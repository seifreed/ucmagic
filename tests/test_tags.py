"""Library tests for the tags endpoints."""

from urllib.parse import parse_qs

from tests.conftest import FakeApi
from ucmagic.client import UCMagic

TID = "5963ddcc1888db964ad5db79"
OTHER = "68695eaebe69e3fe9ab761e6"


def body(fake_api: FakeApi) -> dict[str, list[str]]:
    return parse_qs(fake_api.last.content.decode())


def test_list(client: UCMagic, fake_api: FakeApi) -> None:
    client.tags.list(order_by=["name", "-color"], page_size=3)
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/v2/tags/"
    assert fake_api.last_query() == {"order_by": "name,-color", "page_size": "3"}


def test_iter_all(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"id": "a"}], "meta": {"has_next": True}})
    fake_api.queue({"resources": [{"id": "b"}], "meta": {"has_next": False}})
    assert list(client.tags.iter_all()) == [{"id": "a"}, {"id": "b"}]
    assert [r.url.params["page_count"] for r in fake_api.requests] == ["1", "2"]


def test_create(client: UCMagic, fake_api: FakeApi) -> None:
    client.tags.create(name="apt", color="#ff0000", dryrun=True)
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/tags/"
    assert fake_api.last_query() == {"dryrun": "true"}
    assert body(fake_api) == {"name": ["apt"], "color": ["#ff0000"]}


def test_get(client: UCMagic, fake_api: FakeApi) -> None:
    client.tags.get(TID, read_mask="name")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == f"/v2/tags/{TID}/"
    assert fake_api.last_query() == {"read_mask": "name"}


def test_get_quotes_the_id(client: UCMagic, fake_api: FakeApi) -> None:
    client.tags.get("a/b")
    assert fake_api.last.url.raw_path == b"/v2/tags/a%2Fb/"


def test_update_derives_update_mask(client: UCMagic, fake_api: FakeApi) -> None:
    client.tags.update(TID, color="#000000")
    assert fake_api.last.method == "PATCH"
    assert fake_api.last.url.path == f"/v2/tags/{TID}/"
    assert fake_api.last_query() == {"update_mask": "color"}
    assert body(fake_api) == {"color": ["#000000"]}


def test_update_keeps_explicit_update_mask(client: UCMagic, fake_api: FakeApi) -> None:
    client.tags.update(TID, name="n", color="#000000", update_mask=["name"])
    assert fake_api.last_query() == {"update_mask": "name"}


def test_update_without_fields(client: UCMagic, fake_api: FakeApi) -> None:
    client.tags.update(TID)
    assert fake_api.last_query() == {}


def test_delete(client: UCMagic, fake_api: FakeApi) -> None:
    client.tags.delete(TID, force=True)
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == f"/v2/tags/{TID}/"
    assert fake_api.last_query() == {"force": "true"}


def test_list_files(client: UCMagic, fake_api: FakeApi) -> None:
    client.tags.list_files(TID, expand_mask="*")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == f"/v2/tags/{TID}/files/"
    assert fake_api.last_query() == {"expand_mask": "*"}


def test_remove_from_files(client: UCMagic, fake_api: FakeApi) -> None:
    client.tags.remove_from_files(TID, force=True)
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == f"/v2/tags/{TID}/files/"
    assert fake_api.last_query() == {"force": "true"}


def test_bulk_get(client: UCMagic, fake_api: FakeApi) -> None:
    client.tags.bulk([TID, OTHER], action="get", read_mask="name")
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/tags/bulk/"
    assert fake_api.last_query() == {"action": "get", "read_mask": "name"}
    assert body(fake_api) == {"ids": [f"{TID},{OTHER}"]}


def test_bulk_patch_derives_update_mask(client: UCMagic, fake_api: FakeApi) -> None:
    client.tags.bulk([TID], action="patch", color="#00ff00")
    assert fake_api.last_query() == {"action": "patch", "update_mask": "color"}
    assert body(fake_api) == {"ids": [TID], "color": ["#00ff00"]}


def test_bulk_color_without_patch_keeps_mask_unset(
    client: UCMagic, fake_api: FakeApi
) -> None:
    client.tags.bulk([TID], color="#00ff00")
    assert fake_api.last_query() == {}
    assert body(fake_api) == {"ids": [TID], "color": ["#00ff00"]}


def test_bulk_delete(client: UCMagic, fake_api: FakeApi) -> None:
    client.tags.bulk([TID], action="delete", force=True, strict=True)
    assert fake_api.last_query() == {
        "action": "delete",
        "force": "true",
        "strict": "true",
    }
