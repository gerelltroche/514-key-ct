#!/bin/bash
# One render at a time across all agents (two CPU cores).
exec flock -w 1500 /tmp/v2-render.lock python3 "$(dirname "$0")/shot.py" "$@" 2>&1 | grep -vE "^(Fra:|\s*$|Saved|.*Sample [0-9]+/)"
