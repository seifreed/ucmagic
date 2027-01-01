"""CLI tests for ``ucmagic support``."""

from tests.conftest import FakeApi, RunCli


def test_report_bug(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue(content=b"")
    result = cli(
        "support",
        "report-bug",
        "--description",
        "broken",
        "--field",
        "page=files",
        "--field",
        "note=a=b",
    )
    assert result.code == 0
    assert result.stdout_bytes == b""
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/support/bug/"
    assert fake_api.last.content == b"page=files&note=a%3Db&description=broken"


def test_report_bug_rejects_malformed_field(cli: RunCli, fake_api: FakeApi) -> None:
    result = cli("support", "report-bug", "--field", "=value")
    assert result.code == 1
    assert "expected KEY=VALUE" in result.stderr
    assert fake_api.requests == []
