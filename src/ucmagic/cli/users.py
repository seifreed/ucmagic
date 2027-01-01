"""``ucmagic users`` commands: your account, preferences, groups and usage."""

import argparse
from typing import Any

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
from ucmagic.errors import UCMagicError

_GET = (*READ, "dynamic_mask")
_PATCH = (*WRITE, "update_mask")


def _me(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.users.me(**query_options(args))


def _update_account(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.users.update_account(
        name=args.name, public=args.public, **query_options(args)
    )


def _update_preferences(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.users.update_preferences(
        theme=args.theme,
        twenty_four_hour_clock=args.twenty_four_hour_clock,
        fields=parse_fields(args.field),
        **query_options(args),
    )


def _update_notification_preferences(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.users.update_notification_preferences(
        args.notification_type, fields=parse_fields(args.field), **query_options(args)
    )


def _update_notifications(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.users.update_user_notifications(
        args.user_id, args.notification, **query_options(args)
    )


def _list_notifications(client: UCMagic, args: argparse.Namespace) -> Any:
    if args.all:
        return client.users.iter_notifications(**query_options(args))
    return client.users.list_notifications(**query_options(args))


def _update_notification(client: UCMagic, args: argparse.Namespace) -> Any:
    try:
        return client.users.update_notification(
            args.notification_id,
            is_read=args.read,
            toastify=args.toastify,
            **query_options(args),
        )
    except ValueError as exc:
        raise UCMagicError(str(exc)) from exc


def _get_user(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.users.get_user(args.user_id, **query_options(args))


def _get_user_usage(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.users.get_user_usage(args.user_id, **query_options(args))


def _deactivate_account(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.users.deactivate_account(**query_options(args))


def _list_my_groups(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.users.list_my_groups(**query_options(args))


def _get_my_group(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.users.get_my_group(args.group_id, **query_options(args))


def _leave_my_group(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.users.leave_my_group(args.group_id, **query_options(args))


def _add_bool_flag(parser: argparse.ArgumentParser, name: str, help_text: str) -> None:
    parser.add_argument(
        f"--{name}",
        dest=name.replace("-", "_"),
        action=argparse.BooleanOptionalAction,
        default=None,
        help=help_text,
    )


def register(subparsers: Subparsers) -> None:
    """Register the `users` command group."""
    group = add_group(subparsers, "users", "your account, groups and usage")

    parser = add_command(group, "me", _me, "show your account information")
    add_query_options(parser, *READ)

    parser = add_command(
        group, "update-account", _update_account, "update your account"
    )
    parser.add_argument("--name", help="display name")
    _add_bool_flag(parser, "public", "make your profile public (or --no-public)")
    add_query_options(parser, *_PATCH)

    parser = add_command(
        group, "update-preferences", _update_preferences, "update your preferences"
    )
    parser.add_argument("--theme", choices=["dark", "light", "system"], help="UI theme")
    _add_bool_flag(parser, "twenty-four-hour-clock", "use a 24-hour clock")
    add_field_option(parser)
    add_query_options(parser, *_PATCH)

    parser = add_command(
        group,
        "update-notification-preferences",
        _update_notification_preferences,
        "update your notification preferences",
    )
    parser.add_argument(
        "notification_type",
        choices=["app", "email", "sms"],
        help="notification channel whose flags change",
    )
    add_field_option(parser)
    add_query_options(parser, *_PATCH)

    parser = add_command(
        group, "list-notifications", _list_notifications, "list your notifications"
    )
    parser.add_argument("--all", action="store_true", help="follow every page")
    add_query_options(parser, *LIST)

    parser = add_command(
        group,
        "update-notification",
        _update_notification,
        "mark one of your notifications read/unread or toast/untoast it",
    )
    parser.add_argument("notification_id", help="notification id")
    parser.add_argument(
        "--read", action=argparse.BooleanOptionalAction, help="mark read or unread"
    )
    parser.add_argument(
        "--toastify", action=argparse.BooleanOptionalAction, help="show as a toast"
    )
    add_query_options(parser, *_PATCH)

    parser = add_command(
        group,
        "update-notifications",
        _update_notifications,
        "update (mark read/dismiss) a user's notifications",
    )
    parser.add_argument("user_id", help="user id")
    parser.add_argument(
        "--notification",
        action="append",
        required=True,
        help="notification to update (repeatable)",
    )
    add_query_options(parser, *_PATCH)

    parser = add_command(group, "get-user", _get_user, "show a user")
    parser.add_argument("user_id", help="user id")
    add_query_options(parser, *_GET)

    parser = add_command(group, "get-user-usage", _get_user_usage, "show usage")
    parser.add_argument("user_id", help="user id")
    add_query_options(parser, *_GET)

    parser = add_command(
        group, "deactivate-account", _deactivate_account, "deactivate your account"
    )
    add_query_options(parser, *DELETE)

    parser = add_command(
        group, "list-my-groups", _list_my_groups, "list the groups you belong to"
    )
    add_query_options(parser, *READ)

    parser = add_command(
        group, "get-my-group", _get_my_group, "show one of your groups"
    )
    parser.add_argument("group_id", help="group id")
    add_query_options(parser, *READ)

    parser = add_command(group, "leave-my-group", _leave_my_group, "leave a group")
    parser.add_argument("group_id", help="group id")
    add_query_options(parser, *DELETE)
