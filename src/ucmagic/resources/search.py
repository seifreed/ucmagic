"""Search endpoints (reverse-engineered from the web app)."""

from typing import Any, Literal, Unpack

from ucmagic.params import QueryOptions
from ucmagic.resources.base import Resource

type SearchType = Literal[
    "family", "category", "hash", "api_call", "procedure", "string", "url", "ip"
]


class SearchResource(Resource):
    """Search endpoints."""

    def query(
        self,
        search_query: str,
        *,
        exact: bool | None = None,
        search_type: SearchType | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Search values of one type; the API wants at least 3 characters."""
        query = {
            **options,
            "search_query": search_query,
            "search_exact": exact,
            "search_type": search_type,
        }
        return self._requester.request("GET", "/search/", query=query)

    def count(self, query: str, *, exact: bool | None = None) -> Any:
        """Count search matches per value type."""
        return self._requester.request(
            "GET", "/search/count/", query={"query": query, "exact": exact}
        )
