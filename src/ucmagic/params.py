"""Query-string options shared by most MAGIC endpoints."""

from collections.abc import Mapping, Sequence
from typing import Literal, TypedDict

# Values may be str, int, float, bool, a sequence of str, or None (omitted).
# Typed as ``object`` so TypedDicts such as QueryOptions are accepted as-is.
type Query = Mapping[str, object]


class QueryOptions(TypedDict, total=False):
    """Common query parameters accepted by the MAGIC v2 endpoints.

    Masks and ``order_by`` accept a comma separated string or a sequence;
    ``filters`` accepts a semicolon separated string or a sequence.
    """

    format: Literal["json", "csv", "xml"]
    explain: bool
    download: bool
    filename: str
    no_links: bool
    uri: bool
    dryrun: bool
    force: bool
    strict: bool
    unpacked: bool
    read_mask: str | Sequence[str]
    expand_mask: str | Sequence[str]
    dynamic_mask: str | Sequence[str]
    update_mask: str | Sequence[str]
    order_by: str | Sequence[str]
    filters: str | Sequence[str]
    page_count: int
    page_size: int
    skip_count: int


_SEPARATORS = {"filters": ";"}


def encode_query(query: Query) -> dict[str, str]:
    """Serialise query values the way the API expects, dropping ``None``."""
    encoded: dict[str, str] = {}
    for key, value in query.items():
        if value is None:
            continue
        if isinstance(value, bool):
            encoded[key] = "true" if value else "false"
        elif isinstance(value, str | int | float):
            encoded[key] = str(value)
        elif isinstance(value, Sequence):
            encoded[key] = _SEPARATORS.get(key, ",").join(str(item) for item in value)
        else:
            raise TypeError(f"unsupported value for query parameter {key!r}")
    return encoded
