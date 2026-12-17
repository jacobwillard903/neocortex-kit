#!/bin/bash
# NeoTracker: a window that shows what each chat is doing, which ones need the
# person, how long they waited, and what their AI use would cost at list prices.
# Installs the app from the package's release and starts its tracker, which runs
# in the background on this Mac (it reads this Mac's own chats, and Neo Router's
# token counts when Neo Router is here). Nothing to sign in to.
. "$(dirname "$0")/../lib/common.sh"

APP_NAME="Neo Tracker.app"

tracker() { local a; a=$(find_app "$APP_NAME") && "$a/Contents/MacOS/NeoTracker" "$@"; }

check() { find_app "$APP_NAME" >/dev/null && tracker --service-status >/dev/null 2>&1; }

run() {
  local dmg rc app out
  if ! find_app "$APP_NAME" >/dev/null; then
    say "Getting NeoTracker."
    dmg=$(get_release_dmg neo-tracker neocortex-starter/neotracker 'NeoTracker-*.dmg'); rc=$?
    if [ $rc = 2 ]; then
      emit needs-you "NeoTracker's download needs your GitHub sign-in, the account that got the NeoCortex invite. Say when you want to sign in."
      return "$RC_NEEDS_YOU"
    fi
    [ -n "$dmg" ] || { fail "The NeoTracker download did not finish."; return 1; }
    install_app_from_dmg "$dmg" "$APP_NAME" "$(apps_dir)" || { fail "NeoTracker could not be installed."; return 1; }
    step_set_str choices.neotracker "the package's own release, signature checked"
  fi
  app=$(find_app "$APP_NAME")
  step_set_str version "$(app_version "$app")"
  say "Starting NeoTracker's tracker."
  if ! out=$(tracker --install-service 2>&1); then
    fail "$(printf '%s' "$out" | jeval 'd.message' 2>/dev/null || echo "NeoTracker's tracker did not start.")"
    return 1
  fi
  step_set_str url "$(printf '%s' "$out" | jeval 'd.url' 2>/dev/null)"
  [ -z "${NEOCORTEX_NO_OPEN:-}" ] && open -a "$app"
  step_set_str summary "NeoTracker is in your menu bar. It shows each chat working, waiting on you, or done, and keeps counting while its window is closed."
  return 0
}

case "${1:-}" in
  check) check ;;
  run) run ;;
  *) echo "usage: $0 check|run" >&2; exit 2 ;;
esac
