"""Library tests for the reports endpoints."""

from tests.conftest import FakeApi
from ucmagic.client import UCMagic


def test_get_report_html_returns_bytes(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue(content=b"<html></html>", content_type="text/html")
    assert client.reports.get_report_html("abc") == b"<html></html>"
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/v2/reports/abc/html/"


def test_get_stix_bundle_uses_host_root(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue({"objects": []})
    assert client.reports.get_stix_bundle("abc", no_links=True) == {"objects": []}
    assert fake_api.last.url.path == "/stix/bundle/abc/"
    assert fake_api.last_query() == {"no_links": "true"}
