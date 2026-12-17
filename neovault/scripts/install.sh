#!/bin/bash
# Install or repair the NeoVault server on this Mac. Safe to run twice.
#  - the pinned vault server (downloaded when a checked build exists, else built from source)
#  - the pinned web vault
#  - a background service that starts at login and restarts if it stops
#  - a nightly locked backup to iCloud Drive
#  - the `neovault` command in ~/.local/bin
set -euo pipefail
KIT="$(cd "$(dirname "$0")/.." && pwd)"
H="${NEOVAULT_HOME:-$HOME/.neocortex/neovault}"
PORT="${NEOVAULT_PORT:-8222}"
LOGS="$HOME/Library/Logs/neocortex"
AGENTS="$HOME/Library/LaunchAgents"
pin() { python3 -c 'import json,sys; d=json.load(open(sys.argv[1]));
for k in sys.argv[2].split("."): d=d[k]
print(d)' "$KIT/pins.json" "$1"; }
say() { echo "neovault: $*"; }

mkdir -p "$H/bin" "$H/data" "$LOGS" "$AGENTS" "$HOME/.local/bin"
chmod 700 "$H" "$H/data"

# 1. The server binary at the pinned version.
WANT="$(pin vaultwarden.version)"
HAVE="$("$H/bin/vaultwarden" --version 2>/dev/null | head -1 | awk '{print $2}' || true)"
if [ "$HAVE" != "$WANT" ]; then
  URL="$(pin vaultwarden.binary.arm64.url)"
  SUM="$(pin vaultwarden.binary.arm64.sha256)"
  if [ -n "$URL" ] && [ "$(uname -m)" = "arm64" ]; then
    say "downloading the vault server $WANT"
    curl -fsSL -o "$H/bin/vaultwarden.part" "$URL"
    echo "$SUM  $H/bin/vaultwarden.part" | shasum -a 256 -c - >/dev/null || { rm -f "$H/bin/vaultwarden.part"; say "the download did not match its checksum"; exit 1; }
    chmod 755 "$H/bin/vaultwarden.part"
    xattr -d com.apple.quarantine "$H/bin/vaultwarden.part" 2>/dev/null || true
    mv "$H/bin/vaultwarden.part" "$H/bin/vaultwarden"
  else
    say "building the vault server $WANT from source (about 8 minutes)"
    bash "$KIT/scripts/build-vaultwarden.sh" "$H/bin/vaultwarden"
  fi
fi

# 2. The web vault at the pinned version.
WV="$(pin webVault.version)"
if [ "$(cat "$H/web-vault/.neovault-version" 2>/dev/null || true)" != "$WV" ]; then
  say "downloading the web vault $WV"
  TMP="$(mktemp -d)"
  curl -fsSL -o "$TMP/wv.tar.gz" "$(pin webVault.url)"
  echo "$(pin webVault.sha256)  $TMP/wv.tar.gz" | shasum -a 256 -c - >/dev/null || { rm -rf "$TMP"; say "the web vault download did not match its checksum"; exit 1; }
  rm -rf "$H/web-vault"
  tar xzf "$TMP/wv.tar.gz" -C "$H"
  echo "$WV" > "$H/web-vault/.neovault-version"
  rm -rf "$TMP"
fi

# 3. Settings (no secrets). DOMAIN changes when phone access is turned on.
if [ ! -f "$H/vaultwarden.env" ]; then
  OWNER="${NEOVAULT_OWNER_EMAIL:-owner@neovault.local}"
  cat > "$H/vaultwarden.env" <<EOF
ROCKET_ADDRESS=127.0.0.1
ROCKET_PORT=$PORT
DATA_FOLDER=$H/data
WEB_VAULT_FOLDER=$H/web-vault
WEB_VAULT_ENABLED=true
DOMAIN=http://127.0.0.1:$PORT
SIGNUPS_ALLOWED=false
INVITATIONS_ALLOWED=true
ORG_CREATION_USERS=$OWNER
PASSWORD_HINTS_ALLOWED=false
SHOW_PASSWORD_HINT=false
EMERGENCY_ACCESS_ALLOWED=false
SENDS_ALLOWED=false
IP_HEADER=X-Forwarded-For
LOG_LEVEL=warn
EOF
  chmod 600 "$H/vaultwarden.env"
fi

# 4. The admin token: made once, kept in the Keychain only.
if ! security find-generic-password -s ccenv.NEOVAULT_ADMIN_TOKEN -w >/dev/null 2>&1; then
  T="$(openssl rand -base64 48 | tr -d '\n/+=' | cut -c1-48)"
  printf '%s\n%s\n' "$T" "$T" | security add-generic-password -U -a ccenv -s ccenv.NEOVAULT_ADMIN_TOKEN -l ccenv.NEOVAULT_ADMIN_TOKEN -j "NeoVault admin page token" -w >/dev/null 2>&1
  unset T
fi

# 5. The background services.
cp "$KIT/scripts/serve.sh" "$H/bin/serve.sh"
cp "$KIT/scripts/backup.sh" "$H/bin/backup.sh"
chmod 755 "$H/bin/serve.sh" "$H/bin/backup.sh"

plist() { # label, program args (xml), extra keys (xml)
  cat > "$AGENTS/$1.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$1</string>
  <key>ProgramArguments</key><array>$2</array>
  <key>EnvironmentVariables</key><dict><key>NEOVAULT_HOME</key><string>$H</string><key>PATH</key><string>/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin</string></dict>
  <key>StandardOutPath</key><string>$LOGS/$1.log</string>
  <key>StandardErrorPath</key><string>$LOGS/$1.log</string>
$3
</dict>
</plist>
EOF
}
plist com.neocortex.neovault "<string>/bin/bash</string><string>$H/bin/serve.sh</string>" "  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>ThrottleInterval</key><integer>10</integer>"
plist com.neocortex.neovault-backup "<string>/bin/bash</string><string>$H/bin/backup.sh</string>" "  <key>StartCalendarInterval</key><dict><key>Hour</key><integer>3</integer><key>Minute</key><integer>17</integer></dict>"

plist com.neocortex.neovault-sweep "<string>/bin/bash</string><string>-c</string><string>exec node --no-warnings \"$KIT/cli.mjs\" sweep</string>" "  <key>StartInterval</key><integer>300</integer>"

for L in com.neocortex.neovault com.neocortex.neovault-backup com.neocortex.neovault-sweep; do
  launchctl bootout "gui/$(id -u)/$L" 2>/dev/null || true
  # bootout returns before the job is gone; bootstrap too early fails with "Bad request".
  for _ in $(seq 1 20); do launchctl print "gui/$(id -u)/$L" >/dev/null 2>&1 || break; sleep 0.5; done
  for _ in 1 2 3; do launchctl bootstrap "gui/$(id -u)" "$AGENTS/$L.plist" 2>/dev/null && break; sleep 2; done
done

for _ in $(seq 1 30); do
  curl -fsS "http://127.0.0.1:$PORT/alive" >/dev/null 2>&1 && break
  sleep 1
done
curl -fsS "http://127.0.0.1:$PORT/alive" >/dev/null 2>&1 || { say "the vault server did not start; see $LOGS/com.neocortex.neovault.log"; exit 1; }

# 6. The command.
ln -sf "$KIT/bin/neovault" "$HOME/.local/bin/neovault"
say "server $WANT running on 127.0.0.1:$PORT"
