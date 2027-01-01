"""CLI tests for ``ucmagic reports``."""

from pathlib import Path

from tests.conftest import FakeApi, RunCli


def test_html_to_file(cli: RunCli, fake_api: FakeApi, tmp_path: Path) -> None:
    fake_api.queue(content=b"<html></html>", content_type="text/html")
    out = tmp_path / "report.html"
    result = cli("reports", "html", "abc", "--out", str(out))
    assert result.code == 0
    assert out.read_bytes() == b"<html></html>"
    assert fake_api.last.url.path == "/v2/reports/abc/html/"


def test_stix(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"type": "bundle", "objects": []})
    result = cli("reports", "stix", "abc", "-o", "toon")
    assert result.code == 0
    assert "bundle" in result.stdout
    assert fake_api.last.url.path == "/stix/bundle/abc/"
