"""Library tests for the AI analysis endpoints."""

from urllib.parse import parse_qs

from tests.conftest import FakeApi
from ucmagic.client import UCMagic

SHA1 = "ff4a3d7bfa7e6c3c2b3e9f3a1e4b7c2d9e0f1a2b"
PREV = "0a1b2c3d4e5f60718293a4b5c6d7e8f901234567"


def body(fake_api: FakeApi) -> dict[str, list[str]]:
    return parse_qs(fake_api.last.content.decode())


def test_create_analysis(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue({"msg": "# report"})
    result = client.ai.create_analysis(
        SHA1, ["0x401000", "0x402000"], code="python", dryrun=True
    )
    assert result == {"msg": "# report"}
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/v2/ai/"
    assert fake_api.last_query() == {"dryrun": "true"}
    assert body(fake_api) == {
        "hash": [SHA1],
        "rva": ["0x401000", "0x402000"],
        "report_type": ["code"],
        "code": ["python"],
    }


def test_create_analysis_without_code(client: UCMagic, fake_api: FakeApi) -> None:
    client.ai.create_analysis(SHA1, ["0x401000"], report_type="summary")
    assert body(fake_api) == {
        "hash": [SHA1],
        "rva": ["0x401000"],
        "report_type": ["summary"],
    }


def test_get_analysis(client: UCMagic, fake_api: FakeApi) -> None:
    client.ai.get_analysis(SHA1, report_type="code", code="C#", no_links=True)
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == f"/v2/ai/{SHA1}/"
    assert fake_api.last_query() == {
        "report_type": "code",
        "code": "C#",
        "no_links": "true",
    }


def test_get_analysis_with_llm(client: UCMagic, fake_api: FakeApi) -> None:
    client.ai.get_analysis(SHA1, llm="claude", read_mask="_default")
    assert fake_api.last_query() == {"llm": "claude", "read_mask": "_default"}


def test_get_analysis_quotes_the_id(client: UCMagic, fake_api: FakeApi) -> None:
    client.ai.get_analysis("a/b")
    assert fake_api.last.url.raw_path == b"/v2/ai/a%2Fb/"
    assert fake_api.last_query() == {}


def test_get_software_update_analysis(client: UCMagic, fake_api: FakeApi) -> None:
    client.ai.get_software_update_analysis(SHA1, PREV, explain=True)
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/v2/ai/software/analysis/"
    assert fake_api.last_query() == {
        "explain": "true",
        "current": SHA1,
        "previous": PREV,
    }


def test_get_trojan_analysis(client: UCMagic, fake_api: FakeApi) -> None:
    client.ai.get_trojan_analysis(SHA1, PREV)
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/v2/ai/analysis/trojan/"
    assert fake_api.last_query() == {"current": SHA1, "previous": PREV}
