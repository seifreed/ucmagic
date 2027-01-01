"""CLI tests for `ucmagic projects`."""

import json
from urllib.parse import parse_qs

import pytest

from tests.conftest import FakeApi, RunCli

PID = "68695eaebe69e3fe9ab761e6"


def body(fake_api: FakeApi) -> dict[str, list[str]]:
    return parse_qs(fake_api.last.content.decode())


def test_list(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"id": PID}]})
    result = cli("projects", "list", "--filters", "name__eq(a)", "--page-size", "2")
    assert result.code == 0
    assert json.loads(result.stdout) == [{"id": PID}]
    assert fake_api.last.url.path == "/v2/projects/"
    assert fake_api.last_query() == {"filters": "name__eq(a)", "page_size": "2"}


def test_list_all_pages(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"id": "a"}], "meta": {"has_next": True}})
    fake_api.queue({"resources": [{"id": "b"}], "meta": {"has_next": False}})
    result = cli("projects", "list", "--all")
    assert json.loads(result.stdout) == [{"id": "a"}, {"id": "b"}]


def test_create(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("projects", "create", "apt", "--color", "#123456").code == 0
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/projects/"
    assert body(fake_api) == {"name": ["apt"], "color": ["#123456"]}


def test_get(cli: RunCli, fake_api: FakeApi) -> None:
    cli("projects", "get", PID, "--read-mask", "name")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == f"/v2/projects/{PID}/"
    assert fake_api.last_query() == {"read_mask": "name"}


def test_update(cli: RunCli, fake_api: FakeApi) -> None:
    cli("projects", "update", PID, "--name", "new")
    assert fake_api.last.method == "PATCH"
    assert fake_api.last_query() == {"update_mask": "name"}
    assert body(fake_api) == {"name": ["new"]}


def test_update_with_mask(cli: RunCli, fake_api: FakeApi) -> None:
    cli("projects", "update", PID, "--color", "#000000", "--update-mask", "color")
    assert fake_api.last_query() == {"update_mask": "color"}
    assert body(fake_api) == {"color": ["#000000"]}


def test_delete(cli: RunCli, fake_api: FakeApi) -> None:
    cli("projects", "delete", PID, "--force", "--dryrun")
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == f"/v2/projects/{PID}/"
    assert fake_api.last_query() == {"force": "true", "dryrun": "true"}


def test_list_members(cli: RunCli, fake_api: FakeApi) -> None:
    cli("projects", "list-members", PID, "--member-type", "members")
    assert fake_api.last.url.path == f"/v2/projects/{PID}/members/"
    assert fake_api.last_query() == {"member_type": "members"}


def test_add_member(cli: RunCli, fake_api: FakeApi) -> None:
    cli("projects", "add-member", PID, "abc", "--member-type", "rule")
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == f"/v2/projects/{PID}/members/abc/"
    assert fake_api.last_query() == {"member_type": "rule"}


def test_add_member_requires_member_type(cli: RunCli) -> None:
    with pytest.raises(SystemExit):
        cli("projects", "add-member", PID, "abc")


def test_remove_member(cli: RunCli, fake_api: FakeApi) -> None:
    cli("projects", "remove-member", PID, "abc", "--member-type", "genome", "--force")
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == f"/v2/projects/{PID}/members/abc/"
    assert fake_api.last_query() == {"member_type": "genome", "force": "true"}


def test_bulk(cli: RunCli, fake_api: FakeApi) -> None:
    cli("projects", "bulk", PID, "b" * 24, "--action", "get", "--strict")
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/projects/bulk/"
    assert fake_api.last_query() == {"action": "get", "strict": "true"}
    assert body(fake_api) == {"ids": [f"{PID},{'b' * 24}"]}
