"""Tests for scripts/check_eol.py, run against a fake eol-cli executable."""

from __future__ import annotations

import json
import os
import runpy
import stat
import sys
from pathlib import Path
from typing import Any

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "check_eol.py"
sys.path.insert(0, str(SCRIPT.parent))

import check_eol  # noqa: E402

NAME_OR_FLAG = "lacks a string 'name' and a boolean 'isEol'"


def release_json(name: str, *, is_eol: bool, eol_from: Any = "2030-10-31") -> str:
    return json.dumps({"result": {"name": name, "isEol": is_eol, "eolFrom": eol_from}})


def fake_eol_cli(tmp_path: Path, responses: dict[str, tuple[int, str, str]]) -> str:
    """Write a fake eol-cli that answers each release cycle with a canned response."""
    body = (
        "import sys\n"
        f"responses = {responses!r}\n"
        "code, out, err = responses[sys.argv[4]]\n"
        "sys.stdout.write(out)\n"
        "sys.stderr.write(err)\n"
        "sys.exit(code)\n"
    )
    if os.name == "nt":
        # Windows cannot run a script through a shebang: add a .cmd launcher,
        # which shutil.which finds through PATHEXT.
        (tmp_path / "eol-cli.py").write_text(body)
        launcher = tmp_path / "eol-cli.cmd"
        launcher.write_text(f'@"{sys.executable}" "%~dp0eol-cli.py" %*\r\n')
        return str(launcher)
    script = tmp_path / "eol-cli"
    script.write_text(f"#!{sys.executable}\n{body}")
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    return str(script)


def test_supported_cycles_pass(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    exe = fake_eol_cli(
        tmp_path,
        {
            "3.13": (0, release_json("3.13", is_eol=False, eol_from="2029-10-31"), ""),
            "3.14": (0, release_json("3.14", is_eol=False, eol_from=None), ""),
        },
    )
    assert check_eol.main(["3.13", "3.14"], executable=exe) == 0
    out = capsys.readouterr()
    assert out.out.splitlines() == [
        "python 3.13 isEol: False eolFrom: 2029-10-31",
        "python 3.14 isEol: False eolFrom: None",
    ]
    assert out.err == ""


def test_eol_cycle_fails_but_all_cycles_are_checked(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    exe = fake_eol_cli(
        tmp_path,
        {
            "3.8": (0, release_json("3.8", is_eol=True, eol_from="2024-10-07"), ""),
            "3.13": (0, release_json("3.13", is_eol=False), ""),
        },
    )
    assert check_eol.main(["3.8", "3.13"], executable=exe) == 1
    out = capsys.readouterr()
    assert out.out.splitlines() == [
        "python 3.8 isEol: True eolFrom: 2024-10-07",
        "python 3.13 isEol: False eolFrom: 2030-10-31",
    ]
    assert out.err == "error: python 3.8 is end-of-life\n"


@pytest.mark.parametrize(
    ("response", "message"),
    [
        ((1, "", "Error: no release\n"), "failed for 9.9 (exit 1): Error: no release"),
        ((2, "only stdout\n", ""), "failed for 9.9 (exit 2): only stdout"),
        ((0, "not json", ""), "returned invalid JSON for 9.9"),
        ((0, "[]", ""), "output for 9.9 has no 'result' object"),
        ((0, '{"result": "x"}', ""), "output for 9.9 has no 'result' object"),
        ((0, '{"result": {"name": 3, "isEol": false}}', ""), NAME_OR_FLAG),
        ((0, '{"result": {"name": "9.9", "isEol": "no"}}', ""), NAME_OR_FLAG),
        (
            (0, release_json("9.9", is_eol=False, eol_from=1), ""),
            "non-string 'eolFrom'",
        ),
    ],
)
def test_eol_cli_failures_and_invalid_output_fail(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    response: tuple[int, str, str],
    message: str,
) -> None:
    exe = fake_eol_cli(
        tmp_path, {"9.9": response, "3.13": (0, release_json("3.13", is_eol=False), "")}
    )
    assert check_eol.main(["9.9", "3.13"], executable=exe) == 1
    out = capsys.readouterr()
    assert out.out == "python 3.13 isEol: False eolFrom: 2030-10-31\n"
    assert out.err.startswith("error: eol-cli ")
    assert message in out.err


def test_missing_eol_cli_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    assert check_eol.main(["3.13"]) == 1
    err = capsys.readouterr().err
    assert err == "error: eol-cli not found on PATH; install it to run the check\n"


def test_eol_cli_is_found_on_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_eol_cli(tmp_path, {"3.13": (0, release_json("3.13", is_eol=False), "")})
    monkeypatch.setenv("PATH", str(tmp_path))
    assert check_eol.main(["3.13"]) == 0
    assert capsys.readouterr().out == "python 3.13 isEol: False eolFrom: 2030-10-31\n"


def test_cycle_argument_is_required(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc_info:
        check_eol.main([])
    assert exc_info.value.code == 2
    assert "CYCLE" in capsys.readouterr().err


def test_runs_as_a_script(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fake_eol_cli(tmp_path, {"3.13": (0, release_json("3.13", is_eol=True), "")})
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "3.13"])
    with pytest.raises(SystemExit) as exc_info:
        runpy.run_path(str(SCRIPT), run_name="__main__")
    assert exc_info.value.code == 1
    assert capsys.readouterr().out == "python 3.13 isEol: True eolFrom: 2030-10-31\n"
