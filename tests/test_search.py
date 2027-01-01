"""Library tests for the search endpoints."""

from tests.conftest import FakeApi
from ucmagic.client import UCMagic


def test_query(client: UCMagic, fake_api: FakeApi) -> None:
    client.search.query("emotet", exact=True, search_type="family", page_size=5)
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/v2/search/"
    assert fake_api.last_query() == {
        "search_query": "emotet",
        "search_exact": "true",
        "search_type": "family",
        "page_size": "5",
    }


def test_query_sends_only_given_params(client: UCMagic, fake_api: FakeApi) -> None:
    client.search.query("emo")
    assert fake_api.last_query() == {"search_query": "emo"}


def test_count(client: UCMagic, fake_api: FakeApi) -> None:
    client.search.count("emotet", exact=False)
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/v2/search/count/"
    assert fake_api.last_query() == {"query": "emotet", "exact": "false"}
