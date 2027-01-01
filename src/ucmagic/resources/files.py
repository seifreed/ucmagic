"""Files endpoints: upload, inspect, annotate and analyse binaries."""

import os
from collections.abc import Iterator, Mapping, Sequence
from contextlib import ExitStack
from pathlib import Path
from typing import IO, Any, Literal, Unpack, cast
from urllib.parse import quote

from ucmagic.params import Query, QueryOptions
from ucmagic.resources.base import Resource, iter_pages
from ucmagic.transport import FileField, FormValue

type UploadSource = str | os.PathLike[str] | IO[bytes]
type FileJob = Literal[
    "archive",
    "avscan",
    "document",
    "juice",
    "labels",
    "matches",
    "reprocess",
    "reputation",
    "signatures",
    "unpacker",
]
type SimilarityMethod = Literal["semantic_hash", "semantic_similarity"]
type YaraConfig = Literal["dotnet", "example", "experiment", "relaxed", "test"]
type YaraRequestConfig = Literal[
    "dotnet", "example", "experiment", "relaxed", "test", "custom"
]
type BulkAction = Literal["get", "post", "delete"]
type AvscanType = Literal["unknown", "missing"]


class SimilarityOptions(QueryOptions, total=False):
    """Query parameters of the file similarities endpoint."""

    method: SimilarityMethod
    min_threshold: float
    max_threshold: float


class FastListOptions(QueryOptions, total=False):
    """Query parameters of the fast file list endpoint."""

    start_time: str
    end_time: str
    filetype: str
    min_match_count: int
    max_match_count: int
    min_positives: int
    max_positives: int
    avscan_type: AvscanType
    label: str
    group_by_matches: bool
    group_by_avscans: bool
    group_by_labels: bool


class MatchOptions(QueryOptions, total=False):
    """Query parameters of the file matches endpoint."""

    min_threshold: float
    max_threshold: float


class SearchOptions(QueryOptions, total=False):
    """Query parameters of the file search endpoint."""

    type: str


def file_path(binary_id: str, suffix: str = "") -> str:
    """The ``/files/{binary_id}/...`` path with the id quoted."""
    return f"/files/{quote(binary_id, safe='')}/{suffix}"


def segment(value: str) -> str:
    """A user-provided path segment, quoted."""
    return quote(value, safe="")


def form_fields(values: Mapping[str, object]) -> dict[str, FormValue]:
    """Form body from ``values``: ``None`` dropped, booleans as true/false."""
    form: dict[str, FormValue] = {}
    for key, value in values.items():
        if isinstance(value, bool):
            form[key] = "true" if value else "false"
        elif value is not None:
            form[key] = cast(FormValue, value)
    return form


def patch_form(
    values: Mapping[str, object], options: QueryOptions
) -> dict[str, FormValue]:
    """Form body of a PATCH; ``update_mask`` defaults to the fields sent."""
    form = form_fields(values)
    if not form:
        raise ValueError("nothing to update")
    options.setdefault("update_mask", [*form])
    return form


def _query(options: Mapping[str, object], **extra: object) -> Query:
    return {**options, **extra}


def _without_none(values: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in values.items() if value is not None}


def _yara_body(files: Sequence[str], **fields: object) -> dict[str, Any]:
    return {"files": [*files], **_without_none(fields)}


def _upload_name(source: IO[bytes]) -> str:
    name = getattr(source, "name", None)
    return os.path.basename(name) if isinstance(name, str) and name else "filedata"


class FilesResource(Resource):
    """Files endpoints."""

    def upload(
        self,
        sources: Sequence[UploadSource],
        *,
        tags: Sequence[str] | None = None,
        notes: Sequence[str] | None = None,
        password: str | None = None,
        skip_unpack: bool | None = None,
        extract: bool | None = None,
        recursive: bool | None = None,
        retain_wrapper: bool | None = None,
        b64: bool | None = None,
        use_32: bool | None = None,
        use_64: bool | None = None,
        name: str | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Upload one or more files (paths or binary file objects).

        Each file is also sent with a ``filename`` form field, in order, as
        Unknown Cyber's own upload script does: its base name, or ``name``
        when uploading a single file.
        """
        if not sources:
            raise ValueError("upload needs at least one file")
        if name is not None and len(sources) > 1:
            raise ValueError("name applies to a single file only")
        form = _without_none({"tags": tags, "notes": notes, "password": password})
        query = _query(
            options,
            skip_unpack=skip_unpack,
            extract=extract,
            recursive=recursive,
            retain_wrapper=retain_wrapper,
            b64=b64,
            use_32=use_32,
            use_64=use_64,
        )
        with ExitStack() as stack:
            fields: list[FileField] = []
            for source in sources:
                if isinstance(source, str | os.PathLike):
                    path = Path(source)
                    handle: IO[bytes] = stack.enter_context(path.open("rb"))
                    fields.append(("filedata", (path.name, handle)))
                else:
                    fields.append(("filedata", (_upload_name(source), source)))
            form["filename"] = (
                [name] if name is not None else [upload for _, (upload, _) in fields]
            )
            return self._requester.request(
                "POST", "/files/", query=query, form=form, files=fields
            )

    def list(self, **options: Unpack[QueryOptions]) -> Any:
        """List the files in your account (unpublished endpoint)."""
        return self._requester.request("GET", "/files/", query=options)

    def iter_files(self, **options: Unpack[QueryOptions]) -> Iterator[Any]:
        """Iterate over every file in your account, page by page."""
        return iter_pages(lambda page: self.list(**(options | {"page_count": page})))

    def get(self, binary_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Get a file's details."""
        return self._requester.request("GET", file_path(binary_id), query=options)

    def add(self, binary_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Add a publicly accessible file to your account."""
        return self._requester.request("POST", file_path(binary_id), query=options)

    def update(
        self, binary_id: str, *, public: bool, **options: Unpack[QueryOptions]
    ) -> Any:
        """Update a file's visibility."""
        options.setdefault("update_mask", "public")
        return self._requester.request(
            "PATCH",
            file_path(binary_id),
            query=options,
            form={"public": "true" if public else "false"},
        )

    def remove(self, binary_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Remove your ownership of a file (needs ``force=True``)."""
        return self._requester.request("DELETE", file_path(binary_id), query=options)

    def list_children(self, binary_id: str, **options: Unpack[QueryOptions]) -> Any:
        """List the files extracted from a file."""
        return self._requester.request(
            "GET", file_path(binary_id, "children/"), query=options
        )

    def download(
        self,
        binary_id: str,
        *,
        zipped: bool | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Download a file's raw contents.

        ``zipped=True`` returns a password-protected ZIP instead (checked live).
        """
        return self._requester.request(
            "GET",
            file_path(binary_id, "download/"),
            query=_query(options, zipped=zipped),
        )

    def list_families(self, binary_id: str, **options: Unpack[QueryOptions]) -> Any:
        """List a file's malware family labels.

        Taken from Unknown Cyber's official scripts; the server answered 500
        for the sample it was tried on.
        """
        return self._requester.request(
            "GET", file_path(binary_id, "families/"), query=options
        )

    def list_categories(self, binary_id: str, **options: Unpack[QueryOptions]) -> Any:
        """List a file's category labels.

        Taken from Unknown Cyber's official scripts; the server answered 500
        for the sample it was tried on.
        """
        return self._requester.request(
            "GET", file_path(binary_id, "categories/"), query=options
        )

    def create_job(
        self,
        binary_id: str,
        job: FileJob,
        *,
        reprocess: bool | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Send a file for reprocessing by the given job.

        ``reprocess`` is undocumented; the web app sends it to rerun AV scans.
        """
        query = _query(options, job=job, reprocess=reprocess)
        return self._requester.request(
            "POST", file_path(binary_id, "jobs/"), query=query
        )

    def list_notes(self, binary_id: str, **options: Unpack[QueryOptions]) -> Any:
        """List the notes attached to a file."""
        return self._requester.request(
            "GET", file_path(binary_id, "notes/"), query=options
        )

    def create_note(
        self,
        binary_id: str,
        note: str,
        *,
        public: bool | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Attach a note to a file."""
        form = form_fields({"note": note, "public": public})
        return self._requester.request(
            "POST", file_path(binary_id, "notes/"), query=options, form=form
        )

    def list_procedures(self, binary_id: str, **options: Unpack[QueryOptions]) -> Any:
        """List a file's procedures."""
        return self._requester.request(
            "GET", file_path(binary_id, "procedures/"), query=options
        )

    def iter_procedures(
        self, binary_id: str, **options: Unpack[QueryOptions]
    ) -> Iterator[Any]:
        """Iterate over every procedure of a file, page by page."""
        return iter_pages(
            lambda page: self.list_procedures(
                binary_id, **(options | {"page_count": page})
            )
        )

    def list_similarities(
        self, binary_id: str, **options: Unpack[SimilarityOptions]
    ) -> Any:
        """List files similar to a file."""
        return self._requester.request(
            "GET", file_path(binary_id, "similarities/"), query=options
        )

    def iter_similarities(
        self, binary_id: str, **options: Unpack[SimilarityOptions]
    ) -> Iterator[Any]:
        """Iterate over every similar file, page by page."""
        return iter_pages(
            lambda page: self.list_similarities(
                binary_id, **(options | {"page_count": page})
            )
        )

    def list_strings(self, binary_id: str, **options: Unpack[QueryOptions]) -> Any:
        """List the strings found in a file."""
        return self._requester.request(
            "GET", file_path(binary_id, "strings/"), query=options
        )

    def create_tag(
        self,
        binary_id: str,
        name: str,
        *,
        color: str | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Create a tag and bind it to a file."""
        return self._requester.request(
            "POST",
            file_path(binary_id, "tags/"),
            query=options,
            form=_without_none({"name": name, "color": color}),
        )

    def add_tag(
        self, binary_id: str, tag_id: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Associate an existing tag with a file."""
        return self._requester.request(
            "POST",
            file_path(binary_id, f"tags/{segment(tag_id)}/"),
            query=options,
        )

    def remove_tag(
        self, binary_id: str, tag_id: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Remove a tag from a file (needs ``force=True``)."""
        return self._requester.request(
            "DELETE",
            file_path(binary_id, f"tags/{segment(tag_id)}/"),
            query=options,
        )

    def get_yara(
        self,
        binary_id: str,
        *,
        config: YaraConfig | None = None,
        include_all: bool | None = None,
        name: str | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Generate a YARA rule for a file."""
        query = _query(options, config=config, include_all=include_all, name=name)
        return self._requester.request(
            "GET", file_path(binary_id, "yara/"), query=query
        )

    def list_yara_matches(self, binary_id: str, **options: Unpack[QueryOptions]) -> Any:
        """List binaries matching a file's potential YARA procedures."""
        return self._requester.request(
            "GET", file_path(binary_id, "yara/matches/"), query=options
        )

    def bulk(
        self,
        action: BulkAction,
        ids: Sequence[str],
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Get, add or remove many files at once.

        The ids are sent comma-joined, as the web app does: with a repeated
        field the server only acts on the last id (checked live).
        """
        return self._requester.request(
            "POST",
            "/files/bulk/",
            query=_query(options, action=action),
            form={"ids": ",".join(ids)},
        )

    def list_fast(self, **options: Unpack[FastListOptions]) -> Any:
        """List your files through the fast, pre-filtered endpoint."""
        return self._requester.request("GET", "/files/fast/", query=options)

    def iter_fast(self, **options: Unpack[FastListOptions]) -> Iterator[Any]:
        """Iterate over every result of :meth:`list_fast`, page by page."""
        return iter_pages(
            lambda page: self.list_fast(**(options | {"page_count": page}))
        )

    def create_yara(
        self,
        files: Sequence[str],
        *,
        name: str | None = None,
        config: YaraRequestConfig | None = None,
        options: Mapping[str, Any] | None = None,
        include_all: bool | None = None,
        max_signatures: int | None = None,
        **query: Unpack[QueryOptions],
    ) -> Any:
        """Create a YARA rule from several file hashes.

        ``unpacked`` is sent in the request body, as the endpoint expects.
        """
        unpacked = query.pop("unpacked", None)
        body = _yara_body(
            files,
            name=name,
            unpacked=unpacked,
            config=config,
            options=options,
            include_all=include_all,
            max_signatures=max_signatures,
        )
        return self._requester.request("POST", "/files/yara/", query=query, json=body)

    def download_yara_executable(
        self,
        files: Sequence[str],
        *,
        name: str | None = None,
        config: YaraRequestConfig | None = None,
        options: Mapping[str, Any] | None = None,
        include_all: bool | None = None,
        include_filesize: bool | None = None,
        max_signatures: int | None = None,
        **query: Unpack[QueryOptions],
    ) -> Any:
        """Download a YARA scanner executable built from several file hashes.

        Undocumented endpoint; returns bytes. ``strict`` goes in the body.
        """
        strict = query.pop("strict", None)
        body = _yara_body(
            files,
            name=name,
            config=config,
            options=options,
            strict=strict,
            include_all=include_all,
            include_filesize=include_filesize,
            max_signatures=max_signatures,
        )
        return self._requester.request(
            "POST", "/files/yara/executable", query=query, json=body
        )

    def search(self, text: str, **options: Unpack[SearchOptions]) -> Any:
        """Search files by text; ``type`` narrows the result type."""
        return self._requester.request(
            "GET", "/files/search/", query=_query(options, query=text)
        )

    def list_public(self, **options: Unpack[QueryOptions]) -> Any:
        """List community (public) files."""
        return self._requester.request("GET", "/files/public/", query=options)

    def iter_public(self, **options: Unpack[QueryOptions]) -> Iterator[Any]:
        """Iterate over every public file, page by page."""
        return iter_pages(
            lambda page: self.list_public(**(options | {"page_count": page}))
        )

    def toggle_public(self, ids: Sequence[str], **options: Unpack[QueryOptions]) -> Any:
        """Toggle the public flag of several files."""
        return self._requester.request(
            "POST", "/files/toggle_public/", query=options, form={"ids": ",".join(ids)}
        )

    def add_to_groups(
        self,
        file_ids: Sequence[str],
        group_ids: Sequence[str],
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Share several files with several groups."""
        form = {"file_ids": ",".join(file_ids), "group_ids": ",".join(group_ids)}
        return self._requester.request(
            "POST", "/files/add_group_files/", query=options, form=form
        )

    def list_similarities_multi(
        self, ids: Sequence[str], **options: Unpack[MatchOptions]
    ) -> Any:
        """List files similar to any of several files.

        ``read_mask`` defaults to ``detected``: the server's own default
        (``_default``) is rejected by this endpoint (checked live).
        """
        options.setdefault("read_mask", "detected")
        return self._post_similarities("/files/similarities/", ids, options)

    def bulk_list_similarities(
        self, ids: Sequence[str], **options: Unpack[MatchOptions]
    ) -> Any:
        """List similar files for each of several files."""
        return self._post_similarities("/files/bulk/similarities/", ids, options)

    def _post_similarities(
        self, path: str, ids: Sequence[str], options: MatchOptions
    ) -> Any:
        return self._requester.request(
            "POST",
            path,
            query=_query(options, action="get"),
            form={"ids": ",".join(ids)},
        )

    def get_status(self, binary_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Get a file's processing pipeline status."""
        return self._requester.request(
            "GET", file_path(binary_id, "status/"), query=options
        )

    def list_parents(self, binary_id: str, **options: Unpack[QueryOptions]) -> Any:
        """List the files a file was extracted from."""
        return self._requester.request(
            "GET", file_path(binary_id, "parents/"), query=options
        )

    def iter_parents(
        self, binary_id: str, **options: Unpack[QueryOptions]
    ) -> Iterator[Any]:
        """Iterate over every parent of a file, page by page."""
        return iter_pages(
            lambda page: self.list_parents(
                binary_id, **(options | {"page_count": page})
            )
        )

    def list_matches(self, binary_id: str, **options: Unpack[MatchOptions]) -> Any:
        """List a file's matches."""
        return self._requester.request(
            "GET", file_path(binary_id, "matches/"), query=options
        )

    def iter_matches(
        self, binary_id: str, **options: Unpack[MatchOptions]
    ) -> Iterator[Any]:
        """Iterate over every match of a file, page by page."""
        return iter_pages(
            lambda page: self.list_matches(
                binary_id, **(options | {"page_count": page})
            )
        )

    def get_details(self, binary_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Get a file's detailed information."""
        return self._requester.request(
            "GET", file_path(binary_id, "details/"), query=options
        )

    def get_similarity(
        self, binary_id: str, other_id: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Get the similarity between two files."""
        return self._requester.request(
            "GET",
            file_path(binary_id, f"similarities/{segment(other_id)}"),
            query=options,
        )

    def get_avscan(self, binary_id: str, **options: Unpack[QueryOptions]) -> Any:
        """Get a file's antivirus scan results."""
        return self._requester.request(
            "GET", file_path(binary_id, "avscan/"), query=options
        )

    def add_family(
        self,
        binary_id: str,
        label: str,
        *,
        source: str | None = None,
        score: float | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Label a file with a malware family."""
        return self._add_label(binary_id, "families", label, source, score, options)

    def add_category(
        self,
        binary_id: str,
        label: str,
        *,
        source: str | None = None,
        score: float | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Label a file with a category."""
        return self._add_label(binary_id, "categories", label, source, score, options)

    def _add_label(
        self,
        binary_id: str,
        kind: str,
        label: str,
        source: str | None,
        score: float | None,
        options: QueryOptions,
    ) -> Any:
        form = form_fields(
            {
                "label": label,
                "source": source,
                "score": None if score is None else str(score),
            }
        )
        return self._requester.request(
            "POST", file_path(binary_id, kind), query=options, form=form
        )

    def add_payload(
        self, binary_id: str, payload_id: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Link a payload (child) file to a file (inferred from the web app)."""
        return self._requester.request(
            "POST",
            file_path(binary_id, f"payload/{segment(payload_id)}"),
            query=options,
        )

    def update_note(
        self,
        binary_id: str,
        note_id: str,
        *,
        note: str | None = None,
        public: bool | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Update a file's note; ``update_mask`` defaults to the fields given."""
        form = patch_form({"note": note, "public": public}, options)
        return self._requester.request(
            "PATCH",
            file_path(binary_id, f"notes/{segment(note_id)}/"),
            query=options,
            form=form,
        )

    def delete_note(
        self, binary_id: str, note_id: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Delete a file's note (needs ``force=True``)."""
        return self._requester.request(
            "DELETE", file_path(binary_id, f"notes/{segment(note_id)}/"), query=options
        )

    def update_tag(
        self,
        binary_id: str,
        tag_id: str,
        *,
        public: bool,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Make a file's tag public or private.

        The API only accepts ``public`` here (``update_mask=public``); tags are
        renamed by creating a new one. Verified against the live API.
        """
        form = patch_form({"public": public}, options)
        return self._requester.request(
            "PATCH",
            file_path(binary_id, f"tags/{segment(tag_id)}/"),
            query=options,
            form=form,
        )
