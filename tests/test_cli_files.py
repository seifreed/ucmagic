"""CLI tests for the `ucmagic files` commands."""

import json
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import FakeApi, RunCli

SHA = "a" * 64
TAG = "b" * 24


def _page(items: list[Any], has_next: bool) -> dict[str, Any]:
    return {"resources": items, "meta": {"has_next": has_next}}


def test_upload_with_every_option(
    cli: RunCli, fake_api: FakeApi, tmp_path: Path
) -> None:
    first = tmp_path / "one.exe"
    second = tmp_path / "two.dll"
    first.write_bytes(b"MZ1")
    second.write_bytes(b"MZ2")
    result = cli(
        "files",
        "upload",
        str(first),
        str(second),
        "--tag",
        "t1",
        "--tag",
        "t2",
        "--note",
        "n1",
        "--password",
        "infected",
        "--no-skip-unpack",
        "--extract",
        "--recursive",
        "--retain-wrapper",
        "--no-b64",
        "--use-32",
        "--no-use-64",
        "--no-links",
        "--dryrun",
    )
    assert result.code == 0
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/files/"
    assert fake_api.last_query() == {
        "skip_unpack": "false",
        "extract": "true",
        "recursive": "true",
        "retain_wrapper": "true",
        "b64": "false",
        "use_32": "true",
        "use_64": "false",
        "no_links": "true",
        "dryrun": "true",
    }
    body = fake_api.last.content
    assert b'filename="one.exe"' in body
    assert b'filename="two.dll"' in body
    assert body.count(b'name="tags"') == 2
    assert b'name="password"\r\n\r\ninfected' in body


def test_upload_sends_only_given_options(
    cli: RunCli, fake_api: FakeApi, tmp_path: Path
) -> None:
    sample = tmp_path / "one.exe"
    sample.write_bytes(b"MZ")
    assert cli("files", "upload", str(sample), "--no-extract").code == 0
    assert fake_api.last_query() == {"extract": "false"}
    assert b'name="notes"' not in fake_api.last.content
    assert b'name="filename"\r\n\r\none.exe' in fake_api.last.content


def test_upload_with_a_name(cli: RunCli, fake_api: FakeApi, tmp_path: Path) -> None:
    sample = tmp_path / "one.exe"
    sample.write_bytes(b"MZ")
    assert cli("files", "upload", str(sample), "--name", "two.exe").code == 0
    assert b'name="filename"\r\n\r\ntwo.exe' in fake_api.last.content


def test_list_single_page_and_all(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue(_page([{"sha1": "x"}], True))
    result = cli("files", "list", "--page-size", "5", "--dynamic-mask", "d")
    assert json.loads(result.stdout) == [{"sha1": "x"}]
    assert fake_api.last.url.path == "/v2/files/"
    assert fake_api.last_query() == {"page_size": "5", "dynamic_mask": "d"}
    fake_api.queue(_page([1], True))
    fake_api.queue(_page([2], False))
    result = cli("files", "list", "--all")
    assert json.loads(result.stdout) == [1, 2]
    assert fake_api.last_query() == {"page_count": "2"}


@pytest.mark.parametrize(
    ("argv", "method", "path", "query"),
    [
        (
            ["get", SHA, "--read-mask", "sha1", "--dynamic-mask", "x"],
            "GET",
            f"/v2/files/{SHA}/",
            {"read_mask": "sha1", "dynamic_mask": "x"},
        ),
        (["add", SHA, "--dryrun"], "POST", f"/v2/files/{SHA}/", {"dryrun": "true"}),
        (
            ["remove", SHA, "--force"],
            "DELETE",
            f"/v2/files/{SHA}/",
            {"force": "true"},
        ),
        (["list-children", SHA], "GET", f"/v2/files/{SHA}/children/", {}),
        (
            ["create-job", SHA, "avscan", "--force"],
            "POST",
            f"/v2/files/{SHA}/jobs/",
            {"job": "avscan", "force": "true"},
        ),
        (["list-notes", SHA], "GET", f"/v2/files/{SHA}/notes/", {}),
        (
            ["list-procedures", SHA, "--unpacked", "--page", "2"],
            "GET",
            f"/v2/files/{SHA}/procedures/",
            {"unpacked": "true", "page_count": "2"},
        ),
        (
            [
                "list-similarities",
                SHA,
                "--method",
                "semantic_hash",
                "--min-threshold",
                "0.75",
                "--max-threshold",
                "0.95",
            ],
            "GET",
            f"/v2/files/{SHA}/similarities/",
            {
                "method": "semantic_hash",
                "min_threshold": "0.75",
                "max_threshold": "0.95",
            },
        ),
        (["list-strings", SHA], "GET", f"/v2/files/{SHA}/strings/", {}),
        (["add-tag", SHA, TAG], "POST", f"/v2/files/{SHA}/tags/{TAG}/", {}),
        (
            ["remove-tag", SHA, TAG, "--force"],
            "DELETE",
            f"/v2/files/{SHA}/tags/{TAG}/",
            {"force": "true"},
        ),
        (
            [
                "get-yara",
                SHA,
                "--config",
                "test",
                "--no-include-all",
                "--name",
                "r",
                "--unpacked",
            ],
            "GET",
            f"/v2/files/{SHA}/yara/",
            {"config": "test", "include_all": "false", "name": "r", "unpacked": "true"},
        ),
        (
            ["list-yara-matches", SHA, "--expand-mask", "e"],
            "GET",
            f"/v2/files/{SHA}/yara/matches/",
            {"expand_mask": "e"},
        ),
        (
            [
                "list-fast",
                "--start-time",
                "s",
                "--end-time",
                "e",
                "--filetype",
                "pe",
                "--min-match-count",
                "1",
                "--max-match-count",
                "2",
                "--min-positives",
                "3",
                "--max-positives",
                "4",
                "--avscan-type",
                "unknown",
                "--label",
                "l",
                "--group-by-matches",
                "--no-group-by-avscans",
                "--group-by-labels",
                "--order-by=-create_time",
            ],
            "GET",
            "/v2/files/fast/",
            {
                "start_time": "s",
                "end_time": "e",
                "filetype": "pe",
                "min_match_count": "1",
                "max_match_count": "2",
                "min_positives": "3",
                "max_positives": "4",
                "avscan_type": "unknown",
                "label": "l",
                "group_by_matches": "true",
                "group_by_avscans": "false",
                "group_by_labels": "true",
                "order_by": "-create_time",
            },
        ),
    ],
)
def test_simple_commands(
    cli: RunCli,
    fake_api: FakeApi,
    argv: list[str],
    method: str,
    path: str,
    query: dict[str, str],
) -> None:
    assert cli("files", *argv).code == 0
    assert fake_api.last.method == method
    assert fake_api.last.url.path == path
    assert fake_api.last_query() == query


@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        (["list-procedures", SHA, "--all"], f"/v2/files/{SHA}/procedures/"),
        (
            ["list-similarities", SHA, "--all", "--method", "semantic_hash"],
            f"/v2/files/{SHA}/similarities/",
        ),
        (["list-fast", "--all", "--label", "l"], "/v2/files/fast/"),
    ],
)
def test_all_pages(
    cli: RunCli, fake_api: FakeApi, argv: list[str], expected: str
) -> None:
    fake_api.queue(_page(["a"], True))
    fake_api.queue(_page(["b"], False))
    result = cli("files", *argv)
    assert json.loads(result.stdout) == ["a", "b"]
    assert [request.url.path for request in fake_api.requests] == [expected] * 2
    assert fake_api.last.url.params["page_count"] == "2"


def test_update(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("files", "update", SHA, "--no-public").code == 0
    assert fake_api.last.method == "PATCH"
    assert fake_api.last_query() == {"update_mask": "public"}
    assert fake_api.last.content == b"public=false"


def test_update_requires_public(cli: RunCli) -> None:
    with pytest.raises(SystemExit):
        cli("files", "update", SHA)


def test_download_writes_raw_bytes(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue(content=b"\x00\xffraw")
    result = cli("files", "download", SHA, "--download")
    assert result.stdout_bytes == b"\x00\xffraw"
    assert fake_api.last.url.path == f"/v2/files/{SHA}/download/"
    assert fake_api.last_query() == {"download": "true"}


def test_download_zipped(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue(content=b"PK\x03\x04")
    result = cli("files", "download", SHA, "--zipped")
    assert result.stdout_bytes == b"PK\x03\x04"
    assert fake_api.last_query() == {"zipped": "true"}


@pytest.mark.parametrize(
    ("command", "suffix"),
    [("list-families", "families/"), ("list-categories", "categories/")],
)
def test_list_labels(cli: RunCli, fake_api: FakeApi, command: str, suffix: str) -> None:
    fake_api.queue({"resources": [{"name": "locky"}]})
    result = cli("files", command, SHA, "--read-mask", "_default", "--no-links")
    assert result.code == 0
    assert fake_api.last.url.path == f"/v2/files/{SHA}/{suffix}"
    assert fake_api.last_query() == {"read_mask": "_default", "no_links": "true"}


def test_create_note(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("files", "create-note", SHA, "hello", "--public").code == 0
    assert fake_api.last.url.path == f"/v2/files/{SHA}/notes/"
    assert fake_api.last.content == b"note=hello&public=true"


def test_create_tag(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("files", "create-tag", SHA, "evil", "--color", "#000000").code == 0
    assert fake_api.last.url.path == f"/v2/files/{SHA}/tags/"
    assert fake_api.last.content == b"name=evil&color=%23000000"


def test_bulk(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("files", "bulk", "get", "h1", "h2", "--read-mask", "sha1").code == 0
    assert fake_api.last.url.path == "/v2/files/bulk/"
    assert fake_api.last_query() == {"action": "get", "read_mask": "sha1"}
    assert fake_api.last.content == b"ids=h1%2Ch2"


def test_create_yara(cli: RunCli, fake_api: FakeApi) -> None:
    result = cli(
        "files",
        "create-yara",
        "h1",
        "h2",
        "--name",
        "rule",
        "--config",
        "custom",
        "--options",
        '{"min_coverage": 0.9}',
        "--include-all",
        "--max-signatures",
        "8",
        "--unpacked",
        "--strict",
    )
    assert result.code == 0
    assert fake_api.last.url.path == "/v2/files/yara/"
    assert fake_api.last_query() == {"strict": "true"}
    assert fake_api.last_json() == {
        "files": ["h1", "h2"],
        "name": "rule",
        "config": "custom",
        "options": {"min_coverage": 0.9},
        "include_all": True,
        "max_signatures": 8,
        "unpacked": True,
    }


@pytest.mark.parametrize("options", ["{not json", "[1, 2]"])
def test_create_yara_rejects_bad_options(cli: RunCli, options: str) -> None:
    with pytest.raises(SystemExit):
        cli("files", "create-yara", "h1", "--options", options)


@pytest.mark.parametrize(
    ("argv", "method", "path", "query", "body"),
    [
        (
            ["create-job", SHA, "avscan", "--reprocess"],
            "POST",
            f"/v2/files/{SHA}/jobs/",
            {"job": "avscan", "reprocess": "true"},
            b"",
        ),
        (
            ["search", "emotet", "--type", "hash", "--page-size", "2"],
            "GET",
            "/v2/files/search/",
            {"query": "emotet", "type": "hash", "page_size": "2"},
            b"",
        ),
        (["search", "x"], "GET", "/v2/files/search/", {"query": "x"}, b""),
        (["list-public"], "GET", "/v2/files/public/", {}, b""),
        (
            ["toggle-public", "s1", "s2"],
            "POST",
            "/v2/files/toggle_public/",
            {},
            b"ids=s1%2Cs2",
        ),
        (
            ["add-to-groups", "--files", "s1", "s2", "--groups", "g1"],
            "POST",
            "/v2/files/add_group_files/",
            {},
            b"file_ids=s1%2Cs2&group_ids=g1",
        ),
        (
            ["list-similarities-multi", "s1", "--min-threshold", "0.8"],
            "POST",
            "/v2/files/similarities/",
            {"action": "get", "min_threshold": "0.8", "read_mask": "detected"},
            b"ids=s1",
        ),
        (
            ["bulk-list-similarities", "s1", "s2", "--max-threshold", "0.9"],
            "POST",
            "/v2/files/bulk/similarities/",
            {"action": "get", "max_threshold": "0.9"},
            b"ids=s1%2Cs2",
        ),
        (["get-status", SHA], "GET", f"/v2/files/{SHA}/status/", {}, b""),
        (
            ["get-details", SHA, "--read-mask", "sha1"],
            "GET",
            f"/v2/files/{SHA}/details/",
            {"read_mask": "sha1"},
            b"",
        ),
        (["get-avscan", SHA], "GET", f"/v2/files/{SHA}/avscan/", {}, b""),
        (["list-parents", SHA], "GET", f"/v2/files/{SHA}/parents/", {}, b""),
        (
            ["list-matches", SHA, "--min-threshold", "0.7"],
            "GET",
            f"/v2/files/{SHA}/matches/",
            {"min_threshold": "0.7"},
            b"",
        ),
        (
            ["get-similarity", SHA, "o1"],
            "GET",
            f"/v2/files/{SHA}/similarities/o1",
            {},
            b"",
        ),
        (
            ["add-family", SHA, "emotet", "--source", "av", "--score", "0.5"],
            "POST",
            f"/v2/files/{SHA}/families",
            {},
            b"label=emotet&source=av&score=0.5",
        ),
        (
            ["add-category", SHA, "trojan"],
            "POST",
            f"/v2/files/{SHA}/categories",
            {},
            b"label=trojan",
        ),
        (["add-payload", SHA, "p1"], "POST", f"/v2/files/{SHA}/payload/p1", {}, b""),
        (
            ["update-note", SHA, "n1", "--note", "new", "--no-public"],
            "PATCH",
            f"/v2/files/{SHA}/notes/n1/",
            {"update_mask": "note,public"},
            b"note=new&public=false",
        ),
        (
            ["delete-note", SHA, "n1", "--force"],
            "DELETE",
            f"/v2/files/{SHA}/notes/n1/",
            {"force": "true"},
            b"",
        ),
        (
            ["update-tag", SHA, TAG, "--no-public"],
            "PATCH",
            f"/v2/files/{SHA}/tags/{TAG}/",
            {"update_mask": "public"},
            b"public=false",
        ),
    ],
)
def test_undocumented_commands(
    cli: RunCli,
    fake_api: FakeApi,
    argv: list[str],
    method: str,
    path: str,
    query: dict[str, str],
    body: bytes,
) -> None:
    assert cli("files", *argv).code == 0
    assert fake_api.last.method == method
    assert fake_api.last.url.path == path
    assert fake_api.last_query() == query
    assert fake_api.last.content == body


@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        (["list-public", "--all"], "/v2/files/public/"),
        (["list-parents", SHA, "--all"], f"/v2/files/{SHA}/parents/"),
        (
            ["list-matches", SHA, "--all", "--max-threshold", "1.0"],
            f"/v2/files/{SHA}/matches/",
        ),
    ],
)
def test_undocumented_all_pages(
    cli: RunCli, fake_api: FakeApi, argv: list[str], expected: str
) -> None:
    fake_api.queue(_page(["a"], True))
    fake_api.queue(_page(["b"], False))
    result = cli("files", *argv)
    assert json.loads(result.stdout) == ["a", "b"]
    assert [request.url.path for request in fake_api.requests] == [expected] * 2


def test_update_without_fields_fails(cli: RunCli, fake_api: FakeApi) -> None:
    result = cli("files", "update-note", SHA, "x1")
    assert result.code == 1
    assert "nothing to update" in result.stderr
    assert fake_api.requests == []


def test_download_yara_executable(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue(content=b"\x7fELF")
    result = cli(
        "files",
        "download-yara-executable",
        "h1",
        "--config",
        "custom",
        "--options",
        '{"min_coverage": 0.5}',
        "--include-filesize",
        "--strict",
    )
    assert result.stdout_bytes == b"\x7fELF"
    assert fake_api.last.url.path == "/v2/files/yara/executable"
    assert fake_api.last_query() == {}
    assert fake_api.last_json() == {
        "files": ["h1"],
        "config": "custom",
        "options": {"min_coverage": 0.5},
        "strict": True,
        "include_filesize": True,
    }
