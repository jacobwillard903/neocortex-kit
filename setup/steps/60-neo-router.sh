#!/bin/bash
# Neo Router: one place for the person's AI plan logins, so every chat uses them
# and the menu bar shows how much of each plan is left. Installs the app from
# the package's release, opens it, and waits while the person signs in to each
# AI account once (the app's own welcome walks them through it).
. "$(dirname "$0")/../lib/common.sh"

APP_NAME="Neo Router.app"

router_status() { local a; a=$(find_app "$APP_NAME") && "$a/Contents/MacOS/NeoRouter" --status 2>/dev/null; }
router_ready() { router_status | grep -q '^pass Accounts'; }

check() { find_app "$APP_NAME" >/dev/null && router_ready; }

run() {
  local dmg rc app
  if ! find_app "$APP_NAME" >/dev/null; then
    say "Getting Neo Router."
    dmg=$(get_release_dmg neo-router neocortex-starter/neo-router 'Neo-Router-*.dmg'); rc=$?
    if [ $rc = 2 ]; then
      emit needs-you "Neo Router's download needs your GitHub sign-in, the account that got the NeoCortex invite. Say when you want to sign in."
      return "$RC_NEEDS_YOU"
    fi
    [ -n "$dmg" ] || { fail "The Neo Router download did not finish."; return 1; }
    install_app_from_dmg "$dmg" "$APP_NAME" "$(apps_dir)" || { fail "Neo Router could not be installed."; return 1; }
    step_set_str choices.neo-router "the package's own release, signature checked"
  fi
  app=$(find_app "$APP_NAME")
  step_set_str version "$(app_version "$app")"
  router_ready && { step_set_str summary "Neo Router is running with your accounts."; return 0; }
  [ -z "${NEOCORTEX_NO_OPEN:-}" ] && open -a "$app"
  emit needs-you "Neo Router opened. Follow its welcome: start the router, then sign in to each AI account you use. Each one signs in once. Say done when your accounts show up."
  wait_until "$NC_WAIT" router_ready || { emit needs-you "No account is signed in to Neo Router yet. Say when you are done."; return "$RC_NEEDS_YOU"; }
  step_set_str summary "Neo Router is running with your accounts."
  return 0
}

case "${1:-}" in
  check) check ;;
  run) run ;;
  *) echo "usage: $0 check|run" >&2; exit 2 ;;
esac
