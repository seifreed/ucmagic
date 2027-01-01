"""Library tests for the JUCY sandbox endpoints."""

import io
from pathlib import Path
from urllib.parse import parse_qs

import pytest

from tests.conftest import FakeApi
from ucmagic.client import UCMagic
from ucmagic.config import Settings
from ucmagic.resources.jucy import JucyError

SHA1 = "ff4a3d7bfa7e6c3c2b3e9f3a1e4b7c2d9e0f1a2b"


def body(fake_api: FakeApi) -> dict[str, list[str]]:
    return parse_qs(fake_api.last.content.decode())


def test_uses_the_jucy_host(client: UCMagic, fake_api: FakeApi) -> None:
    client.jucy.get_task_status(7)
    assert fake_api.last.method == "GET"
    assert str(fake_api.last.url) == (
        "https://jucy.unknowncyber.com/apiv2/tasks/status/7/"
    )


def test_uses_a_custom_jucy_url(fake_api: FakeApi) -> None:
    settings = Settings(token="k", jucy_url="https://sandbox.example")
    with UCMagic(settings, http_client=fake_api.http_client()) as custom:
        custom.jucy.list_yara_rules()
    assert str(fake_api.last.url) == "https://sandbox.example/apiv2/yara/"


def test_create_file_task_from_path_and_stream(
    client: UCMagic, fake_api: FakeApi, tmp_path: Path
) -> None:
    sample = tmp_path / "sample.exe"
    sample.write_bytes(b"MZpath")
    named = io.BytesIO(b"MZnamed")
    named.name = "/x/named.dll"
    client.jucy.create_file_task(
        [sample, named, io.BytesIO(b"MZanon")],
        priority=2,
        package="exe",
        route="internet",
        tlp="amber",
        timeout=120,
        enforce_timeout=True,
        static=False,
        options=["procmemdump=1", "free=yes"],
        tags_tasks=["apt", "triage"],
        tags="w10",
        machine="win10",
        password="infected",
    )
    request = fake_api.last
    assert request.method == "POST"
    assert request.url.path == "/apiv2/tasks/create/file/"
    content = request.content
    assert b'name="file"; filename="sample.exe"' in content
    assert b'name="file"; filename="named.dll"' in content
    assert b'name="file"; filename="file"' in content
    assert b"MZpath" in content
    assert b"MZnamed" in content
    assert b"MZanon" in content
    for field, value in [
        (b"priority", b"2"),
        (b"package", b"exe"),
        (b"route", b"internet"),
        (b"tlp", b"amber"),
        (b"timeout", b"120"),
        (b"enforce_timeout", b"on"),
        (b"options", b"procmemdump=1,free=yes"),
        (b"tags_tasks", b"apt,triage"),
        (b"tags", b"w10"),
        (b"machine", b"win10"),
        (b"password", b"infected"),
    ]:
        assert b'name="' + field + b'"\r\n\r\n' + value + b"\r\n" in content
    assert b'name="static"' not in content


def test_create_file_task_accepts_a_str_path(
    client: UCMagic, fake_api: FakeApi, tmp_path: Path
) -> None:
    sample = tmp_path / "a.bin"
    sample.write_bytes(b"data")
    client.jucy.create_file_task([str(sample)], priority=None)
    assert b'filename="a.bin"' in fake_api.last.content
    assert b'name="priority"' not in fake_api.last.content


def test_create_file_task_needs_a_file(client: UCMagic, fake_api: FakeApi) -> None:
    with pytest.raises(ValueError, match="at least one file"):
        client.jucy.create_file_task([])
    assert fake_api.requests == []


def test_create_url_task(client: UCMagic, fake_api: FakeApi) -> None:
    client.jucy.create_url_task("https://evil.example/", static=True, tags="w10")
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/apiv2/tasks/create/url/"
    assert body(fake_api) == {
        "url": ["https://evil.example/"],
        "static": ["on"],
        "tags": ["w10"],
    }


def test_create_dlnexec_task(client: UCMagic, fake_api: FakeApi) -> None:
    client.jucy.create_dlnexec_task("https://evil.example/a.exe", timeout=60)
    assert fake_api.last.url.path == "/apiv2/tasks/create/dlnexec/"
    assert body(fake_api) == {
        "dlnexec": ["https://evil.example/a.exe"],
        "timeout": ["60"],
    }


@pytest.mark.parametrize(
    ("limit", "offset", "path"),
    [
        (None, None, "/apiv2/tasks/list/"),
        (10, None, "/apiv2/tasks/list/10/"),
        (10, 0, "/apiv2/tasks/list/10/0/"),
    ],
)
def test_list_tasks(
    client: UCMagic,
    fake_api: FakeApi,
    limit: int | None,
    offset: int | None,
    path: str,
) -> None:
    client.jucy.list_tasks(limit, offset)
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == path
    assert fake_api.last_query() == {}


def test_list_tasks_of_the_public_workspace(client: UCMagic, fake_api: FakeApi) -> None:
    client.jucy.list_tasks(5, public=True)
    assert fake_api.last_query() == {"public": "true"}


def test_list_tasks_offset_needs_limit(client: UCMagic, fake_api: FakeApi) -> None:
    with pytest.raises(ValueError, match="needs a limit"):
        client.jucy.list_tasks(offset=5)
    assert fake_api.requests == []


def test_iter_tasks(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue({"data": [{"id": 1}, {"id": 2}]})
    fake_api.queue({"data": [{"id": 3}]})
    tasks = list(client.jucy.iter_tasks(2, public=False))
    assert tasks == [{"id": 1}, {"id": 2}, {"id": 3}]
    assert [r.url.path for r in fake_api.requests] == [
        "/apiv2/tasks/list/2/0/",
        "/apiv2/tasks/list/2/2/",
    ]
    assert fake_api.last_query() == {"public": "false"}


def test_iter_tasks_stops_on_an_empty_page(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue({"data": None})
    assert list(client.jucy.iter_tasks()) == []
    assert fake_api.last.url.path == "/apiv2/tasks/list/100/0/"


def test_iter_tasks_rejects_a_bad_page_size(client: UCMagic) -> None:
    with pytest.raises(ValueError, match="at least 1"):
        client.jucy.iter_tasks(0)


def test_search_tasks(client: UCMagic, fake_api: FakeApi) -> None:
    client.jucy.search_tasks("sha1", SHA1, public=True)
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == f"/apiv2/tasks/search/sha1/{SHA1}/"
    assert fake_api.last_query() == {"public": "true"}


def test_search_tasks_quotes_segments(client: UCMagic, fake_api: FakeApi) -> None:
    client.jucy.search_tasks("a/b", "c d")
    assert fake_api.last.url.raw_path == b"/apiv2/tasks/search/a%2Fb/c%20d/"


def test_get_task_report(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue({"info": {"id": 7}})
    assert client.jucy.get_task_report(7, "mongo") == {"info": {"id": 7}}
    assert fake_api.last.url.path == "/apiv2/tasks/get/report/7/mongo/"


def test_get_task_report_defaults_to_mongo(client: UCMagic, fake_api: FakeApi) -> None:
    client.jucy.get_task_report(7)
    assert fake_api.last.url.path == "/apiv2/tasks/get/report/7/mongo/"


def test_get_task_report_in_the_api_default_format(
    client: UCMagic, fake_api: FakeApi
) -> None:
    fake_api.queue(content=b"<html/>", content_type="text/html")
    assert client.jucy.get_task_report(7, None) == b"<html/>"
    assert fake_api.last.url.path == "/apiv2/tasks/get/report/7/"


@pytest.mark.parametrize(
    ("answer", "message"),
    [
        ({"error": True, "error_value": "Task failed"}, "JUCY: Task failed"),
        ({"error": True, "failed": "Task(s) ID(s) 7 failed"}, "Task\\(s\\) ID"),
        ({"error": True, "message": "nope"}, "JUCY: nope"),
        ({"error": True}, "JUCY: request failed"),
    ],
)
def test_error_answers_raise(
    client: UCMagic, fake_api: FakeApi, answer: dict[str, object], message: str
) -> None:
    fake_api.queue(answer)
    with pytest.raises(JucyError, match=message):
        client.jucy.delete_task(7, confirm=True)


def test_a_false_error_flag_is_a_normal_answer(
    client: UCMagic, fake_api: FakeApi
) -> None:
    fake_api.queue({"error": False, "data": "reported"})
    assert client.jucy.get_task_status(7) == {"error": False, "data": "reported"}


def test_get_task_screenshots(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue(content=b"PK\x03\x04", content_type="application/zip")
    assert client.jucy.get_task_screenshots(7) == b"PK\x03\x04"
    assert fake_api.last.url.path == "/apiv2/tasks/get/screenshot/7/"


def test_reprocess_task(client: UCMagic, fake_api: FakeApi) -> None:
    client.jucy.reprocess_task(7)
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/apiv2/tasks/reprocess/7/"


def test_delete_task(client: UCMagic, fake_api: FakeApi) -> None:
    client.jucy.delete_task(7, confirm=True)
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/apiv2/tasks/delete/7/"


def test_delete_task_needs_confirm(client: UCMagic, fake_api: FakeApi) -> None:
    with pytest.raises(ValueError, match="confirm=True"):
        client.jucy.delete_task(7)
    assert fake_api.requests == []


def test_list_yara_rules(client: UCMagic, fake_api: FakeApi) -> None:
    client.jucy.list_yara_rules()
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/apiv2/yara/"


def test_create_yara_rule(client: UCMagic, fake_api: FakeApi) -> None:
    client.jucy.create_yara_rule({"name": "r1", "rule": "rule r1 {}"})
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/apiv2/yara/"
    assert fake_api.last.headers["content-type"] == "application/json"
    assert fake_api.last_json() == {"name": "r1", "rule": "rule r1 {}"}


def test_delete_yara_rule(client: UCMagic, fake_api: FakeApi) -> None:
    client.jucy.delete_yara_rule("r/1", confirm=True)
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.raw_path == b"/apiv2/yara/r%2F1/"


def test_delete_yara_rule_needs_confirm(client: UCMagic, fake_api: FakeApi) -> None:
    with pytest.raises(ValueError, match="confirm=True"):
        client.jucy.delete_yara_rule("r1", confirm=False)
    assert fake_api.requests == []
