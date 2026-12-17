#!/bin/bash
# NeoVault: the person's own password vault, on this Mac only. In order, each
# part skipped when it is already true:
#   1. The vault server (an unchanged open source server at a pinned version),
#      running in the background, plus a nightly locked backup to iCloud Drive.
#   2. One vault folder per hat (from hats.json) and one read-only robot
#      account per hat, so an agent in one folder cannot open another's logins.
#   3. The import page: every saved password from the browsers on this Mac,
#      Apple Passwords and other password managers, sorted into hats, confirmed
#      by the person. Export files are erased after.
#   4. Phone and Chrome autofill through the free Bitwarden apps, over the
#      private Tailscale link when it has HTTPS.
# Secrets stay in the Keychain. Nothing here prints a password.
. "$(dirname "$0")/../lib/common.sh"

NV_KIT="$NC_KIT/neovault"
NV_HOME="${NEOVAULT_HOME:-$NC_HOME/neovault}"
NV="$NC_BIN/neovault"
HATS="$NV_HOME/hats.json"
PORT="${NEOVAULT_PORT:-8222}"
APP_PAGE="https://bitwarden.com/download/"
QR_APP="$NC_HOME/qr/bitwarden-phone.png"

ready() { [ -x "$NV" ] && "$NV" status 2>/dev/null | jeval 'd.ready ? "yes" : undefined' >/dev/null 2>&1; }
check() { ready && [ -n "$(step_get imported)" ]; }

install_server() {
  say "Setting up NeoVault, a password vault that lives only on this Mac."
  NEOVAULT_HOME="$NV_HOME" NEOVAULT_PORT="$PORT" bash "$NV_KIT/scripts/install.sh" >&2 \
    || { fail "The vault server did not start. The log is in ~/Library/Logs/neocortex."; return 1; }
  step_set_str version "$(json get "$NV_KIT/pins.json" vaultwarden.version)"
}

make_hats() {
  [ -f "$HATS" ] || cp "$NV_KIT/hats.example.json" "$HATS"
  say "Making a vault folder and a read-only robot for each hat."
  NEOVAULT_HOME="$NV_HOME" "$NV" init --hats "$HATS" --root "$NC_ESTATE" >&2 \
    || { fail "The vault folders could not be made."; return 1; }
}

# The import page waits for the person. The step records that it ran.
import_logins() {
  [ -n "$(step_get imported)" ] && return 0
  local out pid url i
  out=$(mktemp /tmp/neovault-import.XXXXXX)
  NEOVAULT_HOME="$NV_HOME" "$NV" import >"$out" 2>>"$NC_LOGS/neovault-import.log" &
  pid=$!
  for i in $(seq 1 60); do
    url=$(head -1 "$out" 2>/dev/null | jeval 'd.page' 2>/dev/null) && [ -n "$url" ] && break
    sleep 1
  done
  [ -n "$url" ] || { kill "$pid" 2>/dev/null; rm -f "$out"; fail "The import page did not open."; return 1; }
  emit needs-you "Open this page. It lists the passwords saved on this Mac and which hat each goes to. Fix any hat, then press Import. If your Mac asks to allow access to saved browser passwords, click Always Allow." "" "$url"
  wait "$pid"
  local rc=$?
  local result; result=$(sed -n 2p "$out")
  rm -f "$out"
  [ $rc = 0 ] || { emit needs-you "The import was not finished. Say when you want the page again."; return "$RC_NEEDS_YOU"; }
  step_set_str imported "$(now_iso)"
  step_set imports "$result"
}

# Phone and Chrome autofill: the Bitwarden apps need HTTPS, which Tailscale gives.
phone_link() {
  have tailscale || return 0
  local dns
  dns=$(tailscale status --json 2>/dev/null | jeval '(d.CertDomains||[])[0]') || return 0
  [ -n "$dns" ] || return 0
  tailscale serve --bg --https="$PORT" "http://127.0.0.1:$PORT" >&2 || return 0
  if ! grep -q "^DOMAIN=https://$dns:$PORT$" "$NV_HOME/vaultwarden.env"; then
    sed -i '' "s#^DOMAIN=.*#DOMAIN=https://$dns:$PORT#" "$NV_HOME/vaultwarden.env"
    launchctl kickstart -k "gui/$(id -u)/com.neocortex.neovault" >/dev/null 2>&1
  fi
  step_set_str phoneUrl "https://$dns:$PORT"
  [ -f "$QR_APP" ] || NC_QR_TEXT="$APP_PAGE" qr_png "$QR_APP" || true
  emit running "For autofill on your phone and in Chrome, get the free Bitwarden app, choose self-hosted, and use the server https://$dns:$PORT. Your vault email and passphrase show in a Mac window when you ask for them." "$QR_APP" "$APP_PAGE"
}

run() {
  install_server || return $?
  make_hats || return $?
  import_logins || return $?
  phone_link
  step_set_str summary "Your passwords are in NeoVault on this Mac. Agents sign in to websites for you without seeing a password."
  return 0
}

case "${1:-}" in
  check) check ;;
  run) run ;;
  *) echo "usage: $0 check|run" >&2; exit 2 ;;
esac
