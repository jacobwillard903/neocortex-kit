#!/bin/bash
# env-delete.sh <KEY_NAME>
# Removes a secret from the Keychain and the names registry.
set -euo pipefail
REG="$HOME/.config/claude-code-env/registry"
NAME="${1:-}"
[ -z "$NAME" ] && { echo "ERROR: usage: env-delete.sh <KEY_NAME>" >&2; exit 2; }
security delete-generic-password -a "ccenv" -s "ccenv.$NAME" >/dev/null 2>&1 \
  && echo "Deleted \"$NAME\" from Keychain." \
  || echo "No Keychain entry for \"$NAME\" (already gone)."
if [ -f "$REG" ]; then
  TMP="$(mktemp)"
  awk -F'\t' -v n="$NAME" '$1!=n' "$REG" > "$TMP" && mv "$TMP" "$REG"
fi
