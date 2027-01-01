"""``--field KEY=VALUE`` options for endpoints with open-ended bodies."""

import argparse
from collections.abc import Iterable

from ucmagic.errors import UCMagicError


def add_field_option(parser: argparse.ArgumentParser) -> None:
    """Add a repeatable ``--field KEY=VALUE`` option (dest ``field``)."""
    parser.add_argument(
        "--field",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="extra body field to send (repeatable)",
    )


def parse_fields(items: Iterable[str]) -> dict[str, str]:
    """Turn ``KEY=VALUE`` strings into a mapping; the value may contain ``=``."""
    fields = {}
    for item in items:
        key, separator, value = item.partition("=")
        if not separator or not key:
            raise UCMagicError(f"invalid --field {item!r}, expected KEY=VALUE")
        fields[key] = value
    return fields
