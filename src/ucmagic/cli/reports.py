"""``ucmagic reports`` commands: HTML reports and STIX bundles."""

import argparse
from typing import Any

from ucmagic.cli.common import (
    READ,
    Subparsers,
    add_command,
    add_group,
    add_query_options,
    query_options,
)
from ucmagic.client import UCMagic

_GET = (*READ, "dynamic_mask")


def _html(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.reports.get_report_html(args.binary_id, **query_options(args))


def _stix(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.reports.get_stix_bundle(args.binary_id, **query_options(args))


def register(subparsers: Subparsers) -> None:
    """Register the `reports` command group."""
    group = add_group(subparsers, "reports", "file reports")

    parser = add_command(group, "html", _html, "get a file's HTML report")
    parser.add_argument("binary_id", help="file hash")
    add_query_options(parser, *_GET)

    parser = add_command(group, "stix", _stix, "get a file's STIX 2.x bundle")
    parser.add_argument("binary_id", help="file hash")
    add_query_options(parser, *_GET)
