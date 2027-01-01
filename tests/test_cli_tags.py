"""CLI tests for `ucmagic tags`."""

import json
from urllib.parse import parse_qs

from tests.conftest import FakeApi, RunCli

TID = "5963ddcc1888db964ad5db79"


def body(fake_api: FakeApi) -> dict[str, list[str]]:
    return parse_qs(fake_api.last.content.decode())


def test_list(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"id": TID}]})
    result = cli("tags", "list", "--order-by", "name", "--skip", "1")
    assert result.code == 0
    assert json.loads(result.stdout) == [{"id": TID}]
    assert fake_api.last.url.path == "/v2/tags/"
    assert fake_api.last_query() == {"order_by": "name", "skip_count": "1"}


def test_list_all_pages(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"id": "a"}], "meta": {"has_next": True}})
    fake_api.queue({"resources": [{"id": "b"}], "meta": {"has_next": False}})
    result = cli("-o", "toon", "tags", "list", "--all")
    assert result.code == 0
    assert len(fake_api.requests) == 2


def test_create(cli: RunCli, fake_api: FakeApi) -> None:
    cli("tags", "create", "--name", "apt", "--color", "#123456")
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/tags/"
    assert body(fake_api) == {"name": ["apt"], "color": ["#123456"]}


def test_get(cli: RunCli, fake_api: FakeApi) -> None:
    cli("tags", "get", TID, "--read-mask", "name")
    assert fake_api.last.url.path == f"/v2/tags/{TID}/"
    assert fake_api.last_query() == {"read_mask": "name"}


def test_update(cli: RunCli, fake_api: FakeApi) -> None:
    cli("tags", "update", TID, "--name", "new", "--color", "#000000")
    assert fake_api.last.method == "PATCH"
    assert fake_api.last_query() == {"update_mask": "name,color"}
    assert body(fake_api) == {"name": ["new"], "color": ["#000000"]}


def test_delete(cli: RunCli, fake_api: FakeApi) -> None:
    cli("tags", "delete", TID, "--force")
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == f"/v2/tags/{TID}/"
    assert fake_api.last_query() == {"force": "true"}


def test_list_files(cli: RunCli, fake_api: FakeApi) -> None:
    cli("tags", "list-files", TID, "--expand-mask", "*")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == f"/v2/tags/{TID}/files/"
    assert fake_api.last_query() == {"expand_mask": "*"}


def test_remove_from_files(cli: RunCli, fake_api: FakeApi) -> None:
    cli("tags", "remove-from-files", TID, "--force")
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == f"/v2/tags/{TID}/files/"
    assert fake_api.last_query() == {"force": "true"}


def test_bulk_patch(cli: RunCli, fake_api: FakeApi) -> None:
    cli("tags", "bulk", TID, "a" * 24, "--action", "patch", "--color", "#00ff00")
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/tags/bulk/"
    assert fake_api.last_query() == {"action": "patch", "update_mask": "color"}
    assert body(fake_api) == {"ids": [f"{TID},{'a' * 24}"], "color": ["#00ff00"]}


def test_bulk_delete(cli: RunCli, fake_api: FakeApi) -> None:
    cli("tags", "bulk", TID, "--action", "delete", "--force", "--strict")
    assert fake_api.last_query() == {
        "action": "delete",
        "force": "true",
        "strict": "true",
    }
