#!/bin/bash
# Tailscale and the phone: a private network between this Mac and the person's
# phone (the normal free Tailscale account), so T3 Code works on the phone from
# anywhere. In order, each part skipped when it is already true:
#   1. Tailscale for Mac (the official standalone app; checksum, signature and
#      notarization checked), turned on and signed in.
#   2. Tailscale on the phone, signed in to the same account (a QR code opens
#      the download page).
#   3. T3 Code reachable on the private network: over HTTPS through Tailscale
#      Serve when the account allows HTTPS certificates (one click in the
#      Tailscale admin page), else T3's own Network access switch.
#   4. The phone paired with T3 Code (a QR code with a one-time pairing link).
# Set NEOCORTEX_TAILSCALE_HTTP=1 to skip asking for HTTPS and use plain http.
. "$(dirname "$0")/../lib/common.sh"

TS_APP_NAME="Tailscale.app"
TS_TEAM="W5364U7YZB"            # Tailscale Inc.'s Apple signing team
PAIR_LABEL="NeoCortex phone"
PHONE_PAGE="https://tailscale.com/download"
DNS_PAGE="https://login.tailscale.com/admin/dns"
QR_PHONE_APP="$NC_HOME/qr/tailscale-phone.png"
QR_PAIR="$NC_PRIVATE/t3-phone-pairing.png"

ts() {
  local app
  if app=$(find_app "$TS_APP_NAME"); then "$app/Contents/MacOS/Tailscale" "$@"
  elif have tailscale; then tailscale "$@"
  else return 127; fi
}
ts_status() { ts status --json 2>/dev/null; }
ts_installed() { find_app "$TS_APP_NAME" >/dev/null || have tailscale; }
ts_running() { ts_status | jeval 'd.BackendState==="Running" ? "yes" : undefined' >/dev/null 2>&1; }
ts_phone() {
  ts_status | jeval 'Object.keys(d.Peer||{}).some(function(k){var o=(d.Peer[k].OS||"").toLowerCase(); return o==="ios"||o==="android"}) ? "yes" : undefined' >/dev/null 2>&1
}
ts_https() { ts_status | jeval '(d.CertDomains||[]).length ? "yes" : undefined' >/dev/null 2>&1; }
ts_dns() { ts_status | jeval 'd && d.Self && (d.Self.DNSName||"").replace(/\.$/,"") || undefined' 2>/dev/null; }
ts_ip() { ts_status | jeval 'd && d.Self && (d.Self.TailscaleIPs||[]).filter(function(x){return x.indexOf(":")<0})[0] || undefined' 2>/dev/null; }

t3_port() { json get "$NC_T3_HOME/userdata/server-runtime.json" port 2>/dev/null; }
serve_ok() {
  local port; port=$(t3_port) || return 1
  ts serve status --json 2>/dev/null | jeval 'JSON.stringify(d).indexOf("127.0.0.1:" + a[0]) >= 0 ? "yes" : undefined' "$port" >/dev/null 2>&1
}
exposed_ok() {
  [ "$(json get "$NC_T3_HOME/userdata/desktop-settings.json" serverExposureMode 2>/dev/null)" = network-accessible ]
}
t3_reachable() { serve_ok || exposed_ok; }

# Where the phone reaches T3: the HTTPS name when Serve carries it, else the private IP.
t3_phone_url() {
  if serve_ok; then echo "https://$(ts_dns)"
  else echo "http://$(ts_ip):$(t3_port)"; fi
}

phone_paired() {
  t3_cli auth session list --json 2>/dev/null | jeval \
    '(d||[]).some(function(s){var c=s.client||{}; return c.label===a[0] || c.deviceType==="mobile"}) ? "yes" : undefined' "$PAIR_LABEL" >/dev/null 2>&1
}

check() { ts_installed && ts_running && ts_phone && t3_reachable && phone_paired; }

install_mac_app() {
  ts_installed && return 0
  local v zip want tmp app dest
  v=$(pin tailscale || true)
  [ -n "$v" ] || v=$(curl -fsSL --proto '=https' 'https://pkgs.tailscale.com/stable/?mode=json' | jeval 'd.MacZipsVersion') \
    || { fail "Could not find the newest Tailscale. Check the internet connection."; return 1; }
  zip="Tailscale-$v-macos.zip"
  say "Downloading Tailscale."
  fetch "https://pkgs.tailscale.com/stable/$zip" "$NC_DOWNLOADS/$zip" || { fail "The Tailscale download did not finish."; return 1; }
  want=$(curl -fsSL --proto '=https' "https://pkgs.tailscale.com/stable/$zip.sha256") || { fail "Could not check the Tailscale download."; return 1; }
  verify_sha "$NC_DOWNLOADS/$zip" "$want" || { fail "The Tailscale download was damaged, so it was not installed."; return 1; }
  tmp=$(mktemp -d /tmp/neocortex-ts.XXXXXX)
  ditto -x -k "$NC_DOWNLOADS/$zip" "$tmp" || { fail "The Tailscale download could not be opened."; return 1; }
  app="$tmp/$TS_APP_NAME"
  codesign --verify --deep --strict "$app" >&2 && [ "$(app_team "$app")" = "$TS_TEAM" ] && spctl --assess --type execute "$app" >&2 \
    || { fail "Tailscale's signature did not check out, so it was not installed."; return 1; }
  # Tailscale's network setting only works from the main Applications folder.
  dest="${NEOCORTEX_APPS_DIR:-/Applications}"
  if [ -w "$dest" ]; then
    ditto "$app" "$dest/$TS_APP_NAME" || { fail "Tailscale could not be put in Applications."; return 1; }
  else
    emit needs-you "Your Mac asks for its password once, to put Tailscale in Applications. Type it in the Mac's own window."
    NC_SRC="$app" NC_DEST="$dest/$TS_APP_NAME" osascript -e 'do shell script "/usr/bin/ditto " & quoted form of (system attribute "NC_SRC") & " " & quoted form of (system attribute "NC_DEST") with administrator privileges' >&2 \
      || { emit needs-you "Tailscale needs your Mac password once to go in Applications. Say when you are ready to try again."; return "$RC_NEEDS_YOU"; }
  fi
  rm -rf "$tmp" "$NC_DOWNLOADS/$zip"
  step_set_str version "$v"
  step_set_str choices.tailscale "official standalone app from pkgs.tailscale.com, checksum, signature and notarization checked"
}

sign_in_mac() {
  ts_running && return 0
  local app logf url pid
  if app=$(find_app "$TS_APP_NAME") && [ -z "${NEOCORTEX_NO_OPEN:-}" ]; then
    open -a "$app"
    emit needs-you "Tailscale opened. If your Mac asks to add a VPN setting or to allow a system extension, click Allow (System Settings, Privacy and Security)."
    wait_until 60 ts status
  fi
  logf=$(mktemp /tmp/neocortex-ts-login.XXXXXX)
  ts login > "$logf" 2>&1 &
  pid=$!
  wait_until 30 grep -q 'https://' "$logf"
  url=$(grep -o 'https://[^ ]*' "$logf" | head -1)
  if [ -n "$url" ]; then
    [ -z "${NEOCORTEX_NO_OPEN:-}" ] && open "$url"
    emit needs-you "A Tailscale sign-in page opened. Make a free account or sign in (Google or Apple works), then come back." "" "$url"
  fi
  wait_until "$NC_WAIT" ts_running; local ok=$?
  kill "$pid" 2>/dev/null; rm -f "$logf"
  [ $ok = 0 ] || { emit needs-you "Tailscale is not signed in yet. Say when you are done and I check again."; return "$RC_NEEDS_YOU"; }
}

phone_app() {
  ts_phone && return 0
  [ -f "$QR_PHONE_APP" ] || NC_QR_TEXT="$PHONE_PAGE" qr_png "$QR_PHONE_APP" || { fail "Could not make the phone code."; return 1; }
  emit needs-you "On your phone, scan this code with the camera to get Tailscale. Open it and sign in with the same account you just used on the Mac." "$QR_PHONE_APP" "$PHONE_PAGE"
  wait_until "$NC_WAIT" ts_phone || { emit needs-you "Your phone is not on Tailscale yet. Say when it is signed in."; return "$RC_NEEDS_YOU"; }
}

reach_t3() {
  t3_reachable && return 0
  t3_up || { fail "T3 Code is not running. Open it and try again."; return 1; }
  if [ -z "${NEOCORTEX_TAILSCALE_HTTP:-}" ] && ! ts_https; then
    [ -z "${NEOCORTEX_NO_OPEN:-}" ] && open "$DNS_PAGE"
    emit needs-you "One click for a secure phone link: on the Tailscale page that opened, find HTTPS Certificates and click Enable." "" "$DNS_PAGE"
    wait_until "$NC_WAIT" ts_https || { emit needs-you "HTTPS is not on yet. Say when you clicked Enable."; return "$RC_NEEDS_YOU"; }
  fi
  if ts_https && [ -z "${NEOCORTEX_TAILSCALE_HTTP:-}" ]; then
    say "Connecting T3 Code to your private network."
    ts serve --bg --https=443 "http://127.0.0.1:$(t3_port)" >&2 || { fail "Tailscale could not share T3 Code."; return 1; }
    step_set_str access "https"
  else
    emit needs-you "In T3 Code, open Settings, then Connections, and turn on Network access."
    wait_until "$NC_WAIT" exposed_ok || { emit needs-you "Network access is still off in T3 Code. Say when it is on."; return "$RC_NEEDS_YOU"; }
    step_set_str access "http"
  fi
}

pair_phone() {
  phone_paired && { rm -f "$QR_PAIR"; return 0; }
  local out code
  mkdir -p "$NC_PRIVATE"; chmod 700 "$NC_PRIVATE"
  # A fresh one-time link each run; the old picture is replaced, never reused.
  out=$(t3_cli pair --ttl 30m --label "$PAIR_LABEL" 2>/dev/null) || { fail "T3 Code could not make a pairing code."; return 1; }
  # The pairing link ends in "#token=<code>"; keep only the code.
  code=$(printf '%s\n' "$out" | sed -n 's/.*#token=//p' | head -1 | tr -cd '[:alnum:]_-'); out=""
  [ -n "$code" ] || { fail "T3 Code did not give a pairing code."; return 1; }
  ( umask 077; NC_QR_TEXT="$(t3_phone_url)/pair#token=$code" qr_png "$QR_PAIR" ) || { fail "Could not make the pairing code picture."; return 1; }
  code=""
  emit needs-you "On your phone, scan this code with the camera. T3 Code opens in the browser, signed in. Then tap Share and Add to Home Screen." "$QR_PAIR"
  if wait_until "$NC_WAIT" phone_paired; then rm -f "$QR_PAIR"; return 0; fi
  emit needs-you "The phone is not paired yet. Say when you scanned the code, or ask for a new one."
  return "$RC_NEEDS_YOU"
}

run() {
  mkdir -p "$NC_DOWNLOADS"
  install_mac_app || return $?
  sign_in_mac || return $?
  phone_app || return $?
  reach_t3 || return $?
  pair_phone || return $?
  step_set_str phoneUrl "$(t3_phone_url)"
  step_set_str summary "Your phone is connected. Open T3 Code from its Home Screen icon anywhere."
  return 0
}

case "${1:-}" in
  check) check ;;
  run) run ;;
  *) echo "usage: $0 check|run" >&2; exit 2 ;;
esac
