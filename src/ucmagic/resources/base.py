"""Shared plumbing for API resource groups."""

from collections.abc import Callable, Iterator
from typing import Any

from ucmagic.transport import Requester


class Resource:
    """A group of related endpoints sharing one :class:`Requester`."""

    def __init__(self, requester: Requester) -> None:
        self._requester = requester


def iter_pages(fetch: Callable[[int], Any], start: int = 1) -> Iterator[Any]:
    """Yield every item of a paginated list, requesting page after page.

    ``fetch`` receives the page number and returns an API envelope; iteration
    stops when ``meta.has_next`` is false or a page comes back empty.
    """
    page = start
    while True:
        envelope = fetch(page)
        items = envelope.get("resources") or []
        yield from items
        meta = envelope.get("meta") or {}
        if not items or not meta.get("has_next"):
            return
        page += 1
