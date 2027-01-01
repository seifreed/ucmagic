"""Library tests for the groups endpoints."""

from tests.conftest import FakeApi
from ucmagic.client import UCMagic


def test_list_groups(client: UCMagic, fake_api: FakeApi) -> None:
    client.groups.list_groups(page_size=5)
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/v2/groups/"
    assert fake_api.last_query() == {"page_size": "5"}


def test_iter_groups_walks_pages(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"id": 1}], "meta": {"has_next": True}})
    fake_api.queue({"resources": [{"id": 2}], "meta": {"has_next": False}})
    assert list(client.groups.iter_groups(page_size=1)) == [{"id": 1}, {"id": 2}]
    assert [r.url.params["page_count"] for r in fake_api.requests] == ["1", "2"]


def test_create_group(client: UCMagic, fake_api: FakeApi) -> None:
    client.groups.create_group("team")
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/groups/"
    assert fake_api.last.content == b"name=team"


def test_get_group_quotes_id(client: UCMagic, fake_api: FakeApi) -> None:
    client.groups.get_group("a/b")
    assert fake_api.last.url.raw_path.startswith(b"/v2/groups/a%2Fb/")


def test_delete_group(client: UCMagic, fake_api: FakeApi) -> None:
    client.groups.delete_group("g1", force=True)
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == "/v2/groups/g1/"
    assert fake_api.last_query() == {"force": "true"}


def test_add_group_member(client: UCMagic, fake_api: FakeApi) -> None:
    client.groups.add_group_member("g1", "u1")
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/groups/g1/members/u1/"
    assert fake_api.last.content == b""


def test_update_group_member(client: UCMagic, fake_api: FakeApi) -> None:
    client.groups.update_group_member("g1", "u1", fields={"is_admin": "true"})
    assert fake_api.last.method == "PATCH"
    assert fake_api.last.url.path == "/v2/groups/g1/members/u1/"
    assert fake_api.last_query() == {"update_mask": "is_admin"}
    assert fake_api.last.content == b"is_admin=true"


def test_update_group_member_without_fields(client: UCMagic, fake_api: FakeApi) -> None:
    client.groups.update_group_member("g1", "u1", fields={})
    assert fake_api.last_query() == {}


def test_remove_group_member(client: UCMagic, fake_api: FakeApi) -> None:
    client.groups.remove_group_member("g1", "u1", force=True)
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == "/v2/groups/g1/members/u1/"
    assert fake_api.last_query() == {"force": "true"}


def test_group_login(client: UCMagic, fake_api: FakeApi) -> None:
    client.groups.group_login("g1")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/v2/groups/g1/login/"


def test_group_logout(client: UCMagic, fake_api: FakeApi) -> None:
    client.groups.group_logout()
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/v2/groups/logout/"
