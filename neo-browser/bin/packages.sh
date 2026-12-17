# Sourced by both launchers after NODE is found. A Mac that got this code by a git pull (node_modules
# is not in git) may not have the packages in package.json yet: install them once, before starting.
# npm prints to stderr only (the tool server's stdout carries the protocol).
NB_DIR="$HERE/.."
if [ ! -d "$NB_DIR/node_modules/patchright-core" ] || [ ! -d "$NB_DIR/node_modules/ghost-cursor" ]; then
  NPM="$(dirname "$NODE")/npm"
  [ -x "$NPM" ] || NPM="$(command -v npm || true)"
  if [ -n "$NPM" ]; then
    LOCK="$NB_DIR/.npm-installing"
    find "$LOCK" -maxdepth 0 -mmin +5 -exec rmdir {} \; 2>/dev/null || true
    if mkdir "$LOCK" 2>/dev/null; then
      (cd "$NB_DIR" && PATH="$(dirname "$NODE"):$PATH" "$NPM" install --omit=dev --no-audit --no-fund >&2) || true
      rmdir "$LOCK" 2>/dev/null || true
    else
      # Another launch is installing: wait for it (up to a minute).
      for _ in $(seq 1 120); do [ -d "$LOCK" ] || break; sleep 0.5; done
    fi
  fi
fi
