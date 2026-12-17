#!/bin/bash
# Build the pinned vault server from its public source, unchanged. Needs Apple's
# command line tools; installs the Rust compiler (Homebrew, else rustup) when missing.
# usage: build-vaultwarden.sh <output-binary-path>
set -euo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$1"
VER="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["vaultwarden"]["version"])' "$HERE/pins.json")"
COMMIT="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["vaultwarden"]["commit"])' "$HERE/pins.json")"
FEATURES="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["vaultwarden"]["features"])' "$HERE/pins.json")"
SRC="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["vaultwarden"]["source"])' "$HERE/pins.json")"
WORK="${NEOVAULT_HOME:-$HOME/.neocortex/neovault}/build"
mkdir -p "$WORK"

if ! command -v cargo >/dev/null 2>&1; then
  if [ -x /opt/homebrew/opt/rustup/bin/cargo ]; then
    export PATH="/opt/homebrew/opt/rustup/bin:$PATH"
  elif [ -x "$HOME/.cargo/bin/cargo" ]; then
    export PATH="$HOME/.cargo/bin:$PATH"
  elif command -v brew >/dev/null 2>&1; then
    brew install rustup >/dev/null
    export PATH="$(brew --prefix rustup)/bin:$PATH"
  else
    # The Rust project's own installer, into this person's home folder only.
    curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --no-modify-path --default-toolchain none >/dev/null
    export PATH="$HOME/.cargo/bin:$PATH"
  fi
fi

DIR="$WORK/vaultwarden-$VER"
if [ ! -d "$DIR/.git" ]; then
  rm -rf "$DIR"
  git clone -q --depth 1 --branch "$VER" "$SRC" "$DIR"
fi
GOT="$(git -C "$DIR" rev-parse HEAD)"
if [ "$GOT" != "$COMMIT" ]; then
  echo "the source for $VER is not the pinned commit ($GOT)" >&2
  exit 1
fi
(cd "$DIR" && cargo build --release --features "$FEATURES")
mkdir -p "$(dirname "$OUT")"
cp "$DIR/target/release/vaultwarden" "$OUT"
