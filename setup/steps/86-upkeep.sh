#!/bin/bash
# Upkeep: three small cleaning jobs, on by default. No AI usage, nothing to click, nothing sent anywhere.
# For a Mac that runs many agent chats, which leaves things behind:
#   leftover tool servers  stopped every hour, only when the chat that started them is gone and no live
#                          process still talks to them
#   T3 Code's database     compacted when it holds a lot of empty room, only while T3 Code is closed and
#                          nothing has the file open; the old file is kept 3 days
#   build caches           cleared every night: only cache folders that rebuild themselves, idle 3 days,
#                          with no program working in that project
# Each job checks it is safe first and does nothing when a check fails. Off: tell your agent "turn off
# upkeep" (upkeep.sh jobs off), or one job ("turn off the cache cleaner": upkeep.sh jobs off caches).
# A job you switched off stays off when this step runs again. Log: ~/.neocortex/logs/upkeep.log.
. "$(dirname "$0")/../lib/common.sh"

UPKEEP="$NC_SETUP_DIR/upkeep.sh"
LINK="$NC_HOME/bin/neocortex-upkeep"

linked() { [ -L "$LINK" ] && [ "$(readlink "$LINK")" = "$UPKEEP" ]; }

check() { linked && /bin/bash "$UPKEEP" jobs check >/dev/null 2>&1; }

run() {
  if [ "$(uname -s)" != Darwin ] && [ -z "${NEOCORTEX_NO_LAUNCHD:-}" ]; then
    step_set_str summary "The upkeep jobs run on a Mac; skipped here."
    return "$RC_UNAVAILABLE"
  fi
  say "Turning on the upkeep jobs."
  chmod +x "$UPKEEP" 2>/dev/null
  mkdir -p "$NC_HOME/bin" && ln -sfn "$UPKEEP" "$LINK" || { fail "Could not make $LINK."; return 1; }
  local off; off=$(/usr/bin/python3 -c 'import json,sys
try: print(",".join(json.load(open(sys.argv[1])).get("off", [])))
except Exception: print("")' "$NC_HOME/upkeep.json" 2>/dev/null)
  local jobs="" j
  for j in reap t3 caches; do case ",$off," in *",$j,"*) ;; *) jobs="$jobs${jobs:+,}$j" ;; esac; done
  [ -z "$jobs" ] || /bin/bash "$UPKEEP" jobs on "$jobs" >&2 || { fail "The upkeep jobs could not be turned on."; return 1; }
  step_set_str summary "Upkeep is on: leftover tool servers are stopped, T3 Code's database is kept small while it is closed, and build caches are cleared at night. No AI usage. Say 'turn off upkeep' any time."
  return 0
}

case "${1:-}" in
  check) check ;;
  run) run ;;
  *) echo "usage: $0 check|run" >&2; exit 2 ;;
esac
