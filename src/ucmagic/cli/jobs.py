"""``ucmagic jobs`` commands: job status, results and service logs."""

import argparse
from typing import Any

from ucmagic.cli.common import (
    READ,
    Subparsers,
    add_command,
    add_group,
    add_query_options,
    query_options,
)
from ucmagic.client import UCMagic

_GET = (*READ, "dynamic_mask")


def _get(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.jobs.get_job(args.job_id, **query_options(args))


def _results(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.jobs.get_job_results(args.job_id, **query_options(args))


def _log(client: UCMagic, args: argparse.Namespace) -> Any:
    return client.jobs.get_file_service_log(
        args.binary_id, args.service, **query_options(args)
    )


def register(subparsers: Subparsers) -> None:
    """Register the `jobs` command group."""
    group = add_group(subparsers, "jobs", "job status, results and service logs")

    parser = add_command(group, "get", _get, "show a job's status")
    parser.add_argument("job_id", help="job id")
    add_query_options(parser, *_GET)

    parser = add_command(group, "results", _results, "show a job's results")
    parser.add_argument("job_id", help="job id")
    add_query_options(parser, *_GET)

    parser = add_command(group, "log", _log, "show a file's service log")
    parser.add_argument("binary_id", help="file hash")
    parser.add_argument("service", help="processing service, e.g. juice, unpacker")
    add_query_options(parser, *_GET)
