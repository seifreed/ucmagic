"""CLI tests for `ucmagic search`."""

import json

from tests.conftest import FakeApi, RunCli


def test_query(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"value_type": "family", "value": "emotet"}]})
    result = cli(
        "search", "query", "emotet", "--exact", "--type", "family", "--page", "2"
    )
    assert result.code == 0
    assert json.loads(result.stdout) == [{"value_type": "family", "value": "emotet"}]
    assert fake_api.last.url.path == "/v2/search/"
    assert fake_api.last_query() == {
        "search_query": "emotet",
        "search_exact": "true",
        "search_type": "family",
        "page_count": "2",
    }


def test_count(cli: RunCli, fake_api: FakeApi) -> None:
    result = cli("search", "count", "emotet", "--no-exact", "-o", "toon")
    assert result.code == 0
    assert fake_api.last.url.path == "/v2/search/count/"
    assert fake_api.last_query() == {"query": "emotet", "exact": "false"}
