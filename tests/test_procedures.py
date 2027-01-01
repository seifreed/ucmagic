"""Library tests for the procedures endpoints."""

from urllib.parse import parse_qs

from tests.conftest import FakeApi
from ucmagic.client import UCMagic

PROC = "0123456789abcdef0123456789abcdef"


def test_list_files(client: UCMagic, fake_api: FakeApi) -> None:
    client.procedures.list_files(PROC, page_size=10, read_mask=["sha1", "sha256"])
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == f"/v2/procedures/{PROC}/files/"
    assert fake_api.last_query() == {"page_size": "10", "read_mask": "sha1,sha256"}


def test_list_files_quotes_the_hash(client: UCMagic, fake_api: FakeApi) -> None:
    client.procedures.list_files("a/b")
    assert fake_api.last.url.raw_path == b"/v2/procedures/a%2Fb/files/"


def test_iter_files_walks_every_page(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"sha1": "a"}], "meta": {"has_next": True}})
    fake_api.queue({"resources": [{"sha1": "b"}], "meta": {"has_next": False}})
    items = list(client.procedures.iter_files(PROC, page_size=1, page_count=9))
    assert items == [{"sha1": "a"}, {"sha1": "b"}]
    pages = [request.url.params["page_count"] for request in fake_api.requests]
    assert pages == ["1", "2"]


def test_create_yara_with_every_field(client: UCMagic, fake_api: FakeApi) -> None:
    client.procedures.create_yara(
        [PROC, "f" * 32],
        name="rule",
        condition="all",
        include_all=False,
        max_signatures=5,
        dryrun=True,
    )
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/procedures/yara/"
    assert fake_api.last_query() == {"dryrun": "true"}
    assert parse_qs(fake_api.last.content.decode()) == {
        "proc_hashes": [PROC, "f" * 32],
        "name": ["rule"],
        "condition": ["all"],
        "include_all": ["false"],
        "max_signatures": ["5"],
    }


def test_create_yara_sends_only_given_fields(
    client: UCMagic, fake_api: FakeApi
) -> None:
    client.procedures.create_yara([PROC], include_all=True)
    assert parse_qs(fake_api.last.content.decode()) == {
        "proc_hashes": [PROC],
        "include_all": ["true"],
    }


def test_create_yara_with_hashes_only(client: UCMagic, fake_api: FakeApi) -> None:
    client.procedures.create_yara([PROC])
    assert parse_qs(fake_api.last.content.decode()) == {"proc_hashes": [PROC]}


def test_get(client: UCMagic, fake_api: FakeApi) -> None:
    client.procedures.get(PROC, dynamic_mask="notes")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == f"/v2/procedures/{PROC}/"
    assert fake_api.last_query() == {"dynamic_mask": "notes"}


def test_list_notes(client: UCMagic, fake_api: FakeApi) -> None:
    client.procedures.list_notes(PROC, order_by="-create_time")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == f"/v2/procedures/{PROC}/notes/"
    assert fake_api.last_query() == {"order_by": "-create_time"}


def test_iter_notes(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"id": "n1"}], "meta": {"has_next": True}})
    fake_api.queue({"resources": [{"id": "n2"}], "meta": {"has_next": False}})
    assert list(client.procedures.iter_notes(PROC)) == [{"id": "n1"}, {"id": "n2"}]
    assert fake_api.last.url.path == f"/v2/procedures/{PROC}/notes/"
    assert fake_api.last_query() == {"page_count": "2"}


def test_create_note(client: UCMagic, fake_api: FakeApi) -> None:
    client.procedures.create_note(PROC, "looks like RC4")
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == f"/v2/procedures/{PROC}/notes/"
    assert parse_qs(fake_api.last.content.decode()) == {"note": ["looks like RC4"]}


def test_update_note(client: UCMagic, fake_api: FakeApi) -> None:
    client.procedures.update_note(PROC, "n1", note="edited")
    assert fake_api.last.method == "PATCH"
    assert fake_api.last.url.path == f"/v2/procedures/{PROC}/notes/n1"
    assert fake_api.last_query() == {"update_mask": "note"}
    assert parse_qs(fake_api.last.content.decode()) == {"note": ["edited"]}


def test_delete_note(client: UCMagic, fake_api: FakeApi) -> None:
    client.procedures.delete_note(PROC, "n1", force=True)
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == f"/v2/procedures/{PROC}/notes/n1/"
    assert fake_api.last_query() == {"force": "true"}


def test_list_tags(client: UCMagic, fake_api: FakeApi) -> None:
    client.procedures.list_tags(PROC, page_size=0)
    assert fake_api.last.url.path == f"/v2/procedures/{PROC}/tags/"
    assert fake_api.last_query() == {"page_size": "0"}


def test_iter_tags(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"id": "t1"}], "meta": {"has_next": False}})
    assert list(client.procedures.iter_tags(PROC)) == [{"id": "t1"}]
    assert fake_api.last.url.path == f"/v2/procedures/{PROC}/tags/"


def test_create_tag(client: UCMagic, fake_api: FakeApi) -> None:
    client.procedures.create_tag(PROC, "crypto")
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == f"/v2/procedures/{PROC}/tags/"
    assert parse_qs(fake_api.last.content.decode()) == {"name": ["crypto"]}


def test_update_tag_keeps_explicit_mask(client: UCMagic, fake_api: FakeApi) -> None:
    client.procedures.update_tag(PROC, "t/1", public=True, update_mask="*")
    assert fake_api.last.method == "PATCH"
    assert fake_api.last.url.raw_path.partition(b"?")[0] == (
        f"/v2/procedures/{PROC}/tags/t%2F1".encode()
    )
    assert fake_api.last_query() == {"update_mask": "*"}
    assert parse_qs(fake_api.last.content.decode()) == {"public": ["true"]}


def test_delete_tag(client: UCMagic, fake_api: FakeApi) -> None:
    client.procedures.delete_tag(PROC, "t1", force=True)
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == f"/v2/procedures/{PROC}/tags/t1/"
    assert fake_api.last_query() == {"force": "true"}


def test_download_yara_executable(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue(content=b"rule x {}", content_type="application/octet-stream")
    result = client.procedures.download_yara_executable(
        [PROC],
        name="rule",
        config="custom",
        config_options={"min_size": 4},
        strict=True,
        include_all=False,
        include_filesize=True,
        max_signatures=7,
    )
    assert result == b"rule x {}"
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/procedures/yara/executable"
    assert fake_api.last.headers["content-type"] == "application/json"
    assert fake_api.last_json() == {
        "proc_hashes": [PROC],
        "name": "rule",
        "config": "custom",
        "options": {"min_size": 4},
        "strict": True,
        "include_all": False,
        "include_filesize": True,
        "max_signatures": 7,
    }


def test_download_yara_executable_minimal(client: UCMagic, fake_api: FakeApi) -> None:
    client.procedures.download_yara_executable([PROC])
    assert fake_api.last_json() == {"proc_hashes": [PROC]}
