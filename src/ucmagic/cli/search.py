"""`ucmagic search` commands."""

import argparse
from typing import TYPE_CHECKING, Any

from ucmagic.cli.common import (
    LIST,
    Subparsers,
    add_command,
    add_group,
    add_query_options,
    query_options,
)

if TYPE_CHECKING:
    from ucmagic.client import UCMagic

SEARCH_TYPES = [
    "family",
    "category",
    "hash",
    "api_call",
    "procedure",
    "string",
    "url",
    "ip",
]


def _query(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.search.query(
        args.text,
        exact=args.exact,
        search_type=args.search_type,
        **query_options(args),
    )


def _count(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.search.count(args.text, exact=args.exact)


def _add_search_text(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("text", help="text to search (at least 3 characters)")
    parser.add_argument(
        "--exact",
        action=argparse.BooleanOptionalAction,
        help="match the whole value exactly",
    )


def register(subparsers: Subparsers) -> None:
    """Register the `search` command group."""
    group = add_group(subparsers, "search", "search the platform")

    parser = add_command(group, "query", _query, "search values of one type")
    _add_search_text(parser)
    parser.add_argument(
        "--type", dest="search_type", choices=SEARCH_TYPES, help="value type"
    )
    add_query_options(parser, *LIST)

    parser = add_command(group, "count", _count, "count matches per value type")
    _add_search_text(parser)
