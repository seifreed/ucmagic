"""Projects endpoints: projects, their members and bulk lookups."""

from collections.abc import Iterator, Sequence
from typing import Any, Literal, Unpack
from urllib.parse import quote

from ucmagic.params import QueryOptions
from ucmagic.resources.base import Resource, iter_pages

type MemberType = Literal["file", "function", "gene", "genome", "rule"]
type MemberTypeFilter = Literal["members", "file", "function", "gene", "genome", "rule"]


def _project_path(project_id: str) -> str:
    return f"/projects/{quote(project_id, safe='')}/"


def _member_path(project_id: str, member_id: str) -> str:
    return f"{_project_path(project_id)}members/{quote(member_id, safe='')}/"


def _project_form(name: str | None, color: str | None) -> dict[str, str]:
    fields = {"name": name, "color": color}
    return {key: value for key, value in fields.items() if value is not None}


class ProjectsResource(Resource):
    """Projects endpoints."""

    def list(self, **options: Unpack[QueryOptions]) -> Any:
        """List one page of projects."""
        return self._requester.request("GET", "/projects/", query=options)

    def iter_all(self, **options: Unpack[QueryOptions]) -> Iterator[Any]:
        """Iterate every project, across all pages."""
        return iter_pages(lambda page: self.list(**(options | {"page_count": page})))

    def create(
        self, name: str, *, color: str | None = None, **options: Unpack[QueryOptions]
    ) -> Any:
        """Create a project."""
        return self._requester.request(
            "POST",
            "/projects/",
            query=options,
            form=_project_form(name, color),
        )

    def get(self, project_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Get a project's details."""
        return self._requester.request("GET", _project_path(project_id), query=options)

    def update(
        self,
        project_id: str,
        *,
        name: str | None = None,
        color: str | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Update a project's name and/or color.

        When ``update_mask`` is not given it defaults to the fields passed.
        """
        form = _project_form(name, color)
        if form:
            options.setdefault("update_mask", list(form))
        return self._requester.request(
            "PATCH", _project_path(project_id), query=options, form=form
        )

    def delete(self, project_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Delete a project (the API requires ``force=True``)."""
        return self._requester.request(
            "DELETE", _project_path(project_id), query=options
        )

    def list_members(
        self,
        project_id: str,
        *,
        member_type: MemberTypeFilter | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """List a project's members, optionally only those of one type."""
        return self._requester.request(
            "GET",
            f"{_project_path(project_id)}members/",
            query={**options, "member_type": member_type},
        )

    def add_member(
        self,
        project_id: str,
        member_id: str,
        *,
        member_type: MemberType,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Add a member to a project.

        ``member_id`` is a file hash for ``file``, a ``hard_hash`` for
        ``function`` and an object id for the remaining types.
        """
        return self._requester.request(
            "POST",
            _member_path(project_id, member_id),
            query={**options, "member_type": member_type},
        )

    def remove_member(
        self,
        project_id: str,
        member_id: str,
        *,
        member_type: MemberType,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Remove a member from a project (the API requires ``force=True``)."""
        return self._requester.request(
            "DELETE",
            _member_path(project_id, member_id),
            query={**options, "member_type": member_type},
        )

    def bulk(
        self,
        ids: Sequence[str],
        *,
        action: Literal["get"] | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Get several projects at once."""
        return self._requester.request(
            "POST",
            "/projects/bulk/",
            query={**options, "action": action},
            form={"ids": ",".join(ids)},
        )
