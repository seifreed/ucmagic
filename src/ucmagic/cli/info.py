"""`ucmagic info` commands."""

import argparse
from typing import TYPE_CHECKING, Any

from ucmagic.cli.common import (
    COMMON,
    LIST,
    READ,
    Subparsers,
    add_command,
    add_group,
    add_query_options,
    query_options,
)

if TYPE_CHECKING:
    from ucmagic.client import UCMagic


def _account(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.info.account(**query_options(args))


def _counts(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.info.counts(user_id=args.user_id)


def _labels(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.info.labels(**query_options(args))


def _yara_configs(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.info.yara_configs(**query_options(args))


def _subscriptions(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.info.public_subscriptions()


def register(subparsers: Subparsers) -> None:
    """Register the `info` command group."""
    group = add_group(subparsers, "info", "account info and reference data")

    parser = add_command(group, "account", _account, "show the current account")
    add_query_options(parser, *READ, "dynamic_mask")

    parser = add_command(group, "counts", _counts, "show resource counts")
    parser.add_argument("--id", dest="user_id", help="user id or group alt_id")

    parser = add_command(group, "labels", _labels, "list labels")
    add_query_options(parser, *LIST)

    parser = add_command(
        group, "yara-configs", _yara_configs, "list YARA generation presets"
    )
    add_query_options(parser, *COMMON, "read_mask", "filters")

    add_command(
        group, "subscriptions", _subscriptions, "list public subscription products"
    )
