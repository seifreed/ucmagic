"""`ucmagic files` commands."""

import argparse
import json
from collections.abc import Callable
from pathlib import Path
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
from ucmagic.errors import UCMagicError

if TYPE_CHECKING:
    from ucmagic.client import UCMagic

JOBS = [
    "archive",
    "avscan",
    "document",
    "juice",
    "labels",
    "matches",
    "reprocess",
    "reputation",
    "signatures",
    "unpacker",
]
YARA_CONFIGS = ["dotnet", "example", "experiment", "relaxed", "test"]
UPLOAD_SWITCHES = (
    "skip_unpack",
    "extract",
    "recursive",
    "retain_wrapper",
    "b64",
    "use_32",
    "use_64",
)
THRESHOLDS = ("min_threshold", "max_threshold")
SIMILARITY_OPTIONS = ("method", *THRESHOLDS)
FAST_OPTIONS = (
    "start_time",
    "end_time",
    "filetype",
    "min_match_count",
    "max_match_count",
    "min_positives",
    "max_positives",
    "avscan_type",
    "label",
    "group_by_matches",
    "group_by_avscans",
    "group_by_labels",
)


def _given(args: argparse.Namespace, *names: str) -> dict[str, Any]:
    """The named arguments that were given on the command line."""
    return {
        name: getattr(args, name) for name in names if getattr(args, name) is not None
    }


def _switch(parser: argparse.ArgumentParser, flag: str, help_text: str) -> None:
    parser.add_argument(
        flag, action=argparse.BooleanOptionalAction, default=None, help=help_text
    )


def _json_object(text: str) -> dict[str, Any]:
    try:
        value = json.loads(text)
    except json.JSONDecodeError as exc:
        raise argparse.ArgumentTypeError(f"invalid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise argparse.ArgumentTypeError("expected a JSON object")
    return value


def _upload(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.upload(
        args.files,
        tags=args.tags,
        notes=args.notes,
        password=args.password,
        name=args.name,
        **_given(args, *UPLOAD_SWITCHES),
        **query_options(args),
    )


def _list(client: "UCMagic", args: argparse.Namespace) -> Any:
    if args.all:
        return client.files.iter_files(**query_options(args))
    return client.files.list(**query_options(args))


def _get(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.get(args.binary_id, **query_options(args))


def _add(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.add(args.binary_id, **query_options(args))


def _update(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.update(
        args.binary_id, public=args.public, **query_options(args)
    )


def _remove(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.remove(args.binary_id, **query_options(args))


def _list_children(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.list_children(args.binary_id, **query_options(args))


def _download(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.download(
        args.binary_id, zipped=args.zipped, **query_options(args)
    )


def _list_families(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.list_families(args.binary_id, **query_options(args))


def _list_categories(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.list_categories(args.binary_id, **query_options(args))


def _create_job(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.create_job(
        args.binary_id, args.job, reprocess=args.reprocess, **query_options(args)
    )


def _list_notes(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.list_notes(args.binary_id, **query_options(args))


def _create_note(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.create_note(
        args.binary_id, args.note, public=args.public, **query_options(args)
    )


def _list_procedures(client: "UCMagic", args: argparse.Namespace) -> Any:
    if args.all:
        return client.files.iter_procedures(args.binary_id, **query_options(args))
    return client.files.list_procedures(args.binary_id, **query_options(args))


def _list_similarities(client: "UCMagic", args: argparse.Namespace) -> Any:
    options = _given(args, *SIMILARITY_OPTIONS)
    if args.all:
        return client.files.iter_similarities(
            args.binary_id, **options, **query_options(args)
        )
    return client.files.list_similarities(
        args.binary_id, **options, **query_options(args)
    )


def _list_strings(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.list_strings(args.binary_id, **query_options(args))


def _create_tag(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.create_tag(
        args.binary_id, args.name, color=args.color, **query_options(args)
    )


def _add_tag(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.add_tag(args.binary_id, args.tag_id, **query_options(args))


def _remove_tag(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.remove_tag(args.binary_id, args.tag_id, **query_options(args))


def _get_yara(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.get_yara(
        args.binary_id,
        config=args.yara_config,
        include_all=args.include_all,
        name=args.name,
        **query_options(args),
    )


def _list_yara_matches(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.list_yara_matches(args.binary_id, **query_options(args))


def _bulk(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.bulk(args.action, args.ids, **query_options(args))


def _list_fast(client: "UCMagic", args: argparse.Namespace) -> Any:
    options = _given(args, *FAST_OPTIONS)
    if args.all:
        return client.files.iter_fast(**options, **query_options(args))
    return client.files.list_fast(**options, **query_options(args))


def _create_yara(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.create_yara(
        args.hashes,
        name=args.name,
        config=args.yara_config,
        options=args.options,
        include_all=args.include_all,
        max_signatures=args.max_signatures,
        **query_options(args),
    )


def _binary_id(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
    parser.add_argument("binary_id", help="file hash (md5, sha1, sha256 or sha512)")
    return parser


def _all_pages(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--all", action="store_true", help="fetch every page")


def _by_id(method: str) -> Callable[["UCMagic", argparse.Namespace], Any]:
    """Handler calling ``client.files.<method>(binary_id, **options)``."""

    def handler(client: "UCMagic", args: argparse.Namespace) -> Any:
        return getattr(client.files, method)(args.binary_id, **query_options(args))

    return handler


def _search(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.search(args.text, **_given(args, "type"), **query_options(args))


def _list_public(client: "UCMagic", args: argparse.Namespace) -> Any:
    if args.all:
        return client.files.iter_public(**query_options(args))
    return client.files.list_public(**query_options(args))


def _toggle_public(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.toggle_public(args.ids, **query_options(args))


def _add_to_groups(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.add_to_groups(
        args.file_ids, args.group_ids, **query_options(args)
    )


def _list_similarities_multi(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.list_similarities_multi(
        args.ids, **_given(args, *THRESHOLDS), **query_options(args)
    )


def _bulk_list_similarities(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.bulk_list_similarities(
        args.ids, **_given(args, *THRESHOLDS), **query_options(args)
    )


def _download_yara_executable(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.download_yara_executable(
        args.hashes,
        name=args.name,
        config=args.yara_config,
        options=args.options,
        include_all=args.include_all,
        include_filesize=args.include_filesize,
        max_signatures=args.max_signatures,
        **query_options(args),
    )


def _list_parents(client: "UCMagic", args: argparse.Namespace) -> Any:
    if args.all:
        return client.files.iter_parents(args.binary_id, **query_options(args))
    return client.files.list_parents(args.binary_id, **query_options(args))


def _list_matches(client: "UCMagic", args: argparse.Namespace) -> Any:
    options = _given(args, *THRESHOLDS)
    if args.all:
        return client.files.iter_matches(
            args.binary_id, **options, **query_options(args)
        )
    return client.files.list_matches(args.binary_id, **options, **query_options(args))


def _get_similarity(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.get_similarity(
        args.binary_id, args.other_id, **query_options(args)
    )


def _add_family(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.add_family(
        args.binary_id,
        args.label,
        source=args.source,
        score=args.score,
        **query_options(args),
    )


def _add_category(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.add_category(
        args.binary_id,
        args.label,
        source=args.source,
        score=args.score,
        **query_options(args),
    )


def _add_payload(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.add_payload(
        args.binary_id, args.payload_id, **query_options(args)
    )


def _update_note(client: "UCMagic", args: argparse.Namespace) -> Any:
    try:
        return client.files.update_note(
            args.binary_id,
            args.note_id,
            note=args.note,
            public=args.public,
            **query_options(args),
        )
    except ValueError as exc:
        raise UCMagicError(str(exc)) from exc


def _delete_note(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.delete_note(args.binary_id, args.note_id, **query_options(args))


def _update_tag(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.files.update_tag(
        args.binary_id, args.tag_id, public=args.public, **query_options(args)
    )


def _thresholds(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--min-threshold", type=float, help="0.7 to 1.0")
    parser.add_argument("--max-threshold", type=float, help="0.7 to 1.0")


def _yara_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("hashes", nargs="+", help="file hashes")
    parser.add_argument("--name", help="rule name")
    parser.add_argument(
        "--config",
        dest="yara_config",
        choices=[*YARA_CONFIGS, "custom"],
        help="rule configuration",
    )
    parser.add_argument(
        "--options", type=_json_object, help="custom config options as JSON object"
    )
    _switch(parser, "--include-all", "include every procedure")
    parser.add_argument("--max-signatures", type=int, help="signature limit")


def _register_upload(commands: Subparsers) -> None:
    parser = add_command(commands, "upload", _upload, "upload files for processing")
    parser.add_argument("files", nargs="+", type=Path, help="files to upload")
    parser.add_argument(
        "--tag", dest="tags", action="append", help="tag to apply (repeatable)"
    )
    parser.add_argument(
        "--note", dest="notes", action="append", help="note to apply (repeatable)"
    )
    parser.add_argument("--password", help="archive password for every file")
    parser.add_argument("--name", help="file name to record (single file only)")
    _switch(parser, "--skip-unpack", "skip unpacking the files")
    _switch(parser, "--extract", "extract archive contents")
    _switch(parser, "--recursive", "extract nested archives recursively")
    _switch(parser, "--retain-wrapper", "keep the archive itself as a file")
    _switch(parser, "--b64", "files are base64 encoded")
    _switch(parser, "--use-32", "unpack with the 32-bit unpacker")
    _switch(parser, "--use-64", "unpack with the 64-bit unpacker")
    add_query_options(parser, *WRITE)


def _register_file_commands(commands: Subparsers) -> None:
    parser = add_command(commands, "list", _list, "list the files in your account")
    _all_pages(parser)
    add_query_options(parser, *LIST, "dynamic_mask")

    parser = _binary_id(add_command(commands, "get", _get, "get a file's details"))
    add_query_options(parser, *READ, "dynamic_mask")

    parser = _binary_id(
        add_command(commands, "add", _add, "add a public file to your account")
    )
    add_query_options(parser, *WRITE)

    parser = _binary_id(
        add_command(commands, "update", _update, "change a file's visibility")
    )
    parser.add_argument(
        "--public",
        action=argparse.BooleanOptionalAction,
        required=True,
        help="make the file public or private",
    )
    add_query_options(parser, *COMMON, "update_mask")

    parser = _binary_id(
        add_command(commands, "remove", _remove, "remove a file from your account")
    )
    add_query_options(parser, *DELETE)

    parser = _binary_id(
        add_command(
            commands, "list-children", _list_children, "list extracted child files"
        )
    )
    add_query_options(parser, *COMMON)

    parser = _binary_id(
        add_command(commands, "download", _download, "download a file's contents")
    )
    _switch(parser, "--zipped", "get a password-protected ZIP instead")
    add_query_options(parser, "format", "download")

    parser = _binary_id(
        add_command(commands, "create-job", _create_job, "reprocess a file")
    )
    parser.add_argument("job", choices=JOBS, help="job to run")
    _switch(parser, "--reprocess", "force the job to run again")
    add_query_options(parser, *DELETE)


def _register_annotations(commands: Subparsers) -> None:
    parser = _binary_id(
        add_command(commands, "list-notes", _list_notes, "list a file's notes")
    )
    add_query_options(parser, *COMMON)

    parser = _binary_id(
        add_command(commands, "create-note", _create_note, "attach a note to a file")
    )
    parser.add_argument("note", help="note text")
    _switch(parser, "--public", "make the note public")
    add_query_options(parser, *WRITE)

    parser = _binary_id(
        add_command(commands, "create-tag", _create_tag, "create and bind a tag")
    )
    parser.add_argument("name", help="tag name")
    parser.add_argument("--color", help="tag color, e.g. #329db6")
    add_query_options(parser, *WRITE)

    for name, handler, help_text, preset in (
        ("add-tag", _add_tag, "bind an existing tag to a file", COMMON),
        ("remove-tag", _remove_tag, "remove a tag from a file", DELETE),
    ):
        parser = _binary_id(add_command(commands, name, handler, help_text))
        parser.add_argument("tag_id", help="tag id")
        add_query_options(parser, *preset)


def _register_analysis(commands: Subparsers) -> None:
    parser = _binary_id(
        add_command(
            commands, "list-procedures", _list_procedures, "list a file's procedures"
        )
    )
    _all_pages(parser)
    add_query_options(
        parser,
        *COMMON,
        "page_count",
        "page_size",
        "skip_count",
        "read_mask",
        "unpacked",
    )

    parser = _binary_id(
        add_command(
            commands, "list-similarities", _list_similarities, "list similar files"
        )
    )
    _all_pages(parser)
    parser.add_argument(
        "--method", choices=["semantic_hash", "semantic_similarity"], help="algorithm"
    )
    parser.add_argument("--min-threshold", type=float, help="0.7 to 1.0")
    parser.add_argument("--max-threshold", type=float, help="0.7 to 1.0")
    add_query_options(parser, *COMMON, "page_count", "page_size", "skip_count")

    parser = _binary_id(
        add_command(commands, "list-strings", _list_strings, "list a file's strings")
    )
    add_query_options(parser, *COMMON)

    parser = _binary_id(
        add_command(commands, "get-yara", _get_yara, "generate a YARA rule for a file")
    )
    parser.add_argument(
        "--config", dest="yara_config", choices=YARA_CONFIGS, help="rule configuration"
    )
    _switch(parser, "--include-all", "include every procedure")
    parser.add_argument("--name", help="rule name")
    add_query_options(parser, *COMMON, "unpacked")

    parser = _binary_id(
        add_command(
            commands,
            "list-yara-matches",
            _list_yara_matches,
            "list binaries matching a file's YARA procedures",
        )
    )
    add_query_options(parser, *READ)


def _register_collections(commands: Subparsers) -> None:
    parser = add_command(commands, "bulk", _bulk, "get, add or remove many files")
    parser.add_argument("action", choices=["get", "post", "delete"], help="action")
    parser.add_argument("ids", nargs="+", help="file hashes")
    add_query_options(parser, *LIST, *WRITE, "force", "dynamic_mask")

    parser = add_command(commands, "list-fast", _list_fast, "quickly list your files")
    _all_pages(parser)
    parser.add_argument("--start-time", help="earliest upload time")
    parser.add_argument("--end-time", help="latest upload time")
    parser.add_argument("--filetype", help="file type")
    parser.add_argument("--min-match-count", type=int, help="minimum matches")
    parser.add_argument("--max-match-count", type=int, help="maximum matches")
    parser.add_argument("--min-positives", type=int, help="minimum AV positives")
    parser.add_argument("--max-positives", type=int, help="maximum AV positives")
    parser.add_argument(
        "--avscan-type", choices=["unknown", "missing"], help="AV scan state"
    )
    parser.add_argument("--label", help="label")
    _switch(parser, "--group-by-matches", "group by match count")
    _switch(parser, "--group-by-avscans", "group by AV scan")
    _switch(parser, "--group-by-labels", "group by label")
    add_query_options(
        parser,
        *COMMON,
        "page_count",
        "page_size",
        "skip_count",
        "read_mask",
        "order_by",
    )

    parser = add_command(
        commands, "create-yara", _create_yara, "create a YARA rule from many files"
    )
    _yara_arguments(parser)
    add_query_options(parser, *WRITE, "strict", "unpacked")


def _register_discovery(commands: Subparsers) -> None:
    parser = add_command(commands, "search", _search, "search files by text")
    parser.add_argument("text", help="search text")
    parser.add_argument("--type", help="result type, e.g. file or hash")
    add_query_options(parser, *COMMON, "page_count", "page_size", "read_mask")

    parser = add_command(
        commands, "list-public", _list_public, "list community (public) files"
    )
    _all_pages(parser)
    add_query_options(parser, *LIST, "dynamic_mask")

    parser = add_command(
        commands, "toggle-public", _toggle_public, "toggle files' public flag"
    )
    parser.add_argument("ids", nargs="+", help="file hashes")
    add_query_options(parser, *COMMON)

    parser = add_command(
        commands, "add-to-groups", _add_to_groups, "share files with groups"
    )
    parser.add_argument(
        "--files", dest="file_ids", nargs="+", required=True, help="file hashes"
    )
    parser.add_argument(
        "--groups", dest="group_ids", nargs="+", required=True, help="group ids"
    )
    add_query_options(parser, *COMMON)

    for name, handler, help_text in (
        (
            "list-similarities-multi",
            _list_similarities_multi,
            "list files similar to any of several files",
        ),
        (
            "bulk-list-similarities",
            _bulk_list_similarities,
            "list similar files for each of several files",
        ),
    ):
        parser = add_command(commands, name, handler, help_text)
        parser.add_argument("ids", nargs="+", help="file hashes")
        _thresholds(parser)
        add_query_options(parser, *COMMON, "read_mask", "page_size")

    parser = add_command(
        commands,
        "download-yara-executable",
        _download_yara_executable,
        "download a YARA scanner built from many files",
    )
    _yara_arguments(parser)
    _switch(parser, "--include-filesize", "add a file size condition")
    add_query_options(parser, *COMMON, "strict")


def _register_file_details(commands: Subparsers) -> None:
    for name, method, help_text in (
        ("get-status", "get_status", "get a file's processing status"),
        ("get-details", "get_details", "get a file's detailed information"),
        ("get-avscan", "get_avscan", "get a file's antivirus scan results"),
    ):
        parser = _binary_id(add_command(commands, name, _by_id(method), help_text))
        add_query_options(parser, *READ, "dynamic_mask")

    parser = _binary_id(
        add_command(commands, "list-parents", _list_parents, "list parent files")
    )
    _all_pages(parser)
    add_query_options(parser, *LIST, "dynamic_mask")

    parser = _binary_id(
        add_command(commands, "list-matches", _list_matches, "list a file's matches")
    )
    _all_pages(parser)
    _thresholds(parser)
    add_query_options(parser, *LIST, "dynamic_mask")

    parser = _binary_id(
        add_command(
            commands,
            "get-similarity",
            _get_similarity,
            "get the similarity between two files",
        )
    )
    parser.add_argument("other_id", help="hash of the other file")
    add_query_options(parser, *READ, "dynamic_mask")


def _register_labels(commands: Subparsers) -> None:
    for name, handler, help_text in (
        ("list-families", _list_families, "list a file's family labels"),
        ("list-categories", _list_categories, "list a file's category labels"),
    ):
        parser = _binary_id(add_command(commands, name, handler, help_text))
        add_query_options(parser, *READ)

    for name, handler, help_text in (
        ("add-family", _add_family, "label a file with a malware family"),
        ("add-category", _add_category, "label a file with a category"),
    ):
        parser = _binary_id(add_command(commands, name, handler, help_text))
        parser.add_argument("label", help="label")
        parser.add_argument("--source", help="where the label comes from")
        parser.add_argument("--score", type=float, help="confidence score")
        add_query_options(parser, *COMMON)

    parser = _binary_id(
        add_command(commands, "add-payload", _add_payload, "link a payload file")
    )
    parser.add_argument("payload_id", help="payload (child) file hash")
    add_query_options(parser, *COMMON)

    parser = _binary_id(
        add_command(commands, "update-note", _update_note, "update a file's note")
    )
    parser.add_argument("note_id", help="note id")
    parser.add_argument("--note", help="new note text")
    _switch(parser, "--public", "make the note public")
    add_query_options(parser, *COMMON, "update_mask")

    parser = _binary_id(
        add_command(commands, "delete-note", _delete_note, "delete a file's note")
    )
    parser.add_argument("note_id", help="note id")
    add_query_options(parser, *DELETE)

    parser = _binary_id(
        add_command(
            commands, "update-tag", _update_tag, "make a file's tag public or private"
        )
    )
    parser.add_argument("tag_id", help="tag id")
    parser.add_argument(
        "--public",
        action=argparse.BooleanOptionalAction,
        required=True,
        help="make the tag public (--public) or private (--no-public)",
    )
    add_query_options(parser, *COMMON, "update_mask")


def register(subparsers: Subparsers) -> None:
    """Register the `files` command group."""
    commands = add_group(subparsers, "files", "files endpoints")
    _register_upload(commands)
    _register_file_commands(commands)
    _register_annotations(commands)
    _register_analysis(commands)
    _register_collections(commands)
    _register_discovery(commands)
    _register_file_details(commands)
    _register_labels(commands)
