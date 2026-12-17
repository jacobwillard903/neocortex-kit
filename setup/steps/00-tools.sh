#!/bin/bash
# Tools: git (through Apple's command line tools), Node, Claude Code, Codex, gh.
# Every install here goes into this person's own home folder and asks for no
# Mac password, except Apple's command line tools, which install through
# Apple's own popup. Each choice is recorded in the state file under steps.tools.
. "$(dirname "$0")/../lib/common.sh"

NODE_MIN=22
GH_MIN=2.81     # T3 Code's pull request buttons need gh 2.81 or newer
PATH_MARK="# >>> neocortex >>>"

clt_ok() { xcode-select -p >/dev/null 2>&1 && /usr/bin/git --version >/dev/null 2>&1; }
node_ok() { have node && [ "$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null || echo 0)" -ge "$NODE_MIN" ]; }
claude_ok() { have claude && claude --version >/dev/null 2>&1; }
codex_ok() { have codex && codex --version >/dev/null 2>&1; }
gh_ok() { have gh && version_ge "$(gh --version 2>/dev/null | head -1 | awk '{print $3}')" "$GH_MIN"; }
path_ok() { grep -qF "$PATH_MARK" "$HOME/.zprofile" 2>/dev/null; }

check() { clt_ok && node_ok && claude_ok && codex_ok && gh_ok && path_ok; }

# The first record of how a tool got here wins; a re-run must not overwrite it.
choice() { [ -n "$(step_get "choices.$1")" ] || step_set_str "choices.$1" "$2"; }
ver() { step_set_str "versions.$1" "$2"; }

install_clt() {
  clt_ok && return 0
  say "Installing Apple's command line tools (they bring git)."
  xcode-select --install >/dev/null 2>&1
  choice git "Apple command line tools, through Apple's own install popup"
  emit needs-you "A window from Apple asks to install the command line tools. Click Install and wait for it to finish. It can take 10 minutes."
  wait_until "${NEOCORTEX_WAIT_LONG:-1800}" clt_ok || return "$RC_NEEDS_YOU"
}

install_node() {
  node_ok && { choice node "already installed ($(command -v node))"; return 0; }
  say "Installing Node."
  local arch v tgz sums want dir
  arch=$(mac_arch)
  v=$(pin node || true)
  if [ -z "$v" ]; then
    v=$(curl -fsSL --proto '=https' https://nodejs.org/dist/index.json | jeval \
      '(d.find(function(r){return r.lts && parseInt(r.version.slice(1)) >= a[0]})||{}).version' "$NODE_MIN") || return 1
  fi
  v="v${v#v}"
  tgz="node-$v-darwin-$arch.tar.gz"
  fetch "https://nodejs.org/dist/$v/$tgz" "$NC_DOWNLOADS/$tgz" || return 1
  sums=$(curl -fsSL --proto '=https' "https://nodejs.org/dist/$v/SHASUMS256.txt") || return 1
  want=$(printf '%s\n' "$sums" | awk -v f="$tgz" '$2==f {print $1}')
  [ -n "$want" ] && verify_sha "$NC_DOWNLOADS/$tgz" "$want" || return 1
  dir="$NC_TOOLS/node-$v"
  rm -rf "$dir" && mkdir -p "$dir" && tar -xzf "$NC_DOWNLOADS/$tgz" -C "$dir" --strip-components 1 || return 1
  ln -sfn "$dir" "$NC_TOOLS/node"
  for b in node npm npx; do link_bin "$NC_TOOLS/node/bin/$b"; done
  rm -f "$NC_DOWNLOADS/$tgz"
  hash -r
  node_ok || return 1
  choice node "official build from nodejs.org, checksum checked, in ~/.neocortex/tools/node"
  ver node "$v"
}

install_claude() {
  claude_ok && { choice claude "already installed ($(command -v claude))"; return 0; }
  say "Installing the AI helper tools (1 of 2)."
  curl -fsSL --proto '=https' https://claude.ai/install.sh | bash -s -- $(pin claude-code || true) >&2 || return 1
  hash -r
  claude_ok || return 1
  choice claude "official installer (claude.ai/install.sh) into ~/.local/bin"
  ver claude "$(claude --version 2>/dev/null | awk '{print $1}')"
}

install_codex() {
  codex_ok && { choice codex "already installed ($(command -v codex))"; return 0; }
  say "Installing the AI helper tools (2 of 2)."
  local v gbin; v=$(pin codex || echo latest)
  # Into Node's own global folder (the updater updates it there); a Node this
  # person cannot write to gets a private folder instead, so no password is asked.
  if npm install -g --no-audit --no-fund "@openai/codex@$v" >&2; then
    gbin="$(npm prefix -g)/bin"
    choice codex "official npm package @openai/codex, in Node's own global folder"
  else
    npm install -g --prefix "$NC_TOOLS/npm-global" --no-audit --no-fund "@openai/codex@$v" >&2 || return 1
    gbin="$NC_TOOLS/npm-global/bin"
    choice codex "official npm package @openai/codex, in ~/.neocortex/tools/npm-global"
  fi
  link_bin "$gbin/codex"
  hash -r
  codex_ok || return 1
  ver codex "$(codex --version 2>/dev/null | awk '{print $NF}')"
}

install_gh() {
  gh_ok && { choice gh "already installed ($(command -v gh))"; return 0; }
  say "Installing a code sharing tool."
  local v zip sums want dir garch
  garch=$( [ "$(mac_arch)" = arm64 ] && echo arm64 || echo amd64 )
  v=$(pin gh || true)
  [ -n "$v" ] || v=$(github_api repos/cli/cli/releases/latest | jeval 'd.tag_name') || return 1
  v=${v#v}
  zip="gh_${v}_macOS_${garch}.zip"
  fetch "https://github.com/cli/cli/releases/download/v$v/$zip" "$NC_DOWNLOADS/$zip" || return 1
  sums=$(curl -fsSL --proto '=https' "https://github.com/cli/cli/releases/download/v$v/gh_${v}_checksums.txt") || return 1
  want=$(printf '%s\n' "$sums" | awk -v f="$zip" '$2==f {print $1}')
  [ -n "$want" ] && verify_sha "$NC_DOWNLOADS/$zip" "$want" || return 1
  dir="$NC_TOOLS/gh"
  rm -rf "$dir" "$dir.x" && mkdir -p "$dir.x" && ditto -x -k "$NC_DOWNLOADS/$zip" "$dir.x" || return 1
  mv "$dir.x/gh_${v}_macOS_${garch}" "$dir" && rm -rf "$dir.x" "$NC_DOWNLOADS/$zip"
  link_bin "$dir/bin/gh"
  hash -r
  gh_ok || return 1
  choice gh "official GitHub release zip, checksum checked, in ~/.neocortex/tools/gh"
  ver gh "$v"
}

# New Terminal windows and T3 Code (which reads the login shell) find the tools.
add_path() {
  path_ok && return 0
  {
    printf '\n%s\n' "$PATH_MARK"
    printf '%s\n' 'export PATH="$HOME/.local/bin:$HOME/.neocortex/tools/node/bin:$HOME/.neocortex/tools/npm-global/bin:$PATH"'
    printf '%s\n' "# <<< neocortex <<<"
  } >> "$HOME/.zprofile"
}

run() {
  mkdir -p "$NC_TOOLS" "$NC_BIN" "$NC_DOWNLOADS"
  install_clt || return $?
  install_node || fail "Node did not install." || return 1
  install_claude || fail "One of the AI helper tools did not install." || return 1
  install_codex || fail "One of the AI helper tools did not install." || return 1
  install_gh || fail "The code sharing tool did not install." || return 1
  add_path
  step_set_str summary "Your tools are installed."
  return 0
}

case "${1:-}" in
  check) check ;;
  run) run ;;
  *) echo "usage: $0 check|run" >&2; exit 2 ;;
esac
