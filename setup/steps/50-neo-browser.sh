#!/bin/bash
# Neo Browser: agents browse websites in real Google Chrome: one agent Chrome, one
# window, every agent a tab, signed in once and staying signed in. In order, each part skipped when it is
# already true:
#   1. Google Chrome is installed (the person installs it if not).
#   2. The Neo Browser tool is installed and the `neo-browser` command is linked.
#   3. Its settings point at this NeoCortex folder and the hat list from NeoVault.
#   4. Both agent apps (claude and codex on this Mac) get the browser tool.
#   5. Each hat's Google account is signed in to the agent Chrome, once, by the person.
# Never the person's everyday Chrome folder. Nothing here prints a password.
. "$(dirname "$0")/../lib/common.sh"

NB_KIT="$NC_KIT/neo-browser"
NB_HOME="$NC_HOME/neo-browser"
NB_CONFIG="$NB_HOME/config.json"
NB="$NC_BIN/neo-browser"
NB_MCP="$NB_KIT/bin/neo-browser-mcp"
CHROME_APP="/Applications/Google Chrome.app"
CHROME_PAGE="https://www.google.com/chrome/"

chrome_ok() { [ -x "$CHROME_APP/Contents/MacOS/Google Chrome" ]; }
# The browser driver (patchright-core) and the human mouse paths (ghost-cursor), from package.json.
packages_ok() { [ -d "$NB_KIT/node_modules/patchright-core" ] && [ -d "$NB_KIT/node_modules/ghost-cursor" ]; }
installed() { [ -x "$NB" ] && packages_ok && [ -f "$NB_CONFIG" ]; }
claude_ok() { ! have claude || claude mcp get neo-browser >/dev/null 2>&1; }
codex_ok() { ! have codex || codex mcp get neo-browser >/dev/null 2>&1; }
# Hats whose Google account is not signed in to the agent Chrome yet, one id per line (asks Google
# in a background tab). A hat with no account on file counts once any Google account is signed in.
unsigned() { "$NB" accounts --json 2>/dev/null | jeval '((x)=>{const any=(x.others||[]).some(o=>o.signedIn)||(x.hats||[]).some(h=>h.state==="signed in");return (x.hats||[]).filter(h=>h.account?h.state!=="signed in":!any).map(h=>h.hat).join("\n")})(d||{})'; }
default_hat() { "$NB" hats 2>/dev/null | sed -n 's/.*everything else -> //p'; }
default_signed() { local d; d=$(default_hat); [ -n "$d" ] && ! unsigned | grep -qx "$d"; }

check() { chrome_ok && installed && claude_ok && codex_ok && default_signed; }

need_chrome() {
  chrome_ok && return 0
  emit needs-you "Neo Browser uses Google Chrome. Install it from this page, open it once, then say done." "" "$CHROME_PAGE"
  return "$RC_NEEDS_YOU"
}

install_tool() {
  if ! packages_ok; then
    say "Installing Neo Browser, the browser your agents use."
    (cd "$NB_KIT" && npm install --omit=dev --no-audit --no-fund >&2) \
      || { fail "Neo Browser did not install. The details are in the setup log."; return 1; }
  fi
  mkdir -p "$NC_BIN"
  ln -sfn "$NB_KIT/bin/neo-browser" "$NB"
  chmod +x "$NB_KIT/bin/neo-browser" "$NB_MCP"
}

write_config() {
  [ -f "$NB_CONFIG" ] && return 0
  mkdir -p "$NB_HOME"
  # The hats come from NeoVault's hat list. Until it exists there is one hat, "me".
  cat > "$NB_CONFIG" <<EOF
{
  "home": $(jstr "$NC_ESTATE"),
  "hatsFile": $(jstr "$NC_HOME/neovault/hats.json"),
  "defaultHat": "me",
  "hats": [{ "id": "me" }],
  "walls": {}
}
EOF
}

register() {
  if have claude && ! claude mcp get neo-browser >/dev/null 2>&1; then
    claude mcp add -s user neo-browser -- "$NB_MCP" >&2 || { fail "One of your AI agent apps did not take the browser tool. The details are in the setup log."; return 1; }
  fi
  if have codex && ! codex mcp get neo-browser >/dev/null 2>&1; then
    codex mcp add neo-browser -- "$NB_MCP" >&2 || { fail "One of your AI agent apps did not take the browser tool. The details are in the setup log."; return 1; }
  fi
}

# One Google sign-in per hat, by the person, each in a tab of the agent Chrome's one window.
sign_in() {
  local list hat names=""
  list=$(unsigned)
  [ -z "$list" ] && return 0
  for hat in $list; do
    "$NB" signin --as "$hat" >&2 || true
    names="$names${names:+, }$hat"
  done
  step_set_str waitingOn "$names"
  if default_signed; then
    emit running "Google sign-in tabs are open in the agent Chrome (its Dock icon) for these hats: $names. Sign each one in when you are ready. You only do this once."
    return 0
  fi
  emit needs-you "The agent Chrome (its Dock icon) has a Google sign-in tab for each hat: $names. In each tab, sign in to that hat's Google account; if Chrome offers to sign in to Chrome itself, say no. You only do this once. Then say done."
  return "$RC_NEEDS_YOU"
}

run() {
  need_chrome || return $?
  install_tool || return $?
  write_config || return $?
  register || return $?
  sign_in || return $?
  step_set_str version "$(json get "$NB_KIT/package.json" version)"
  step_set_str summary "Agents browse websites as tabs in one agent Chrome window, already signed in."
  return 0
}

case "${1:-}" in
  check) check ;;
  run) run ;;
  *) echo "usage: $0 check|run" >&2; exit 2 ;;
esac
