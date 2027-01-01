"""JUCY sandbox endpoints (CAPE-style API under ``{jucy_url}/apiv2``).

Reverse-engineered from the web app; these paths are not in the OpenAPI spec.
The base URL comes from ``Settings.jucy_url`` (private workspaces set their own).
"""

import os
from collections.abc import Iterator, Mapping, Sequence
from contextlib import ExitStack
from pathlib import Path
from typing import IO, Any, TypedDict, Unpack, cast
from urllib.parse import quote

from ucmagic.errors import UCMagicError
from ucmagic.params import Query
from ucmagic.resources.base import Resource
from ucmagic.transport import FileField, FormValue

type UploadSource = str | os.PathLike[str] | IO[bytes]


class JucyError(UCMagicError):
    """The sandbox answered a request with ``{"error": true, ...}``.

    The CAPE-style API reports failures with HTTP 200 and that body.
    """


class TaskSettings(TypedDict, total=False):
    """Analysis settings shared by every task submission.

    ``None`` and ``False`` values are not sent; ``True`` is sent as ``on``.
    ``options`` is joined with commas (e.g. ``["procmemdump=1", "free=yes"]``).
    ``machine`` names the guest (Unknown Cyber's own script sends e.g.
    ``win10``).
    """

    priority: int | None
    machine: str | None
    package: str | None
    route: str | None
    tlp: str | None
    timeout: int | None
    enforce_timeout: bool | None
    static: bool | None
    options: Sequence[str] | None


class TaggedTaskSettings(TaskSettings, total=False):
    """Task settings of file and URL submissions.

    ``tags_tasks`` are task tag names (joined with commas); ``tags`` is the
    machine tag (the web app sends ``w10`` unless on an appliance; without
    it the sandbox fails the task at once).
    """

    tags_tasks: Sequence[str] | None
    tags: str | None


class FileTaskSettings(TaggedTaskSettings, total=False):
    """Task settings of file submissions: ``password`` opens a ZIP sample."""

    password: str | None


def _task_form(settings: Mapping[str, object]) -> dict[str, FormValue]:
    form: dict[str, FormValue] = {}
    for key, value in settings.items():
        if value is None or value is False:
            continue
        if value is True:
            form[key] = "on"
        elif isinstance(value, str | int):
            form[key] = str(value)
        else:
            form[key] = ",".join(cast(Sequence[str], value))
    return form


def _upload_name(source: IO[bytes]) -> str:
    name = getattr(source, "name", None)
    return os.path.basename(name) if isinstance(name, str) and name else "file"


def _segment(value: str | int) -> str:
    return quote(str(value), safe="")


def _checked(result: Any) -> Any:
    if isinstance(result, dict) and result.get("error") is True:
        detail = next(
            (
                result[key]
                for key in ("error_value", "failed", "message")
                if isinstance(result.get(key), str)
            ),
            "request failed",
        )
        raise JucyError(f"JUCY: {detail}")
    return result


def _require_confirm(confirm: bool, action: str) -> None:
    if confirm is not True:
        raise ValueError(f"{action} is irreversible: pass confirm=True")


class JucyResource(Resource):
    """JUCY sandbox endpoints.

    Answers of the form ``{"error": true, ...}`` raise :class:`JucyError`.
    """

    def _call(
        self,
        method: str,
        path: str,
        *,
        query: Query | None = None,
        form: Mapping[str, FormValue] | None = None,
        files: Sequence[FileField] | None = None,
        json: Any = None,
    ) -> Any:
        return _checked(
            self._requester.request(
                method,
                path,
                query=query,
                form=form,
                files=files,
                json=json,
                service="jucy",
            )
        )

    def create_file_task(
        self, sources: Sequence[UploadSource], **settings: Unpack[FileTaskSettings]
    ) -> Any:
        """Submit files (paths or binary file objects) for sandbox analysis."""
        if not sources:
            raise ValueError("create_file_task needs at least one file")
        with ExitStack() as stack:
            fields: list[FileField] = []
            for source in sources:
                if isinstance(source, str | os.PathLike):
                    path = Path(source)
                    handle: IO[bytes] = stack.enter_context(path.open("rb"))
                    fields.append(("file", (path.name, handle)))
                else:
                    fields.append(("file", (_upload_name(source), source)))
            return self._call(
                "POST",
                "/tasks/create/file/",
                form=_task_form(settings),
                files=fields,
            )

    def create_url_task(self, url: str, **settings: Unpack[TaggedTaskSettings]) -> Any:
        """Submit a URL for sandbox analysis.

        The web app sends multipart fields; they are sent form-encoded here.
        """
        return self._call(
            "POST",
            "/tasks/create/url/",
            form={"url": url, **_task_form(settings)},
        )

    def create_dlnexec_task(self, url: str, **settings: Unpack[TaskSettings]) -> Any:
        """Have the sandbox download a URL and execute it.

        The web app sends multipart fields; they are sent form-encoded here.
        """
        return self._call(
            "POST",
            "/tasks/create/dlnexec/",
            form={"dlnexec": url, **_task_form(settings)},
        )

    def list_tasks(
        self,
        limit: int | None = None,
        offset: int | None = None,
        *,
        public: bool | None = None,
    ) -> Any:
        """List tasks (``offset`` needs ``limit``); ``public`` picks the workspace."""
        if offset is not None and limit is None:
            raise ValueError("list_tasks needs a limit to use an offset")
        segments = "".join(
            f"{value}/" for value in (limit, offset) if value is not None
        )
        return self._call("GET", f"/tasks/list/{segments}", query={"public": public})

    def iter_tasks(
        self, page_size: int = 100, *, public: bool | None = None
    ) -> Iterator[Any]:
        """Iterate every task, ``page_size`` at a time.

        Assumes the CAPE response shape: the tasks come in the ``data`` key.
        """
        if page_size < 1:
            raise ValueError("page_size must be at least 1")
        return self._iter_tasks(page_size, public)

    def _iter_tasks(self, page_size: int, public: bool | None) -> Iterator[Any]:
        offset = 0
        while True:
            items = self.list_tasks(page_size, offset, public=public).get("data") or []
            yield from items
            if len(items) < page_size:
                return
            offset += page_size

    def search_tasks(
        self, search_type: str, value: str, *, public: bool | None = None
    ) -> Any:
        """Search tasks by ``search_type`` (e.g. ``sha1``, ``md5``, ``sha256``)."""
        path = f"/tasks/search/{_segment(search_type)}/{_segment(value)}/"
        return self._call("GET", path, query={"public": public})

    def get_task_status(self, task_id: int) -> Any:
        """Get a task's status."""
        return self._call("GET", f"/tasks/status/{_segment(task_id)}/")

    def get_task_report(self, task_id: int, report_format: str | None = "mongo") -> Any:
        """Get a task's report, by default in the ``mongo`` format (the web app's).

        ``None`` asks for the API default, which the live sandbox answers with
        "Reports directory does not exist". Returns decoded JSON, or bytes for
        other report formats.
        """
        path = f"/tasks/get/report/{_segment(task_id)}/"
        if report_format is not None:
            path += f"{_segment(report_format)}/"
        return self._call("GET", path)

    def get_task_screenshots(self, task_id: int) -> Any:
        """Download a task's screenshots (bytes)."""
        return self._call("GET", f"/tasks/get/screenshot/{_segment(task_id)}/")

    def reprocess_task(self, task_id: int) -> Any:
        """Reprocess a task (a GET request that changes state)."""
        return self._call("GET", f"/tasks/reprocess/{_segment(task_id)}/")

    def delete_task(self, task_id: int, *, confirm: bool = False) -> Any:
        """Delete a task (a GET request); ``confirm`` must be ``True``."""
        _require_confirm(confirm, "delete_task")
        return self._call("GET", f"/tasks/delete/{_segment(task_id)}/")

    def list_yara_rules(self) -> Any:
        """List the YARA rules (private workspaces only)."""
        return self._call("GET", "/yara/")

    def create_yara_rule(self, rule: Mapping[str, Any]) -> Any:
        """Create a YARA rule from a JSON object (shape inferred: name, rule)."""
        return self._call("POST", "/yara/", json=dict(rule))

    def delete_yara_rule(self, rule_id: str, *, confirm: bool = False) -> Any:
        """Delete a YARA rule; ``confirm`` must be ``True``."""
        _require_confirm(confirm, "delete_yara_rule")
        return self._call("DELETE", f"/yara/{_segment(rule_id)}/")
