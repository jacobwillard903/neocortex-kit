#!/bin/bash
# Talk style and settings, on by default. No AI usage, nothing to click. Claude Code, plus the
# status line in Codex (Codex has no other such settings; its rules come from the folder's AGENTS.md).
#   talk style   Plain words: small words, short sentences, the last line says what happened and what
#                you must do. Set as the output style unless you already chose one.
#                Off: type /config in Claude Code and set Output style to Default, or tell your agent
#                "turn off plain words" (guards.sh wire off style).
#   settings     Claude's own hidden memory off (your folders are the memory), its small background
#                model on Sonnet instead of the cheapest model, tool search on, the status line (model,
#                how full the chat is, the 5-hour usage limit), and the rarely used kit skills listed
#                by name only (each description cut to 120 characters) so the skill list stays short,
#                and the two phone pings on (a chat waits on your answer; the agent may push a note).
#   Codex        the same status line (model, how full the chat is, the 5-hour limit) in its own
#                [tui] status_line, only when it has none.
# A setting you already have is never changed: each one is added only when you have none for it.
. "$(dirname "$0")/../lib/common.sh"

GUARDS="$NC_SETUP_DIR/guards.sh"
LINK="$NC_HOME/bin/neocortex-guards"
PIECES="env,style,statusline,skills,notify"
PY=/usr/bin/python3
[ -x "$PY" ] || PY="$(command -v python3 2>/dev/null)"

check() {
  [ -n "$PY" ] || return 1
  [ -L "$LINK" ] && [ "$(readlink "$LINK")" = "$GUARDS" ] && /bin/bash "$GUARDS" wire check "$PIECES" >/dev/null 2>&1
}

run() {
  [ -n "$PY" ] || { fail "This Mac has no python3. The tools step installs it; run that step first."; return 1; }
  say "Setting the talk style and the settings defaults."
  mkdir -p "$NC_HOME/bin" && ln -sfn "$GUARDS" "$LINK" || { fail "Could not make $LINK."; return 1; }
  /bin/bash "$GUARDS" wire on "$PIECES" >&2 || { fail "Could not add the settings defaults."; return 1; }
  step_set_str summary "Your agent now talks in plain words and ends each reply with one short line, and the status line shows the model, how full the chat is and your 5-hour limit. Say 'turn off plain words' any time."
  return 0
}

case "${1:-}" in
  check) check ;;
  run) run ;;
  *) echo "usage: $0 check|run" >&2; exit 2 ;;
esac
