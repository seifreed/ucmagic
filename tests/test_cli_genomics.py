"""CLI tests for the `ucmagic genomics` commands."""

import json
from typing import Any

import pytest

from tests.conftest import FakeApi, RunCli
from ucmagic.resources.genomics import PROCEDURE_READ_MASK

SHA = "a" * 40
RVA = "0x401000"
BASE = f"/v2/files/{SHA}/genomics/{RVA}"


def _page(items: list[Any], has_next: bool) -> dict[str, Any]:
    return {"resources": items, "meta": {"has_next": has_next}}


@pytest.mark.parametrize(
    ("argv", "method", "path", "query", "body"),
    [
        (
            ["list", SHA, "--page-size", "5"],
            "GET",
            f"/v2/files/{SHA}/genomics/",
            {"page_size": "5", "read_mask": PROCEDURE_READ_MASK},
            b"",
        ),
        (
            ["get-procedure", SHA, RVA, "--read-mask", "strings"],
            "GET",
            BASE,
            {"read_mask": "strings"},
            b"",
        ),
        (
            ["update-procedure", SHA, RVA, "--procedure-name", "m", "--is-library"],
            "PATCH",
            f"{BASE}/",
            {"update_mask": "procedure_name,is_library"},
            b"procedure_name=m&is_library=true",
        ),
        (["list-notes", SHA, RVA], "GET", f"{BASE}/notes", {}, b""),
        (["create-note", SHA, RVA, "hi"], "POST", f"{BASE}/notes", {}, b"note=hi"),
        (
            ["update-note", SHA, RVA, "n1", "bye"],
            "PATCH",
            f"{BASE}/notes/n1",
            {"update_mask": "note"},
            b"note=bye",
        ),
        (
            ["delete-note", SHA, RVA, "n1", "--force"],
            "DELETE",
            f"{BASE}/notes/n1/",
            {"force": "true"},
            b"",
        ),
        (["list-tags", SHA, RVA], "GET", f"{BASE}/tags", {}, b""),
        (["create-tag", SHA, RVA, "rc4"], "POST", f"{BASE}/tags", {}, b"name=rc4"),
        (
            ["update-tag", SHA, RVA, "t1", "--public"],
            "PATCH",
            f"{BASE}/tags/t1",
            {"update_mask": "public"},
            b"public=true",
        ),
        (
            ["delete-tag", SHA, RVA, "t1", "--force"],
            "DELETE",
            f"{BASE}/tags/t1/",
            {"force": "true"},
            b"",
        ),
    ],
)
def test_commands(
    cli: RunCli,
    fake_api: FakeApi,
    argv: list[str],
    method: str,
    path: str,
    query: dict[str, str],
    body: bytes,
) -> None:
    assert cli("genomics", *argv).code == 0
    assert fake_api.last.method == method
    assert fake_api.last.url.path == path
    assert fake_api.last_query() == query
    assert fake_api.last.content == body


@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        (["list", SHA, "--all"], f"/v2/files/{SHA}/genomics/"),
        (["list-notes", SHA, RVA, "--all"], f"{BASE}/notes"),
        (["list-tags", SHA, RVA, "--all"], f"{BASE}/tags"),
    ],
)
def test_all_pages(
    cli: RunCli, fake_api: FakeApi, argv: list[str], expected: str
) -> None:
    fake_api.queue(_page(["a"], True))
    fake_api.queue(_page(["b"], False))
    result = cli("genomics", *argv, "-o", "toon")
    assert result.code == 0
    assert [request.url.path for request in fake_api.requests] == [expected] * 2
    assert fake_api.last.url.params["page_count"] == "2"


def test_update_procedure_without_fields_fails(cli: RunCli, fake_api: FakeApi) -> None:
    result = cli("genomics", "update-procedure", SHA, RVA)
    assert result.code == 1
    assert "nothing to update" in result.stderr
    assert fake_api.requests == []


def test_json_output(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"resource": {"start_ea": RVA}})
    result = cli("genomics", "get-procedure", SHA, RVA)
    assert json.loads(result.stdout) == {"start_ea": RVA}
