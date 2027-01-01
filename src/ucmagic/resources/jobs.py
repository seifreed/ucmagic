"""Job status/results and per-file service logs (inferred from the web app)."""

from typing import Any, Unpack
from urllib.parse import quote

from ucmagic.params import QueryOptions
from ucmagic.resources.base import Resource


def _job_path(job_id: str) -> str:
    return f"/jobs/{quote(job_id, safe='')}/"


class JobsResource(Resource):
    """``/jobs/`` and ``/logs/`` endpoints."""

    def get_job(self, job_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Retrieve a job's status."""
        return self._requester.request("GET", _job_path(job_id), query=options)

    def get_job_results(self, job_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Retrieve a job's results."""
        return self._requester.request(
            "GET", f"{_job_path(job_id)}results", query=options
        )

    def get_file_service_log(
        self, binary_id: str, service: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Retrieve a file's log for a processing service (e.g. juice, unpacker)."""
        path = f"/logs/{quote(binary_id, safe='')}/{quote(service, safe='')}"
        return self._requester.request("GET", path, query=options)
