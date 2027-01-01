"""HTTP boundary: the only module that talks to the network."""

import base64
import json
import math
import time
from collections.abc import Callable, Mapping, Sequence
from types import TracebackType
from typing import IO, Any, Literal, Protocol, Self

import httpx

from ucmagic._version import __version__
from ucmagic.config import Settings
from ucmagic.errors import ApiError, UCMagicError
from ucmagic.params import Query, encode_query

type Service = Literal["api", "root", "auth", "v0", "jucy"]
type FormValue = str | Sequence[str]
type FileField = tuple[str, tuple[str, IO[bytes]]]


class Requester(Protocol):
    """What resources need from a transport.

    Services: ``api`` (``/v2``), ``root`` (API host root: chat, stix,
    products), ``auth`` (``/auth``), ``v0`` (``/v0`` alpha API) and
    ``jucy`` (JUCY sandbox ``/apiv2``).
    """

    def request(
        self,
        method: str,
        path: str,
        *,
        query: Query | None = None,
        form: Mapping[str, FormValue] | None = None,
        files: Sequence[FileField] | None = None,
        json: Any = None,
        service: Service = "api",
    ) -> Any:
        """Send a request; return decoded JSON, or bytes for other content."""
        ...


class HttpTransport:
    """:class:`Requester` backed by :mod:`httpx`."""

    def __init__(
        self,
        settings: Settings,
        client: httpx.Client | None = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._settings = settings
        self._client = client or httpx.Client(timeout=settings.timeout)
        self._clock = clock
        self._headers = {
            "User-Agent": f"ucmagic/{__version__}",
            "Accept": "application/json",
            **settings.auth_headers(),
        }

    def _url(self, service: Service, path: str) -> str:
        base = self._settings.base_url
        roots = {
            "api": f"{base}/v2",
            "root": base,
            "auth": f"{base}/auth",
            "v0": f"{base}/v0",
            "jucy": f"{self._settings.jucy_url}/apiv2",
        }
        return roots[service] + path

    def request(
        self,
        method: str,
        path: str,
        *,
        query: Query | None = None,
        form: Mapping[str, FormValue] | None = None,
        files: Sequence[FileField] | None = None,
        json: Any = None,
        service: Service = "api",
    ) -> Any:
        """Send a request.

        Returns decoded JSON, bytes for other content, or ``None`` when the
        response has no body (e.g. a successful DELETE).
        """
        self._refresh_if_expiring()
        response = self._send(
            method,
            self._url(service, path),
            path,
            params=encode_query(query or {}),
            data=dict(form) if form else None,
            files=list(files) if files else None,
            json=json,
            headers=self._headers,
        )
        if not response.content:
            return None
        if "json" in response.headers.get("content-type", ""):
            try:
                return response.json()
            except ValueError as exc:
                raise UCMagicError(f"invalid JSON from {path}: {exc}") from exc
        return response.content

    def _send(self, method: str, url: str, path: str, **kwargs: Any) -> httpx.Response:
        try:
            response = self._client.request(method, url, **kwargs)
        except httpx.HTTPError as exc:
            raise UCMagicError(f"request to {path} failed: {exc}") from exc
        if response.is_error:
            raise _api_error(response)
        return response

    def _refresh_if_expiring(self) -> None:
        """Renew a JWT that expires within a minute, if a refresh token is set.

        Done before sending (not after a 401) so request bodies such as file
        uploads are never sent twice.
        """
        refresh = self._settings.refresh_token
        token = self._headers.get("Authorization", "").removeprefix("Bearer ")
        if not refresh or not token or _jwt_expiry(token) > self._clock() + 60:
            return
        response = self._send(
            "POST",
            self._url("auth", "/tokens/jwt/refresh/"),
            "/tokens/jwt/refresh/",
            json={"refresh": refresh},
            headers={"User-Agent": self._headers["User-Agent"]},
        )
        try:
            access = response.json()["resource"]["access"]
        except (ValueError, KeyError, TypeError) as exc:
            raise UCMagicError("token refresh returned no access token") from exc
        if not isinstance(access, str):
            raise UCMagicError("token refresh returned no access token")
        self._headers["Authorization"] = f"Bearer {access}"

    def close(self) -> None:
        """Release the underlying connection pool."""
        self._client.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()


def _jwt_expiry(token: str) -> float:
    """The ``exp`` claim of a JWT (unverified), or +inf when unreadable."""
    try:
        payload = token.split(".")[1]
        claims = json.loads(
            base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))
        )
        return float(claims["exp"])
    except (IndexError, ValueError, KeyError, TypeError):
        return math.inf


def _api_error(response: httpx.Response) -> ApiError:
    try:
        body = response.json()
    except ValueError:
        body = None
    if not isinstance(body, dict):
        return ApiError(response.status_code, response.reason_phrase or "error")
    meta = body.get("meta")
    performance = meta.get("performance") if isinstance(meta, dict) else None
    request_id = (
        performance.get("request_id") if isinstance(performance, dict) else None
    )
    raw_errors = body.get("errors")
    errors = raw_errors if isinstance(raw_errors, list) else []
    return ApiError(
        response.status_code,
        str(
            body.get("message")
            or body.get("detail")
            or body.get("title")
            or response.reason_phrase
            or "error"
        ),
        [error for error in errors if isinstance(error, dict)],
        request_id if isinstance(request_id, str) else None,
    )
