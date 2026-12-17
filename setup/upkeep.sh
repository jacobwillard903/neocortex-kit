#!/bin/bash
# NeoCortex upkeep: three cleaning jobs for a Mac that runs many agent chats. No AI usage, nothing sent
# anywhere, and each job checks it is safe first (details: upkeep/upkeep.py). The upkeep setup step links
# this file as ~/.neocortex/bin/neocortex-upkeep, and the background jobs run it through that link.
#
#   upkeep.sh reap [--dry]                 stop leftover tool servers whose chat is gone      (every hour)
#   upkeep.sh t3-compact [--dry] [--now]   shrink T3 Code's database, only while it is closed (checked every 30 min)
#   upkeep.sh caches [--dry]               clear build caches that rebuild themselves         (4:40 every night)
#   upkeep.sh jobs on|off|status|check [reap,t3,caches]    the background jobs (launchd)
#   upkeep.sh test                         the self-tests (no AI, made-up data, a made-up home)
#
# Log: ~/.neocortex/logs/upkeep.log. Settings (optional): ~/.neocortex/upkeep.json.
src="${BASH_SOURCE[0]}"
while [ -L "$src" ]; do
  t="$(readlink "$src")"
  case "$t" in /*) src="$t" ;; *) src="$(dirname "$src")/$t" ;; esac
done
here="$(cd "$(dirname "$src")" && pwd)"
py=/usr/bin/python3
[ -x "$py" ] || py="$(command -v python3 2>/dev/null)"
[ -n "$py" ] || { echo "upkeep needs python3" >&2; exit 1; }
case "${1:-}" in
  test)
    rc=0
    for t in "$here"/upkeep/tests/test_*.py; do "$py" -E -s -B "$t" -q 2>&1 | tail -3; [ "${PIPESTATUS[0]}" = 0 ] || rc=1; done
    exit $rc ;;
  reap|t3-compact|caches|jobs)
    exec "$py" -E -s -B "$here/upkeep/upkeep.py" "$@" ;;
  *) sed -n '2,12p' "$src" | sed 's/^# \{0,1\}//'; exit 2 ;;
esac
