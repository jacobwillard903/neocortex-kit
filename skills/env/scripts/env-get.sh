#!/bin/bash
# env-get.sh <KEY_NAME>
# Prints the secret value to stdout. ONLY meant to be used inside a command
# substitution so the value flows into another process and is never shown:
#   KEY=$(~/.claude/skills/env/scripts/env-get.sh OPENAI_API_KEY) && curl -H "Authorization: Bearer $KEY" ...
# Do NOT run it bare in a Bash tool call, or the value lands in the transcript.
set -euo pipefail
if [ "$(uname)" != "Darwin" ] || ! command -v security >/dev/null 2>&1; then
  echo "ERROR: /env requires macOS (Keychain). Not available on this system." >&2
  exit 3
fi
NAME="${1:-}"
[ -z "$NAME" ] && { echo "ERROR: usage: env-get.sh <KEY_NAME>" >&2; exit 2; }
security find-generic-password -w -a "ccenv" -s "ccenv.$NAME" 2>/dev/null \
  || { echo "ERROR: no key named \"$NAME\" in Keychain. Run /env to store it." >&2; exit 1; }
