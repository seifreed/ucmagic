"""``ucmagic support`` commands."""

import argparse
from typing import Any

from ucmagic.cli.common import (
    COMMON,
    Subparsers,
    add_command,
    add_group,
    add_query_options,
    query_options,
)
from ucmagic.cli.fields import add_field_option, parse_fields
from ucmagic.client import UCMagic


def _report_bug(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.support.report_bug(
        description=args.description,
        fields=parse_fields(args.field),
        **query_options(args),
    )


def register(subparsers: Subparsers) -> None:
    """Register the `support` command group."""
    group = add_group(subparsers, "support", "support requests")

    parser = add_command(group, "report-bug", _report_bug, "report a bug")
    parser.add_argument("--description", help="what went wrong")
    add_field_option(parser)
    add_query_options(parser, *COMMON)
