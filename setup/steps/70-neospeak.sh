#!/bin/bash
# NeoSpeak: hold a key, talk, let go, and the words are typed where the cursor
# is. Installs the app from the package's release and opens it once; the Mac
# then asks the person to allow the microphone and accessibility. It uses the
# person's own Claude sign-in, so there is nothing else to sign in to.
. "$(dirname "$0")/../lib/common.sh"

APP_NAME="NeoSpeak.app"

check() { find_app "$APP_NAME" >/dev/null && [ "$(step_get opened)" = true ]; }

run() {
  local dmg rc app
  if ! find_app "$APP_NAME" >/dev/null; then
    say "Getting NeoSpeak."
    dmg=$(get_release_dmg neospeak neocortex-starter/neospeak 'NeoSpeak*.dmg'); rc=$?
    if [ $rc = 2 ]; then
      emit needs-you "NeoSpeak's download needs your GitHub sign-in, the account that got the NeoCortex invite. Say when you want to sign in."
      return "$RC_NEEDS_YOU"
    fi
    [ -n "$dmg" ] || { fail "The NeoSpeak download did not finish."; return 1; }
    install_app_from_dmg "$dmg" "$APP_NAME" "$(apps_dir)" || { fail "NeoSpeak could not be installed."; return 1; }
    step_set_str choices.neospeak "the package's own release, signature checked"
  fi
  app=$(find_app "$APP_NAME")
  step_set_str version "$(app_version "$app")"
  [ -z "${NEOCORTEX_NO_OPEN:-}" ] && open -a "$app"
  step_set opened true
  step_set_str summary "NeoSpeak is in your menu bar. When your Mac asks, allow the microphone and accessibility. Then hold the right Option key, talk, and let go."
  return 0
}

case "${1:-}" in
  check) check ;;
  run) run ;;
  *) echo "usage: $0 check|run" >&2; exit 2 ;;
esac
