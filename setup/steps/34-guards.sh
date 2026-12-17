#!/bin/bash
# Guards: the safety gates and the reply rules, on by default. No AI usage, nothing to click.
#   safety gates  an agent never texts, iMessages or emails a person on its own, never opens a file on
#                 your screen unless you asked, never takes your mouse, keyboard or front window, and
#                 never puts the cheapest model (Haiku) to work
#   reply rules   the reply check (the last line is one short plain line), the ask gate (only real
#                 questions), and the reply rules put back after a long chat is shortened
#   session board a reply hook that notes each chat's last line, so /clearable can say which chats are
#                 done and which need you (and a Mac notification when one turns done or needs you;
#                 off: NEOCORTEX_DONE_PING=off in the settings env)
# Wired for Claude Code and, when it is installed, Codex (guards.sh wire). Your own hooks are kept.
# It also links ~/.neocortex/bin/neocortex-guards (what the apps run) and puts the reply rules file in
# your system area when it is missing. Every guard is fail-open: a broken guard never blocks you.
. "$(dirname "$0")/../lib/common.sh"

GUARDS="$NC_SETUP_DIR/guards.sh"
LINK="$NC_HOME/bin/neocortex-guards"
CONTRACT_SRC="$NC_KIT/template/system/references/reply-contract.md"
CONTRACT_DST="$NC_ESTATE/system/references/reply-contract.md"
PIECES="gates,ask,lint,reinject,board"
PY=/usr/bin/python3
[ -x "$PY" ] || PY="$(command -v python3 2>/dev/null)"

linked() { [ -L "$LINK" ] && [ "$(readlink "$LINK")" = "$GUARDS" ]; }

# The system area comes from the install interview; until it exists the reply check reads the kit's copy.
contract_ok() { [ -d "$NC_ESTATE/system" ] || return 0; [ -f "$CONTRACT_DST" ]; }

# Seed the session board once from the last 3 days of chats (it never overwrites a row the hook wrote).
seed_board() {
  local s
  for s in "$HOME/.claude/skills/clearable/scripts/session-state.py" "$NC_KIT/skills/clearable/scripts/session-state.py"; do
    [ -f "$s" ] && { "$PY" -E -s -B "$s" --backfill 72 >/dev/null 2>&1; return 0; }
  done
  return 0
}

check() {
  [ -n "$PY" ] || return 1
  linked && contract_ok && /bin/bash "$GUARDS" wire check "$PIECES" >/dev/null 2>&1
}

run() {
  [ -n "$PY" ] || { fail "This Mac has no python3. The tools step installs it; run that step first."; return 1; }
  say "Turning on the safety guards and the reply rules."
  chmod +x "$GUARDS" "$NC_SETUP_DIR/guards/gate-front.sh" 2>/dev/null
  mkdir -p "$NC_HOME/bin" && ln -sfn "$GUARDS" "$LINK" || { fail "Could not make $LINK."; return 1; }
  if [ -d "$NC_ESTATE/system" ] && [ ! -f "$CONTRACT_DST" ] && [ -f "$CONTRACT_SRC" ]; then
    mkdir -p "$(dirname "$CONTRACT_DST")" && cp "$CONTRACT_SRC" "$CONTRACT_DST"
  fi
  /bin/bash "$GUARDS" wire on "$PIECES" >&2 || { fail "Could not add the guards to the agent apps."; return 1; }
  seed_board
  step_set_str summary "Guards are on: no agent messages anyone, opens files on your screen or takes your mouse on its own, the cheapest model stays off, replies end with one short plain line, and /clearable shows which chats are done. New chats get them."
  return 0
}

case "${1:-}" in
  check) check ;;
  run) run ;;
  *) echo "usage: $0 check|run" >&2; exit 2 ;;
esac
