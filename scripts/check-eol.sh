#!/bin/sh
# Fail when the given Python release cycle is end-of-life (endoflife.date via eol-cli).
set -eu
cycle="$1"
eol-cli products release python "$cycle" --json | python3 -c '
import json, sys
result = json.load(sys.stdin)["result"]
print("python", result["name"], "isEol:", result["isEol"], "eolFrom:", result["eolFrom"])
sys.exit(1 if result["isEol"] else 0)
'
