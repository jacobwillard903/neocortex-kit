#!/bin/bash
# Start the vault server. launchd runs this; exec keeps the server the process launchd watches.
set -euo pipefail
H="${NEOVAULT_HOME:-$HOME/.neocortex/neovault}"
set -a
. "$H/vaultwarden.env"
set +a
# The admin token stays in the Keychain, never in a file.
ADMIN_TOKEN="$(security find-generic-password -s "ccenv.${NEOVAULT_KEYCHAIN_PREFIX:-NEOVAULT_}ADMIN_TOKEN" -w 2>/dev/null || true)"
if [ -n "$ADMIN_TOKEN" ]; then export ADMIN_TOKEN; fi
cd "$H"
exec "$H/bin/vaultwarden"
