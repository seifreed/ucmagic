"""Library tests for the users endpoints."""

import pytest

from tests.conftest import FakeApi
from ucmagic.client import UCMagic


def test_me(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue({"resource": {"username": "alice"}})
    result = client.users.me(read_mask=["username", "email"], expand_mask="groups")
    assert result == {"resource": {"username": "alice"}}
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/v2/users/me/"
    assert fake_api.last_query() == {
        "read_mask": "username,email",
        "expand_mask": "groups",
    }


def test_deactivate_account(client: UCMagic, fake_api: FakeApi) -> None:
    client.users.deactivate_account(force=True)
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == "/v2/users/me/"
    assert fake_api.last_query() == {"force": "true"}


def test_list_my_groups(client: UCMagic, fake_api: FakeApi) -> None:
    client.users.list_my_groups(no_links=True)
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/v2/users/me/groups/"
    assert fake_api.last_query() == {"no_links": "true"}


def test_get_my_group_quotes_the_id(client: UCMagic, fake_api: FakeApi) -> None:
    client.users.get_my_group("a/b", read_mask="name")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.raw_path.startswith(b"/v2/users/me/groups/a%2Fb/")
    assert fake_api.last_query() == {"read_mask": "name"}


def test_leave_my_group(client: UCMagic, fake_api: FakeApi) -> None:
    client.users.leave_my_group("5f2b3c4d5e6f7a8b9c0d1e2f", force=True)
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == "/v2/users/me/groups/5f2b3c4d5e6f7a8b9c0d1e2f/"
    assert fake_api.last_query() == {"force": "true"}


def test_update_account_defaults_update_mask(
    client: UCMagic, fake_api: FakeApi
) -> None:
    client.users.update_account(name="Ada", public=False)
    assert fake_api.last.method == "PATCH"
    assert fake_api.last.url.path == "/v2/users/me/"
    assert fake_api.last_query() == {"update_mask": "name,is_public"}
    assert fake_api.last.content == b"name=Ada&is_public=false"


def test_update_account_keeps_explicit_update_mask(
    client: UCMagic, fake_api: FakeApi
) -> None:
    client.users.update_account(public=True, update_mask="is_public")
    assert fake_api.last_query() == {"update_mask": "is_public"}
    assert fake_api.last.content == b"is_public=true"


def test_update_account_without_fields_sends_no_mask(
    client: UCMagic, fake_api: FakeApi
) -> None:
    client.users.update_account()
    assert fake_api.last_query() == {}
    assert fake_api.last.content == b""


def test_update_preferences(client: UCMagic, fake_api: FakeApi) -> None:
    client.users.update_preferences(
        theme="dark", twenty_four_hour_clock=True, fields={"lang": "en"}
    )
    assert fake_api.last.method == "PATCH"
    assert fake_api.last.url.path == "/v2/users/me/preferences/"
    assert fake_api.last_query() == {"update_mask": "lang,theme,twenty_four_hour_clock"}
    assert fake_api.last.content == b"lang=en&theme=dark&twenty_four_hour_clock=true"


def test_update_notification_preferences(client: UCMagic, fake_api: FakeApi) -> None:
    client.users.update_notification_preferences(
        "email", fields={"matches_found": "false"}
    )
    assert fake_api.last.method == "PATCH"
    assert fake_api.last.url.path == "/v2/users/me/preferences/notifications/"
    assert fake_api.last_query() == {"update_mask": "matches_found"}
    assert fake_api.last.content == b"matches_found=false&notification_type=email"


def test_update_notification_preferences_without_fields_sends_no_mask(
    client: UCMagic, fake_api: FakeApi
) -> None:
    client.users.update_notification_preferences("app", fields={})
    assert fake_api.last_query() == {}
    assert fake_api.last.content == b"notification_type=app"


def test_update_notification_preferences_keeps_explicit_mask(
    client: UCMagic, fake_api: FakeApi
) -> None:
    client.users.update_notification_preferences(
        "sms", fields={"matches_found": "true"}, update_mask="matches_found"
    )
    assert fake_api.last_query() == {"update_mask": "matches_found"}


def test_update_user_notifications(client: UCMagic, fake_api: FakeApi) -> None:
    client.users.update_user_notifications("u1", ["n1", "n2"])
    assert fake_api.last.method == "PATCH"
    assert fake_api.last.url.path == "/v2/users/u1/notifications/"
    assert fake_api.last_query() == {"update_mask": "notifications"}
    assert fake_api.last.content == b"notifications=n1&notifications=n2"


def test_get_user(client: UCMagic, fake_api: FakeApi) -> None:
    client.users.get_user("u/1", dynamic_mask="stats")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.raw_path.startswith(b"/v2/users/u%2F1/")
    assert fake_api.last_query() == {"dynamic_mask": "stats"}


def test_get_user_usage(client: UCMagic, fake_api: FakeApi) -> None:
    client.users.get_user_usage("u1")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/v2/users/u1/usage/"


def test_list_and_iter_notifications(client: UCMagic, fake_api: FakeApi) -> None:
    client.users.list_notifications(page_size=2)
    assert fake_api.last.url.path == "/v2/users/me/notifications/"
    assert fake_api.last_query() == {"page_size": "2"}
    fake_api.queue({"resources": [{"id": "n1"}], "meta": {"has_next": True}})
    fake_api.queue({"resources": [{"id": "n2"}], "meta": {"has_next": False}})
    assert [n["id"] for n in client.users.iter_notifications()] == ["n1", "n2"]


def test_update_notification(client: UCMagic, fake_api: FakeApi) -> None:
    client.users.update_notification("n/1", is_read=True, toastify=False)
    assert fake_api.last.method == "PATCH"
    assert fake_api.last.url.raw_path.startswith(b"/v2/users/me/notifications/n%2F1/")
    assert fake_api.last_query() == {"update_mask": "is_read,toastify"}
    assert fake_api.last.content == b"is_read=true&toastify=false"
    with pytest.raises(ValueError, match="nothing to update"):
        client.users.update_notification("n1")
