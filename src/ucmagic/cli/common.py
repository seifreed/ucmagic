"""Building blocks shared by every CLI command group."""

import argparse
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

from ucmagic.output import OUTPUT_FORMATS
from ucmagic.params import QueryOptions

if TYPE_CHECKING:
    from ucmagic.client import UCMagic

type Handler = Callable[["UCMagic", argparse.Namespace], Any]
type Subparsers = argparse._SubParsersAction[argparse.ArgumentParser]

# option name -> (flag, argparse kwargs)
_QUERY_FLAGS: dict[str, tuple[str, dict[str, Any]]] = {
    "format": (
        "--api-format",
        {"choices": ["json", "csv", "xml"], "help": "format the API responds in"},
    ),
    "explain": ("--explain", {"action": "store_true", "help": "show endpoint explain"}),
    "download": (
        "--download",
        {"action": "store_true", "help": "ask the API to send the response as a file"},
    ),
    "filename": ("--filename", {"help": "file name used with --download"}),
    "no_links": (
        "--no-links",
        {"action": "store_true", "help": "drop the 'links' key from responses"},
    ),
    "uri": ("--uri", {"action": "store_true", "help": "use resource URIs as ids"}),
    "dryrun": (
        "--dryrun",
        {"action": "store_true", "help": "validate without side effects"},
    ),
    "force": ("--force", {"action": "store_true", "help": "confirm destructive call"}),
    "strict": (
        "--strict",
        {"action": "store_true", "help": "every bulk item must validate"},
    ),
    "unpacked": (
        "--unpacked",
        {"action": "store_true", "help": "use unpacked instead of original binaries"},
    ),
    "read_mask": ("--read-mask", {"help": "comma separated keys to return"}),
    "expand_mask": ("--expand-mask", {"help": "comma separated relations to expand"}),
    "dynamic_mask": (
        "--dynamic-mask",
        {"help": "comma separated dynamic fields to compute"},
    ),
    "update_mask": ("--update-mask", {"help": "comma separated keys to update"}),
    "order_by": ("--order-by", {"help": "comma separated sort keys, '-' descending"}),
    "filters": ("--filters", {"help": "semicolon separated filters"}),
    "page_count": ("--page", {"type": int, "help": "page number"}),
    "page_size": ("--page-size", {"type": int, "help": "items per page (max 1000)"}),
    "skip_count": ("--skip", {"type": int, "help": "items to skip"}),
}

COMMON = ("format", "explain", "download", "filename", "no_links", "uri")
READ = (*COMMON, "read_mask", "expand_mask")
LIST = (*READ, "filters", "order_by", "page_count", "page_size", "skip_count")
WRITE = (*COMMON, "dryrun")
DELETE = (*COMMON, "force")


def add_global_options(parser: argparse.ArgumentParser) -> None:
    """Connection options, accepted before the command group."""
    parser.add_argument(
        "--config", dest="config_file", type=Path, help="path to a TOML config file"
    )
    parser.add_argument("--token", help="JWT or API key (overrides UCMAGIC)")
    parser.add_argument(
        "--base-url", help="API root (default: https://api.unknowncyber.com)"
    )
    parser.add_argument(
        "--auth-scheme",
        choices=["auto", "bearer", "api_key"],
        help="how the token is sent (default: auto)",
    )
    parser.add_argument(
        "--timeout", type=float, help="request timeout in seconds (default: 60)"
    )
    add_output_options(parser)


def add_output_options(
    parser: argparse.ArgumentParser, *, inherited: bool = False
) -> None:
    """Output options, valid both before the group and after the command.

    Leaf commands repeat them with suppressed defaults so that
    ``ucmagic files get X -o toon`` works like ``ucmagic -o toon files get X``.
    """

    def default(value: object) -> object:
        return argparse.SUPPRESS if inherited else value

    parser.add_argument(
        "-o",
        "--output",
        choices=OUTPUT_FORMATS,
        default=default("json"),
        help="output format (default: json)",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        default=default(False),
        help="print the whole API envelope",
    )
    parser.add_argument(
        "--out", type=Path, default=default(None), help="write the result to a file"
    )


_INHERITED = argparse.ArgumentParser(add_help=False)
add_output_options(_INHERITED, inherited=True)


def add_command(
    subparsers: Subparsers, name: str, handler: Handler, help_text: str
) -> argparse.ArgumentParser:
    """Register a sub-command whose ``handler`` receives the client and args."""
    parser = subparsers.add_parser(
        name, help=help_text, description=help_text, parents=[_INHERITED]
    )
    parser.set_defaults(handler=handler)
    return parser


def add_group(subparsers: Subparsers, name: str, help_text: str) -> Subparsers:
    """Register a command group and return its own sub-parsers."""
    parser = subparsers.add_parser(name, help=help_text, description=help_text)
    return parser.add_subparsers(dest=f"{name}_command", required=True)


def add_query_options(parser: argparse.ArgumentParser, *names: str) -> None:
    """Expose common query parameters as CLI flags."""
    for name in dict.fromkeys(names):
        flag, kwargs = _QUERY_FLAGS[name]
        default = None if kwargs.get("action") != "store_true" else False
        parser.add_argument(flag, dest=f"q_{name}", default=default, **kwargs)


def query_options(args: argparse.Namespace) -> QueryOptions:
    """Collect the query flags that were given on the command line."""
    options = {
        key.removeprefix("q_"): value
        for key, value in vars(args).items()
        if key.startswith("q_") and value is not None and value is not False
    }
    return cast(QueryOptions, options)
