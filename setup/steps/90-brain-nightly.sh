#!/bin/bash
# Night brain updates: a yes or no question, not a piece to install. The brain is built once at
# install; this keeps it current. Each night the notes changed, the person's own agent reads the new
# notes into the brain. That uses some of their AI usage, so they choose. Off unless they say yes.
#
#   NEOCORTEX_BRAIN_NIGHTLY=on  setup.sh --step brain-nightly   turn it on (the person said yes)
#   NEOCORTEX_BRAIN_NIGHTLY=off setup.sh --step brain-nightly   turn it off (no, or later "turn it off")
#   setup.sh --step brain-nightly                                with no answer: asks (needs-you)
# The job itself is setup/brain-update.sh (it can also be switched with --nightly on|off there).
. "$(dirname "$0")/../lib/common.sh"

BRAIN="$NC_SETUP_DIR/brain-update.sh"
ANSWER="${NEOCORTEX_BRAIN_NIGHTLY:-}"

job_on() { [ "$(/bin/bash "$BRAIN" --nightly status 2>/dev/null | head -1 | cut -c1-2)" = on ]; }

# Done once the person answered and the job matches the answer. A new answer runs the step again.
check() {
  local choice; choice=$(step_get choice)
  case "$choice" in on|off) ;; *) return 1 ;; esac
  [ -z "$ANSWER" ] || [ "$ANSWER" = "$choice" ] || return 1
  if [ "$choice" = on ]; then job_on; else ! job_on; fi
}

run() {
  case "$ANSWER" in
    on|yes)
      /bin/bash "$BRAIN" --nightly on || { fail "The night brain update could not be turned on."; return 1; }
      step_set_str choice on
      step_set_str summary "Your brain updates itself each night your notes changed. Nights with no changes use no AI. Say 'turn off night brain updates' any time."
      return 0 ;;
    off|no)
      /bin/bash "$BRAIN" --nightly off || { fail "The night brain update could not be turned off."; return 1; }
      step_set_str choice off
      step_set_str summary "Night brain updates are off. Your brain still updates whenever you ask a chat to update it."
      return 0 ;;
    *)
      emit needs-you "Ask them: Do you want your brain to keep itself up to date? Each night your notes changed, your Mac reads the new notes into your brain, so any chat can find them the next day. It uses some of your AI usage on those nights, and none on nights nothing changed. You can turn it off any time. If they are not sure, the answer is no."
      return "$RC_NEEDS_YOU" ;;
  esac
}

case "${1:-}" in
  check) check ;;
  run) run ;;
  *) echo "usage: $0 check|run" >&2; exit 2 ;;
esac
