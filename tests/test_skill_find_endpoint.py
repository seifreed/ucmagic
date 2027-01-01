"""Tests for the skill script skills/ucmagic-web-discovery/scripts/find_endpoint.py."""

from __future__ import annotations

import functools
import importlib.util
import os
import runpy
import sys
import tempfile
import threading
from collections.abc import Iterator
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "ucmagic-web-discovery"
    / "scripts"
    / "find_endpoint.py"
)

INDEX_HTML = '<script type="module" src="/assets/index-Ab_1.js"></script>'
CONFIG_JS = (
    'window.config={API_URL:"https://api.example",JUCY_URL:"https://jucy.example",X:1}'
)
INDEX_JS = (
    'import("./assets/chunk-a.js");import("assets/missing-b.js");'
    'fetch("/v2/files/x/matches")'
)
CHUNK_JS = "a\n/v2/files/x/matches\nb"


def load_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("find_endpoint", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


find_endpoint = load_module()


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        """Keep the test output clean."""

    def list_directory(self, path: str | os.PathLike[str]) -> None:
        """Answer 404 instead of a listing, like a site without index.html."""
        self.send_error(404)


@pytest.fixture
def site_root(tmp_path: Path) -> Path:
    root = tmp_path / "site"
    (root / "assets").mkdir(parents=True)
    (root / "index.html").write_text(INDEX_HTML)
    (root / "config.js").write_text(CONFIG_JS)
    (root / "assets" / "index-Ab_1.js").write_text(INDEX_JS)
    (root / "assets" / "chunk-a.js").write_text(CHUNK_JS)
    return root


@pytest.fixture
def site(site_root: Path) -> Iterator[str]:
    handler = functools.partial(QuietHandler, directory=str(site_root))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}/"
    server.shutdown()
    server.server_close()
    thread.join()


def test_downloads_bundle_and_prints_matches(
    site: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    cache = tmp_path / "cache"
    assert find_endpoint.main(["/v2/files/x/matches", str(cache), "--site", site]) == 0
    assert sorted(p.name for p in cache.iterdir()) == [
        "chunk-a.js",
        "config.js",
        "index.html",
        "index.js",
    ]
    out, err = capsys.readouterr()
    assert err.splitlines() == [
        f"bundle: {cache} (4 files)",
        'API_URL:"https://api.example"',
        'JUCY_URL:"https://jucy.example"',
    ]
    assert out.splitlines() == [
        "[chunk-a.js] a /v2/files/x/matches b",
        f"[index.js] {INDEX_JS}",
    ]


def test_reuses_cached_bundle_and_caps_matches(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "index.html").write_text(INDEX_HTML)
    (tmp_path / "config.js").write_text("no urls here")
    (tmp_path / "a.js").write_text("x" * 600 + "needle" + "y" * 600 + "needle" * 45)
    (tmp_path / "b.js").write_text("needle")
    assert find_endpoint.main(["needle", str(tmp_path)]) == 0
    out, err = capsys.readouterr()
    assert err == f"bundle: {tmp_path} (4 files)\n"
    lines = out.splitlines()
    assert len(lines) == find_endpoint.MAX_MATCHES
    assert lines[0] == "[a.js] " + "x" * 250 + "needle" + "y" * 250
    assert all(line.startswith("[a.js] ") for line in lines)


def test_default_cache_dir_is_a_new_temp_dir(
    site: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    temp_root = tmp_path / "tmp"
    temp_root.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(temp_root))
    assert find_endpoint.main(["absent", "--site", site]) == 0
    (created,) = temp_root.iterdir()
    assert created.name.startswith("ucmagic-web.")
    out, err = capsys.readouterr()
    assert out == ""
    assert err.startswith(f"bundle: {created} (4 files)\n")


@pytest.mark.parametrize("missing", ["index.html", "config.js", "assets/index-Ab_1.js"])
def test_required_file_missing_fails(
    missing: str,
    site: str,
    site_root: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    (site_root / missing).unlink()
    assert find_endpoint.main(["x", str(tmp_path / "cache"), "--site", site]) == 1
    err = capsys.readouterr().err
    assert err.startswith(f"error: cannot fetch {site.rstrip('/')}/")
    assert "404" in err


def test_index_without_main_script_fails(
    site: str, site_root: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (site_root / "index.html").write_text("<html></html>")
    assert find_endpoint.main(["x", str(tmp_path / "cache"), "--site", site]) == 1
    assert capsys.readouterr().err == (
        f"error: no assets/index-*.js referenced by {site.rstrip('/')}/\n"
    )


def test_fetch_refuses_non_http_schemes(tmp_path: Path) -> None:
    secret = tmp_path / "secret.js"
    secret.write_text("private")
    with pytest.raises(find_endpoint.urllib.error.URLError, match="unknown url type"):
        find_endpoint.fetch(secret.as_uri())


def test_chunk_names_stay_inside_assets() -> None:
    text = 'assets/ok.js "assets/../../etc/passwd.js" assets/ok.js assets/..js'
    assert find_endpoint.chunk_names(text) == ["assets/..js", "assets/ok.js"]


@pytest.mark.parametrize("site", ["file:///etc", "ftp://host", "http://"])
def test_rejects_non_http_site(
    site: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as exit_info:
        find_endpoint.main(["x", str(tmp_path), "--site", site])
    assert exit_info.value.code == 2
    assert "not an http(s) site URL" in capsys.readouterr().err


def test_runs_as_script(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "index.html").write_text(INDEX_HTML)
    (tmp_path / "config.js").write_text(CONFIG_JS)
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "API_URL", str(tmp_path)])
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_path(str(SCRIPT), run_name="__main__")
    assert exit_info.value.code == 0
    assert "bundle:" in capsys.readouterr().err
