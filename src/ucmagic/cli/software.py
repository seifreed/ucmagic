"""``ucmagic software`` commands: the software catalog."""

import argparse
from typing import Any

from ucmagic.cli.common import (
    LIST,
    READ,
    Subparsers,
    add_command,
    add_group,
    add_query_options,
    query_options,
)
from ucmagic.client import UCMagic


def _list(client: UCMagic, args: argparse.Namespace) -> Any:
    options = query_options(args)
    if args.all:
        return client.software.iter_software(**options)
    return client.software.list_software(**options)


def _get(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.software.get_software(args.software_id, **query_options(args))


def _update(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.software.update_software(args.software_id)


def register(subparsers: Subparsers) -> None:
    """Register the `software` command group."""
    group = add_group(subparsers, "software", "software catalog")

    parser = add_command(group, "list", _list, "list software products")
    parser.add_argument("--all", action="store_true", help="fetch every page")
    add_query_options(parser, *LIST, "dynamic_mask")

    parser = add_command(group, "get", _get, "show a software product")
    parser.add_argument("software_id", help="software id")
    add_query_options(parser, *READ, "dynamic_mask")

    parser = add_command(
        group, "update", _update, "refresh/reprocess a software product"
    )
    parser.add_argument("software_id", help="software id")
