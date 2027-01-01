"""`ucmagic projects` commands."""

import argparse
from typing import TYPE_CHECKING, Any

from ucmagic.cli.common import (
    COMMON,
    DELETE,
    LIST,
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

MEMBER_TYPES = ["file", "function", "gene", "genome", "rule"]


def _list(client: "UCMagic", args: argparse.Namespace) -> Any:
    options = query_options(args)
    if args.all:
        return client.projects.iter_all(**options)
    return client.projects.list(**options)


def _create(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.projects.create(args.name, color=args.color, **query_options(args))


def _get(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.projects.get(args.project_id, **query_options(args))


def _update(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.projects.update(
        args.project_id, name=args.name, color=args.color, **query_options(args)
    )


def _delete(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.projects.delete(args.project_id, **query_options(args))


def _list_members(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.projects.list_members(
        args.project_id, member_type=args.member_type, **query_options(args)
    )


def _add_member(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.projects.add_member(
        args.project_id,
        args.member_id,
        member_type=args.member_type,
        **query_options(args),
    )


def _remove_member(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.projects.remove_member(
        args.project_id,
        args.member_id,
        member_type=args.member_type,
        **query_options(args),
    )


def _bulk(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.projects.bulk(args.ids, action=args.action, **query_options(args))


def _add_member_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("project_id", help="project id")
    parser.add_argument(
        "member_id",
        help="file hash (file), hard_hash (function) or object id (other types)",
    )
    parser.add_argument(
        "--member-type", required=True, choices=MEMBER_TYPES, help="kind of member"
    )


def register(subparsers: Subparsers) -> None:
    """Register the `projects` command group."""
    group = add_group(subparsers, "projects", "projects endpoints")

    parser = add_command(group, "list", _list, "list projects")
    parser.add_argument("--all", action="store_true", help="fetch every page")
    add_query_options(parser, *LIST)

    parser = add_command(group, "create", _create, "create a project")
    parser.add_argument("name", help="project name")
    parser.add_argument("--color", help="hex color, e.g. #329db6")
    add_query_options(parser, *WRITE)

    parser = add_command(group, "get", _get, "get a project")
    parser.add_argument("project_id", help="project id")
    add_query_options(parser, *READ)

    parser = add_command(group, "update", _update, "update a project")
    parser.add_argument("project_id", help="project id")
    parser.add_argument("--name", help="new project name")
    parser.add_argument("--color", help="new hex color, e.g. #329db6")
    add_query_options(parser, *WRITE, "update_mask")

    parser = add_command(group, "delete", _delete, "delete a project")
    parser.add_argument("project_id", help="project id")
    add_query_options(parser, *DELETE, "dryrun")

    parser = add_command(group, "list-members", _list_members, "list project members")
    parser.add_argument("project_id", help="project id")
    parser.add_argument(
        "--member-type",
        choices=["members", *MEMBER_TYPES],
        help="only members of this kind (default: all)",
    )
    add_query_options(parser, *COMMON, "expand_mask")

    parser = add_command(group, "add-member", _add_member, "add a project member")
    _add_member_arguments(parser)
    add_query_options(parser, *WRITE)

    parser = add_command(
        group, "remove-member", _remove_member, "remove a project member"
    )
    _add_member_arguments(parser)
    add_query_options(parser, *DELETE)

    parser = add_command(group, "bulk", _bulk, "get several projects at once")
    parser.add_argument("ids", nargs="+", help="project ids")
    parser.add_argument("--action", choices=["get"], help="bulk action (get)")
    add_query_options(parser, *READ, "strict")
