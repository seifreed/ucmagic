"""Library tests for the genomics endpoints."""

from collections.abc import Callable
from typing import Any

import pytest

from tests.conftest import FakeApi
from ucmagic.client import UCMagic
from ucmagic.resources.genomics import PROCEDURE_READ_MASK

SHA = "a" * 40
RVA = "0x401000"
BASE = f"/v2/files/{SHA}/genomics/{RVA}"


def _page(items: list[Any], has_next: bool) -> dict[str, Any]:
    return {"resources": items, "meta": {"has_next": has_next}}


@pytest.mark.parametrize(
    ("call", "method", "path", "query", "body"),
    [
        (
            lambda c: c.genomics.list(SHA, read_mask="start_ea"),
            "GET",
            f"/v2/files/{SHA}/genomics/",
            {"read_mask": "start_ea"},
            b"",
        ),
        (
            lambda c: c.genomics.get_procedure(SHA, RVA),
            "GET",
            BASE,
            {"read_mask": PROCEDURE_READ_MASK},
            b"",
        ),
        (
            lambda c: c.genomics.list(SHA),
            "GET",
            f"/v2/files/{SHA}/genomics/",
            {"read_mask": PROCEDURE_READ_MASK},
            b"",
        ),
        (
            lambda c: c.genomics.get_procedure(SHA, RVA, read_mask="notes"),
            "GET",
            BASE,
            {"read_mask": "notes"},
            b"",
        ),
        (
            lambda c: c.genomics.update_procedure(
                SHA, RVA, procedure_name="main", is_library=False
            ),
            "PATCH",
            f"{BASE}/",
            {"update_mask": "procedure_name,is_library"},
            b"procedure_name=main&is_library=false",
        ),
        (
            lambda c: c.genomics.list_notes(SHA, RVA),
            "GET",
            f"{BASE}/notes",
            {},
            b"",
        ),
        (
            lambda c: c.genomics.create_note(SHA, RVA, "hi"),
            "POST",
            f"{BASE}/notes",
            {},
            b"note=hi",
        ),
        (
            lambda c: c.genomics.update_note(SHA, RVA, "n1", "bye"),
            "PATCH",
            f"{BASE}/notes/n1",
            {"update_mask": "note"},
            b"note=bye",
        ),
        (
            lambda c: c.genomics.delete_note(SHA, RVA, "n1", force=True),
            "DELETE",
            f"{BASE}/notes/n1/",
            {"force": "true"},
            b"",
        ),
        (
            lambda c: c.genomics.list_tags(SHA, RVA),
            "GET",
            f"{BASE}/tags",
            {},
            b"",
        ),
        (
            lambda c: c.genomics.create_tag(SHA, RVA, "crypto"),
            "POST",
            f"{BASE}/tags",
            {},
            b"name=crypto",
        ),
        (
            lambda c: c.genomics.update_tag(SHA, RVA, "t1", public=False),
            "PATCH",
            f"{BASE}/tags/t1",
            {"update_mask": "public"},
            b"public=false",
        ),
        (
            lambda c: c.genomics.delete_tag(SHA, RVA, "t1", force=True),
            "DELETE",
            f"{BASE}/tags/t1/",
            {"force": "true"},
            b"",
        ),
    ],
)
def test_endpoints(
    client: UCMagic,
    fake_api: FakeApi,
    call: Callable[[UCMagic], Any],
    method: str,
    path: str,
    query: dict[str, str],
    body: bytes,
) -> None:
    call(client)
    assert fake_api.last.method == method
    assert fake_api.last.url.path == path
    assert fake_api.last_query() == query
    assert fake_api.last.content == body


def test_update_procedure_needs_a_field(client: UCMagic) -> None:
    with pytest.raises(ValueError, match="nothing to update"):
        client.genomics.update_procedure(SHA, RVA)


def test_rva_is_quoted(client: UCMagic, fake_api: FakeApi) -> None:
    client.genomics.get_procedure(SHA, "a/b")
    raw_path = fake_api.last.url.raw_path.split(b"?")[0]
    assert raw_path == f"/v2/files/{SHA}/genomics/a%2Fb".encode()


def test_iterators(client: UCMagic, fake_api: FakeApi) -> None:
    for _ in range(3):
        fake_api.queue(_page([1], True))
        fake_api.queue(_page([2], False))
    assert list(client.genomics.iter_genomics(SHA)) == [1, 2]
    assert list(client.genomics.iter_notes(SHA, RVA)) == [1, 2]
    assert list(client.genomics.iter_tags(SHA, RVA, page_size=1)) == [1, 2]
    assert [r.url.path for r in fake_api.requests] == [
        f"/v2/files/{SHA}/genomics/",
        f"/v2/files/{SHA}/genomics/",
        f"{BASE}/notes",
        f"{BASE}/notes",
        f"{BASE}/tags",
        f"{BASE}/tags",
    ]
    assert fake_api.last_query() == {"page_size": "1", "page_count": "2"}
