"""CLI tests for `ucmagic info`."""

import json

from tests.conftest import FakeApi, RunCli


def test_account(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue({"resource": {"username": "me"}})
    result = cli("info", "account", "--dynamic-mask", "counts")
    assert result.code == 0
    assert json.loads(result.stdout) == {"username": "me"}
    assert fake_api.last.url.path == "/v2/info/account/"
    assert fake_api.last_query() == {"dynamic_mask": "counts"}


def test_counts(cli: RunCli, fake_api: FakeApi) -> None:
    cli("info", "counts", "--id", "u1")
    assert fake_api.last.url.path == "/v2/info/counts/"
    assert fake_api.last_query() == {"id": "u1"}


def test_labels(cli: RunCli, fake_api: FakeApi) -> None:
    cli("info", "labels", "--page-size", "10")
    assert fake_api.last.url.path == "/v2/labels/"
    assert fake_api.last_query() == {"page_size": "10"}


def test_yara_configs(cli: RunCli, fake_api: FakeApi) -> None:
    cli("info", "yara-configs", "--read-mask", "name")
    assert fake_api.last.url.path == "/v2/yara/configs"
    assert fake_api.last_query() == {"read_mask": "name"}


def test_subscriptions(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("info", "subscriptions").code == 0
    assert fake_api.last.url.path == "/products/subscriptions/public/"
