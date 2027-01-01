"""CLI tests for ``ucmagic groups``."""

import json
import tomllib
from pathlib import Path

import pytest

from tests.conftest import FakeApi, RunCli

TOKENS = {"resource": {"refresh": "r.e.f", "access": "g.r.p"}}


def test_list(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"name": "team"}]})
    result = cli("groups", "list", "--filters", "name__eq(team)")
    assert result.code == 0
    assert json.loads(result.stdout) == [{"name": "team"}]
    assert fake_api.last.url.path == "/v2/groups/"
    assert fake_api.last_query() == {"filters": "name__eq(team)"}


def test_list_all(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"id": 1}], "meta": {"has_next": True}})
    fake_api.queue({"resources": [{"id": 2}], "meta": {"has_next": False}})
    result = cli("groups", "list", "--all")
    assert result.code == 0
    assert json.loads(result.stdout) == [{"id": 1}, {"id": 2}]


def test_create(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("groups", "create", "team").code == 0
    assert fake_api.last.method == "POST"
    assert fake_api.last.content == b"name=team"


def test_get(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("groups", "get", "g1", "--read-mask", "name").code == 0
    assert fake_api.last.url.path == "/v2/groups/g1/"
    assert fake_api.last_query() == {"read_mask": "name"}


def test_delete(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("groups", "delete", "g1", "--force").code == 0
    assert fake_api.last.method == "DELETE"
    assert fake_api.last_query() == {"force": "true"}


def test_add_member(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("groups", "add-member", "g1", "u1").code == 0
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/groups/g1/members/u1/"


def test_update_member(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("groups", "update-member", "g1", "u1", "--field", "is_admin=1").code == 0
    assert fake_api.last.method == "PATCH"
    assert fake_api.last.content == b"is_admin=1"


def test_remove_member(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("groups", "remove-member", "g1", "u1", "--force").code == 0
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == "/v2/groups/g1/members/u1/"


def test_login_save(
    cli: RunCli, fake_api: FakeApi, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    fake_api.queue(TOKENS)
    result = cli("groups", "login", "g1", "--save")
    assert result.code == 0
    assert fake_api.last.url.path == "/v2/groups/g1/login/"
    saved = tmp_path / "xdg" / "ucmagic" / "config.toml"
    assert json.loads(result.stdout) == {"saved_to": str(saved)}
    assert tomllib.loads(saved.read_text(encoding="utf-8")) == {
        "token": "g.r.p",
        "refresh_token": "r.e.f",
    }


def test_logout(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue(TOKENS)
    result = cli("groups", "logout")
    assert result.code == 0
    assert json.loads(result.stdout) == TOKENS["resource"]
    assert fake_api.last.url.path == "/v2/groups/logout/"
