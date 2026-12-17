#!/bin/bash
# Lock a copy of the vault with the owner's passphrase and put it in iCloud Drive
# (off this Mac). Keeps the newest 30. To restore one:
#   openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -in <file> | tar xz -C <empty folder>
set -euo pipefail
H="${NEOVAULT_HOME:-$HOME/.neocortex/neovault}"
DEST="${NEOVAULT_BACKUP_DIR:-$HOME/Library/Mobile Documents/com~apple~CloudDocs/NeoVault Backups}"
[ -f "$H/data/db.sqlite3" ] || { echo "no vault to back up yet" >&2; exit 1; }
PASS="$(security find-generic-password -s ccenv.NEOVAULT_OWNER -w 2>/dev/null || true)"
[ -n "$PASS" ] || { echo "the owner passphrase is not in the Keychain" >&2; exit 1; }
mkdir -p "$DEST"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir "$TMP/data"
sqlite3 "$H/data/db.sqlite3" ".backup '$TMP/data/db.sqlite3'"
for f in rsa_key.pem rsa_key.pub.pem config.json; do [ -f "$H/data/$f" ] && cp "$H/data/$f" "$TMP/data/"; done
for d in attachments sends; do [ -d "$H/data/$d" ] && cp -R "$H/data/$d" "$TMP/data/"; done
OUT="$DEST/neovault-$(date +%Y-%m-%d-%H%M).tar.gz.enc"
tar czf - -C "$TMP" data | /usr/bin/openssl enc -aes-256-cbc -pbkdf2 -iter 600000 -salt -pass fd:3 -out "$OUT.part" 3<<<"$PASS"
mv "$OUT.part" "$OUT"
# Keep the newest 30. Under launchd, macOS can refuse to LIST the iCloud folder even though
# the write above worked; that used to end the run with exit 1 after a good backup (2026-12-13),
# so a refused listing now skips the trim with a note instead of failing the job.
if list="$(ls -1t "$DEST"/neovault-*.tar.gz.enc 2>&1)"; then
  printf '%s\n' "$list" | tail -n +31 | while read -r old; do rm -f "$old"; done
else
  echo "kept every old backup: could not list $DEST ($list)" >&2
fi
echo "backed up to $OUT"
