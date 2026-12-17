#!/bin/bash
# Folder backup: a yes or no question, not an install. Your whole brain sits on this one Mac. With a
# yes, each day your NeoCortex folder is copied to a PRIVATE repository on your own GitHub
# (<your name>/neocortex-backup), only on days something changed. Secrets, raw chat notes (_harvest),
# the built brain (graphify-out) and node_modules are never copied. Off unless they say yes.
# It needs GitHub signed in on this Mac (gh). The sign-in is the person's own, on GitHub's page; no
# token is ever asked for in the chat. Without it the step says so plainly and skips.
#
#   NEOCORTEX_BACKUP=on  setup.sh --step backup   turn it on (the person said yes)
#   NEOCORTEX_BACKUP=off setup.sh --step backup   turn it off (no, or later "turn off backup")
#   setup.sh --step backup                         with no answer: asks (needs-you)
# The job itself is setup/backup.sh (--setup, --run, --daily on|off|status, --check).
. "$(dirname "$0")/../lib/common.sh"

BACKUP="$NC_SETUP_DIR/backup.sh"
ANSWER="${NEOCORTEX_BACKUP:-}"

job_on() { [ "$(/bin/bash "$BACKUP" --daily status 2>/dev/null | head -1 | cut -c1-2)" = on ]; }

check() {
  local choice; choice=$(step_get choice)
  case "$choice" in on|off) ;; *) return 1 ;; esac
  [ -z "$ANSWER" ] || [ "$ANSWER" = "$choice" ] || return 1
  if [ "$choice" = on ]; then job_on; else ! job_on; fi
}

run() {
  case "$ANSWER" in
    on|yes)
      local out rc
      out=$(/bin/bash "$BACKUP" --setup 2>&1); rc=$?
      log "$out"
      if [ "$rc" = 4 ]; then
        step_set_str summary "$(printf '%s' "$out" | tail -1) To turn the backup on later: sign in to GitHub (your agent runs 'gh auth login --web', you type the short code on GitHub's page and click Authorize), then say 'turn on backup'."
        return "$RC_UNAVAILABLE"
      fi
      [ "$rc" = 0 ] || { fail "The backup could not start: $(printf '%s' "$out" | tail -1)"; return 1; }
      /bin/bash "$BACKUP" --daily on >&2 || { fail "The daily backup could not be turned on."; return 1; }
      step_set_str choice on
      step_set_str summary "$(printf '%s' "$out" | tail -1) From now on it is copied each day something changed. Say 'turn off backup' any time."
      return 0 ;;
    off|no)
      /bin/bash "$BACKUP" --daily off >&2 || { fail "The daily backup could not be turned off."; return 1; }
      step_set_str choice off
      step_set_str summary "Folder backup is off. Your folder stays only on this Mac."
      return 0 ;;
    *)
      emit needs-you "Ask them: Do you want a daily backup of your NeoCortex folder? Right now your notes live only on this Mac. With a yes, each day something changed, your Mac copies the folder to a private place on your own GitHub account that only you can see. Passwords, keys and raw chat notes are never copied. It uses no AI. It needs you signed in to GitHub on this Mac. You can turn it off any time. If they are not sure, the answer is no."
      return "$RC_NEEDS_YOU" ;;
  esac
}

case "${1:-}" in
  check) check ;;
  run) run ;;
  *) echo "usage: $0 check|run" >&2; exit 2 ;;
esac
