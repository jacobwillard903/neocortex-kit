#!/bin/bash
# NeoCortex setup. One script for both doors: the NeoCortex Setup app runs it,
# and so does an agent for someone who came from GitHub.
#
#   setup.sh [--json]                 the base steps (below 30): tools, AI sign-in,
#                                     T3 Code, the folder, the first chat
#   setup.sh --step <name> [--json]   one step, base or extra (tailscale, neo-router, ...)
#   setup.sh --all [--json]           every step in order
#   setup.sh --list                   every step and whether it is done, as JSON
#   setup.sh --ai chatgpt|claude|both record which AI the person pays for
#
# Each step is steps/NN-<name>.sh and takes `check` (exit 0 when already done)
# or `run`. A step that is done is skipped, so running this twice is safe.
# With --json there is one line per event:
#   {"step":"<name>","state":"running|done|skipped|failed|needs-you","message":"..."}
# A needs-you line may also carry "image" (a picture to show, like a QR code)
# and "url" (a page to open). State lives in ~/.neocortex/setup-state.json.
set -u

SELF_DIR="$(cd "$(dirname "$0")" && pwd)"
KIT_DIR="$(cd "$SELF_DIR/.." && pwd)"

# A kit inside an app bundle moves when the app updates: run from a steady copy.
case "$KIT_DIR" in
  *.app/Contents/*)
    STEADY="${NEOCORTEX_HOME:-$HOME/.neocortex}/kit"
    mkdir -p "$STEADY" && rsync -a --delete "$KIT_DIR/" "$STEADY/" && exec /bin/bash "$STEADY/setup/setup.sh" "$@"
    ;;
esac

export NC_SETUP_DIR="$SELF_DIR" NC_KIT="$KIT_DIR"
. "$SELF_DIR/lib/common.sh"

ONLY="" ALL=0 LIST=0 AI=""
while [ $# -gt 0 ]; do
  case "$1" in
    --json) NC_JSON_MODE=1 ;;
    --step) ONLY="${2:-}"; shift ;;
    --step=*) ONLY="${1#--step=}" ;;
    --all) ALL=1 ;;
    --list) LIST=1 ;;
    --ai) AI="${2:-}"; shift ;;
    --ai=*) AI="${1#--ai=}" ;;
    -h|--help) sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "setup.sh: unknown option $1" >&2; exit 2 ;;
  esac
  shift
done
export NC_JSON_MODE

exec 3>&1
mkdir -p "$NC_HOME" "$NC_LOGS"
chmod 700 "$NC_HOME"

# Who and where, recorded once so later tools (the agent, the updater) find the kit.
[ "$(state_get kit)" = "$NC_KIT" ] || state_set_str kit "$NC_KIT"
[ "$(state_get estate)" = "$NC_ESTATE" ] || state_set_str estate "$NC_ESTATE"
[ -n "$(state_get version)" ] || state_set version 1

if [ -n "$AI" ]; then
  case "$AI" in
    chatgpt|claude|both) state_set_str ai "$AI" ;;
    *) echo "setup.sh: --ai takes chatgpt, claude or both" >&2; exit 2 ;;
  esac
fi

# Every step file, in number order: "<number> <name> <path>" per line.
all_steps() {
  local f base
  for f in "$NC_SETUP_DIR"/steps/[0-9][0-9]-*.sh; do
    [ -f "$f" ] || continue
    base=$(basename "$f" .sh)
    echo "${base%%-*} ${base#*-} $f"
  done
}

if [ "$LIST" = 1 ]; then
  first=1
  printf '['
  while read -r num name file; do
    NC_STEP="$name"
    if /bin/bash "$file" check </dev/null >/dev/null 2>&1; then st=done; else st=todo; fi
    [ $first = 1 ] || printf ','
    first=0
    printf '{"step":%s,"number":%d,"base":%s,"status":"%s"}' "$(jstr "$name")" "$((10#$num))" "$([ "$((10#$num))" -lt 30 ] && echo true || echo false)" "$st"
  done <<EOF
$(all_steps)
EOF
  printf ']\n'
  exit 0
fi

# run_step <name> <file>: returns 0 done or skipped, 3 needs-you, 4 not available, 1 failed.
run_step() {
  local name=$1 file=$2 rc logf
  export NC_STEP="$name"
  logf="$NC_LOGS/setup-$name.log"
  printf '\n==== %s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$name" >> "$logf"
  if /bin/bash "$file" check </dev/null >> "$logf" 2>&1; then
    if [ "$(step_get state)" != done ]; then step_set_str state done; step_set_str at "$(now_iso)"; fi
    emit skipped "Already set up."
    return 0
  fi
  emit running "Starting."
  json del "$NC_STATE" "steps.$name.error" 2>/dev/null
  /bin/bash "$file" run </dev/null >> "$logf" 2>&1
  rc=$?
  case $rc in
    0)
      if /bin/bash "$file" check </dev/null >> "$logf" 2>&1; then
        step_set_str state done; step_set_str at "$(now_iso)"
        emit done "$(step_get summary || echo Done.)"
        return 0
      fi
      step_set_str state failed
      emit failed "The step finished but the check still says it is not set up. Details are in $logf"
      return 1 ;;
    3) step_set_str state needs-you; return 3 ;;
    4) emit skipped "$(step_get summary || echo 'Not available yet.')"; return 4 ;;
    *)
      step_set_str state failed
      emit failed "$(step_get error || echo 'Something went wrong.') Details are in $logf"
      return 1 ;;
  esac
}

found=0 status=0
while read -r num name file; do
  [ -n "$name" ] || continue
  n=$((10#$num))
  if [ -n "$ONLY" ]; then
    [ "$name" = "$ONLY" ] || continue
  elif [ "$ALL" = 0 ] && [ "$n" -ge 30 ]; then
    continue
  fi
  found=1
  run_step "$name" "$file"
  rc=$?
  case $rc in
    0|4) ;;
    *) status=$rc; break ;;   # later base steps need this one; stop here
  esac
done <<EOF
$(all_steps)
EOF

if [ "$found" = 0 ]; then
  NC_STEP=setup
  emit failed "There is no setup step called ${ONLY:-anything}."
  exit 2
fi
exit $status
