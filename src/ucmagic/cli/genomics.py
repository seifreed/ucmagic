"""`ucmagic genomics` commands."""

import argparse
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from ucmagic.cli.common import (
    COMMON,
    DELETE,
    LIST,
    READ,
    Handler,
    Subparsers,
    add_command,
    add_group,
    add_query_options,
    query_options,
)
from ucmagic.errors import UCMagicError

if TYPE_CHECKING:
    from ucmagic.client import UCMagic


def _list(client: "UCMagic", args: argparse.Namespace) -> Any:
    if args.all:
        return client.genomics.iter_genomics(args.binary_id, **query_options(args))
    return client.genomics.list(args.binary_id, **query_options(args))


def _get_procedure(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.genomics.get_procedure(
        args.binary_id, args.rva, **query_options(args)
    )


def _update_procedure(client: "UCMagic", args: argparse.Namespace) -> Any:
    try:
        return client.genomics.update_procedure(
            args.binary_id,
            args.rva,
            procedure_name=args.procedure_name,
            is_library=args.is_library,
            **query_options(args),
        )
    except ValueError as exc:
        raise UCMagicError(str(exc)) from exc


def _list_notes(client: "UCMagic", args: argparse.Namespace) -> Any:
    if args.all:
        return client.genomics.iter_notes(
            args.binary_id, args.rva, **query_options(args)
        )
    return client.genomics.list_notes(args.binary_id, args.rva, **query_options(args))


def _create_note(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.genomics.create_note(
        args.binary_id, args.rva, args.note, **query_options(args)
    )


def _update_note(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.genomics.update_note(
        args.binary_id, args.rva, args.note_id, args.note, **query_options(args)
    )


def _delete_note(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.genomics.delete_note(
        args.binary_id, args.rva, args.note_id, **query_options(args)
    )


def _list_tags(client: "UCMagic", args: argparse.Namespace) -> Any:
    if args.all:
        return client.genomics.iter_tags(
            args.binary_id, args.rva, **query_options(args)
        )
    return client.genomics.list_tags(args.binary_id, args.rva, **query_options(args))


def _create_tag(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.genomics.create_tag(
        args.binary_id, args.rva, args.name, **query_options(args)
    )


def _update_tag(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.genomics.update_tag(
        args.binary_id,
        args.rva,
        args.tag_id,
        public=args.public,
        **query_options(args),
    )


def _delete_tag(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.genomics.delete_tag(
        args.binary_id, args.rva, args.tag_id, **query_options(args)
    )


def _procedure(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
    parser.add_argument("binary_id", help="file hash (md5, sha1, sha256 or sha512)")
    parser.add_argument("rva", help="procedure start address, e.g. 0x401000")
    return parser


def _all_pages(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--all", action="store_true", help="fetch every page")


def _register_procedures(commands: Subparsers) -> None:
    parser = add_command(commands, "list", _list, "list a file's procedures")
    parser.add_argument("binary_id", help="file hash (md5, sha1, sha256 or sha512)")
    _all_pages(parser)
    add_query_options(parser, *LIST, "dynamic_mask")

    parser = _procedure(
        add_command(commands, "get-procedure", _get_procedure, "get a procedure")
    )
    add_query_options(parser, *READ, "dynamic_mask")

    parser = _procedure(
        add_command(
            commands, "update-procedure", _update_procedure, "update a procedure"
        )
    )
    parser.add_argument("--procedure-name", help="new procedure name")
    parser.add_argument(
        "--is-library",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="mark the procedure as library code",
    )
    add_query_options(parser, *COMMON, "update_mask")


def _note_update_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("note", help="new note text")


def _tag_update_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--public",
        action=argparse.BooleanOptionalAction,
        required=True,
        help="make the tag public (--public) or private (--no-public)",
    )


def _register_annotations(
    commands: Subparsers,
    kind: str,
    field: str,
    handlers: tuple[Handler, Handler, Handler, Handler],
    update_args: Callable[[argparse.ArgumentParser], None],
) -> None:
    list_handler, create_handler, update_handler, delete_handler = handlers
    item = kind.removesuffix("s")
    item_id = f"{item}_id"

    parser = _procedure(
        add_command(
            commands, f"list-{kind}", list_handler, f"list a procedure's {kind}"
        )
    )
    _all_pages(parser)
    add_query_options(parser, *LIST, "dynamic_mask")

    parser = _procedure(
        add_command(
            commands, f"create-{item}", create_handler, f"add a {item} to a procedure"
        )
    )
    parser.add_argument(field, help=f"{item} {field}")
    add_query_options(parser, *COMMON)

    parser = _procedure(
        add_command(
            commands, f"update-{item}", update_handler, f"update a procedure's {item}"
        )
    )
    parser.add_argument(item_id, help=f"{item} id")
    update_args(parser)
    add_query_options(parser, *COMMON, "update_mask")

    parser = _procedure(
        add_command(
            commands, f"delete-{item}", delete_handler, f"delete a procedure's {item}"
        )
    )
    parser.add_argument(item_id, help=f"{item} id")
    add_query_options(parser, *DELETE)


def register(subparsers: Subparsers) -> None:
    """Register the `genomics` command group."""
    commands = add_group(subparsers, "genomics", "file procedures (genomics)")
    _register_procedures(commands)
    _register_annotations(
        commands,
        "notes",
        "note",
        (_list_notes, _create_note, _update_note, _delete_note),
        _note_update_args,
    )
    _register_annotations(
        commands,
        "tags",
        "name",
        (_list_tags, _create_tag, _update_tag, _delete_tag),
        _tag_update_args,
    )
