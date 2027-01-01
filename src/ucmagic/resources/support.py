"""Support endpoints."""

from collections.abc import Mapping
from typing import Any, Unpack

from ucmagic.params import QueryOptions
from ucmagic.resources.base import Resource


class SupportResource(Resource):
    """``/support/`` endpoints."""

    def report_bug(
        self,
        *,
        description: str | None = None,
        fields: Mapping[str, str] | None = None,
        **options: Unpack[QueryOptions],
    ) -> Any:
        """Report a bug; the body is free-form since the spec leaves it undocumented."""
        form = dict(fields or {})
        if description is not None:
            form["description"] = description
        return self._requester.request(
            "POST", "/support/bug/", query=options, form=form
        )
