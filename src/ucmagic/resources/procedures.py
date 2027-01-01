"""Procedures endpoints: details, notes, tags, files and YARA generation."""

from collections.abc import Iterator, Mapping, Sequence
from typing import Any, Literal, Unpack
from urllib.parse import quote

from ucmagic.params import QueryOptions
from ucmagic.resources.base import Resource, iter_pages
from ucmagic.resources.files import patch_form

type Condition = Literal["any", "all"]


def _path(proc_hash: str, suffix: str = "") -> str:
    return f"/procedures/{quote(proc_hash, safe='')}/{suffix}"


def _flag(value: bool) -> str:
    return "true" if value else "false"


class ProceduresResource(Resource):
    """Procedures endpoints."""

    def get(self, proc_hash: str, **options: Unpack[QueryOptions]) -> Any:
        """Get a procedure's details."""
        return self._requester.request("GET", _path(proc_hash), query=options)

    def list_files(self, proc_hash: str, **options: Unpack[QueryOptions]) -> Any:
        """List one page of the files that contain a procedure."""
        return self._requester.request("GET", _path(proc_hash, "files/"), query=options)

    def iter_files(
        self, proc_hash: str, **options: Unpack[QueryOptions]
    ) -> Iterator[Any]:
        """Iterate every file that contains a procedure, across all pages."""
        return iter_pages(
            lambda page: self.list_files(proc_hash, **(options | {"page_count": page}))
        )

    def list_notes(self, proc_hash: str, **options: Unpack[QueryOptions]) -> Any:
        """List one page of a procedure's notes."""
        return self._requester.request("GET", _path(proc_hash, "notes/"), query=options)

    def iter_notes(
        self, proc_hash: str, **options: Unpack[QueryOptions]
    ) -> Iterator[Any]:
        """Iterate every note of a procedure, across all pages."""
        return iter_pages(
            lambda page: self.list_notes(proc_hash, **(options | {"page_count": page}))
        )

    def create_note(
        self, proc_hash: str, note: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Add a note to a procedure."""
        return self._requester.request(
            "POST", _path(proc_hash, "notes/"), query=options, form={"note": note}
        )

    def update_note(
        self,
        proc_hash: str,
        note_id: str,
        *,
        note: str,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Change a procedure note's text (``update_mask`` defaults to ``note``)."""
        options.setdefault("update_mask", "note")
        path = _path(proc_hash, f"notes/{quote(note_id, safe='')}")
        return self._requester.request(
            "PATCH", path, query=options, form={"note": note}
        )

    def delete_note(
        self, proc_hash: str, note_id: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Delete a procedure note (the API requires ``force=True``)."""
        path = _path(proc_hash, f"notes/{quote(note_id, safe='')}/")
        return self._requester.request("DELETE", path, query=options)

    def list_tags(self, proc_hash: str, **options: Unpack[QueryOptions]) -> Any:
        """List one page of a procedure's tags."""
        return self._requester.request("GET", _path(proc_hash, "tags/"), query=options)

    def iter_tags(
        self, proc_hash: str, **options: Unpack[QueryOptions]
    ) -> Iterator[Any]:
        """Iterate every tag of a procedure, across all pages."""
        return iter_pages(
            lambda page: self.list_tags(proc_hash, **(options | {"page_count": page}))
        )

    def create_tag(
        self, proc_hash: str, name: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Tag a procedure."""
        return self._requester.request(
            "POST", _path(proc_hash, "tags/"), query=options, form={"name": name}
        )

    def update_tag(
        self,
        proc_hash: str,
        tag_id: str,
        *,
        public: bool,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Make a procedure tag public or private.

        The API only accepts ``public`` here (``update_mask=public``); tags are
        renamed by creating a new one. Verified against the live API.
        """
        form = patch_form({"public": public}, options)
        path = _path(proc_hash, f"tags/{quote(tag_id, safe='')}")
        return self._requester.request("PATCH", path, query=options, form=form)

    def delete_tag(
        self, proc_hash: str, tag_id: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Remove a tag from a procedure (the API requires ``force=True``)."""
        path = _path(proc_hash, f"tags/{quote(tag_id, safe='')}/")
        return self._requester.request("DELETE", path, query=options)

    def create_yara(
        self,
        proc_hashes: Sequence[str],
        *,
        name: str | None = None,
        condition: Condition | None = None,
        include_all: bool | None = None,
        max_signatures: int | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Create a YARA rule from several procedures."""
        form: dict[str, str | list[str]] = {"proc_hashes": list(proc_hashes)}
        if name is not None:
            form["name"] = name
        if condition is not None:
            form["condition"] = condition
        if include_all is not None:
            form["include_all"] = _flag(include_all)
        if max_signatures is not None:
            form["max_signatures"] = str(max_signatures)
        return self._requester.request(
            "POST", "/procedures/yara/", query=options, form=form
        )

    def download_yara_executable(
        self,
        proc_hashes: Sequence[str],
        *,
        name: str | None = None,
        config: str | None = None,
        config_options: Mapping[str, Any] | None = None,
        strict: bool | None = None,
        include_all: bool | None = None,
        include_filesize: bool | None = None,
        max_signatures: int | None = None,
    ) -> Any:
        """Download a YARA rule built from procedures as a file (bytes).

        ``config`` names a preset (see ``info.yara_configs``);
        ``config_options`` is sent as ``options`` and used when
        ``config="custom"``. Fields were inferred from the web app.
        """
        fields = {
            "name": name,
            "config": config,
            "options": None if config_options is None else dict(config_options),
            "strict": strict,
            "include_all": include_all,
            "include_filesize": include_filesize,
            "max_signatures": max_signatures,
        }
        body = {"proc_hashes": list(proc_hashes)} | {
            key: value for key, value in fields.items() if value is not None
        }
        return self._requester.request("POST", "/procedures/yara/executable", json=body)
