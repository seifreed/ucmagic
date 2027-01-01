"""Library tests for the auth API endpoints."""

import pytest

from tests.conftest import FakeApi
from ucmagic.client import UCMagic

TOKENS = {"resource": {"refresh": "r.e.f", "access": "a.c.c"}}


def test_issue_jwt(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue(TOKENS)
    assert client.auth.issue_jwt("alice", "s3cret", format="json") == TOKENS
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.host == "api.unknowncyber.com"
    assert fake_api.last.url.path == "/auth/tokens/jwt/issue/"
    assert fake_api.last_query() == {"format": "json"}
    assert fake_api.last.headers["content-type"] == "application/json"
    assert fake_api.last_json() == {"username": "alice", "password": "s3cret"}


def test_refresh_jwt(client: UCMagic, fake_api: FakeApi) -> None:
    client.auth.refresh_jwt("r.e.f")
    assert fake_api.last.url.path == "/auth/tokens/jwt/refresh/"
    assert fake_api.last_json() == {"refresh": "r.e.f"}


def test_group_login(client: UCMagic, fake_api: FakeApi) -> None:
    client.auth.group_login("5f2b3c4d5e6f7a8b9c0d1e2f")
    assert fake_api.last.url.path == "/auth/groups/login/"
    assert fake_api.last_json() == {"id": "5f2b3c4d5e6f7a8b9c0d1e2f"}


def test_group_logout_sends_no_body(client: UCMagic, fake_api: FakeApi) -> None:
    client.auth.group_logout()
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/auth/groups/logout/"
    assert fake_api.last.content == b""


def test_register_account_minimal(client: UCMagic, fake_api: FakeApi) -> None:
    client.auth.register_account("a@example.com", "pw", "pw")
    assert fake_api.last.url.path == "/auth/account/register/"
    assert fake_api.last_json() == {
        "email": "a@example.com",
        "password": "pw",
        "password2": "pw",
    }


def test_register_account_full(client: UCMagic, fake_api: FakeApi) -> None:
    client.auth.register_account(
        "a@example.com",
        "pw",
        "pw",
        first_name="Ada",
        last_name="Lovelace",
        name="ada",
        is_public=False,
    )
    assert fake_api.last_json() == {
        "email": "a@example.com",
        "password": "pw",
        "password2": "pw",
        "first_name": "Ada",
        "last_name": "Lovelace",
        "name": "ada",
        "is_public": False,
    }


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("resend_activation_email", "/auth/account/activate/"),
        ("reset_password", "/auth/password/reset/"),
    ],
)
def test_email_endpoints(
    client: UCMagic, fake_api: FakeApi, method: str, path: str
) -> None:
    getattr(client.auth, method)("a@example.com")
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == path
    assert fake_api.last_json() == {"email": "a@example.com"}


def test_change_password(client: UCMagic, fake_api: FakeApi) -> None:
    client.auth.change_password("old", "new", "new")
    assert fake_api.last.url.path == "/auth/password/change/"
    assert fake_api.last_json() == {
        "current_password": "old",
        "new_password": "new",
        "re_new_password": "new",
    }


def test_deactivate_account(client: UCMagic, fake_api: FakeApi) -> None:
    client.auth.deactivate_account(force=True)
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == "/auth/account/deactivate/"
    assert fake_api.last_query() == {"force": "true"}
