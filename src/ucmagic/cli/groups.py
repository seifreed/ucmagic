"""``ucmagic groups`` commands: groups, their members and group sessions."""

import argparse
from typing import Any

from ucmagic.cli.auth import add_save_option, maybe_save_token
from ucmagic.cli.common import (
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
from ucmagic.cli.fields import add_field_option, parse_fields
from ucmagic.client import UCMagic


def _list(client: UCMagic, args: argparse.Namespace) -> Any:
    options = query_options(args)
    if args.all:
        return client.groups.iter_groups(**options)
    return client.groups.list_groups(**options)


def _create(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.groups.create_group(args.name, **query_options(args))


def _get(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.groups.get_group(args.group_id, **query_options(args))


def _delete(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.groups.delete_group(args.group_id, **query_options(args))


def _add_member(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.groups.add_group_member(
        args.group_id, args.member_id, **query_options(args)
    )


def _update_member(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.groups.update_group_member(
        args.group_id,
        args.member_id,
        fields=parse_fields(args.field),
        **query_options(args),
    )


def _remove_member(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.groups.remove_group_member(
        args.group_id, args.member_id, **query_options(args)
    )


def _login(client: UCMagic, args: argparse.Namespace) -> Any:
    response = client.groups.group_login(args.group_id, **query_options(args))
    return maybe_save_token(args, response)


def _logout(client: UCMagic, args: argparse.Namespace) -> Any:
    return maybe_save_token(args, client.groups.group_logout(**query_options(args)))


def _add_member_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("group_id", help="group id")
    parser.add_argument("member_id", help="user id of the member")


def register(subparsers: Subparsers) -> None:
    """Register the `groups` command group."""
    group = add_group(subparsers, "groups", "groups, members and group sessions")

    parser = add_command(group, "list", _list, "list groups")
    parser.add_argument("--all", action="store_true", help="fetch every page")
    add_query_options(parser, *LIST, "dynamic_mask")

    parser = add_command(group, "create", _create, "create a group")
    parser.add_argument("name", help="group name")
    add_query_options(parser, *WRITE)

    parser = add_command(group, "get", _get, "show a group")
    parser.add_argument("group_id", help="group id")
    add_query_options(parser, *READ, "dynamic_mask")

    parser = add_command(group, "delete", _delete, "delete a group")
    parser.add_argument("group_id", help="group id")
    add_query_options(parser, *DELETE)

    parser = add_command(group, "add-member", _add_member, "add a user to a group")
    _add_member_arguments(parser)
    add_query_options(parser, *WRITE)

    parser = add_command(
        group, "update-member", _update_member, "update a member's role"
    )
    _add_member_arguments(parser)
    add_field_option(parser)
    add_query_options(parser, *WRITE, "update_mask")

    parser = add_command(
        group, "remove-member", _remove_member, "remove a user from a group"
    )
    _add_member_arguments(parser)
    add_query_options(parser, *DELETE)

    parser = add_command(group, "login", _login, "get tokens acting as a group")
    parser.add_argument("group_id", help="group id")
    add_save_option(parser)

    parser = add_command(
        group, "logout", _logout, "get your own tokens back from a group session"
    )
    add_save_option(parser)
