"""CLI tests for ``ucmagic software``."""

import json

from tests.conftest import FakeApi, RunCli


def test_list(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"product_name": "7zip"}]})
    result = cli("software", "list", "--page-size", "10")
    assert result.code == 0
    assert json.loads(result.stdout) == [{"product_name": "7zip"}]
    assert fake_api.last.url.path == "/v2/sw"
    assert fake_api.last_query() == {"page_size": "10"}


def test_list_all(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"resources": [{"id": "a"}], "meta": {"has_next": False}})
    result = cli("software", "list", "--all")
    assert result.code == 0
    assert json.loads(result.stdout) == [{"id": "a"}]
    assert fake_api.last_query() == {"page_count": "1"}


def test_get(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("software", "get", "s1").code == 0
    assert fake_api.last.url.path == "/v2/sw/s1/"


def test_update(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("software", "update", "s1").code == 0
    assert fake_api.last.method == "PUT"
    assert fake_api.last.url.path == "/v2/sw/s1/"
