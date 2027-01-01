"""`ucmagic procedures` commands."""

import argparse
import json
from typing import TYPE_CHECKING, Any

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

if TYPE_CHECKING:
    from ucmagic.client import UCMagic

PAGED_READ = (*READ, "page_count", "page_size", "skip_count")
PAGED_LIST = (*LIST, "dynamic_mask")


def _json_object(text: str) -> dict[str, Any]:
    try:
        value = json.loads(text)
    except json.JSONDecodeError as exc:
        raise argparse.ArgumentTypeError(f"invalid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise argparse.ArgumentTypeError("expected a JSON object")
    return value


def _get(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.procedures.get(args.proc_hash, **query_options(args))


def _list_files(client: "UCMagic", args: argparse.Namespace) -> Any:
    options = query_options(args)
    if args.all:
        return client.procedures.iter_files(args.proc_hash, **options)
    return client.procedures.list_files(args.proc_hash, **options)


def _list_notes(client: "UCMagic", args: argparse.Namespace) -> Any:
    options = query_options(args)
    if args.all:
        return client.procedures.iter_notes(args.proc_hash, **options)
    return client.procedures.list_notes(args.proc_hash, **options)


def _create_note(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.procedures.create_note(
        args.proc_hash, args.note, **query_options(args)
    )


def _update_note(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.procedures.update_note(
        args.proc_hash, args.note_id, note=args.note, **query_options(args)
    )


def _delete_note(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.procedures.delete_note(
        args.proc_hash, args.note_id, **query_options(args)
    )


def _list_tags(client: "UCMagic", args: argparse.Namespace) -> Any:
    options = query_options(args)
    if args.all:
        return client.procedures.iter_tags(args.proc_hash, **options)
    return client.procedures.list_tags(args.proc_hash, **options)


def _create_tag(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.procedures.create_tag(
        args.proc_hash, args.name, **query_options(args)
    )


def _update_tag(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.procedures.update_tag(
        args.proc_hash, args.tag_id, public=args.public, **query_options(args)
    )


def _delete_tag(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.procedures.delete_tag(
        args.proc_hash, args.tag_id, **query_options(args)
    )


def _create_yara(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.procedures.create_yara(
        args.proc_hashes,
        name=args.name,
        condition=args.condition,
        include_all=args.include_all,
        max_signatures=args.max_signatures,
        **query_options(args),
    )


def _download_yara_executable(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.procedures.download_yara_executable(
        args.proc_hashes,
        name=args.name,
        config=args.yara_config,
        config_options=args.yara_options,
        strict=args.yara_strict,
        include_all=args.include_all,
        include_filesize=args.include_filesize,
        max_signatures=args.max_signatures,
    )


def _add_proc_hash(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("proc_hash", help="procedure hash")


def _add_yara_fields(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("proc_hashes", nargs="+", help="procedure hashes")
    parser.add_argument("--name", help="rule name")
    parser.add_argument(
        "--include-all",
        action=argparse.BooleanOptionalAction,
        help="include every procedure signature",
    )
    parser.add_argument(
        "--max-signatures", type=int, help="maximum signatures in the rule"
    )


def _register_notes(group: Subparsers) -> None:
    parser = add_command(group, "list-notes", _list_notes, "list procedure notes")
    _add_proc_hash(parser)
    parser.add_argument("--all", action="store_true", help="fetch every page")
    add_query_options(parser, *PAGED_LIST)

    parser = add_command(group, "create-note", _create_note, "add a procedure note")
    _add_proc_hash(parser)
    parser.add_argument("note", help="note text")
    add_query_options(parser, *WRITE)

    parser = add_command(group, "update-note", _update_note, "edit a procedure note")
    _add_proc_hash(parser)
    parser.add_argument("note_id", help="note id")
    parser.add_argument("note", help="new note text")
    add_query_options(parser, *WRITE, "update_mask")

    parser = add_command(group, "delete-note", _delete_note, "delete a procedure note")
    _add_proc_hash(parser)
    parser.add_argument("note_id", help="note id")
    add_query_options(parser, *DELETE)


def _register_tags(group: Subparsers) -> None:
    parser = add_command(group, "list-tags", _list_tags, "list procedure tags")
    _add_proc_hash(parser)
    parser.add_argument("--all", action="store_true", help="fetch every page")
    add_query_options(parser, *PAGED_LIST)

    parser = add_command(group, "create-tag", _create_tag, "tag a procedure")
    _add_proc_hash(parser)
    parser.add_argument("name", help="tag name")
    add_query_options(parser, *WRITE)

    parser = add_command(
        group, "update-tag", _update_tag, "make a procedure tag public or private"
    )
    _add_proc_hash(parser)
    parser.add_argument("tag_id", help="tag id")
    parser.add_argument(
        "--public",
        action=argparse.BooleanOptionalAction,
        required=True,
        help="make the tag public (--public) or private (--no-public)",
    )
    add_query_options(parser, *WRITE, "update_mask")

    parser = add_command(group, "delete-tag", _delete_tag, "untag a procedure")
    _add_proc_hash(parser)
    parser.add_argument("tag_id", help="tag id")
    add_query_options(parser, *DELETE)


def _register_yara(group: Subparsers) -> None:
    parser = add_command(
        group, "create-yara", _create_yara, "create a YARA rule from procedures"
    )
    _add_yara_fields(parser)
    parser.add_argument(
        "--condition", choices=["any", "all"], help="how the strings must match"
    )
    add_query_options(parser, *WRITE)

    parser = add_command(
        group,
        "download-yara-executable",
        _download_yara_executable,
        "download a YARA rule file built from procedures",
    )
    _add_yara_fields(parser)
    parser.add_argument(
        "--config", dest="yara_config", help="preset name (see info yara-configs)"
    )
    parser.add_argument(
        "--options",
        dest="yara_options",
        type=_json_object,
        help="JSON object of options, used with --config custom",
    )
    parser.add_argument(
        "--strict",
        dest="yara_strict",
        action=argparse.BooleanOptionalAction,
        help="strict rule generation",
    )
    parser.add_argument(
        "--include-filesize",
        action=argparse.BooleanOptionalAction,
        help="add a filesize condition",
    )


def register(subparsers: Subparsers) -> None:
    """Register the `procedures` command group."""
    group = add_group(subparsers, "procedures", "procedures endpoints")

    parser = add_command(group, "get", _get, "get a procedure")
    _add_proc_hash(parser)
    add_query_options(parser, *READ, "dynamic_mask")

    parser = add_command(
        group, "list-files", _list_files, "list the files containing a procedure"
    )
    _add_proc_hash(parser)
    parser.add_argument("--all", action="store_true", help="fetch every page")
    add_query_options(parser, *PAGED_READ)

    _register_notes(group)
    _register_tags(group)
    _register_yara(group)
