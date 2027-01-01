"""Genomics endpoints: a file's procedures and their notes and tags.

These endpoints are undocumented; they mirror what the web app calls.
"""

from collections.abc import Iterator
from typing import Any, Unpack

from ucmagic.params import QueryOptions
from ucmagic.resources.base import Resource, iter_pages
from ucmagic.resources.files import file_path, form_fields, patch_form, segment

PROCEDURE_READ_MASK = (
    "start_ea,end_ea,procedure_hash,procedure_name,procedure_segment,"
    "is_library,code_count,block_count,occurrence_count,tags,notes"
)
"""Fields asked for when the caller gives no ``read_mask``.

Without one the server returns every procedure as an empty object (checked
live); the web app always sends an explicit mask.
"""


def _procedure_path(binary_id: str, rva: str, suffix: str = "") -> str:
    return file_path(binary_id, f"genomics/{segment(rva)}{suffix}")


class GenomicsResource(Resource):
    """Genomics endpoints."""

    def list(self, binary_id: str, **options: Unpack[QueryOptions]) -> Any:
        """List a file's procedures with their genomics.

        ``read_mask`` defaults to :data:`PROCEDURE_READ_MASK`.
        """
        options.setdefault("read_mask", PROCEDURE_READ_MASK)
        return self._requester.request(
            "GET", file_path(binary_id, "genomics/"), query=options
        )

    def iter_genomics(
        self, binary_id: str, **options: Unpack[QueryOptions]
    ) -> Iterator[Any]:
        """Iterate over every procedure of a file, page by page."""
        return iter_pages(
            lambda page: self.list(binary_id, **(options | {"page_count": page}))
        )

    def get_procedure(
        self, binary_id: str, rva: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Get one procedure of a file by its start address (e.g. ``0x401000``).

        ``read_mask`` defaults to :data:`PROCEDURE_READ_MASK`.
        """
        options.setdefault("read_mask", PROCEDURE_READ_MASK)
        return self._requester.request(
            "GET", _procedure_path(binary_id, rva), query=options
        )

    def update_procedure(
        self,
        binary_id: str,
        rva: str,
        *,
        procedure_name: str | None = None,
        is_library: bool | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Update a procedure (body fields inferred from the web app)."""
        form = patch_form(
            {"procedure_name": procedure_name, "is_library": is_library}, options
        )
        return self._requester.request(
            "PATCH", _procedure_path(binary_id, rva, "/"), query=options, form=form
        )

    def list_notes(
        self, binary_id: str, rva: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """List a procedure's notes."""
        return self._requester.request(
            "GET", _procedure_path(binary_id, rva, "/notes"), query=options
        )

    def iter_notes(
        self, binary_id: str, rva: str, **options: Unpack[QueryOptions]
    ) -> Iterator[Any]:
        """Iterate over every note of a procedure, page by page."""
        return iter_pages(
            lambda page: self.list_notes(
                binary_id, rva, **(options | {"page_count": page})
            )
        )

    def create_note(
        self, binary_id: str, rva: str, note: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Attach a note to a procedure."""
        return self._requester.request(
            "POST",
            _procedure_path(binary_id, rva, "/notes"),
            query=options,
            form=form_fields({"note": note}),
        )

    def update_note(
        self,
        binary_id: str,
        rva: str,
        note_id: str,
        note: str,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Change the text of a procedure's note."""
        form = patch_form({"note": note}, options)
        return self._requester.request(
            "PATCH",
            _procedure_path(binary_id, rva, f"/notes/{segment(note_id)}"),
            query=options,
            form=form,
        )

    def delete_note(
        self, binary_id: str, rva: str, note_id: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Delete a procedure's note (needs ``force=True``)."""
        return self._requester.request(
            "DELETE",
            _procedure_path(binary_id, rva, f"/notes/{segment(note_id)}/"),
            query=options,
        )

    def list_tags(
        self, binary_id: str, rva: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """List a procedure's tags."""
        return self._requester.request(
            "GET", _procedure_path(binary_id, rva, "/tags"), query=options
        )

    def iter_tags(
        self, binary_id: str, rva: str, **options: Unpack[QueryOptions]
    ) -> Iterator[Any]:
        """Iterate over every tag of a procedure, page by page."""
        return iter_pages(
            lambda page: self.list_tags(
                binary_id, rva, **(options | {"page_count": page})
            )
        )

    def create_tag(
        self, binary_id: str, rva: str, name: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Create a tag on a procedure."""
        return self._requester.request(
            "POST",
            _procedure_path(binary_id, rva, "/tags"),
            query=options,
            form=form_fields({"name": name}),
        )

    def update_tag(
        self,
        binary_id: str,
        rva: str,
        tag_id: str,
        *,
        public: bool,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Make a procedure's tag public or private.

        The API only accepts ``public`` here (``update_mask=public``); tags are
        renamed by creating a new one. Verified against the live API.
        """
        form = patch_form({"public": public}, options)
        return self._requester.request(
            "PATCH",
            _procedure_path(binary_id, rva, f"/tags/{segment(tag_id)}"),
            query=options,
            form=form,
        )

    def delete_tag(
        self, binary_id: str, rva: str, tag_id: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Remove a tag from a procedure (needs ``force=True``)."""
        return self._requester.request(
            "DELETE",
            _procedure_path(binary_id, rva, f"/tags/{segment(tag_id)}/"),
            query=options,
        )
