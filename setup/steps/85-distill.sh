#!/bin/bash
# Notes from your chats: a yes or no question, not an install. With a yes, each chat in your NeoCortex
# folder is saved as raw notes (_harvest/sessions/, kept out of the brain and out of git), and each
# night there are new ones, your own agent reads them and files only the lasting facts as dated notes
# in the area that owns each one (<area>/knowledge/YYYY-MM-DD-distilled.md), with anything shaped like
# a password masked. That uses some of their AI usage, so they choose. Off unless they say yes.
#
#   NEOCORTEX_DISTILL=on  setup.sh --step distill   turn it on (the person said yes)
#   NEOCORTEX_DISTILL=off setup.sh --step distill   turn it off (no, or later "turn it off")
#   setup.sh --step distill                          with no answer: asks (needs-you)
# The pieces: memory.sh wire on|off export (the chat saver) and memory.sh distill --nightly on|off.
. "$(dirname "$0")/../lib/common.sh"

MEM="$NC_SETUP_DIR/memory.sh"
LINK="$NC_HOME/bin/neocortex-memory"
ANSWER="${NEOCORTEX_DISTILL:-}"

job_on() { [ "$(/bin/bash "$MEM" distill --nightly status 2>/dev/null | head -1 | cut -c1-2)" = on ]; }
saver_on() { /bin/bash "$MEM" wire check export >/dev/null 2>&1; }

check() {
  local choice; choice=$(step_get choice)
  case "$choice" in on|off) ;; *) return 1 ;; esac
  [ -z "$ANSWER" ] || [ "$ANSWER" = "$choice" ] || return 1
  if [ "$choice" = on ]; then job_on && saver_on; else ! job_on && ! saver_on; fi
}

# _harvest/ holds raw chats: never in the folder's history.
ignore_harvest() {
  local gi="$NC_ESTATE/.gitignore"
  [ -d "$NC_ESTATE" ] || return 0
  grep -qx '_harvest/' "$gi" 2>/dev/null || printf '%s\n' '_harvest/' >> "$gi"
}

run() {
  case "$ANSWER" in
    on|yes)
      mkdir -p "$NC_HOME/bin" && ln -sfn "$MEM" "$LINK"
      ignore_harvest
      /bin/bash "$MEM" wire on export >&2 || { fail "Could not add the chat saver to the agent apps."; return 1; }
      /bin/bash "$MEM" distill --nightly on >&2 || { fail "The night distiller could not be turned on."; return 1; }
      step_set_str choice on
      step_set_str summary "Your chats now turn into notes: each night there are new chats, the lasting facts are filed in the right area. Nights with no new chats use no AI. Say 'turn off notes from my chats' any time."
      return 0 ;;
    off|no)
      /bin/bash "$MEM" wire off export >&2 || { fail "Could not take the chat saver out."; return 1; }
      /bin/bash "$MEM" distill --nightly off >&2 || { fail "The night distiller could not be turned off."; return 1; }
      step_set_str choice off
      step_set_str summary "Notes from your chats are off. Your agent still files what it learns when you ask it to."
      return 0 ;;
    *)
      emit needs-you "Ask them: Do you want your chats to turn into notes by themselves? Each night you had new chats in your NeoCortex folder, your Mac reads them and files the lasting facts (decisions, people, plans, what changed) as dated notes in the right area, so your brain remembers them. Passwords are masked first. It uses some of your AI usage on those nights, and none on nights with no new chats. You can turn it off any time. If they are not sure, the answer is no."
      return "$RC_NEEDS_YOU" ;;
  esac
}

case "${1:-}" in
  check) check ;;
  run) run ;;
  *) echo "usage: $0 check|run" >&2; exit 2 ;;
esac
