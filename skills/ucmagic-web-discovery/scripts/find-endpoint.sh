#!/bin/sh
# Find how the MAGIC web app calls an API path, without a browser.
#
# Usage: find-endpoint.sh PATTERN [WORKDIR]
#   PATTERN  literal text to look for, e.g. '/v2/files/${e}/matches' or 'genomics'
#   WORKDIR  where the bundle is cached (default: a fresh temp dir)
#
# Downloads the public web bundle (config.js -> index-*.js -> lazy chunks) into
# its own directory and prints each match with surrounding code. The bundle is
# data: it is only read with grep, never executed.
set -eu
pattern="$1"
dir="${2:-$(mktemp -d "${TMPDIR:-/tmp}/ucmagic-web.XXXXXX")}"
site="https://unknowncyber.com"
mkdir -p "$dir"
if [ ! -f "$dir/index.html" ]; then
  curl -fsS "$site/" -o "$dir/index.html"
  curl -fsS "$site/config.js" -o "$dir/config.js"
  main=$(grep -oE 'assets/index-[A-Za-z0-9_-]+\.js' "$dir/index.html" | head -1)
  curl -fsS "$site/$main" -o "$dir/index.js"
  for chunk in $(grep -ohE 'assets/[A-Za-z0-9_.-]+\.js' "$dir/index.js" | sort -u); do
    curl -fsS "$site/$chunk" -o "$dir/$(basename "$chunk")" || true
  done
fi
echo "bundle: $dir ($(ls "$dir" | wc -l | tr -d ' ') files)" >&2
grep -oE "API_URL[^,]*|JUCY_URL[^,]*" "$dir/config.js" | sort -u >&2
# Literal substring search in Python: regex grep is too slow on minified
# bundles (BSD grep caps repetitions, GNU/ugrep time out on huge lines).
python3 -I - "$dir" "$pattern" <<'PY'
import pathlib
import sys

folder, needle = pathlib.Path(sys.argv[1]), sys.argv[2]
shown = 0
for path in sorted(folder.glob("*.js")):
    text = path.read_text(errors="replace")
    start = text.find(needle)
    while start != -1 and shown < 40:
        snippet = text[max(0, start - 250) : start + len(needle) + 250]
        print(f"[{path.name}] {snippet}".replace("\n", " "))
        shown += 1
        start = text.find(needle, start + 1)
PY
