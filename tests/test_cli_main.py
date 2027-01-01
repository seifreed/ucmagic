"""Global CLI behaviour: output formats, envelopes, files and errors."""

from pathlib import Path

import pytest

from tests.conftest import FakeApi, RunCli
from ucmagic._version import __version__
from ucmagic.cli import main as cli_main

ME = {"resource": {"id": "u1", "email": "a@b.c"}, "errors": [], "warnings": []}


def test_json_is_default_and_unwraps(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue(ME)
    result = cli("users", "me")
    assert result.code == 0
    assert result.stdout == '{\n  "id": "u1",\n  "email": "a@b.c"\n}\n'


@pytest.mark.parametrize(
    "argv",
    [("-o", "toon", "users", "me"), ("users", "me", "-o", "toon")],
)
def test_toon_output_before_or_after_command(
    cli: RunCli, fake_api: FakeApi, argv: tuple[str, ...]
) -> None:
    fake_api.queue(ME)
    assert cli(*argv).stdout == "id: u1\nemail: a@b.c\n"


def test_full_envelope(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue(ME)
    assert '"errors": []' in cli("users", "me", "--full").stdout


def test_out_writes_text_file(cli: RunCli, fake_api: FakeApi, tmp_path: Path) -> None:
    fake_api.queue(ME)
    target = tmp_path / "me.json"
    result = cli("--out", str(target), "users", "me")
    assert (result.code, result.stdout) == (0, "")
    assert '"u1"' in target.read_text(encoding="utf-8")


def test_bytes_to_stdout_and_file(
    cli: RunCli, fake_api: FakeApi, tmp_path: Path
) -> None:
    sha = "a" * 40
    fake_api.queue(content=b"\x00MZ")
    assert cli("files", "download", sha).stdout_bytes == b"\x00MZ"
    fake_api.queue(content=b"\x00MZ")
    target = tmp_path / "sample.bin"
    assert cli("files", "download", sha, "--out", str(target)).code == 0
    assert target.read_bytes() == b"\x00MZ"


def test_iterators_are_materialised(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"id": "t1"}], "meta": {"has_next": False}})
    assert '"t1"' in cli("tags", "list", "--all").stdout


def test_api_error_exit_code(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"message": "Unauthorized", "errors": []}, status=401)
    result = cli("users", "me")
    assert (result.code, result.stdout) == (1, "")
    assert result.stderr == "error: HTTP 401: Unauthorized\n"


def test_connection_flags_override_env(cli: RunCli, fake_api: FakeApi) -> None:
    result = cli(
        "--token",
        "a.b.c",
        "--base-url",
        "https://example.test",
        "--auth-scheme",
        "bearer",
        "users",
        "me",
        env={},
    )
    assert result.code == 0
    assert str(fake_api.last.url).startswith("https://example.test/v2/users/me/")
    assert fake_api.last.headers["Authorization"] == "Bearer a.b.c"


def test_config_error(cli: RunCli, tmp_path: Path) -> None:
    result = cli("--config", str(tmp_path / "missing.toml"), "users", "me")
    assert result.code == 1
    assert "config file not found" in result.stderr


def test_main_entry_point(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.argv", ["ucmagic", "--version"])
    with pytest.raises(SystemExit) as info:
        cli_main.main()
    assert info.value.code == 0
    assert capsys.readouterr().out.strip() == __version__


def test_zero_query_values_are_sent(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [], "meta": {}})
    assert cli("tags", "list", "--page-size", "0", "--skip", "0").code == 0
    assert fake_api.last_query() == {"page_size": "0", "skip_count": "0"}


def test_timeout_flag_is_validated(cli: RunCli) -> None:
    result = cli("--timeout", "0", "users", "me")
    assert (result.code, result.stderr) == (1, "error: timeout must be positive\n")


def test_empty_response_prints_nothing(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue(content=b"")
    result = cli("projects", "delete", "p1", "--force")
    assert (result.code, result.stdout) == (0, "")
