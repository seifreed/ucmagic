"""Library tests for the software endpoints."""

from tests.conftest import FakeApi
from ucmagic.client import UCMagic


def test_list_software(client: UCMagic, fake_api: FakeApi) -> None:
    client.software.list_software(order_by="-product_name")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/v2/sw"
    assert fake_api.last_query() == {"order_by": "-product_name"}


def test_iter_software_walks_pages(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"id": "a"}], "meta": {"has_next": True}})
    fake_api.queue({"resources": [], "meta": {"has_next": True}})
    assert list(client.software.iter_software()) == [{"id": "a"}]
    assert len(fake_api.requests) == 2


def test_get_software(client: UCMagic, fake_api: FakeApi) -> None:
    client.software.get_software("s1", expand_mask="versions")
    assert fake_api.last.url.path == "/v2/sw/s1/"
    assert fake_api.last_query() == {"expand_mask": "versions"}


def test_update_software_sends_put_without_body(
    client: UCMagic, fake_api: FakeApi
) -> None:
    client.software.update_software("s1")
    assert fake_api.last.method == "PUT"
    assert fake_api.last.url.path == "/v2/sw/s1/"
    assert fake_api.last.content == b""
