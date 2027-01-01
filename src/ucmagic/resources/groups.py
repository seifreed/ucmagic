"""Group management endpoints (inferred from the web app, not from the spec)."""

from collections.abc import Iterator, Mapping
from typing import Any, Unpack
from urllib.parse import quote

from ucmagic.params import QueryOptions
from ucmagic.resources.base import Resource, iter_pages


def _group_path(group_id: str) -> str:
    return f"/groups/{quote(group_id, safe='')}/"


def _member_path(group_id: str, member_id: str) -> str:
    return f"{_group_path(group_id)}members/{quote(member_id, safe='')}/"


class GroupsResource(Resource):
    """``/groups/`` endpoints."""

    def list_groups(self, **options: Unpack[QueryOptions]) -> Any:
        """List one page of groups."""
        return self._requester.request("GET", "/groups/", query=options)

    def iter_groups(self, **options: Unpack[QueryOptions]) -> Iterator[Any]:
        """Iterate every group, across all pages."""
        return iter_pages(
            lambda page: self.list_groups(**(options | {"page_count": page}))
        )

    def create_group(self, name: str, **options: Unpack[QueryOptions]) -> Any:
        """Create a group."""
        return self._requester.request(
            "POST", "/groups/", query=options, form={"name": name}
        )

    def get_group(self, group_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Retrieve a group."""
        return self._requester.request("GET", _group_path(group_id), query=options)

    def delete_group(self, group_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Delete a group (requires ``force=True``)."""
        return self._requester.request("DELETE", _group_path(group_id), query=options)

    def add_group_member(
        self, group_id: str, member_id: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Add a user to a group."""
        return self._requester.request(
            "POST", _member_path(group_id, member_id), query=options
        )

    def update_group_member(
        self,
        group_id: str,
        member_id: str,
        *,
        fields: Mapping[str, str],
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Update a member's role; the body fields are unknown, pass them as-is."""
        form = dict(fields)
        if form:
            options.setdefault("update_mask", list(form))
        return self._requester.request(
            "PATCH", _member_path(group_id, member_id), query=options, form=form
        )

    def remove_group_member(
        self, group_id: str, member_id: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Remove a user from a group (requires ``force=True``)."""
        return self._requester.request(
            "DELETE", _member_path(group_id, member_id), query=options
        )

    def group_login(self, group_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Get JWT tokens that act on behalf of a group."""
        return self._requester.request(
            "GET", f"{_group_path(group_id)}login/", query=options
        )

    def group_logout(self, **options: Unpack[QueryOptions]) -> Any:
        """Get JWT tokens for the original user back from a group session."""
        return self._requester.request("GET", "/groups/logout/", query=options)
