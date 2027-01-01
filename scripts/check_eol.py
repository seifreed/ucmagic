"""Fail when a Python release cycle is end-of-life (endoflife.date via eol-cli)."""

from __future__ import annotations

import argparse
import json
import shutil

# subprocess only runs the eol-cli executable, with an argument list and no shell.
import subprocess  # nosec B404
import sys
from collections.abc import Sequence
from dataclasses import dataclass

EOL_CLI = "eol-cli"
PRODUCT = "python"


class EolCheckError(Exception):
    """eol-cli is missing, failed, or returned data that is not a release record."""


@dataclass(frozen=True)
class Release:
    name: str
    is_eol: bool
    eol_from: str | None

    def describe(self) -> str:
        return f"{PRODUCT} {self.name} isEol: {self.is_eol} eolFrom: {self.eol_from}"


def locate_eol_cli(executable: str | None) -> str:
    """Return the eol-cli path to run: the given one, or the one found on PATH."""
    path = executable if executable is not None else shutil.which(EOL_CLI)
    if path is None:
        raise EolCheckError(f"{EOL_CLI} not found on PATH; install it to run the check")
    return path


def parse_release(cycle: str, payload: str) -> Release:
    """Validate the `eol-cli ... --json` output for one cycle."""
    try:
        document = json.loads(payload)
    except json.JSONDecodeError as exc:
        message = f"{EOL_CLI} returned invalid JSON for {cycle}: {exc}"
        raise EolCheckError(message) from exc
    result = document.get("result") if isinstance(document, dict) else None
    if not isinstance(result, dict):
        raise EolCheckError(f"{EOL_CLI} output for {cycle} has no 'result' object")
    name = result.get("name")
    is_eol = result.get("isEol")
    eol_from = result.get("eolFrom")
    if not isinstance(name, str) or not isinstance(is_eol, bool):
        raise EolCheckError(
            f"{EOL_CLI} output for {cycle} lacks a string 'name' and a boolean 'isEol'"
        )
    if eol_from is not None and not isinstance(eol_from, str):
        raise EolCheckError(f"{EOL_CLI} output for {cycle} has a non-string 'eolFrom'")
    return Release(name=name, is_eol=is_eol, eol_from=eol_from)


def fetch_release(executable: str, cycle: str) -> Release:
    """Run eol-cli for one Python cycle and return its parsed release record."""
    command = [executable, "products", "release", PRODUCT, cycle, "--json"]
    # The executable is eol-cli, resolved by shutil.which or passed explicitly;
    # the arguments are a list and no shell is involved.
    completed = subprocess.run(  # noqa: S603  # nosec B603
        command, capture_output=True, text=True, check=False
    )
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip()
        raise EolCheckError(
            f"{EOL_CLI} failed for {cycle} (exit {completed.returncode}): {detail}"
        )
    return parse_release(cycle, completed.stdout)


def main(argv: Sequence[str] | None = None, executable: str | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "cycles", nargs="+", metavar="CYCLE", help="Python release cycle, e.g. 3.13"
    )
    args = parser.parse_args(argv)
    try:
        eol_cli = locate_eol_cli(executable)
    except EolCheckError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    status = 0
    for cycle in args.cycles:
        try:
            release = fetch_release(eol_cli, cycle)
        except EolCheckError as exc:
            print(f"error: {exc}", file=sys.stderr)
            status = 1
            continue
        print(release.describe())
        if release.is_eol:
            print(f"error: {PRODUCT} {release.name} is end-of-life", file=sys.stderr)
            status = 1
    return status


if __name__ == "__main__":
    raise SystemExit(main())
