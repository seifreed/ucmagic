"""``ucmagic auth`` commands: tokens, group sessions, account and password.

Secrets are never taken from command-line flags (they would leak into shell
history and process lists): they are prompted for with :func:`getpass.getpass`,
or read one per line from standard input when ``--*-stdin`` is given.
"""

import argparse
import getpass
import json
import os
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from ucmagic.cli.common import (
    Subparsers,
    add_command,
    add_group,
    add_query_options,
    query_options,
)
from ucmagic.client import UCMagic
from ucmagic.config import default_config_paths, read_config_file
from ucmagic.errors import UCMagicError

_CONFIG_DIR_MODE = 0o700
_CONFIG_FILE_MODE = 0o600


def _read_secrets(args: argparse.Namespace, *prompts: str) -> list[str]:
    """Read one secret per prompt, from stdin or an interactive prompt."""
    secrets = []
    for prompt in prompts:
        if args.secrets_stdin:
            secret = sys.stdin.readline().rstrip("\r\n")
        else:
            secret = getpass.getpass(prompt)
        if not secret:
            raise UCMagicError(f"empty value for {prompt.rstrip(': ').lower()}")
        secrets.append(secret)
    return secrets


def _toml_value(key: str, value: object) -> str:
    if isinstance(value, str):
        escaped = "".join(
            f"\\u{ord(char):04x}" if char in '"\\' or not char.isprintable() else char
            for char in value
        )
        return f'"{escaped}"'
    if isinstance(value, int | float) and not isinstance(value, bool):
        return json.dumps(value)
    raise UCMagicError(f"cannot save config key {key!r}: unsupported value type")


def _config_path(args: argparse.Namespace) -> Path:
    if args.config_file is not None:
        return Path(args.config_file)
    return default_config_paths(os.environ, Path.cwd(), Path.home())[-1]


def _read_config(path: Path) -> dict[str, object]:
    return read_config_file(path) if path.is_file() else {}


def save_token(path: Path, token: str, refresh_token: str | None = None) -> None:
    """Store ``token`` (and ``refresh_token`` when given) in the TOML config file.

    Other keys of the file are kept, including a stored refresh token when no
    new one is given.
    """
    values = _read_config(path)
    values["token"] = token
    if refresh_token is not None:
        values["refresh_token"] = refresh_token
    text = "".join(f"{key} = {_toml_value(key, val)}\n" for key, val in values.items())
    try:
        path.parent.mkdir(mode=_CONFIG_DIR_MODE, parents=True, exist_ok=True)
        descriptor = os.open(
            path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, _CONFIG_FILE_MODE
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            os.fchmod(handle.fileno(), _CONFIG_FILE_MODE)
            handle.write(text)
    except OSError as exc:
        raise UCMagicError(f"cannot write config file {path}: {exc}") from exc


def _token_field(resource: Mapping[str, Any], key: str) -> str | None:
    value = resource.get(key)
    return value if isinstance(value, str) and value else None


def _tokens(response: Any) -> tuple[str, str | None]:
    """Return the access token and, when present, the refresh token."""
    resource = response.get("resource") if isinstance(response, Mapping) else None
    fields = resource if isinstance(resource, Mapping) else {}
    access = _token_field(fields, "access")
    if access is None:
        raise UCMagicError("the response carries no access token to save")
    return access, _token_field(fields, "refresh")


_TOKEN_KEYS = frozenset({"access", "refresh"})


def maybe_save_token(args: argparse.Namespace, response: Any) -> Any:
    """Store the access token, and the refresh token if any, when ``--save``.

    Without ``--save`` the response is returned unchanged. With it, the tokens
    are kept out of the output (terminal scrollback, logs): only where the token
    was saved and the remaining non-secret fields are returned.
    """
    if not args.save:
        return response
    path = _config_path(args)
    save_token(path, *_tokens(response))
    details = response.get("resource") if isinstance(response, dict) else None
    public = {
        key: value
        for key, value in (details if isinstance(details, dict) else {}).items()
        if key not in _TOKEN_KEYS
    }
    return {"saved_to": str(path), **public}


def _login(client: UCMagic, args: argparse.Namespace) -> Any:
    (password,) = _read_secrets(args, "Password: ")
    response = client.auth.issue_jwt(args.username, password, **query_options(args))
    return maybe_save_token(args, response)


def _stored_refresh_token(args: argparse.Namespace) -> str:
    path = _config_path(args)
    token = _read_config(path).get("refresh_token")
    if not isinstance(token, str) or not token:
        raise UCMagicError(f"no refresh_token stored in {path}")
    return token


def _refresh(client: UCMagic, args: argparse.Namespace) -> Any:
    if args.from_config:
        refresh = _stored_refresh_token(args)
    else:
        (refresh,) = _read_secrets(args, "Refresh token: ")
    return maybe_save_token(
        args, client.auth.refresh_jwt(refresh, **query_options(args))
    )


def _group_login(client: UCMagic, args: argparse.Namespace) -> Any:
    response = client.auth.group_login(args.group_id, **query_options(args))
    return maybe_save_token(args, response)


def _group_logout(client: UCMagic, args: argparse.Namespace) -> Any:
    return maybe_save_token(args, client.auth.group_logout(**query_options(args)))


def _register(client: UCMagic, args: argparse.Namespace) -> Any:
    password, password2 = _read_secrets(args, "Password: ", "Confirm password: ")
    return client.auth.register_account(
        args.email,
        password,
        password2,
        first_name=args.first_name,
        last_name=args.last_name,
        name=args.name,
        is_public=args.is_public,
        **query_options(args),
    )


def _resend_activation(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.auth.resend_activation_email(args.email, **query_options(args))


def _reset_password(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.auth.reset_password(args.email, **query_options(args))


def _change_password(client: UCMagic, args: argparse.Namespace) -> Any:
    current, new, retyped = _read_secrets(
        args, "Current password: ", "New password: ", "Confirm new password: "
    )
    return client.auth.change_password(current, new, retyped, **query_options(args))


def _deactivate_account(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.auth.deactivate_account(**query_options(args))


def _add_secret_stdin(parser: argparse.ArgumentParser, flag: str, what: str) -> None:
    parser.add_argument(
        flag,
        dest="secrets_stdin",
        action="store_true",
        help=f"read {what} from stdin, one per line, instead of prompting",
    )


def add_save_option(parser: argparse.ArgumentParser) -> None:
    """Add ``--save`` to a command whose response carries an access token."""
    parser.add_argument(
        "--save",
        action="store_true",
        help=(
            "store the access token (and the refresh token, if returned) in the"
            " config file (--config or the user one)"
        ),
    )


def register(subparsers: Subparsers) -> None:
    """Register the `auth` command group."""
    group = add_group(subparsers, "auth", "tokens, group sessions and account")

    parser = add_command(group, "login", _login, "issue a JWT token pair")
    parser.add_argument("username", help="account user name or email")
    _add_secret_stdin(parser, "--password-stdin", "the password")
    add_save_option(parser)
    add_query_options(parser, "format")

    parser = add_command(group, "refresh", _refresh, "get a new access token")
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--refresh-stdin",
        dest="secrets_stdin",
        action="store_true",
        help="read the refresh token from stdin instead of prompting",
    )
    source.add_argument(
        "--from-config",
        action="store_true",
        help="use the refresh_token stored in the config file",
    )
    add_save_option(parser)
    add_query_options(parser, "format")

    parser = add_command(
        group, "group-login", _group_login, "get a token acting as a group"
    )
    parser.add_argument("group_id", help="group id")
    add_save_option(parser)
    add_query_options(parser, "format")

    parser = add_command(
        group, "group-logout", _group_logout, "turn a group token into a user token"
    )
    add_save_option(parser)
    add_query_options(parser, "format")

    parser = add_command(group, "register", _register, "create a new user account")
    parser.add_argument("email", help="account email")
    parser.add_argument("--first-name", help="first name")
    parser.add_argument("--last-name", help="last name")
    parser.add_argument("--name", help="display name")
    parser.add_argument(
        "--public",
        dest="is_public",
        action="store_const",
        const=True,
        help="make the profile public",
    )
    _add_secret_stdin(parser, "--password-stdin", "password and confirmation")
    add_query_options(parser, "format")

    parser = add_command(
        group, "resend-activation", _resend_activation, "resend the activation email"
    )
    parser.add_argument("email", help="account email")
    add_query_options(parser, "format")

    parser = add_command(
        group, "reset-password", _reset_password, "email a password reset link"
    )
    parser.add_argument("email", help="account email")
    add_query_options(parser, "format")

    parser = add_command(
        group, "change-password", _change_password, "change your password"
    )
    _add_secret_stdin(
        parser, "--password-stdin", "current, new and confirmed new password"
    )
    add_query_options(parser, "format")

    parser = add_command(
        group, "deactivate-account", _deactivate_account, "deactivate your account"
    )
    add_query_options(parser, "format", "force")
