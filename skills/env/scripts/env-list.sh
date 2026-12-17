#!/bin/bash
# env-list.sh
# Lists the NAMES of stored secrets (never the values). Safe to show in the
# transcript. Verifies each registered name still resolves in the Keychain.
set -euo pipefail
REG="$HOME/.config/claude-code-env/registry"
if [ ! -s "$REG" ]; then
  echo "No secrets stored yet. Run /env to add one."
  exit 0
fi
echo "Stored secrets (names only):"
while IFS=$'\t' read -r NAME LABEL; do
  [ -z "$NAME" ] && continue
  if security find-generic-password -a "ccenv" -s "ccenv.$NAME" >/dev/null 2>&1; then
    STATUS="ok"
  else
    STATUS="MISSING from Keychain"
  fi
  if [ -n "${LABEL:-}" ]; then
    printf "  - %s  (%s)  [%s]\n" "$NAME" "$LABEL" "$STATUS"
  else
    printf "  - %s  [%s]\n" "$NAME" "$STATUS"
  fi
done < "$REG"
