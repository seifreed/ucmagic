"""Library tests for the jobs and logs endpoints."""

from tests.conftest import FakeApi
from ucmagic.client import UCMagic


def test_get_job(client: UCMagic, fake_api: FakeApi) -> None:
    client.jobs.get_job("j1", read_mask="status")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/v2/jobs/j1/"
    assert fake_api.last_query() == {"read_mask": "status"}


def test_get_job_results_has_no_trailing_slash(
    client: UCMagic, fake_api: FakeApi
) -> None:
    client.jobs.get_job_results("j1")
    assert fake_api.last.url.path == "/v2/jobs/j1/results"


def test_get_file_service_log(client: UCMagic, fake_api: FakeApi) -> None:
    client.jobs.get_file_service_log("abc", "unpacker")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/v2/logs/abc/unpacker"
