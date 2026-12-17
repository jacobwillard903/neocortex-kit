#!/bin/bash
# env-store.sh <KEY_NAME> [label]
# Pops a native macOS dialog with HIDDEN input. The secret you type goes
# straight into the macOS Keychain. It never appears in your terminal
# scrollback and is never returned to Claude's transcript/context.
#
# Only the KEY_NAME (e.g. OPENAI_API_KEY) and a short label are non-secret
# and may appear in the conversation. The value never does.
set -euo pipefail

# Fail SAFE on anything that isn't macOS with the Keychain + GUI present.
# We never fall back to a plaintext file or chat-paste; refusing is the safe move.
if [ "$(uname)" != "Darwin" ] || ! command -v security >/dev/null 2>&1 || ! command -v osascript >/dev/null 2>&1; then
  echo "ERROR: /env requires macOS with the Keychain and a desktop session." >&2
  echo "It will NOT store secrets on this system, by design (no insecure fallback)." >&2
  exit 3
fi

ACCOUNT="ccenv"                      # fixed namespace so we can list our own keys
REG="$HOME/.config/claude-code-env/registry"
mkdir -p "$(dirname "$REG")"; touch "$REG"

NAME="${1:-}"
LABEL="${2:-}"
if [ -z "$NAME" ]; then
  echo "ERROR: usage: env-store.sh <KEY_NAME> [label]" >&2
  exit 2
fi

# Native GUI prompt, hidden input. stdout of osascript is ONLY the typed text;
# we capture it into a shell var and never echo it.
#
# `activate` forces the dialog to the FOREGROUND. Without it, osascript runs as a
# background process and the dialog can open BEHIND the terminal, so the user
# never sees it and the call just hangs. `giving up after` caps that hang so a
# missed dialog fails fast instead of blocking. We capture osascript's stderr and
# exit code separately so a real failure is reported instead of being silently
# swallowed and mislabeled "Cancelled".
OSA_ERR="$(mktemp -t env-osa)"
set +e
SECRET="$(osascript 2>"$OSA_ERR" <<OSA
activate
set theReply to (display dialog "Paste your secret for:  $NAME

It is hidden as you type, stored in your Mac Keychain, and never shown in the terminal or to Claude." default answer "" with hidden answer with title "NeoCortex  /env" buttons {"Cancel","Store"} default button "Store" giving up after 110)
if gave up of theReply then error "timed out" number 5
text returned of theReply
OSA
)"
OSA_EXIT=$?
set -e
OSA_ERRTXT="$(cat "$OSA_ERR" 2>/dev/null)"; rm -f "$OSA_ERR"

if [ "$OSA_EXIT" -ne 0 ]; then
  case "$OSA_ERRTXT" in
    *"User canceled"*|*-128*) echo "Cancelled. Nothing stored."; exit 0 ;;
    *"timed out"*) echo "The dialog timed out (no input). Run /env again and paste when the box appears." >&2; exit 5 ;;
    *) echo "ERROR: the secret dialog could not open." >&2
       [ -n "$OSA_ERRTXT" ] && echo "$OSA_ERRTXT" | sed 's/^/  osascript: /' >&2
       echo "If you are on SSH / a remote session (no desktop), run this same command in Terminal on the Mac itself." >&2
       exit 4 ;;
  esac
fi

if [ -z "$SECRET" ]; then
  echo "The Store box was empty. Nothing stored (run /env again to retry)."
  exit 0
fi

# -U updates if it already exists.
#
# TWO WRITE PATHS, and the reason is a silent-truncation bug found 2026-08-23.
#
# The preferred path feeds the secret to `-w` (no value) via stdin using printf
# (a shell BUILTIN), so it is never a process argument and never appears in
# `ps`/argv. security's -w prompts twice (enter + retype), so we send the value
# twice. printf's format string is fixed, so a literal '%' in the secret is safe.
#
# BUT security's interactive -w read caps at 128 characters and truncates
# ANYTHING longer WITHOUT AN ERROR. An OpenAI sk-proj- key is ~164 chars, so it
# stored as a 128-char fragment and every call with it returned 401 with no clue
# why. Verified: a 200-char value through stdin reads back as 128; the same value
# through argv reads back as 200.
#
# So over 128 chars we pass the value as an argument instead. That trades a
# millisecond of `ps` visibility on the user's own machine for a key that is
# actually correct, which is the right trade: a silently corrupted secret is a
# guaranteed failure, argv exposure is a local-attacker-with-a-poll-loop failure.
# Under the limit nothing changes and the secret still never touches argv.
if [ ${#SECRET} -le 128 ]; then
  printf '%s\n%s\n' "$SECRET" "$SECRET" | security add-generic-password -U \
    -a "$ACCOUNT" -s "ccenv.$NAME" -j "${LABEL:-NeoCortex /env secret}" \
    -l "ccenv.$NAME" -w 2>/dev/null
else
  security add-generic-password -U \
    -a "$ACCOUNT" -s "ccenv.$NAME" -j "${LABEL:-NeoCortex /env secret}" \
    -l "ccenv.$NAME" -w "$SECRET" 2>/dev/null
fi

# Read back what actually landed and refuse to report success on a short write.
STORED=$(security find-generic-password -s "ccenv.$NAME" -w 2>/dev/null | head -c 100000)
if [ "${#STORED}" -ne "${#SECRET}" ]; then
  echo "STORE FAILED: ${#SECRET} chars given, ${#STORED} chars landed in the Keychain." >&2
  echo "Nothing usable was saved. Run /env again." >&2
  unset SECRET STORED
  exit 5
fi
unset STORED

# Maintain a names-only registry (no secret values).
if ! awk -F'\t' -v n="$NAME" '$1==n{f=1} END{exit !f}' "$REG"; then
  printf '%s\t%s\n' "$NAME" "${LABEL:-}" >> "$REG"
fi

LEN=${#SECRET}
unset SECRET
echo "Stored \"$NAME\" in Keychain (${LEN} chars). Retrieve at runtime with:"
echo "  KEY=\$(~/.claude/skills/env/scripts/env-get.sh $NAME) && <command using \$KEY>"
