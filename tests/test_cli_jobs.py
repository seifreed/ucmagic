"""CLI tests for ``ucmagic jobs``."""

from tests.conftest import FakeApi, RunCli


def test_get(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("jobs", "get", "j1", "--explain").code == 0
    assert fake_api.last.url.path == "/v2/jobs/j1/"
    assert fake_api.last_query() == {"explain": "true"}


def test_results(cli: RunCli, fake_api: FakeApi) -> None:
    assert cli("jobs", "results", "j1").code == 0
    assert fake_api.last.url.path == "/v2/jobs/j1/results"


def test_log(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue(content=b"log line\n", content_type="text/plain")
    result = cli("jobs", "log", "abc", "juice")
    assert result.code == 0
    assert result.stdout_bytes == b"log line\n"
    assert fake_api.last.url.path == "/v2/logs/abc/juice"
