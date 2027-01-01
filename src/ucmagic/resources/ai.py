"""AI analysis endpoints: LLM reports on procedures and file versions.

Reverse-engineered from the web app; these paths are not in the OpenAPI spec.
"""

from collections.abc import Sequence
from typing import Any, Unpack
from urllib.parse import quote

from ucmagic.params import QueryOptions
from ucmagic.resources.base import Resource
from ucmagic.transport import FormValue


class AiResource(Resource):
    """AI analysis endpoints."""

    def create_analysis(
        self,
        binary_id: str,
        rva: Sequence[str],
        *,
        code: str | None = None,
        report_type: str = "code",
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Ask for an AI report on procedures of a file (by their ``start_ea``).

        ``code`` is the target language (e.g. ``python``); the answer's
        ``msg`` holds the report as markdown.
        """
        form: dict[str, FormValue] = {
            "hash": binary_id,
            "rva": list(rva),
            "report_type": report_type,
        }
        if code is not None:
            form["code"] = code
        return self._requester.request("POST", "/ai/", query=options, form=form)

    def get_analysis(
        self,
        binary_id: str,
        *,
        report_type: str | None = None,
        code: str | None = None,
        llm: str | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Get the AI analysis of a file (path id assumed to be its hash).

        ``llm`` picks the model family (Unknown Cyber's own script sends
        ``claude``, with ``read_mask="_default"``).
        """
        query = {**options, "report_type": report_type, "code": code, "llm": llm}
        return self._requester.request(
            "GET", f"/ai/{quote(binary_id, safe='')}/", query=query
        )

    def get_software_update_analysis(
        self, current: str, previous: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Compare two versions of a software file (sha1 of each)."""
        query = {**options, "current": current, "previous": previous}
        return self._requester.request("GET", "/ai/software/analysis/", query=query)

    def get_trojan_analysis(
        self, current: str, previous: str, **options: Unpack[QueryOptions]
    ) -> Any:
        """Check a new file version for trojanised changes (sha1 of each)."""
        query = {**options, "current": current, "previous": previous}
        return self._requester.request("GET", "/ai/analysis/trojan/", query=query)
