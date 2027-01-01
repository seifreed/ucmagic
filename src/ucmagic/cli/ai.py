"""`ucmagic ai` commands."""

import argparse
from typing import TYPE_CHECKING, Any

from ucmagic.cli.common import (
    COMMON,
    WRITE,
    Subparsers,
    add_command,
    add_group,
    add_query_options,
    query_options,
)

if TYPE_CHECKING:
    from ucmagic.client import UCMagic


def _create(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.ai.create_analysis(
        args.binary_id,
        args.rva,
        code=args.code,
        report_type=args.report_type,
        **query_options(args),
    )


def _get(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.ai.get_analysis(
        args.binary_id,
        report_type=args.report_type,
        code=args.code,
        llm=args.llm,
        **query_options(args),
    )


def _software_update(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.ai.get_software_update_analysis(
        args.current, args.previous, **query_options(args)
    )


def _trojan(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.ai.get_trojan_analysis(
        args.current, args.previous, **query_options(args)
    )


def _add_versions(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("current", help="sha1 of the current version")
    parser.add_argument("previous", help="sha1 of the previous version")
    add_query_options(parser, *COMMON)


def register(subparsers: Subparsers) -> None:
    """Register the `ai` command group."""
    group = add_group(subparsers, "ai", "AI analysis endpoints")

    parser = add_command(group, "create", _create, "AI report on file procedures")
    parser.add_argument("binary_id", help="file sha1")
    parser.add_argument("rva", nargs="+", help="procedure start_ea values")
    parser.add_argument("--code", help="target language, e.g. python or C#")
    parser.add_argument(
        "--report-type", default="code", help="report type (default: code)"
    )
    add_query_options(parser, *WRITE)

    parser = add_command(group, "get", _get, "get a file's AI analysis")
    parser.add_argument("binary_id", help="file sha1")
    parser.add_argument("--report-type", help="report type, e.g. code")
    parser.add_argument("--code", help="target language, e.g. python")
    parser.add_argument("--llm", help="model family, e.g. claude")
    add_query_options(parser, *COMMON, "read_mask")

    parser = add_command(
        group, "software-update", _software_update, "compare two software versions"
    )
    _add_versions(parser)

    parser = add_command(
        group, "trojan", _trojan, "check a new version for trojanised changes"
    )
    _add_versions(parser)
