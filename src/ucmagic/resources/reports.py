"""File reports: rendered HTML and STIX bundles (inferred from the web app)."""

from typing import Any, Unpack
from urllib.parse import quote

from ucmagic.params import QueryOptions
from ucmagic.resources.base import Resource


class ReportsResource(Resource):
    """``/reports/`` and ``/stix/`` endpoints."""

    def get_report_html(self, binary_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Retrieve the rendered content of an HTML file (bytes unless JSON).

        The web app only calls this for files whose ``object_class`` is
        ``source.html``; for other files (e.g. PE) the server answers 500.
        """
        return self._requester.request(
            "GET", f"/reports/{quote(binary_id, safe='')}/html/", query=options
        )

    def get_stix_bundle(self, binary_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Retrieve a file's STIX 2.x bundle (served outside ``/v2``)."""
        return self._requester.request(
            "GET",
            f"/stix/bundle/{quote(binary_id, safe='')}/",
            query=options,
            service="root",
        )
