"""`ucmagic tags` commands (the API deprecates tags in favour of projects)."""

import argparse
from typing import TYPE_CHECKING, Any

from ucmagic.cli.common import (
    COMMON,
    DELETE,
    READ,
    WRITE,
    Subparsers,
    add_command,
    add_group,
    add_query_options,
    query_options,
)

if TYPE_CHECKING:
    from ucmagic.client import UCMagic

LIST_TAGS = (
    *COMMON,
    "read_mask",
    "filters",
    "order_by",
    "page_count",
    "page_size",
    "skip_count",
)


def _list(client: "UCMagic", args: argparse.Namespace) -> Any:
    options = query_options(args)
    if args.all:
        return client.tags.iter_all(**options)
    return client.tags.list(**options)


def _create(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.tags.create(name=args.name, color=args.color, **query_options(args))


def _get(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.tags.get(args.tag_id, **query_options(args))


def _update(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.tags.update(
        args.tag_id, name=args.name, color=args.color, **query_options(args)
    )


def _delete(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.tags.delete(args.tag_id, **query_options(args))


def _list_files(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.tags.list_files(args.tag_id, **query_options(args))


def _remove_from_files(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.tags.remove_from_files(args.tag_id, **query_options(args))


def _bulk(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.tags.bulk(
        args.ids, action=args.action, color=args.color, **query_options(args)
    )


def _add_tag_fields(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--name", help="tag name")
    parser.add_argument("--color", help="hex color, e.g. #329db6")


def register(subparsers: Subparsers) -> None:
    """Register the `tags` command group."""
    group = add_group(subparsers, "tags", "tags endpoints (deprecated: use projects)")

    parser = add_command(group, "list", _list, "list tags")
    parser.add_argument("--all", action="store_true", help="fetch every page")
    add_query_options(parser, *LIST_TAGS)

    parser = add_command(group, "create", _create, "create a tag")
    _add_tag_fields(parser)
    add_query_options(parser, *WRITE)

    parser = add_command(
        group, "get", _get, "get a tag (route removed by the server; use projects get)"
    )
    parser.add_argument("tag_id", help="tag id")
    add_query_options(parser, *COMMON, "read_mask")

    parser = add_command(
        group,
        "update",
        _update,
        "update a tag (route removed by the server; use projects update / tags bulk)",
    )
    parser.add_argument("tag_id", help="tag id")
    _add_tag_fields(parser)
    add_query_options(parser, *COMMON, "update_mask")

    parser = add_command(
        group,
        "delete",
        _delete,
        "delete a tag (route removed by the server; use projects delete / tags bulk)",
    )
    parser.add_argument("tag_id", help="tag id")
    add_query_options(parser, *DELETE)

    parser = add_command(
        group,
        "list-files",
        _list_files,
        "list files with a tag"
        " (route removed by the server; use projects list-members)",
    )
    parser.add_argument("tag_id", help="tag id")
    add_query_options(parser, *READ)

    parser = add_command(
        group,
        "remove-from-files",
        _remove_from_files,
        "remove a tag from every file"
        " (route removed by the server; use files remove-tag)",
    )
    parser.add_argument("tag_id", help="tag id")
    add_query_options(parser, *DELETE)

    parser = add_command(group, "bulk", _bulk, "get, patch or delete several tags")
    parser.add_argument("ids", nargs="+", help="tag ids")
    parser.add_argument(
        "--action", choices=["delete", "get", "patch"], help="bulk action"
    )
    parser.add_argument("--color", help="hex color applied by --action patch")
    add_query_options(parser, *DELETE, "read_mask", "update_mask", "strict")
