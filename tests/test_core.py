"""Transport, query encoding, pagination and output rendering."""

import io
import json
from typing import Any

import httpx
import pytest

from tests.conftest import TOKEN, FakeApi
from ucmagic._version import __version__
from ucmagic.client import UCMagic
from ucmagic.config import Settings
from ucmagic.errors import ApiError, UCMagicError
from ucmagic.output import render, unwrap
from ucmagic.params import encode_query
from ucmagic.resources.base import iter_pages
from ucmagic.transport import HttpTransport


def transport(fake_api: FakeApi, **settings: Any) -> HttpTransport:
    return HttpTransport(Settings(**settings), fake_api.http_client())


def test_encode_query() -> None:
    assert encode_query(
        {
            "a": None,
            "t": True,
            "f": False,
            "n": 3,
            "x": 0.5,
            "s": "v",
            "read_mask": ["id", "name"],
            "filters": ["a__eq(1)", "b__eq(2)"],
        }
    ) == {
        "t": "true",
        "f": "false",
        "n": "3",
        "x": "0.5",
        "s": "v",
        "read_mask": "id,name",
        "filters": "a__eq(1);b__eq(2)",
    }


def test_request_builds_url_headers_and_query(fake_api: FakeApi) -> None:
    api = transport(fake_api, token=TOKEN, base_url="https://h")
    assert api.request("GET", "/files/", query={"page_size": 2}) == {
        "resource": {},
        "errors": [],
        "warnings": [],
    }
    request = fake_api.last
    assert str(request.url) == "https://h/v2/files/?page_size=2"
    assert request.headers["X-API-KEY"] == TOKEN
    assert request.headers["User-Agent"] == f"ucmagic/{__version__}"


@pytest.mark.parametrize(
    ("service", "url"),
    [
        ("auth", "https://h/auth/x/"),
        ("jucy", "https://j/apiv2/x/"),
        ("root", "https://h/x/"),
        ("v0", "https://h/v0/x/"),
    ],
)
def test_services(fake_api: FakeApi, service: Any, url: str) -> None:
    transport(fake_api, base_url="https://h", jucy_url="https://j").request(
        "POST", "/x/", service=service
    )
    assert str(fake_api.last.url) == url
    assert "authorization" not in fake_api.last.headers


def test_form_files_and_json(fake_api: FakeApi) -> None:
    api = transport(fake_api)
    api.request(
        "POST",
        "/files/",
        form={"tags": ["a", "b"], "notes": "n"},
        files=[("filedata", ("s.bin", io.BytesIO(b"MZ")))],
    )
    body = fake_api.last.content
    assert b'name="tags"\r\n\r\na' in body
    assert b'name="tags"\r\n\r\nb' in body
    assert b'filename="s.bin"' in body
    api.request("POST", "/x/", json={"k": "v"})
    assert fake_api.last_json() == {"k": "v"}


def test_non_json_response_returns_bytes(fake_api: FakeApi) -> None:
    fake_api.queue(content=b"\x00raw")
    assert transport(fake_api).request("GET", "/d") == b"\x00raw"


def test_api_error_from_envelope(fake_api: FakeApi) -> None:
    fake_api.queue(
        {
            "message": "Unauthorized",
            "errors": [{"code": "UNAUTHORIZED_ACCESS", "message": "Denied"}, "junk"],
            "meta": {"performance": {"request_id": "rid"}},
        },
        status=401,
    )
    with pytest.raises(ApiError) as info:
        transport(fake_api).request("GET", "/users/me/")
    error = info.value
    assert (error.status, error.message, error.request_id) == (
        401,
        "Unauthorized",
        "rid",
    )
    assert error.errors == [{"code": "UNAUTHORIZED_ACCESS", "message": "Denied"}]
    assert str(error) == "HTTP 401: Unauthorized (UNAUTHORIZED_ACCESS: Denied)"


@pytest.mark.parametrize(
    "payload",
    [
        {"errors": "bad", "meta": "bad"},
        {"meta": {"performance": "bad"}},
        {"meta": {"performance": {"request_id": 5}}},
    ],
)
def test_api_error_tolerates_odd_envelopes(fake_api: FakeApi, payload: Any) -> None:
    fake_api.queue(payload, status=404)
    with pytest.raises(ApiError) as info:
        transport(fake_api).request("GET", "/x")
    assert (info.value.message, info.value.errors, info.value.request_id) == (
        "Not Found",
        [],
        None,
    )
    assert str(info.value) == "HTTP 404: Not Found"


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(500, content=b"<html>", headers={"content-type": "text/html"}),
        httpx.Response(502, json=["not", "a", "dict"]),
    ],
)
def test_api_error_without_envelope(response: httpx.Response) -> None:
    client = httpx.Client(transport=httpx.MockTransport(lambda _: response))
    with pytest.raises(ApiError, match=rf"HTTP {response.status_code}: "):
        HttpTransport(Settings(), client).request("GET", "/x")


def test_api_error_without_reason_phrase() -> None:
    response = httpx.Response(599, json={})
    client = httpx.Client(transport=httpx.MockTransport(lambda _: response))
    with pytest.raises(ApiError, match="HTTP 599: error"):
        HttpTransport(Settings(), client).request("GET", "/x")
    plain = httpx.Response(599, content=b"")
    client = httpx.Client(transport=httpx.MockTransport(lambda _: plain))
    with pytest.raises(ApiError, match="HTTP 599: error"):
        HttpTransport(Settings(), client).request("GET", "/x")


def test_network_error_is_wrapped() -> None:
    def fail(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("boom", request=request)

    client = httpx.Client(transport=httpx.MockTransport(fail))
    with pytest.raises(UCMagicError, match="request to /x failed: boom"):
        HttpTransport(Settings(), client).request("GET", "/x")


def test_transport_context_manager_closes(fake_api: FakeApi) -> None:
    client = fake_api.http_client()
    with HttpTransport(Settings(), client):
        pass
    assert client.is_closed
    assert HttpTransport(Settings())._client.timeout.read == 60.0


def test_iter_pages() -> None:
    pages = {
        1: {"resources": [1, 2], "meta": {"has_next": True}},
        2: {"resources": [3], "meta": {"has_next": False}},
    }
    assert list(iter_pages(pages.__getitem__)) == [1, 2, 3]
    assert (
        list(iter_pages(lambda _: {"resources": [], "meta": {"has_next": True}})) == []
    )
    assert list(iter_pages(lambda _: {"resources": [9]})) == [9]


def test_unwrap_and_render() -> None:
    assert unwrap({"resource": {"a": 1}}) == {"a": 1}
    assert unwrap({"resources": [1]}) == [1]
    assert unwrap({"data": [2], "meta": {}}) == [2]
    assert unwrap({"other": 1}) == {"other": 1}
    assert unwrap([1]) == [1]
    assert render({"a": "é"}, "json") == '{\n  "a": "é"\n}'
    assert render({"rows": [{"x": 1}, {"x": 2}]}, "toon") == "rows[2]{x}:\n  1\n  2"


def test_client_from_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("UCMAGIC", "envkey")
    with UCMagic.from_env() as magic:
        assert magic.settings.token == "envkey"
    assert UCMagic().settings == Settings()


def test_encode_query_rejects_unsupported_values() -> None:
    assert encode_query({"ids": (1, 2)}) == {"ids": "1,2"}
    with pytest.raises(TypeError, match="'bad'"):
        encode_query({"bad": {"a": 1}})


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        ({"detail": "Sample not found", "title": "Not Found"}, "Sample not found"),
        ({"title": "Conflict"}, "Conflict"),
    ],
)
def test_problem_json_errors(fake_api: FakeApi, payload: Any, message: str) -> None:
    fake_api.queue(payload, status=409)
    with pytest.raises(ApiError, match=f"HTTP 409: {message}"):
        transport(fake_api).request("GET", "/samples/x", service="v0")


def test_empty_body_returns_none(fake_api: FakeApi) -> None:
    fake_api.responses.append(
        httpx.Response(200, headers={"content-type": "application/json"})
    )
    assert transport(fake_api).request("DELETE", "/projects/p/") is None


def test_invalid_json_body_is_reported(fake_api: FakeApi) -> None:
    fake_api.queue(content=b"<html>", content_type="application/json")
    with pytest.raises(UCMagicError, match="invalid JSON from /x"):
        transport(fake_api).request("GET", "/x")


def _jwt(exp: object) -> str:
    import base64 as b64
    import json as js

    payload = b64.urlsafe_b64encode(js.dumps({"exp": exp}).encode()).rstrip(b"=")
    return f"h.{payload.decode()}.s"


def refreshing(fake_api: FakeApi, token: str, now: float = 1000.0) -> HttpTransport:
    settings = Settings(token=token, refresh_token="r.e.f", base_url="https://h")
    return HttpTransport(settings, fake_api.http_client(), clock=lambda: now)


def test_expired_jwt_is_refreshed_before_the_request(fake_api: FakeApi) -> None:
    api = refreshing(fake_api, _jwt(1030))
    fake_api.queue({"resource": {"access": "n.e.w"}})
    fake_api.queue({"resource": {"id": "me"}})
    assert api.request("GET", "/users/me/") == {"resource": {"id": "me"}}
    api.request("GET", "/users/me/")
    refresh, first, second = fake_api.requests
    assert str(refresh.url) == "https://h/auth/tokens/jwt/refresh/"
    assert json.loads(refresh.content) == {"refresh": "r.e.f"}
    assert "authorization" not in refresh.headers
    assert first.headers["Authorization"] == "Bearer n.e.w"
    assert second.headers["Authorization"] == "Bearer n.e.w"


@pytest.mark.parametrize("token", [_jwt(5000), "h.notbase64!.s", _jwt("soon"), "k"])
def test_no_refresh_when_valid_unreadable_or_not_jwt(
    fake_api: FakeApi, token: str
) -> None:
    refreshing(fake_api, token).request("GET", "/x")
    assert [r.url.path for r in fake_api.requests] == ["/v2/x"]


def test_no_refresh_without_refresh_token(fake_api: FakeApi) -> None:
    api = HttpTransport(Settings(token=_jwt(1)), fake_api.http_client(), lambda: 9e9)
    api.request("GET", "/x")
    assert len(fake_api.requests) == 1


@pytest.mark.parametrize(
    "payload", [{"resource": {}}, {"resource": {"access": 5}}, ["x"]]
)
def test_refresh_without_access_token_fails(fake_api: FakeApi, payload: Any) -> None:
    fake_api.queue(payload)
    with pytest.raises(UCMagicError, match="token refresh returned no access token"):
        refreshing(fake_api, _jwt(1)).request("GET", "/x")


def test_refresh_with_non_json_body_fails(fake_api: FakeApi) -> None:
    fake_api.queue(content=b"<html>", content_type="text/html")
    with pytest.raises(UCMagicError, match="no access token"):
        refreshing(fake_api, _jwt(1)).request("GET", "/x")
