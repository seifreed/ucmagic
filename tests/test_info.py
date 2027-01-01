"""Library tests for the info endpoints."""

from tests.conftest import FakeApi
from ucmagic.client import UCMagic


def test_account(client: UCMagic, fake_api: FakeApi) -> None:
    client.info.account(read_mask="username")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/v2/info/account/"
    assert fake_api.last_query() == {"read_mask": "username"}


def test_counts(client: UCMagic, fake_api: FakeApi) -> None:
    client.info.counts(user_id="u1")
    assert fake_api.last.url.path == "/v2/info/counts/"
    assert fake_api.last_query() == {"id": "u1"}


def test_counts_without_id(client: UCMagic, fake_api: FakeApi) -> None:
    client.info.counts()
    assert fake_api.last_query() == {}


def test_labels(client: UCMagic, fake_api: FakeApi) -> None:
    client.info.labels(filters="name__eq(x)")
    assert fake_api.last.url.path == "/v2/labels/"
    assert fake_api.last_query() == {"filters": "name__eq(x)"}


def test_yara_configs(client: UCMagic, fake_api: FakeApi) -> None:
    client.info.yara_configs()
    assert fake_api.last.url.path == "/v2/yara/configs"


def test_public_subscriptions_use_the_host_root(
    client: UCMagic, fake_api: FakeApi
) -> None:
    client.info.public_subscriptions()
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/products/subscriptions/public/"
