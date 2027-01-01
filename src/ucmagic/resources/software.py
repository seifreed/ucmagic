"""Software catalog endpoints (inferred from the web app)."""

from collections.abc import Iterator
from typing import Any, Unpack
from urllib.parse import quote

from ucmagic.params import QueryOptions
from ucmagic.resources.base import Resource, iter_pages


def _software_path(software_id: str) -> str:
    return f"/sw/{quote(software_id, safe='')}/"


class SoftwareResource(Resource):
    """``/sw`` endpoints."""

    def list_software(self, **options: Unpack[QueryOptions]) -> Any:
        """List one page of software products."""
        return self._requester.request("GET", "/sw", query=options)

    def iter_software(self, **options: Unpack[QueryOptions]) -> Iterator[Any]:
        """Iterate every software product, across all pages."""
        return iter_pages(
            lambda page: self.list_software(**(options | {"page_count": page}))
        )

    def get_software(self, software_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Retrieve a software product and its versions."""
        return self._requester.request(
            "GET", _software_path(software_id), query=options
        )

    def update_software(self, software_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Refresh/reprocess a software product (the web app sends no body)."""
        return self._requester.request(
            "PUT", _software_path(software_id), query=options
        )
