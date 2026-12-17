#!/bin/bash
# T3 Code: the real app from its publisher's GitHub releases, the newest stable
# version (or the one release.json pins). The download's checksum must match the
# one GitHub publishes, and the app must carry the publisher's Apple signature
# and notarization before it is put in Applications. Updates are the updater's job.
. "$(dirname "$0")/../lib/common.sh"

REPO="pingdotgg/t3code"

app_ok() { local a; a=$(t3_app) && [ "$(app_team "$a")" = "$T3_TEAM" ]; }
check() { app_ok && t3_cli --version >/dev/null 2>&1; }

# asset_digest <release json> <asset name>: the sha256 GitHub lists for an asset.
asset_digest() {
  printf '%s' "$1" | jeval '((d.assets||[]).find(function(x){return x.name===a[0]})||{}).digest' "$2"
}

# unpacked_app <folder>: the T3 app inside an unpacked download, by the names
# T3 has used (Beta since 0.1.0, Alpha before). Nothing else is installed.
unpacked_app() {
  local n
  for n in "${T3_APP_NAMES[@]}"; do
    [ -d "$1/$n" ] && { echo "$1/$n"; return 0; }
  done
  return 1
}

install_app() {
  local v=$1 rel=$2 arch zip want tmp app dest
  arch=$(mac_arch)
  zip="T3-Code-$v-$arch.zip"
  want=$(asset_digest "$rel" "$zip") || { fail "T3 Code $v has no download for this Mac."; return 1; }
  say "Downloading T3 Code $v."
  fetch "https://github.com/$REPO/releases/download/v$v/$zip" "$NC_DOWNLOADS/$zip" || { fail "The T3 Code download did not finish."; return 1; }
  verify_sha "$NC_DOWNLOADS/$zip" "$want" || { fail "The T3 Code download was damaged, so it was not installed."; return 1; }
  tmp=$(mktemp -d /tmp/neocortex-t3.XXXXXX)
  ditto -x -k "$NC_DOWNLOADS/$zip" "$tmp" || { fail "The T3 Code download could not be opened."; return 1; }
  app=$(unpacked_app "$tmp") || { fail "The T3 Code download holds no T3 Code app, so it was not installed."; return 1; }
  say "Checking T3 Code's signature."
  codesign --verify --deep --strict "$app" >&2 || { fail "T3 Code's signature did not check out, so it was not installed."; return 1; }
  [ "$(app_team "$app")" = "$T3_TEAM" ] || { fail "T3 Code is signed by someone else, so it was not installed."; return 1; }
  spctl --assess --type execute "$app" >&2 || { fail "Apple has not approved this T3 Code download, so it was not installed."; return 1; }
  # Keep the release's own name: 0.1.x lands as "T3 Code (Beta).app", 0.0.x as "(Alpha)".
  dest="$(apps_dir)/$(basename "$app")"
  rm -rf "$dest" && ditto "$app" "$dest" || { fail "T3 Code could not be put in Applications."; return 1; }
  rm -rf "$tmp" "$NC_DOWNLOADS/$zip"
  step_set_str app "$dest"
  step_set_str version "$v"
  step_set_str choices.t3 "official app from the publisher's GitHub releases, checksum, signature and notarization checked"
}

# Only when the app cannot lend its own command line: the same version's standalone build.
install_cli() {
  local v=$1 rel tgz want dir
  t3_app_cli --version >/dev/null 2>&1 && return 0
  rel=$(github_api "repos/$REPO/releases/tags/v$v") || return 1
  tgz="t3-$v-darwin-$(mac_arch).tar.gz"
  want=$(asset_digest "$rel" "$tgz") || return 1
  fetch "https://github.com/$REPO/releases/download/v$v/$tgz" "$NC_DOWNLOADS/$tgz" || return 1
  verify_sha "$NC_DOWNLOADS/$tgz" "$want" || return 1
  dir="$NC_TOOLS/t3"
  rm -rf "$dir" && mkdir -p "$dir" && tar -xzf "$NC_DOWNLOADS/$tgz" -C "$dir" --strip-components 1 || return 1
  rm -f "$NC_DOWNLOADS/$tgz"
}

run() {
  local have_v v rel
  have_v=$(app_ok && app_version "$(t3_app)")
  v=$(pin t3 || true)
  if [ -z "$v" ]; then
    v=$(github_api "repos/$REPO/releases/latest" | jeval 'd.prerelease ? undefined : d.tag_name') \
      || { fail "Could not find the newest T3 Code release. Check the internet connection."; return 1; }
  fi
  v=${v#v}
  rel=$(github_api "repos/$REPO/releases/tags/v$v") || { fail "Could not read the T3 Code $v release."; return 1; }
  if [ -z "$have_v" ]; then
    install_app "$v" "$rel" || return 1
  fi
  install_cli "$(app_version "$(t3_app)")" || { fail "T3 Code's command line did not install."; return 1; }
  step_set_str summary "T3 Code $(app_version "$(t3_app)") is installed."
  return 0
}

case "${1:-}" in
  check) check ;;
  run) run ;;
  *) echo "usage: $0 check|run" >&2; exit 2 ;;
esac
