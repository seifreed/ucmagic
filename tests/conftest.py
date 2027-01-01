"""Shared fixtures: an in-process fake of the MAGIC HTTP API.

Only the network boundary is replaced (``httpx.MockTransport``); every
piece of ucmagic code runs for real.
"""

import io
import json
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
import pytest

from ucmagic.cli.main import run
from ucmagic.client import UCMagic
from ucmagic.config import Settings

TOKEN = "test-api-key"


@dataclass
class FakeApi:
    """Records requests and answers them with queued responses."""

    requests: list[httpx.Request] = field(default_factory=list)
    responses: list[httpx.Response] = field(default_factory=list)

    def queue(
        self,
        payload: Any = None,
        *,
        status: int = 200,
        content: bytes | None = None,
        content_type: str = "application/octet-stream",
    ) -> None:
        """Queue the next response: JSON ``payload`` or raw ``content``."""
        if content is not None:
            response = httpx.Response(
                status, content=content, headers={"content-type": content_type}
            )
        else:
            body = {"resource": {}} if payload is None else payload
            response = httpx.Response(status, json=body)
        self.responses.append(response)

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.responses:
            return self.responses.pop(0)
        return httpx.Response(200, json={"resource": {}, "errors": [], "warnings": []})

    def http_client(self) -> httpx.Client:
        return httpx.Client(transport=httpx.MockTransport(self.handle))

    @property
    def last(self) -> httpx.Request:
        """The most recent request."""
        return self.requests[-1]

    def last_query(self) -> dict[str, str]:
        """Query parameters of the most recent request."""
        return dict(self.last.url.params)

    def last_json(self) -> Any:
        """JSON body of the most recent request."""
        return json.loads(self.last.content)


@pytest.fixture
def fake_api() -> FakeApi:
    return FakeApi()


@pytest.fixture
def client(fake_api: FakeApi) -> UCMagic:
    return UCMagic(Settings(token=TOKEN), http_client=fake_api.http_client())


@dataclass
class CliResult:
    code: int
    stdout: str
    stderr: str
    stdout_bytes: bytes


type RunCli = Callable[..., CliResult]


@pytest.fixture
def cli(fake_api: FakeApi, tmp_path: Path) -> RunCli:
    """Run ``ucmagic`` in-process against the fake API."""

    def invoke(*argv: str, env: dict[str, str] | None = None) -> CliResult:
        raw = io.BytesIO()
        stdout = io.TextIOWrapper(
            raw, encoding="utf-8", newline="\n", write_through=True
        )
        stderr = io.StringIO()
        code = run(
            list(argv),
            env={"UCMAGIC": TOKEN} if env is None else env,
            cwd=tmp_path,
            home=tmp_path,
            stdout=stdout,
            stderr=stderr,
            http_client=fake_api.http_client(),
        )
        stdout.flush()
        data = raw.getvalue()
        return CliResult(code, data.decode("utf-8", "replace"), stderr.getvalue(), data)

    return invoke
