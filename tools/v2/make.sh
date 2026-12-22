#!/bin/bash
# Whole graphics build: parts -> scene -> lightmaps -> app/v2/assets.   tools/v2/make.sh [--draft] [--standin] [--force] [--skip-prep] [--parts a,b]
# Resumable: run it again after an interruption and finished passes are kept, as long as the geometry did not change.
set -eo pipefail
cd "$(dirname "$0")"; T0=$SECONDS
Q='^(Info|Fra:|INFO|Saved|Read|\s*$)|DeprecationWarning|use_nodes = True|\| INFO'
[ -d pack/node_modules ] || (cd pack && npm ci --no-audit --no-fund)
python3 -c 'import xatlas, pyoidn, scipy, cv2, PIL' 2>/dev/null || pip install -q xatlas pyoidn scipy opencv-python-headless pillow
run() { nice -n 10 python3 "$@" 2>&1 | { grep --line-buffered -vE "$Q" || true; }; }
case " $* " in *" --skip-prep "*) ;; *) run bake.py prep "$@";; esac
run bake.py bake "$@"
run export.py "$@"   # after the bake: the live GLB and lightmaps change together
run bake.py encode "$@"
run bake.py report "$@"
echo "== make.sh finished in $((SECONDS - T0)) s"
