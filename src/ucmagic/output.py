"""Rendering of API results for humans and machines (JSON or TOON)."""

import json
from typing import Any, Literal

import toon_format

type OutputFormat = Literal["json", "toon"]
OUTPUT_FORMATS: tuple[OutputFormat, ...] = ("json", "toon")


def unwrap(payload: Any) -> Any:
    """Return the payload of an API envelope, else the payload itself.

    v2 envelopes carry ``resource``/``resources``; v0 envelopes carry ``data``.
    """
    if isinstance(payload, dict):
        for key in ("resource", "resources", "data"):
            if key in payload:
                return payload[key]
    return payload


def render(data: Any, fmt: OutputFormat) -> str:
    """Serialise JSON-compatible data as JSON or TOON text."""
    if fmt == "toon":
        return toon_format.encode(data)
    return json.dumps(data, indent=2, ensure_ascii=False)
