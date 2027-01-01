"""CLI tests for `ucmagic jucy`."""

import json
from pathlib import Path
from urllib.parse import parse_qs

import pytest

from tests.conftest import FakeApi, RunCli


def body(fake_api: FakeApi) -> dict[str, list[str]]:
    return parse_qs(fake_api.last.content.decode())


def test_submit_file_with_every_option(
    cli: RunCli, fake_api: FakeApi, tmp_path: Path
) -> None:
    sample = tmp_path / "sample.exe"
    sample.write_bytes(b"MZ")
    result = cli(
        "jucy",
        "submit-file",
        str(sample),
        "--priority",
        "3",
        "--package",
        "exe",
        "--route",
        "internet",
        "--tlp",
        "red",
        "--timeout",
        "90",
        "--enforce-timeout",
        "--static",
        "--option",
        "procmemdump=1",
        "--option",
        "free=yes",
        "--task-tag",
        "apt",
        "--task-tag",
        "triage",
        "--machine",
        "win10",
        "--machine-tag",
        "w11",
        "--password",
        "infected",
    )
    assert result.code == 0
    request = fake_api.last
    assert request.method == "POST"
    assert request.url.path == "/apiv2/tasks/create/file/"
    content = request.content
    assert b'name="file"; filename="sample.exe"' in content
    for field, value in [
        (b"priority", b"3"),
        (b"package", b"exe"),
        (b"route", b"internet"),
        (b"tlp", b"red"),
        (b"timeout", b"90"),
        (b"enforce_timeout", b"on"),
        (b"static", b"on"),
        (b"options", b"procmemdump=1,free=yes"),
        (b"tags_tasks", b"apt,triage"),
        (b"tags", b"w11"),
        (b"machine", b"win10"),
        (b"password", b"infected"),
    ]:
        assert b'name="' + field + b'"\r\n\r\n' + value + b"\r\n" in content


def test_submit_url(cli: RunCli, fake_api: FakeApi) -> None:
    cli("jucy", "submit-url", "https://evil.example/")
    assert fake_api.last.url.path == "/apiv2/tasks/create/url/"
    assert body(fake_api) == {"url": ["https://evil.example/"], "tags": ["w10"]}


def test_submit_dlnexec(cli: RunCli, fake_api: FakeApi) -> None:
    cli("jucy", "submit-dlnexec", "https://evil.example/a.exe", "--priority", "1")
    assert fake_api.last.url.path == "/apiv2/tasks/create/dlnexec/"
    assert body(fake_api) == {
        "dlnexec": ["https://evil.example/a.exe"],
        "priority": ["1"],
    }


def test_list_tasks(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"error": False, "data": [{"id": 1}]})
    result = cli("jucy", "list-tasks", "--limit", "10", "--offset", "20", "--public")
    assert result.code == 0
    assert json.loads(result.stdout) == [{"id": 1}]
    assert fake_api.last.url.path == "/apiv2/tasks/list/10/20/"
    assert fake_api.last_query() == {"public": "true"}


def test_list_tasks_private_workspace(cli: RunCli, fake_api: FakeApi) -> None:
    cli("jucy", "list-tasks", "--no-public")
    assert fake_api.last.url.path == "/apiv2/tasks/list/"
    assert fake_api.last_query() == {"public": "false"}


def test_list_all_tasks(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"data": [{"id": 1}]})
    fake_api.queue({"data": []})
    result = cli("jucy", "list-tasks", "--all", "--page-size", "1")
    assert json.loads(result.stdout) == [{"id": 1}]
    assert [r.url.path for r in fake_api.requests] == [
        "/apiv2/tasks/list/1/0/",
        "/apiv2/tasks/list/1/1/",
    ]


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (["--offset", "5"], "needs a limit"),
        (["--all", "--page-size", "0"], "at least 1"),
    ],
)
def test_list_tasks_rejects_bad_paging(
    cli: RunCli, fake_api: FakeApi, argv: list[str], message: str
) -> None:
    result = cli("jucy", "list-tasks", *argv)
    assert result.code == 1
    assert message in result.stderr
    assert fake_api.requests == []


def test_search_tasks(cli: RunCli, fake_api: FakeApi) -> None:
    cli("jucy", "search-tasks", "md5", "abc")
    assert fake_api.last.url.path == "/apiv2/tasks/search/md5/abc/"
    assert fake_api.last_query() == {}


@pytest.mark.parametrize(
    ("command", "path"),
    [
        ("status", "/apiv2/tasks/status/7/"),
        ("report", "/apiv2/tasks/get/report/7/mongo/"),
        ("reprocess", "/apiv2/tasks/reprocess/7/"),
    ],
)
def test_task_commands(cli: RunCli, fake_api: FakeApi, command: str, path: str) -> None:
    assert cli("jucy", command, "7").code == 0
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == path


def test_report_format(cli: RunCli, fake_api: FakeApi) -> None:
    cli("jucy", "report", "7", "--report-format", "json")
    assert fake_api.last.url.path == "/apiv2/tasks/get/report/7/json/"


def test_sandbox_errors_fail_the_command(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"error": True, "error_value": "Task failed"})
    result = cli("jucy", "report", "7")
    assert result.code == 1
    assert "JUCY: Task failed" in result.stderr


def test_screenshots_written_to_a_file(
    cli: RunCli, fake_api: FakeApi, tmp_path: Path
) -> None:
    fake_api.queue(content=b"PK\x03\x04", content_type="application/zip")
    target = tmp_path / "shots.zip"
    assert cli("jucy", "screenshots", "7", "--out", str(target)).code == 0
    assert target.read_bytes() == b"PK\x03\x04"
    assert fake_api.last.url.path == "/apiv2/tasks/get/screenshot/7/"


def test_delete(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("jucy", "delete", "7", "--force").code == 0
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/apiv2/tasks/delete/7/"


@pytest.mark.parametrize("argv", [["delete", "7"], ["delete-yara", "r1"]])
def test_deletions_need_force(cli: RunCli, fake_api: FakeApi, argv: list[str]) -> None:
    result = cli("jucy", *argv)
    assert result.code == 1
    assert "--force" in result.stderr
    assert fake_api.requests == []


def test_list_yara(cli: RunCli, fake_api: FakeApi) -> None:
    cli("jucy", "list-yara")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/apiv2/yara/"


def test_create_yara(cli: RunCli, fake_api: FakeApi, tmp_path: Path) -> None:
    rule = tmp_path / "r1.yar"
    rule.write_text("rule r1 { condition: true }", encoding="utf-8")
    result = cli("jucy", "create-yara", "r1", str(rule), "--field", "description=test")
    assert result.code == 0
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/apiv2/yara/"
    assert fake_api.last_json() == {
        "name": "r1",
        "rule": "rule r1 { condition: true }",
        "description": "test",
    }


def test_delete_yara(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("jucy", "delete-yara", "r1", "--force").code == 0
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == "/apiv2/yara/r1/"


def test_task_timeout_does_not_change_http_timeout(
    cli: RunCli, fake_api: FakeApi
) -> None:
    fake_api.queue({"error": False, "data": {"task_ids": [1]}})
    result = cli(
        "--timeout", "30", "jucy", "submit-url", "https://e.test", "--timeout", "120"
    )
    assert result.code == 0
    assert b"timeout=120" in fake_api.last.content
