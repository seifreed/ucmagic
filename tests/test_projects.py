"""Library tests for the projects endpoints."""

from urllib.parse import parse_qs

from tests.conftest import FakeApi
from ucmagic.client import UCMagic

PID = "68695eaebe69e3fe9ab761e6"
OTHER = "5963ddcc1888db964ad5db79"


def body(fake_api: FakeApi) -> dict[str, list[str]]:
    return parse_qs(fake_api.last.content.decode())


def test_list(client: UCMagic, fake_api: FakeApi) -> None:
    client.projects.list(filters=["name__eq(a)", "color__eq(b)"], order_by="-name")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/v2/projects/"
    assert fake_api.last_query() == {
        "filters": "name__eq(a);color__eq(b)",
        "order_by": "-name",
    }


def test_iter_all(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"id": PID}], "meta": {"has_next": True}})
    fake_api.queue({"resources": [], "meta": {"has_next": True}})
    assert list(client.projects.iter_all(page_size=1)) == [{"id": PID}]
    assert [r.url.params["page_count"] for r in fake_api.requests] == ["1", "2"]


def test_create(client: UCMagic, fake_api: FakeApi) -> None:
    client.projects.create("apt", color="#ff0000", dryrun=True)
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/projects/"
    assert fake_api.last_query() == {"dryrun": "true"}
    assert body(fake_api) == {"name": ["apt"], "color": ["#ff0000"]}


def test_create_without_color(client: UCMagic, fake_api: FakeApi) -> None:
    client.projects.create("apt")
    assert body(fake_api) == {"name": ["apt"]}


def test_get(client: UCMagic, fake_api: FakeApi) -> None:
    client.projects.get(PID, read_mask="name")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == f"/v2/projects/{PID}/"
    assert fake_api.last_query() == {"read_mask": "name"}


def test_get_quotes_the_id(client: UCMagic, fake_api: FakeApi) -> None:
    client.projects.get("a/b")
    assert fake_api.last.url.raw_path == b"/v2/projects/a%2Fb/"


def test_update_derives_update_mask(client: UCMagic, fake_api: FakeApi) -> None:
    client.projects.update(PID, name="new", color="#000000")
    assert fake_api.last.method == "PATCH"
    assert fake_api.last.url.path == f"/v2/projects/{PID}/"
    assert fake_api.last_query() == {"update_mask": "name,color"}
    assert body(fake_api) == {"name": ["new"], "color": ["#000000"]}


def test_update_keeps_explicit_update_mask(client: UCMagic, fake_api: FakeApi) -> None:
    client.projects.update(PID, color="#000000", update_mask="*")
    assert fake_api.last_query() == {"update_mask": "*"}
    assert body(fake_api) == {"color": ["#000000"]}


def test_update_without_fields(client: UCMagic, fake_api: FakeApi) -> None:
    client.projects.update(PID)
    assert fake_api.last_query() == {}
    assert fake_api.last.content == b""


def test_delete(client: UCMagic, fake_api: FakeApi) -> None:
    client.projects.delete(PID, force=True)
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == f"/v2/projects/{PID}/"
    assert fake_api.last_query() == {"force": "true"}


def test_list_members(client: UCMagic, fake_api: FakeApi) -> None:
    client.projects.list_members(PID, member_type="gene", expand_mask="*")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == f"/v2/projects/{PID}/members/"
    assert fake_api.last_query() == {"member_type": "gene", "expand_mask": "*"}


def test_list_members_of_every_type(client: UCMagic, fake_api: FakeApi) -> None:
    client.projects.list_members(PID)
    assert fake_api.last_query() == {}


def test_add_member(client: UCMagic, fake_api: FakeApi) -> None:
    client.projects.add_member(PID, "a" * 64, member_type="file", dryrun=True)
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == f"/v2/projects/{PID}/members/{'a' * 64}/"
    assert fake_api.last_query() == {"member_type": "file", "dryrun": "true"}


def test_remove_member(client: UCMagic, fake_api: FakeApi) -> None:
    client.projects.remove_member(PID, "x/y", member_type="function", force=True)
    assert fake_api.last.method == "DELETE"
    raw_path = fake_api.last.url.raw_path.partition(b"?")[0]
    assert raw_path == f"/v2/projects/{PID}/members/x%2Fy/".encode()
    assert fake_api.last_query() == {"member_type": "function", "force": "true"}


def test_bulk(client: UCMagic, fake_api: FakeApi) -> None:
    client.projects.bulk([PID, OTHER], action="get", strict=True)
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/projects/bulk/"
    assert fake_api.last_query() == {"action": "get", "strict": "true"}
    assert body(fake_api) == {"ids": [f"{PID},{OTHER}"]}


def test_bulk_default_action(client: UCMagic, fake_api: FakeApi) -> None:
    client.projects.bulk([PID])
    assert fake_api.last_query() == {}
