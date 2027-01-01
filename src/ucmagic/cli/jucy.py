"""`ucmagic jucy` commands (JUCY sandbox)."""

import argparse
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ucmagic.cli.common import Subparsers, add_command, add_group
from ucmagic.cli.fields import add_field_option, parse_fields
from ucmagic.errors import UCMagicError
from ucmagic.resources.jucy import FileTaskSettings, TaggedTaskSettings, TaskSettings

if TYPE_CHECKING:
    from ucmagic.client import UCMagic


def _settings(args: argparse.Namespace) -> TaskSettings:
    return {
        "priority": args.priority,
        "package": args.package,
        "route": args.route,
        "tlp": args.tlp,
        "timeout": args.task_timeout,
        "enforce_timeout": args.enforce_timeout,
        "static": args.static,
        "options": args.task_options,
        "machine": args.machine,
    }


def _tagged_settings(args: argparse.Namespace) -> TaggedTaskSettings:
    return {**_settings(args), "tags_tasks": args.tags_tasks, "tags": args.machine_tag}


def _file_settings(args: argparse.Namespace) -> FileTaskSettings:
    return {**_tagged_settings(args), "password": args.password}


def _require_force(args: argparse.Namespace) -> None:
    if not args.force:
        raise UCMagicError("this deletion is irreversible: pass --force to confirm")


def _submit_file(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.jucy.create_file_task(args.files, **_file_settings(args))


def _submit_url(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.jucy.create_url_task(args.url, **_tagged_settings(args))


def _submit_dlnexec(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.jucy.create_dlnexec_task(args.url, **_settings(args))


def _list_tasks(client: "UCMagic", args: argparse.Namespace) -> Any:
    try:
        if args.all:
            return client.jucy.iter_tasks(args.page_size, public=args.public)
        return client.jucy.list_tasks(args.limit, args.offset, public=args.public)
    except ValueError as exc:
        raise UCMagicError(str(exc)) from exc


def _search_tasks(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.jucy.search_tasks(args.search_type, args.value, public=args.public)


def _status(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.jucy.get_task_status(args.task_id)


def _report(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.jucy.get_task_report(args.task_id, args.report_format)


def _screenshots(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.jucy.get_task_screenshots(args.task_id)


def _reprocess(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.jucy.reprocess_task(args.task_id)


def _delete(client: "UCMagic", args: argparse.Namespace) -> Any:
    _require_force(args)
    return client.jucy.delete_task(args.task_id, confirm=True)


def _list_yara(client: "UCMagic", args: argparse.Namespace) -> Any:
    return client.jucy.list_yara_rules()


def _create_yara(client: "UCMagic", args: argparse.Namespace) -> Any:
    rule = {"name": args.name, "rule": args.rule_file.read_text(encoding="utf-8")}
    return client.jucy.create_yara_rule(rule | parse_fields(args.field))


def _delete_yara(client: "UCMagic", args: argparse.Namespace) -> Any:
    _require_force(args)
    return client.jucy.delete_yara_rule(args.rule_id, confirm=True)


def _add_settings(parser: argparse.ArgumentParser, *, tagged: bool) -> None:
    parser.add_argument("--priority", type=int, help="task priority")
    parser.add_argument("--package", help="analysis package")
    parser.add_argument("--route", help="network route, e.g. internet")
    parser.add_argument("--tlp", help="TLP level")
    parser.add_argument(
        "--timeout",
        dest="task_timeout",
        type=int,
        help="analysis timeout in seconds (the HTTP timeout is the global --timeout)",
    )
    parser.add_argument(
        "--enforce-timeout", action="store_true", help="run for the whole timeout"
    )
    parser.add_argument("--static", action="store_true", help="static analysis only")
    parser.add_argument(
        "--option",
        dest="task_options",
        action="append",
        metavar="KEY=VALUE",
        help="analysis option, e.g. procmemdump=1 (repeatable)",
    )
    parser.add_argument("--machine", help="guest machine name, e.g. win10")
    if tagged:
        parser.add_argument(
            "--task-tag",
            dest="tags_tasks",
            action="append",
            help="task tag name (repeatable)",
        )
        parser.add_argument(
            "--machine-tag",
            default="w10",
            help="machine tag; without one the sandbox fails the task "
            "(default: w10, as the web app)",
        )


def _add_task_id(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("task_id", type=int, help="task id")


def _add_public(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--public",
        action=argparse.BooleanOptionalAction,
        help="use the public (or, with --no-public, the private) workspace",
    )


def _register_tasks(group: Subparsers) -> None:
    parser = add_command(group, "submit-file", _submit_file, "submit files")
    parser.add_argument("files", nargs="+", type=Path, help="files to analyse")
    _add_settings(parser, tagged=True)
    parser.add_argument("--password", help="password of a ZIP sample")

    parser = add_command(group, "submit-url", _submit_url, "submit a URL")
    parser.add_argument("url", help="URL to analyse")
    _add_settings(parser, tagged=True)

    parser = add_command(
        group, "submit-dlnexec", _submit_dlnexec, "download a URL and execute it"
    )
    parser.add_argument("url", help="URL to download and execute")
    _add_settings(parser, tagged=False)

    parser = add_command(group, "list-tasks", _list_tasks, "list tasks")
    parser.add_argument("--limit", type=int, help="tasks to return")
    parser.add_argument("--offset", type=int, help="tasks to skip (needs --limit)")
    parser.add_argument("--all", action="store_true", help="fetch every task")
    parser.add_argument(
        "--page-size", type=int, default=100, help="tasks per request with --all"
    )
    _add_public(parser)

    parser = add_command(group, "search-tasks", _search_tasks, "search tasks")
    parser.add_argument("search_type", help="what to search by, e.g. sha1 or md5")
    parser.add_argument("value", help="value to search for")
    _add_public(parser)

    parser = add_command(group, "status", _status, "get a task's status")
    _add_task_id(parser)

    parser = add_command(group, "report", _report, "get a task's report")
    _add_task_id(parser)
    parser.add_argument(
        "--report-format",
        default="mongo",
        help="report format (default: mongo, as the web app; the API default "
        "format is not generated by the sandbox)",
    )

    parser = add_command(
        group, "screenshots", _screenshots, "download a task's screenshots"
    )
    _add_task_id(parser)

    parser = add_command(group, "reprocess", _reprocess, "reprocess a task")
    _add_task_id(parser)

    parser = add_command(group, "delete", _delete, "delete a task")
    _add_task_id(parser)
    parser.add_argument("--force", action="store_true", help="confirm the deletion")


def _register_yara(group: Subparsers) -> None:
    add_command(group, "list-yara", _list_yara, "list YARA rules")

    parser = add_command(group, "create-yara", _create_yara, "create a YARA rule")
    parser.add_argument("name", help="rule name")
    parser.add_argument("rule_file", type=Path, help="file with the rule text")
    add_field_option(parser)

    parser = add_command(group, "delete-yara", _delete_yara, "delete a YARA rule")
    parser.add_argument("rule_id", help="rule name (as `list-yara` shows it)")
    parser.add_argument("--force", action="store_true", help="confirm the deletion")


def register(subparsers: Subparsers) -> None:
    """Register the `jucy` command group."""
    group = add_group(subparsers, "jucy", "JUCY sandbox endpoints")
    _register_tasks(group)
    _register_yara(group)
