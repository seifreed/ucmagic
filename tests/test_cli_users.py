"""CLI tests for ``ucmagic users``."""

import json

from tests.conftest import FakeApi, RunCli


def test_me(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"resource": {"username": "alice"}})
    result = cli("users", "me", "--read-mask", "username")
    assert result.code == 0
    assert json.loads(result.stdout) == {"username": "alice"}
    assert fake_api.last.url.path == "/v2/users/me/"
    assert fake_api.last_query() == {"read_mask": "username"}


def test_deactivate_account_passes_force(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("users", "deactivate-account", "--force").code == 0
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == "/v2/users/me/"
    assert fake_api.last_query() == {"force": "true"}


def test_list_my_groups(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"name": "team"}]})
    result = cli("-o", "toon", "users", "list-my-groups")
    assert result.code == 0
    assert "team" in result.stdout
    assert fake_api.last.url.path == "/v2/users/me/groups/"


def test_get_my_group(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("users", "get-my-group", "g1", "--expand-mask", "members").code == 0
    assert fake_api.last.url.path == "/v2/users/me/groups/g1/"
    assert fake_api.last_query() == {"expand_mask": "members"}


def test_leave_my_group(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("users", "leave-my-group", "g1", "--force").code == 0
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == "/v2/users/me/groups/g1/"
    assert fake_api.last_query() == {"force": "true"}


def test_update_account(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("users", "update-account", "--name", "Ada", "--no-public").code == 0
    assert fake_api.last.method == "PATCH"
    assert fake_api.last.url.path == "/v2/users/me/"
    assert fake_api.last_query() == {"update_mask": "name,is_public"}
    assert fake_api.last.content == b"name=Ada&is_public=false"


def test_update_preferences(cli: RunCli, fake_api: FakeApi) -> None:
    result = cli(
        "users",
        "update-preferences",
        "--theme",
        "light",
        "--twenty-four-hour-clock",
        "--field",
        "lang=en",
    )
    assert result.code == 0
    assert fake_api.last.url.path == "/v2/users/me/preferences/"
    assert fake_api.last.content == b"lang=en&theme=light&twenty_four_hour_clock=true"


def test_update_preferences_rejects_malformed_field(
    cli: RunCli, fake_api: FakeApi
) -> None:
    result = cli("users", "update-preferences", "--field", "novalue")
    assert result.code == 1
    assert "expected KEY=VALUE" in result.stderr
    assert fake_api.requests == []


def test_update_notification_preferences(cli: RunCli, fake_api: FakeApi) -> None:
    result = cli(
        "users",
        "update-notification-preferences",
        "app",
        "--field",
        "labels_inferred=true",
    )
    assert result.code == 0
    assert fake_api.last.url.path == "/v2/users/me/preferences/notifications/"
    assert fake_api.last_query() == {"update_mask": "labels_inferred"}
    assert fake_api.last.content == b"labels_inferred=true&notification_type=app"


def test_update_notifications(cli: RunCli, fake_api: FakeApi) -> None:
    result = cli(
        "users", "update-notifications", "u1", "--notification", "n1", "--dryrun"
    )
    assert result.code == 0
    assert fake_api.last.url.path == "/v2/users/u1/notifications/"
    assert fake_api.last_query() == {"update_mask": "notifications", "dryrun": "true"}
    assert fake_api.last.content == b"notifications=n1"


def test_get_user(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("users", "get-user", "u1", "--dynamic-mask", "x").code == 0
    assert fake_api.last.url.path == "/v2/users/u1/"
    assert fake_api.last_query() == {"dynamic_mask": "x"}


def test_get_user_usage(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("users", "get-user-usage", "u1").code == 0
    assert fake_api.last.url.path == "/v2/users/u1/usage/"


def test_cli_notifications(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"id": "n1"}], "meta": {"has_next": False}})
    assert '"n1"' in cli("users", "list-notifications", "--all").stdout
    assert cli("users", "list-notifications", "--page-size", "5").code == 0
    assert fake_api.last_query() == {"page_size": "5"}
    assert cli("users", "update-notification", "n1", "--read").code == 0
    assert fake_api.last.content == b"is_read=true"
    result = cli("users", "update-notification", "n1")
    assert (result.code, result.stderr) == (1, "error: nothing to update\n")
