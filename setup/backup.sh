#!/bin/bash
# A daily copy of your NeoCortex folder in a private repository on your own GitHub.
#
#   backup.sh --setup                     make the private repository and push the first copy
#   backup.sh --run                       push today's copy (only when something changed)
#   backup.sh --daily on|off|status [--at 03:30]   the daily job
#   backup.sh --check                     is GitHub signed in, and where the copy goes
#
# Off unless the person said yes at setup (setup step backup). Secrets, raw chat notes, the built
# brain and node_modules are never copied. It never sends anything to anyone. Log: ~/.neocortex/logs/backup.log
src="${BASH_SOURCE[0]}"
while [ -L "$src" ]; do
  t="$(readlink "$src")"
  case "$t" in /*) src="$t" ;; *) src="$(dirname "$src")/$t" ;; esac
done
here="$(cd "$(dirname "$src")" && pwd)"
py=/usr/bin/python3
[ -x "$py" ] || py="$(command -v python3)"
exec "$py" -E -s -B "$here/backup/backup.py" "$@"
