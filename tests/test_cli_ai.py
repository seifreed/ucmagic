"""CLI tests for `ucmagic ai`."""

import json
from urllib.parse import parse_qs

from tests.conftest import FakeApi, RunCli

SHA1 = "ff4a3d7bfa7e6c3c2b3e9f3a1e4b7c2d9e0f1a2b"
PREV = "0a1b2c3d4e5f60718293a4b5c6d7e8f901234567"


def test_create(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"msg": "# report"})
    result = cli("ai", "create", SHA1, "0x401000", "0x402000", "--code", "python")
    assert result.code == 0
    assert json.loads(result.stdout) == {"msg": "# report"}
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/ai/"
    assert parse_qs(fake_api.last.content.decode()) == {
        "hash": [SHA1],
        "rva": ["0x401000", "0x402000"],
        "report_type": ["code"],
        "code": ["python"],
    }


def test_create_with_report_type_and_dryrun(cli: RunCli, fake_api: FakeApi) -> None:
    cli("ai", "create", SHA1, "0x1", "--report-type", "summary", "--dryrun")
    assert fake_api.last_query() == {"dryrun": "true"}
    assert parse_qs(fake_api.last.content.decode())["report_type"] == ["summary"]


def test_get(cli: RunCli, fake_api: FakeApi) -> None:
    cli("ai", "get", SHA1, "--report-type", "code", "--code", "C#")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == f"/v2/ai/{SHA1}/"
    assert fake_api.last_query() == {"report_type": "code", "code": "C#"}


def test_get_with_llm_and_read_mask(cli: RunCli, fake_api: FakeApi) -> None:
    cli("ai", "get", SHA1, "--llm", "claude", "--read-mask", "_default")
    assert fake_api.last_query() == {"llm": "claude", "read_mask": "_default"}


def test_software_update(cli: RunCli, fake_api: FakeApi) -> None:
    cli("ai", "software-update", SHA1, PREV, "--explain")
    assert fake_api.last.url.path == "/v2/ai/software/analysis/"
    assert fake_api.last_query() == {
        "explain": "true",
        "current": SHA1,
        "previous": PREV,
    }


def test_trojan(cli: RunCli, fake_api: FakeApi) -> None:
    cli("ai", "trojan", SHA1, PREV)
    assert fake_api.last.url.path == "/v2/ai/analysis/trojan/"
    assert fake_api.last_query() == {"current": SHA1, "previous": PREV}
