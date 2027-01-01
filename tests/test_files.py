"""Library tests for the files endpoints."""

import io
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import FakeApi
from ucmagic.client import UCMagic

SHA = "a" * 64
TAG = "b" * 24


def _page(items: list[Any], has_next: bool) -> dict[str, Any]:
    return {"resources": items, "meta": {"has_next": has_next}}


def test_upload_sends_paths_and_file_objects(
    client: UCMagic, fake_api: FakeApi, tmp_path: Path
) -> None:
    sample = tmp_path / "sample.exe"
    sample.write_bytes(b"MZ-first")
    named = io.BytesIO(b"second")
    named.name = "nested/dir/second.bin"
    anonymous = io.BytesIO(b"third")
    client.files.upload(
        [sample, str(sample), named, anonymous],
        tags=["t1", "t2"],
        notes=["n1"],
        password="infected",
        skip_unpack=False,
        extract=True,
        recursive=True,
        retain_wrapper=True,
        b64=False,
        use_32=True,
        use_64=False,
        no_links=True,
    )
    request = fake_api.last
    assert request.method == "POST"
    assert request.url.path == "/v2/files/"
    assert fake_api.last_query() == {
        "skip_unpack": "false",
        "extract": "true",
        "recursive": "true",
        "retain_wrapper": "true",
        "b64": "false",
        "use_32": "true",
        "use_64": "false",
        "no_links": "true",
    }
    body = request.content
    assert body.count(b'; name="filedata"') == 4
    assert b'filename="sample.exe"' in body
    assert b'filename="second.bin"' in body
    assert b'filename="filedata"' in body
    assert b"MZ-first" in body
    assert b"third" in body
    assert body.count(b'name="tags"') == 2
    assert b'name="notes"' in body
    assert b'name="password"\r\n\r\ninfected' in body
    assert body.count(b'; name="filename"') == 4
    assert body.index(b'name="filename"\r\n\r\nsample.exe') < body.index(
        b'name="filename"\r\n\r\nsecond.bin'
    )
    assert b'name="filename"\r\n\r\nfiledata' in body
    assert not named.closed


def test_upload_name_overrides_the_filename_field(
    client: UCMagic, fake_api: FakeApi
) -> None:
    client.files.upload([io.BytesIO(b"MZ")], name="renamed.exe")
    body = fake_api.last.content
    assert body.count(b'; name="filename"') == 1
    assert b'name="filename"\r\n\r\nrenamed.exe' in body


def test_upload_name_needs_a_single_file(client: UCMagic) -> None:
    with pytest.raises(ValueError, match="single file"):
        client.files.upload([io.BytesIO(b"1"), io.BytesIO(b"2")], name="x")


def test_upload_closes_opened_files_and_omits_unset(
    client: UCMagic,
    fake_api: FakeApi,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sample = tmp_path / "sample.exe"
    sample.write_bytes(b"MZ")
    opened: list[Any] = []
    original_open = Path.open

    def tracking_open(self: Path, *args: Any, **kwargs: Any) -> Any:
        handle = original_open(self, *args, **kwargs)
        opened.append(handle)
        return handle

    monkeypatch.setattr(Path, "open", tracking_open)
    client.files.upload([sample])
    assert opened
    assert all(handle.closed for handle in opened)
    assert fake_api.last_query() == {}
    assert b'name="tags"' not in fake_api.last.content
    assert b'name="password"' not in fake_api.last.content


def test_upload_requires_a_file(client: UCMagic) -> None:
    with pytest.raises(ValueError, match="at least one file"):
        client.files.upload([])


def test_list_and_iterate_files(client: UCMagic, fake_api: FakeApi) -> None:
    client.files.list(page_size=10, filters=["a", "b"], read_mask=["sha1", "md5"])
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/v2/files/"
    assert fake_api.last_query() == {
        "page_size": "10",
        "filters": "a;b",
        "read_mask": "sha1,md5",
    }
    fake_api.queue(_page([1, 2], True))
    fake_api.queue(_page([3], False))
    assert list(client.files.iter_files(page_size=2, page_count=7)) == [1, 2, 3]
    assert [r.url.params["page_count"] for r in fake_api.requests[1:]] == ["1", "2"]


@pytest.mark.parametrize(
    ("call", "method", "path", "query"),
    [
        (
            lambda c: c.files.get(SHA, dynamic_mask="x"),
            "GET",
            f"/v2/files/{SHA}/",
            {"dynamic_mask": "x"},
        ),
        (
            lambda c: c.files.add(SHA, dryrun=True),
            "POST",
            f"/v2/files/{SHA}/",
            {"dryrun": "true"},
        ),
        (
            lambda c: c.files.remove(SHA, force=True),
            "DELETE",
            f"/v2/files/{SHA}/",
            {"force": "true"},
        ),
        (
            lambda c: c.files.list_children(SHA),
            "GET",
            f"/v2/files/{SHA}/children/",
            {},
        ),
        (
            lambda c: c.files.create_job(SHA, "reprocess", force=True),
            "POST",
            f"/v2/files/{SHA}/jobs/",
            {"job": "reprocess", "force": "true"},
        ),
        (lambda c: c.files.list_notes(SHA), "GET", f"/v2/files/{SHA}/notes/", {}),
        (
            lambda c: c.files.list_procedures(SHA, unpacked=True, page_size=5),
            "GET",
            f"/v2/files/{SHA}/procedures/",
            {"unpacked": "true", "page_size": "5"},
        ),
        (
            lambda c: c.files.list_similarities(
                SHA, method="semantic_hash", min_threshold=0.8, max_threshold=0.9
            ),
            "GET",
            f"/v2/files/{SHA}/similarities/",
            {"method": "semantic_hash", "min_threshold": "0.8", "max_threshold": "0.9"},
        ),
        (lambda c: c.files.list_strings(SHA), "GET", f"/v2/files/{SHA}/strings/", {}),
        (
            lambda c: c.files.add_tag(SHA, TAG),
            "POST",
            f"/v2/files/{SHA}/tags/{TAG}/",
            {},
        ),
        (
            lambda c: c.files.remove_tag(SHA, TAG, force=True),
            "DELETE",
            f"/v2/files/{SHA}/tags/{TAG}/",
            {"force": "true"},
        ),
        (
            lambda c: c.files.get_yara(
                SHA, config="dotnet", include_all=True, name="r", unpacked=True
            ),
            "GET",
            f"/v2/files/{SHA}/yara/",
            {
                "config": "dotnet",
                "include_all": "true",
                "name": "r",
                "unpacked": "true",
            },
        ),
        (lambda c: c.files.get_yara(SHA), "GET", f"/v2/files/{SHA}/yara/", {}),
        (
            lambda c: c.files.list_yara_matches(SHA, expand_mask="a"),
            "GET",
            f"/v2/files/{SHA}/yara/matches/",
            {"expand_mask": "a"},
        ),
        (
            lambda c: c.files.list_fast(
                start_time="2026-01-01",
                end_time="2026-02-01",
                filetype="pe32",
                min_match_count=1,
                max_match_count=9,
                min_positives=2,
                max_positives=8,
                avscan_type="missing",
                label="trojan",
                group_by_matches=True,
                group_by_avscans=False,
                group_by_labels=True,
                order_by="-create_time",
            ),
            "GET",
            "/v2/files/fast/",
            {
                "start_time": "2026-01-01",
                "end_time": "2026-02-01",
                "filetype": "pe32",
                "min_match_count": "1",
                "max_match_count": "9",
                "min_positives": "2",
                "max_positives": "8",
                "avscan_type": "missing",
                "label": "trojan",
                "group_by_matches": "true",
                "group_by_avscans": "false",
                "group_by_labels": "true",
                "order_by": "-create_time",
            },
        ),
    ],
)
def test_simple_endpoints(
    client: UCMagic,
    fake_api: FakeApi,
    call: Callable[[UCMagic], Any],
    method: str,
    path: str,
    query: dict[str, str],
) -> None:
    call(client)
    assert fake_api.last.method == method
    assert fake_api.last.url.path == path
    assert fake_api.last_query() == query


def test_path_ids_are_quoted(client: UCMagic, fake_api: FakeApi) -> None:
    client.files.add_tag("a/b", "c?d")
    assert fake_api.last.url.raw_path == b"/v2/files/a%2Fb/tags/c%3Fd/"


def test_update_defaults_update_mask(client: UCMagic, fake_api: FakeApi) -> None:
    client.files.update(SHA, public=True)
    assert fake_api.last.method == "PATCH"
    assert fake_api.last.url.path == f"/v2/files/{SHA}/"
    assert fake_api.last_query() == {"update_mask": "public"}
    assert fake_api.last.content == b"public=true"
    client.files.update(SHA, public=False, update_mask=["public"])
    assert fake_api.last_query() == {"update_mask": "public"}
    assert fake_api.last.content == b"public=false"


def test_download_returns_bytes(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue(content=b"\x00binary")
    assert client.files.download(SHA, download=True) == b"\x00binary"
    assert fake_api.last.url.path == f"/v2/files/{SHA}/download/"
    assert fake_api.last_query() == {"download": "true"}


def test_download_zipped(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue(content=b"PK\x03\x04")
    assert client.files.download(SHA, zipped=True) == b"PK\x03\x04"
    assert fake_api.last_query() == {"zipped": "true"}


@pytest.mark.parametrize(
    ("call", "suffix"),
    [
        (lambda c: c.files.list_families(SHA, read_mask="_default"), "families/"),
        (lambda c: c.files.list_categories(SHA, read_mask="_default"), "categories/"),
    ],
)
def test_list_labels(
    client: UCMagic,
    fake_api: FakeApi,
    call: Callable[[UCMagic], Any],
    suffix: str,
) -> None:
    fake_api.queue({"resources": [{"name": "locky"}]})
    call(client)
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == f"/v2/files/{SHA}/{suffix}"
    assert fake_api.last_query() == {"read_mask": "_default"}


@pytest.mark.parametrize(
    ("public", "expected"),
    [
        (None, b"note=hello"),
        (True, b"note=hello&public=true"),
        (False, b"public=false"),
    ],
)
def test_create_note(
    client: UCMagic, fake_api: FakeApi, public: bool | None, expected: bytes
) -> None:
    client.files.create_note(SHA, "hello", public=public, dryrun=True)
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == f"/v2/files/{SHA}/notes/"
    assert fake_api.last_query() == {"dryrun": "true"}
    assert expected in fake_api.last.content


def test_create_tag(client: UCMagic, fake_api: FakeApi) -> None:
    client.files.create_tag(SHA, "evil", color="#ff0000")
    assert fake_api.last.url.path == f"/v2/files/{SHA}/tags/"
    assert fake_api.last.content == b"name=evil&color=%23ff0000"
    client.files.create_tag(SHA, "evil")
    assert fake_api.last.content == b"name=evil"


def test_bulk(client: UCMagic, fake_api: FakeApi) -> None:
    client.files.bulk("delete", ["x1", "x2"], force=True)
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/files/bulk/"
    assert fake_api.last_query() == {"action": "delete", "force": "true"}
    assert fake_api.last.content == b"ids=x1%2Cx2"


def test_iterate_paginated_file_lists(client: UCMagic, fake_api: FakeApi) -> None:
    for _ in range(3):
        fake_api.queue(_page(["p"], True))
        fake_api.queue(_page([], True))
    assert list(client.files.iter_procedures(SHA, page_size=1)) == ["p"]
    assert list(client.files.iter_similarities(SHA, method="semantic_similarity")) == [
        "p"
    ]
    assert list(client.files.iter_fast(label="x")) == ["p"]
    paths = [request.url.path for request in fake_api.requests]
    assert paths == [
        f"/v2/files/{SHA}/procedures/",
        f"/v2/files/{SHA}/procedures/",
        f"/v2/files/{SHA}/similarities/",
        f"/v2/files/{SHA}/similarities/",
        "/v2/files/fast/",
        "/v2/files/fast/",
    ]
    assert fake_api.requests[3].url.params["method"] == "semantic_similarity"
    assert fake_api.requests[5].url.params["page_count"] == "2"


def test_create_yara_sends_json(client: UCMagic, fake_api: FakeApi) -> None:
    client.files.create_yara(
        ("h1", "h2"),
        name="rule",
        unpacked=True,
        config="custom",
        options={"min_coverage": 0.9},
        include_all=False,
        max_signatures=4,
        strict=True,
    )
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/files/yara/"
    assert fake_api.last_query() == {"strict": "true"}
    assert json.loads(fake_api.last.content) == {
        "files": ["h1", "h2"],
        "name": "rule",
        "unpacked": True,
        "config": "custom",
        "options": {"min_coverage": 0.9},
        "include_all": False,
        "max_signatures": 4,
    }
    client.files.create_yara(["h1"])
    assert fake_api.last_json() == {"files": ["h1"]}


@pytest.mark.parametrize(
    ("call", "method", "path", "query"),
    [
        (
            lambda c: c.files.create_job(SHA, "avscan", reprocess=True),
            "POST",
            f"/v2/files/{SHA}/jobs/",
            {"job": "avscan", "reprocess": "true"},
        ),
        (
            lambda c: c.files.search("emotet", type="hash", page_size=3),
            "GET",
            "/v2/files/search/",
            {"query": "emotet", "type": "hash", "page_size": "3"},
        ),
        (
            lambda c: c.files.list_public(order_by="-create_time"),
            "GET",
            "/v2/files/public/",
            {"order_by": "-create_time"},
        ),
        (
            lambda c: c.files.get_status(SHA),
            "GET",
            f"/v2/files/{SHA}/status/",
            {},
        ),
        (
            lambda c: c.files.list_parents(SHA, page_size=0),
            "GET",
            f"/v2/files/{SHA}/parents/",
            {"page_size": "0"},
        ),
        (
            lambda c: c.files.list_matches(SHA, min_threshold=0.8, max_threshold=1.0),
            "GET",
            f"/v2/files/{SHA}/matches/",
            {"min_threshold": "0.8", "max_threshold": "1.0"},
        ),
        (
            lambda c: c.files.get_details(SHA, read_mask="sha1"),
            "GET",
            f"/v2/files/{SHA}/details/",
            {"read_mask": "sha1"},
        ),
        (
            lambda c: c.files.get_similarity(SHA, "c" * 40),
            "GET",
            f"/v2/files/{SHA}/similarities/{'c' * 40}",
            {},
        ),
        (
            lambda c: c.files.get_avscan(SHA),
            "GET",
            f"/v2/files/{SHA}/avscan/",
            {},
        ),
        (
            lambda c: c.files.add_payload(SHA, "d" * 40),
            "POST",
            f"/v2/files/{SHA}/payload/{'d' * 40}",
            {},
        ),
        (
            lambda c: c.files.delete_note(SHA, "n1", force=True),
            "DELETE",
            f"/v2/files/{SHA}/notes/n1/",
            {"force": "true"},
        ),
    ],
)
def test_undocumented_endpoints(
    client: UCMagic,
    fake_api: FakeApi,
    call: Callable[[UCMagic], Any],
    method: str,
    path: str,
    query: dict[str, str],
) -> None:
    call(client)
    assert fake_api.last.method == method
    assert fake_api.last.url.path == path
    assert fake_api.last_query() == query


def test_iterate_undocumented_lists(client: UCMagic, fake_api: FakeApi) -> None:
    for _ in range(3):
        fake_api.queue(_page(["x"], True))
        fake_api.queue(_page(["y"], False))
    assert list(client.files.iter_public()) == ["x", "y"]
    assert list(client.files.iter_parents(SHA)) == ["x", "y"]
    assert list(client.files.iter_matches(SHA, min_threshold=0.9)) == ["x", "y"]
    assert [r.url.path for r in fake_api.requests] == [
        "/v2/files/public/",
        "/v2/files/public/",
        f"/v2/files/{SHA}/parents/",
        f"/v2/files/{SHA}/parents/",
        f"/v2/files/{SHA}/matches/",
        f"/v2/files/{SHA}/matches/",
    ]
    assert dict(fake_api.last.url.params) == {"min_threshold": "0.9", "page_count": "2"}


def test_toggle_public_and_add_to_groups(client: UCMagic, fake_api: FakeApi) -> None:
    client.files.toggle_public(["s1", "s2"])
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/files/toggle_public/"
    assert fake_api.last.content == b"ids=s1%2Cs2"
    client.files.add_to_groups(["s1", "s2"], ["g1"])
    assert fake_api.last.url.path == "/v2/files/add_group_files/"
    assert fake_api.last.content == b"file_ids=s1%2Cs2&group_ids=g1"


@pytest.mark.parametrize(
    ("name", "path"),
    [
        ("list_similarities_multi", "/v2/files/similarities/"),
        ("bulk_list_similarities", "/v2/files/bulk/similarities/"),
    ],
)
def test_similarities_for_many_files(
    client: UCMagic, fake_api: FakeApi, name: str, path: str
) -> None:
    getattr(client.files, name)(["s1", "s2"], min_threshold=0.75, read_mask="sha1")
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == path
    assert fake_api.last_query() == {
        "action": "get",
        "min_threshold": "0.75",
        "read_mask": "sha1",
    }
    assert fake_api.last.content == b"ids=s1%2Cs2"


def test_similarities_multi_defaults_read_mask(
    client: UCMagic, fake_api: FakeApi
) -> None:
    client.files.list_similarities_multi(["s1"])
    assert fake_api.last_query() == {"action": "get", "read_mask": "detected"}


def test_download_yara_executable(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue(content=b"\x7fELF")
    result = client.files.download_yara_executable(
        ["h1"],
        name="r",
        config="relaxed",
        include_all=True,
        include_filesize=False,
        max_signatures=3,
        strict=True,
        no_links=True,
    )
    assert result == b"\x7fELF"
    assert fake_api.last.url.path == "/v2/files/yara/executable"
    assert fake_api.last_query() == {"no_links": "true"}
    assert fake_api.last_json() == {
        "files": ["h1"],
        "name": "r",
        "config": "relaxed",
        "strict": True,
        "include_all": True,
        "include_filesize": False,
        "max_signatures": 3,
    }


@pytest.mark.parametrize(
    ("name", "kind"), [("add_family", "families"), ("add_category", "categories")]
)
def test_add_labels(client: UCMagic, fake_api: FakeApi, name: str, kind: str) -> None:
    getattr(client.files, name)(SHA, "emotet", source="av", score=0.5)
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == f"/v2/files/{SHA}/{kind}"
    assert fake_api.last.content == b"label=emotet&source=av&score=0.5"
    getattr(client.files, name)(SHA, "emotet")
    assert fake_api.last.content == b"label=emotet"


def test_update_note_and_tag(client: UCMagic, fake_api: FakeApi) -> None:
    client.files.update_note(SHA, "n1", note="new", public=False)
    assert fake_api.last.method == "PATCH"
    assert fake_api.last.url.path == f"/v2/files/{SHA}/notes/n1/"
    assert fake_api.last_query() == {"update_mask": "note,public"}
    assert fake_api.last.content == b"note=new&public=false"
    client.files.update_tag(SHA, TAG, public=True)
    assert fake_api.last.url.path == f"/v2/files/{SHA}/tags/{TAG}/"
    assert fake_api.last_query() == {"update_mask": "public"}
    assert fake_api.last.content == b"public=true"


def test_patch_needs_a_field(client: UCMagic) -> None:
    with pytest.raises(ValueError, match="nothing to update"):
        client.files.update_note(SHA, "n1")
