#!/usr/bin/env python3
"""Find how the MAGIC web app calls an API path, without a browser.

Usage: find_endpoint.py PATTERN [CACHE_DIR]

Downloads the public web bundle (index.html -> config.js -> index-*.js -> lazy
chunks) into its own directory and prints each literal match of PATTERN with
the surrounding code. The bundle is data: it is only read, never executed.
"""

from __future__ import annotations

import argparse
import re
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Iterator, Sequence
from pathlib import Path

SITE = "https://unknowncyber.com"
MAIN_SCRIPT = re.compile(r"assets/index-[A-Za-z0-9_-]+\.js")
CHUNK = re.compile(r"assets/[A-Za-z0-9_.-]+\.js")
CONFIG_VALUE = re.compile(r"API_URL[^,]*|JUCY_URL[^,]*")
MAX_MATCHES = 40
CONTEXT = 250
TIMEOUT_SECONDS = 30


class FetchError(Exception):
    """A required part of the bundle could not be downloaded."""


def validate_site(site: str) -> str:
    """Return the site base URL without a trailing slash, if it is http(s)."""
    parsed = urllib.parse.urlsplit(site)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise argparse.ArgumentTypeError(f"not an http(s) site URL: {site!r}")
    return site.rstrip("/")


def http_only_opener() -> urllib.request.OpenerDirector:
    """Build an opener that can only speak http(s): no file:, ftp: or data:."""
    opener = urllib.request.OpenerDirector()
    for handler in (
        urllib.request.HTTPHandler(),
        urllib.request.HTTPSHandler(),
        urllib.request.HTTPRedirectHandler(),
        urllib.request.HTTPDefaultErrorHandler(),
        urllib.request.HTTPErrorProcessor(),
        urllib.request.UnknownHandler(),
    ):
        opener.add_handler(handler)
    return opener


OPENER = http_only_opener()


def fetch(url: str) -> bytes:
    """Download one http(s) URL; any other scheme raises URLError."""
    with OPENER.open(url, timeout=TIMEOUT_SECONDS) as response:
        body: bytes = response.read()
    return body


def fetch_required(url: str, target: Path) -> bytes:
    """Download a file the bundle cannot work without, or raise FetchError."""
    try:
        body = fetch(url)
    except (urllib.error.URLError, OSError) as error:
        raise FetchError(f"cannot fetch {url}: {error}") from error
    target.write_bytes(body)
    return body


def chunk_names(index_js: str) -> list[str]:
    """Return the sorted, unique asset chunk paths referenced by index.js."""
    return sorted(set(CHUNK.findall(index_js)))


def download_bundle(site: str, folder: Path) -> None:
    """Store index.html, config.js, index.js and every chunk in folder."""
    html = fetch_required(f"{site}/", folder / "index.html")
    fetch_required(f"{site}/config.js", folder / "config.js")
    main = MAIN_SCRIPT.search(html.decode(errors="replace"))
    if main is None:
        raise FetchError(f"no assets/index-*.js referenced by {site}/")
    index_js = fetch_required(f"{site}/{main.group()}", folder / "index.js")
    for chunk in chunk_names(index_js.decode(errors="replace")):
        try:
            body = fetch(f"{site}/{chunk}")
        except (urllib.error.URLError, OSError):
            continue
        (folder / Path(chunk).name).write_bytes(body)


def config_values(config_js: str) -> list[str]:
    """Return the sorted, unique API_URL / JUCY_URL assignments of config.js."""
    return sorted(set(CONFIG_VALUE.findall(config_js)))


def find_matches(folder: Path, needle: str) -> Iterator[str]:
    """Yield up to MAX_MATCHES literal hits of needle with their context."""
    shown = 0
    for path in sorted(folder.glob("*.js")):
        text = path.read_text(errors="replace")
        start = text.find(needle)
        while start != -1 and shown < MAX_MATCHES:
            snippet = text[max(0, start - CONTEXT) : start + len(needle) + CONTEXT]
            yield f"[{path.name}] {snippet}".replace("\n", " ")
            shown += 1
            start = text.find(needle, start + 1)


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("pattern", help="literal text to look for")
    parser.add_argument(
        "cache_dir",
        nargs="?",
        type=Path,
        help="where the bundle is cached (default: a fresh temp dir)",
    )
    parser.add_argument(
        "--site", type=validate_site, default=SITE, help=argparse.SUPPRESS
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    folder: Path = args.cache_dir or Path(tempfile.mkdtemp(prefix="ucmagic-web."))
    folder.mkdir(parents=True, exist_ok=True)
    if not (folder / "index.html").is_file():
        try:
            download_bundle(args.site, folder)
        except FetchError as error:
            print(f"error: {error}", file=sys.stderr)
            return 1
    files = sum(1 for _ in folder.iterdir())
    print(f"bundle: {folder} ({files} files)", file=sys.stderr)
    for value in config_values((folder / "config.js").read_text(errors="replace")):
        print(value, file=sys.stderr)
    for line in find_matches(folder, args.pattern):
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
