# Shared helpers for setup.sh and every step script. Sourced, never run.
# Works with the bash 3.2 every Mac ships, before any other tool is installed.

NC_SETUP_DIR="${NC_SETUP_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
NC_KIT="${NC_KIT:-$(cd "$NC_SETUP_DIR/.." && pwd)}"
NC_HOME="${NEOCORTEX_HOME:-$HOME/.neocortex}"
NC_STATE="$NC_HOME/setup-state.json"
NC_TOOLS="$NC_HOME/tools"
NC_DOWNLOADS="$NC_HOME/downloads"
NC_PRIVATE="$NC_HOME/private"
NC_LOGS="$NC_HOME/logs"
NC_BIN="$HOME/.local/bin"
NC_ESTATE="${NEOCORTEX_ESTATE:-$HOME/NeoCortex}"
NC_T3_HOME="${T3CODE_HOME:-$HOME/.t3}"
NC_WAIT="${NEOCORTEX_WAIT:-240}"
NC_STEP="${NC_STEP:-setup}"
# A step script knows its own name from its file name (steps/NN-<name>.sh).
case "$0" in */steps/[0-9][0-9]-*.sh) NC_STEP=$(basename "$0" .sh); NC_STEP=${NC_STEP#*-} ;; esac
NC_JSON_MODE="${NC_JSON_MODE:-0}"

# Exit codes a step's `run` uses. setup.sh reads them.
RC_DONE=0; RC_FAILED=1; RC_NEEDS_YOU=3; RC_UNAVAILABLE=4

export PATH="$NC_BIN:$NC_TOOLS/node/bin:$NC_TOOLS/npm-global/bin:$PATH"

# ---- events -----------------------------------------------------------------

# A JSON string literal for $1.
jstr() {
  local s=$1
  s=${s//\\/\\\\}; s=${s//\"/\\\"}
  s=${s//$'\n'/\\n}; s=${s//$'\r'/}; s=${s//$'\t'/ }
  printf '"%s"' "$s"
}

# emit <state> <message> [image] [url]
# One event. JSON mode: one line on the original stdout (fd 3). Otherwise a
# plain line. `image` is a picture to show (a QR code); `url` is a page to open.
emit() {
  local state=$1 msg=$2 image=${3:-} url=${4:-} out
  if [ "$NC_JSON_MODE" = 1 ]; then
    out="{\"step\":$(jstr "$NC_STEP"),\"state\":$(jstr "$state"),\"message\":$(jstr "$msg")"
    [ -n "$image" ] && out="$out,\"image\":$(jstr "$image")"
    [ -n "$url" ] && out="$out,\"url\":$(jstr "$url")"
    out="$out}"
  else
    out="[$NC_STEP] $state: $msg"
    [ -n "$image" ] && out="$out (picture: $image)"
    [ -n "$url" ] && out="$out (page: $url)"
  fi
  if { true >&3; } 2>/dev/null; then printf '%s\n' "$out" >&3; else printf '%s\n' "$out"; fi
}

say() { emit running "$1"; }
log() { printf '%s %s\n' "$(date '+%H:%M:%S')" "$*" >&2; }
# fail <message>: what went wrong, in plain words, for setup.sh's failed event.
fail() { step_set_str error "$1"; return 1; }

# ---- the state file ---------------------------------------------------------

json() { osascript -l JavaScript "$NC_SETUP_DIR/lib/json.js" "$@"; }
# jeval <expr> [args...]: json eval over JSON read from stdin (any size).
jeval() {
  local f rc; f=$(mktemp "${TMPDIR:-/tmp}/neocortex-json.XXXXXX")
  cat > "$f"
  NC_JSON_FILE="$f" json eval "$@"; rc=$?
  rm -f "$f"; return $rc
}
state_get() { [ -f "$NC_STATE" ] && json get "$NC_STATE" "$1" 2>/dev/null; }
state_set() { mkdir -p "$NC_HOME"; json set "$NC_STATE" "$1" "$2"; }
state_set_str() { state_set "$1" "$(jstr "$2")"; }
step_set() { state_set "steps.$NC_STEP.$1" "$2"; }
step_set_str() { state_set_str "steps.$NC_STEP.$1" "$2"; }
step_get() { state_get "steps.$NC_STEP.$1"; }
now_iso() { date -u +%Y-%m-%dT%H:%M:%SZ; }

# ---- small tools ------------------------------------------------------------

have() { command -v "$1" >/dev/null 2>&1; }
uuid() { uuidgen | tr 'A-Z' 'a-z'; }
mac_arch() { [ "$(uname -m)" = arm64 ] && echo arm64 || echo x64; }

# version_ge <a> <b>: true when version a >= b (numbers only, v prefix ok).
version_ge() {
  local a=${1#v} b=${2#v} i x y
  for i in 1 2 3 4; do
    x=$(printf '%s' "$a" | cut -d. -f"$i" | tr -cd '0-9'); y=$(printf '%s' "$b" | cut -d. -f"$i" | tr -cd '0-9')
    x=${x:-0}; y=${y:-0}
    [ "$x" -gt "$y" ] && return 0
    [ "$x" -lt "$y" ] && return 1
  done
  return 0
}

# wait_until <seconds> <command...>: poll every 3 seconds until the command succeeds.
wait_until() {
  local limit=$1 start; shift
  start=$(date +%s)
  while :; do
    "$@" >/dev/null 2>&1 && return 0
    [ $(( $(date +%s) - start )) -ge "$limit" ] && return 1
    sleep 3
  done
}

# Where apps go: /Applications when this person may write there, else ~/Applications.
apps_dir() {
  if [ -n "${NEOCORTEX_APPS_DIR:-}" ]; then echo "$NEOCORTEX_APPS_DIR"
  elif [ -w /Applications ]; then echo /Applications
  else mkdir -p "$HOME/Applications"; echo "$HOME/Applications"; fi
}

# find_app <Name.app>: print the installed path, or fail.
# With NEOCORTEX_APPS_DIR set (tests), only that folder counts.
find_app() {
  local d
  for d in ${NEOCORTEX_APPS_DIR:-/Applications "$HOME/Applications"}; do
    [ -d "$d/$1" ] && { echo "$d/$1"; return 0; }
  done
  return 1
}

app_version() { defaults read "$1/Contents/Info.plist" CFBundleShortVersionString 2>/dev/null; }
app_team() { codesign -dv "$1" 2>&1 | sed -n 's/^TeamIdentifier=//p'; }

# link_bin <target> [name]: put a command on PATH through ~/.local/bin.
link_bin() { mkdir -p "$NC_BIN"; ln -sf "$1" "$NC_BIN/${2:-$(basename "$1")}"; }

# ---- downloads --------------------------------------------------------------

# fetch <url> <dest>: download over HTTPS, following redirects, with retries.
fetch() {
  mkdir -p "$(dirname "$2")"
  curl -fsSL --proto '=https' --retry 3 --retry-delay 2 -o "$2.part" "$1" && mv "$2.part" "$2"
}

sha256_of() { shasum -a 256 "$1" | awk '{print $1}'; }

# verify_sha <file> <expected>: fail and delete the file when the checksum differs.
verify_sha() {
  local got; got=$(sha256_of "$1")
  if [ "$got" != "${2#sha256:}" ]; then
    log "checksum mismatch for $1: got $got want $2"
    rm -f "$1"; return 1
  fi
}

# github_api <path>: the GitHub API, through gh when it is signed in (no rate limit).
github_api() {
  if have gh && gh auth status >/dev/null 2>&1; then gh api "$1"
  else curl -fsSL --proto '=https' -H 'Accept: application/vnd.github+json' "https://api.github.com/$1"; fi
}

# pin <piece>: the version release.json (the updater's known-good set) asks for, if any.
pin() {
  local f="$NC_SETUP_DIR/release.json"
  [ -f "$f" ] || return 1
  jeval '(function(p){return p && typeof p==="object" ? (p.version || undefined) : (p || undefined)})((d.pieces||d)[a[0]])' "$1" < "$f" 2>/dev/null
}

# A disk image from one of the package's own app releases (repo and file name
# from release.json when it names them): a copy the Mac app dropped in
# ~/.neocortex/downloads wins, else gh from the invite-only release repo.
# get_release_dmg <piece> <default repo> <file glob> -> prints the local path.
# Returns 2 when gh is not signed in to an account that can see the repo.
get_release_dmg() {
  local piece=$1 repo=$2 pattern=$3 v asset f rel="$NC_SETUP_DIR/release.json"
  if [ -f "$rel" ]; then
    repo=$(jeval '((d.pieces||{})[a[0]]||{}).repo || undefined' "$piece" < "$rel" 2>/dev/null || echo "$repo")
    asset=$(jeval '((d.pieces||{})[a[0]]||{}).asset || undefined' "$piece" < "$rel" 2>/dev/null)
  fi
  v=$(pin "$piece" || true)
  [ -n "$asset" ] && [ -n "$v" ] && pattern=${asset//\{version\}/$v}
  mkdir -p "$NC_DOWNLOADS"
  f=$(ls -t "$NC_DOWNLOADS"/$pattern 2>/dev/null | head -1)
  [ -n "$f" ] && { echo "$f"; return 0; }
  have gh && gh auth status >/dev/null 2>&1 || return 2
  gh release download ${v:+"v$v"} -R "$repo" -p "$pattern" -D "$NC_DOWNLOADS" --clobber >&2 || return 1
  f=$(ls -t "$NC_DOWNLOADS"/$pattern 2>/dev/null | head -1)
  [ -n "$f" ] && echo "$f"
}

# install_app_from_dmg <dmg> <Name.app> <dest dir>: copy the app out of a disk image.
install_app_from_dmg() {
  local dmg=$1 name=$2 dest=$3 mnt rc=0
  mnt=$(mktemp -d /tmp/neocortex-dmg.XXXXXX)
  hdiutil attach -nobrowse -readonly -mountpoint "$mnt" "$dmg" >&2 || { rmdir "$mnt"; return 1; }
  if [ -d "$mnt/$name" ]; then
    rm -rf "$dest/$name.new" && ditto "$mnt/$name" "$dest/$name.new" || rc=1
    # Our own apps carry no Apple Developer ID. The signature must still hold
    # before the download mark is lifted, so the app opens without a warning.
    if [ $rc = 0 ] && codesign --verify --deep --strict "$dest/$name.new" >&2; then
      xattr -dr com.apple.quarantine "$dest/$name.new" 2>/dev/null
      rm -rf "$dest/$name" && mv "$dest/$name.new" "$dest/$name" || rc=1
    else
      log "$name failed its signature check"; rm -rf "$dest/$name.new"; rc=1
    fi
  else
    log "$name is not inside $dmg"; rc=1
  fi
  hdiutil detach "$mnt" -quiet >&2 || hdiutil detach "$mnt" -force -quiet >&2
  rmdir "$mnt" 2>/dev/null
  return $rc
}

# qr_png <file>: draw the text in $NC_QR_TEXT as a QR code picture (the text
# rides in the environment so a pairing link never shows in a process list).
qr_png() {
  local lib="$NC_TOOLS/qr"
  if [ ! -d "$lib/node_modules/qrcode" ]; then
    mkdir -p "$lib"
    npm install --prefix "$lib" --no-audit --no-fund --silent qrcode@1.5.4 >&2 || return 1
  fi
  mkdir -p "$(dirname "$1")"
  NODE_PATH="$lib/node_modules" node -e '
    require("qrcode").toFile(process.argv[1], process.env.NC_QR_TEXT, { width: 512, margin: 2 }, (e) => process.exit(e ? 1 : 0));
  ' "$1"
}

# ---- T3 ---------------------------------------------------------------------

# T3 0.1.0 renamed the app from Alpha to Beta (2026-10-16); the old names stay
# for Macs not moved yet. Same list as update/pieces/t3.py. Never the nightly build.
T3_APP_NAMES=("T3 Code (Beta).app" "T3 Code (Alpha).app" "T3 Code.app")
T3_TEAM="ARK85ZXQ4Z"   # the T3 Code publisher's Apple signing team

# The T3 command line. The app carries its own (run through the app in Node
# mode), so it always matches the app's version and data. If a later app turns
# that off, the same version's standalone build in ~/.neocortex/tools/t3 is used.
t3_app() {
  local n
  for n in "${T3_APP_NAMES[@]}"; do find_app "$n" && return 0; done
  return 1
}
# t3_exe <app>: the program inside the app (its name follows the app's name).
t3_exe() {
  local e; e=$(defaults read "$1/Contents/Info.plist" CFBundleExecutable 2>/dev/null)
  echo "$1/Contents/MacOS/${e:-$(basename "$1" .app)}"
}
# t3_desktop_running: the T3 app itself is open on this Mac.
t3_desktop_running() {
  local a re; a=$(t3_app) || return 1
  # pgrep never counts itself; the app name's ( ) must be escaped for its pattern.
  re=$(printf '%s' "$a/Contents/MacOS/" | sed 's/[][\.*^$()+?{}|]/\\&/g')
  pgrep -f "$re" >/dev/null 2>&1
}
t3_app_cli() {
  local app; app=$(t3_app) || return 127
  ELECTRON_RUN_AS_NODE=1 "$(t3_exe "$app")" \
    "$app/Contents/Resources/app.asar/apps/server/dist/bin.mjs" "$@" 2> >(grep -v 'Node.js environment variables are disabled' >&2)
}
T3_CLI_MODE=""
t3_cli() {
  if [ -z "$T3_CLI_MODE" ]; then
    if t3_app_cli --version >/dev/null 2>&1; then T3_CLI_MODE=app
    elif [ -x "$NC_TOOLS/t3/t3" ]; then T3_CLI_MODE=standalone
    else return 127; fi
  fi
  if [ "$T3_CLI_MODE" = app ]; then t3_app_cli "$@" --base-dir "$NC_T3_HOME"
  else "$NC_TOOLS/t3/t3" "$@" --base-dir "$NC_T3_HOME"; fi
}

# The address of the T3 server on this Mac, from the file the server writes at start.
t3_origin() {
  local f="$NC_T3_HOME/userdata/server-runtime.json" port
  [ -f "$f" ] || return 1
  port=$(json get "$f" port 2>/dev/null) || return 1
  echo "http://127.0.0.1:$port"
}

t3_up() { local o; o=$(t3_origin) && curl -fs -m 3 -o /dev/null "$o/"; }

# A short-lived T3 sign-in for this script. The token goes to a private header
# file (never argv, never stdout); t3_token_end revokes it and removes the file.
T3_HDR=""; T3_SESSION=""
t3_token_begin() {
  local out
  out=$(t3_cli auth session issue --ttl 20m --label "NeoCortex setup" --json 2>/dev/null) || return 1
  mkdir -p "$NC_PRIVATE"; chmod 700 "$NC_PRIVATE"
  T3_HDR="$NC_PRIVATE/t3-header.$$"
  ( umask 077; NC_JSON="$out" json eval '"Authorization: Bearer " + (d.token || d.accessToken || d.access_token)' > "$T3_HDR" ) || return 1
  T3_SESSION=$(NC_JSON="$out" json eval 'd.sessionId || d.id || ""' 2>/dev/null)
  out=""
  trap t3_token_end EXIT
}
t3_token_end() {
  [ -n "$T3_HDR" ] && rm -f "$T3_HDR"
  [ -n "$T3_SESSION" ] && t3_cli auth session revoke "$T3_SESSION" >/dev/null 2>&1
  T3_HDR=""; T3_SESSION=""
}

# t3_api GET <path> | t3_api POST <path> <json file>
t3_api() {
  local o; o=$(t3_origin) || return 1
  if [ "$1" = POST ]; then
    curl -fsS -m 30 -H @"$T3_HDR" -H 'Content-Type: application/json' -X POST --data @"$3" "$o$2"
  else
    curl -fsS -m 30 -H @"$T3_HDR" "$o$2"
  fi
}
