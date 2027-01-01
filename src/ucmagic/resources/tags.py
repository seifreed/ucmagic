"""Tags endpoints (deprecated by the API in favour of projects)."""

from collections.abc import Iterator, Sequence
from typing import Any, Literal, Unpack
from urllib.parse import quote

from ucmagic.params import QueryOptions
from ucmagic.resources.base import Resource, iter_pages

type BulkAction = Literal["delete", "get", "patch"]


def _tag_path(tag_id: str) -> str:
    return f"/tags/{quote(tag_id, safe='')}/"


def _tag_form(name: str | None, color: str | None) -> dict[str, str]:
    fields = {"name": name, "color": color}
    return {key: value for key, value in fields.items() if value is not None}


class TagsResource(Resource):
    """Tags endpoints."""

    def list(self, **options: Unpack[QueryOptions]) -> Any:
        """List one page of tags."""
        return self._requester.request("GET", "/tags/", query=options)

    def iter_all(self, **options: Unpack[QueryOptions]) -> Iterator[Any]:
        """Iterate every tag, across all pages."""
        return iter_pages(lambda page: self.list(**(options | {"page_count": page})))

    def create(
        self,
        *,
        name: str | None = None,
        color: str | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Create a tag."""
        return self._requester.request(
            "POST", "/tags/", query=options, form=_tag_form(name, color)
        )

    def get(self, tag_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Get a tag's details.

        The server no longer serves ``/tags/{id}/...`` (404, checked live 2027-01-01);
        use ``projects.get``.
        """
        return self._requester.request("GET", _tag_path(tag_id), query=options)

    def update(
        self,
        tag_id: str,
        *,
        name: str | None = None,
        color: str | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Update a tag's name and/or color.

        When ``update_mask`` is not given it defaults to the fields passed.

        The server no longer serves ``/tags/{id}/...`` (404, checked live 2027-01-01);
        use ``projects.update`` or ``bulk(action="patch")``.
        """
        form = _tag_form(name, color)
        if form:
            options.setdefault("update_mask", list(form))
        return self._requester.request(
            "PATCH", _tag_path(tag_id), query=options, form=form
        )

    def delete(self, tag_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Delete a tag (the API requires ``force=True``).

        The server no longer serves ``/tags/{id}/...`` (404, checked live 2027-01-01);
        use ``projects.delete`` or ``bulk(action="delete")``.
        """
        return self._requester.request("DELETE", _tag_path(tag_id), query=options)

    def list_files(self, tag_id: str, **options: Unpack[QueryOptions]) -> Any:
        """List the files carrying a tag.

        The server no longer serves ``/tags/{id}/...`` (404, checked live 2027-01-01);
        use ``projects.list_members``.
        """
        return self._requester.request(
            "GET", f"{_tag_path(tag_id)}files/", query=options
        )

    def remove_from_files(self, tag_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Remove a tag from every file (the API requires ``force=True``).

        The server no longer serves ``/tags/{id}/...`` (404, checked live 2027-01-01);
        use ``files.remove_tag`` per file.
        """
        return self._requester.request(
            "DELETE", f"{_tag_path(tag_id)}files/", query=options
        )

    def bulk(
        self,
        ids: Sequence[str],
        *,
        action: BulkAction | None = None,
        color: str | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Get, patch or delete several tags at once.

        For ``action="patch"`` without ``update_mask``, the mask defaults to
        ``color`` when a color is given; ``action="delete"`` needs ``force``.
        The ids travel comma-joined: given as repeated fields, the server acts
        only on the last one (verified live).
        """
        form = {"ids": ",".join(ids)}
        if color is not None:
            form["color"] = color
            if action == "patch":
                options.setdefault("update_mask", "color")
        return self._requester.request(
            "POST", "/tags/bulk/", query={**options, "action": action}, form=form
        )
