"""Library tests for the support endpoints."""

from tests.conftest import FakeApi
from ucmagic.client import UCMagic


def test_report_bug_sends_description_and_fields(
    client: UCMagic, fake_api: FakeApi
) -> None:
    fake_api.queue(content=b"")
    result = client.support.report_bug(
        description="upload hangs", fields={"page": "files"}, no_links=True
    )
    assert result is None
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/support/bug/"
    assert fake_api.last_query() == {"no_links": "true"}
    assert fake_api.last.content == b"page=files&description=upload+hangs"


def test_report_bug_without_body(client: UCMagic, fake_api: FakeApi) -> None:
    client.support.report_bug()
    assert fake_api.last.url.path == "/v2/support/bug/"
    assert fake_api.last.content == b""
