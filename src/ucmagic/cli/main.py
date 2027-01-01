"""``ucmagic`` command line entry point."""

import argparse
import os
import sys
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any, TextIO

import httpx

from ucmagic._version import __version__
from ucmagic.cli import (
    ai,
    auth,
    chat,
    files,
    genomics,
    groups,
    info,
    jobs,
    jucy,
    procedures,
    projects,
    reports,
    search,
    software,
    support,
    tags,
    users,
    v0,
)
from ucmagic.cli.common import add_global_options
from ucmagic.client import UCMagic
from ucmagic.config import load_settings
from ucmagic.errors import UCMagicError
from ucmagic.output import render, unwrap

COMMAND_GROUPS = (
    ai,
    auth,
    chat,
    files,
    genomics,
    groups,
    info,
    jobs,
    jucy,
    procedures,
    projects,
    reports,
    search,
    software,
    support,
    tags,
    users,
    v0,
)


def build_parser() -> argparse.ArgumentParser:
    """The full argument parser, with every command group registered."""
    parser = argparse.ArgumentParser(
        prog="ucmagic", description="Command line client for the Unknown Cyber API."
    )
    parser.add_argument("--version", action="version", version=__version__)
    add_global_options(parser)
    subparsers = parser.add_subparsers(dest="command", required=True)
    for group in COMMAND_GROUPS:
        group.register(subparsers)
    return parser


def run(
    argv: Sequence[str],
    *,
    env: Mapping[str, str],
    cwd: Path,
    home: Path,
    stdout: TextIO,
    stderr: TextIO,
    http_client: httpx.Client | None = None,
) -> int:
    """Execute one CLI invocation and return its exit status."""
    args = build_parser().parse_args(argv)
    try:
        settings = load_settings(
            env,
            cwd=cwd,
            home=home,
            config_path=args.config_file,
            overrides={
                "token": args.token,
                "base_url": args.base_url,
                "auth_scheme": args.auth_scheme,
                "timeout": args.timeout,
            },
        )
        with UCMagic(settings, http_client=http_client) as client:
            result = args.handler(client, args)
            if isinstance(result, Iterator):
                result = list(result)
    except UCMagicError as exc:
        print(f"error: {exc}", file=stderr)
        return 1
    _emit(result, args, stdout)
    return 0


def _emit(result: Any, args: argparse.Namespace, stdout: TextIO) -> None:
    if result is None:
        return
    if isinstance(result, bytes):
        if args.out:
            args.out.write_bytes(result)
        else:
            stdout.buffer.write(result)
        return
    text = render(result if args.full else unwrap(result), args.output)
    if args.out:
        args.out.write_text(text + "\n", encoding="utf-8")
    else:
        print(text, file=stdout)


def main() -> None:
    """Console-script entry point."""
    sys.exit(
        run(
            sys.argv[1:],
            env=os.environ,
            cwd=Path.cwd(),
            home=Path.home(),
            stdout=sys.stdout,
            stderr=sys.stderr,
        )
    )
