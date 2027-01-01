"""The skill's generated API reference must match the code."""

import runpy
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1] / "skills" / "ucmagic-web-discovery"
SCRIPT = SKILL / "scripts" / "list-api.py"
REFERENCE = SKILL / "references" / "api-reference.md"


def test_reference_is_up_to_date(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as info:
        runpy.run_path(str(SCRIPT), run_name="__main__")
    assert info.value.code == 0
    generated = capsys.readouterr().out
    assert "### `magic.v0.samples`" in generated
    assert "- `ucmagic files upload " in generated
    assert generated == REFERENCE.read_text(encoding="utf-8"), (
        "references/api-reference.md is stale: regenerate it with "
        "`venv/bin/python -I skills/ucmagic-web-discovery/scripts/list-api.py "
        "> skills/ucmagic-web-discovery/references/api-reference.md`"
    )


def test_importing_does_not_print(capsys: pytest.CaptureFixture[str]) -> None:
    namespace = runpy.run_path(str(SCRIPT), run_name="list_api")
    assert callable(namespace["main"])
    assert capsys.readouterr().out == ""


def test_source_signature_rejects_non_plain_functions() -> None:
    namespace = runpy.run_path(str(SCRIPT), run_name="list_api")

    async def coroutine() -> None:
        """Not a plain ``def``."""

    with pytest.raises(TypeError, match="is not a plain function"):
        namespace["_source_signature"](coroutine)
