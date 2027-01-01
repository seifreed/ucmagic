"""CLI tests for `ucmagic procedures`."""

import json
from urllib.parse import parse_qs

import pytest

from tests.conftest import FakeApi, RunCli

PROC = "0123456789abcdef0123456789abcdef"


def test_list_files(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"sha1": "a"}]})
    result = cli("procedures", "list-files", PROC, "--page", "2", "--page-size", "5")
    assert result.code == 0
    assert json.loads(result.stdout) == [{"sha1": "a"}]
    assert fake_api.last.url.path == f"/v2/procedures/{PROC}/files/"
    assert fake_api.last_query() == {"page_count": "2", "page_size": "5"}


def test_list_files_all_pages(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"sha1": "a"}], "meta": {"has_next": True}})
    fake_api.queue({"resources": [{"sha1": "b"}], "meta": {"has_next": False}})
    result = cli("procedures", "list-files", PROC, "--all")
    assert json.loads(result.stdout) == [{"sha1": "a"}, {"sha1": "b"}]
    assert len(fake_api.requests) == 2


def test_create_yara(cli: RunCli, fake_api: FakeApi) -> None:
    result = cli(
        "procedures",
        "create-yara",
        PROC,
        "f" * 32,
        "--name",
        "rule",
        "--condition",
        "any",
        "--include-all",
        "--max-signatures",
        "3",
        "--dryrun",
    )
    assert result.code == 0
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/procedures/yara/"
    assert fake_api.last_query() == {"dryrun": "true"}
    assert parse_qs(fake_api.last.content.decode()) == {
        "proc_hashes": [PROC, "f" * 32],
        "name": ["rule"],
        "condition": ["any"],
        "include_all": ["true"],
        "max_signatures": ["3"],
    }


def test_create_yara_no_include_all(cli: RunCli, fake_api: FakeApi) -> None:
    cli("procedures", "create-yara", PROC, "--no-include-all")
    assert parse_qs(fake_api.last.content.decode()) == {
        "proc_hashes": [PROC],
        "include_all": ["false"],
    }


def test_get(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("procedures", "get", PROC, "--dynamic-mask", "notes").code == 0
    assert fake_api.last.url.path == f"/v2/procedures/{PROC}/"
    assert fake_api.last_query() == {"dynamic_mask": "notes"}


def test_list_notes(cli: RunCli, fake_api: FakeApi) -> None:
    cli("procedures", "list-notes", PROC, "--page-size", "3")
    assert fake_api.last.url.path == f"/v2/procedures/{PROC}/notes/"
    assert fake_api.last_query() == {"page_size": "3"}


def test_list_notes_all(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"id": "n1"}], "meta": {"has_next": False}})
    result = cli("procedures", "list-notes", PROC, "--all")
    assert json.loads(result.stdout) == [{"id": "n1"}]


def test_create_note(cli: RunCli, fake_api: FakeApi) -> None:
    cli("procedures", "create-note", PROC, "hello")
    assert fake_api.last.method == "POST"
    assert parse_qs(fake_api.last.content.decode()) == {"note": ["hello"]}


def test_update_note(cli: RunCli, fake_api: FakeApi) -> None:
    cli("procedures", "update-note", PROC, "n1", "edited")
    assert fake_api.last.method == "PATCH"
    assert fake_api.last.url.path == f"/v2/procedures/{PROC}/notes/n1"
    assert fake_api.last_query() == {"update_mask": "note"}


def test_delete_note(cli: RunCli, fake_api: FakeApi) -> None:
    cli("procedures", "delete-note", PROC, "n1", "--force")
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == f"/v2/procedures/{PROC}/notes/n1/"
    assert fake_api.last_query() == {"force": "true"}


def test_list_tags(cli: RunCli, fake_api: FakeApi) -> None:
    cli("procedures", "list-tags", PROC, "--filters", "name__eq(x)")
    assert fake_api.last.url.path == f"/v2/procedures/{PROC}/tags/"
    assert fake_api.last_query() == {"filters": "name__eq(x)"}


def test_list_tags_all(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"id": "t1"}], "meta": {"has_next": False}})
    result = cli("procedures", "list-tags", PROC, "--all")
    assert json.loads(result.stdout) == [{"id": "t1"}]


def test_create_tag(cli: RunCli, fake_api: FakeApi) -> None:
    cli("procedures", "create-tag", PROC, "crypto")
    assert fake_api.last.url.path == f"/v2/procedures/{PROC}/tags/"
    assert parse_qs(fake_api.last.content.decode()) == {"name": ["crypto"]}


def test_update_tag(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("procedures", "update-tag", PROC, "t1", "--no-public").code == 0
    assert fake_api.last.method == "PATCH"
    assert fake_api.last.url.path == f"/v2/procedures/{PROC}/tags/t1"
    assert fake_api.last_query() == {"update_mask": "public"}
    assert fake_api.last.content == b"public=false"


def test_delete_tag(cli: RunCli, fake_api: FakeApi) -> None:
    cli("procedures", "delete-tag", PROC, "t1", "--force")
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == f"/v2/procedures/{PROC}/tags/t1/"


def test_download_yara_executable(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue(content=b"rule x {}")
    result = cli(
        "procedures",
        "download-yara-executable",
        PROC,
        "--name",
        "rule",
        "--config",
        "custom",
        "--options",
        '{"min_size": 4}',
        "--strict",
        "--no-include-filesize",
        "--include-all",
        "--max-signatures",
        "2",
    )
    assert result.code == 0
    assert result.stdout_bytes == b"rule x {}"
    assert fake_api.last.url.path == "/v2/procedures/yara/executable"
    assert fake_api.last_json() == {
        "proc_hashes": [PROC],
        "name": "rule",
        "config": "custom",
        "options": {"min_size": 4},
        "strict": True,
        "include_all": True,
        "include_filesize": False,
        "max_signatures": 2,
    }


@pytest.mark.parametrize("options", ["{bad", "[1, 2]"])
def test_download_yara_executable_rejects_bad_options(
    cli: RunCli, options: str
) -> None:
    with pytest.raises(SystemExit):
        cli("procedures", "download-yara-executable", PROC, "--options", options)
