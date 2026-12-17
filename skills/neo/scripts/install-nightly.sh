#!/usr/bin/env bash
# install-nightly.sh — schedule `/neo --nightly` to run once a night on this repo.
# macOS -> a launchd LaunchAgent; Linux -> a crontab line. Idempotent.
#
# Usage:  install-nightly.sh [repo-root] [HH:MM]     # default: current dir, 03:30
#         install-nightly.sh --uninstall

set -uo pipefail

LABEL="com.neo.structure"
HOUR=3; MIN=30

if [ "${1:-}" = "--uninstall" ]; then
  case "$(uname -s)" in
    Darwin)
      plist="$HOME/Library/LaunchAgents/$LABEL.plist"
      launchctl unload "$plist" 2>/dev/null || true
      rm -f "$plist" && echo "Removed launchd job $LABEL." ;;
    *)
      crontab -l 2>/dev/null | grep -v "# neo-structure" | crontab -
      echo "Removed neo cron line." ;;
  esac
  exit 0
fi

ROOT="${1:-$PWD}"
ROOT="$(cd "$ROOT" && pwd)"   # absolutize
if [ -n "${2:-}" ]; then HOUR="${2%%:*}"; MIN="${2##*:}"; fi

CLAUDE_BIN="$(command -v claude || true)"
[ -z "$CLAUDE_BIN" ] && { echo "ERROR: 'claude' CLI not on PATH; cannot schedule. Install Claude Code first."; exit 1; }

case "$(uname -s)" in
  Darwin)
    mkdir -p "$HOME/Library/LaunchAgents"
    plist="$HOME/Library/LaunchAgents/$LABEL.plist"
    cat > "$plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>$CLAUDE_BIN</string>
    <string>-p</string>
    <string>/neo --nightly</string>
  </array>
  <key>WorkingDirectory</key><string>$ROOT</string>
  <key>StartCalendarInterval</key>
  <dict><key>Hour</key><integer>$HOUR</integer><key>Minute</key><integer>$MIN</integer></dict>
  <key>StandardOutPath</key><string>/tmp/neo-structure.log</string>
  <key>StandardErrorPath</key><string>/tmp/neo-structure.err</string>
</dict>
</plist>
PLIST
    launchctl unload "$plist" 2>/dev/null || true
    launchctl load "$plist"
    printf 'Scheduled: /neo --nightly daily at %02d:%02d on %s\n' "$HOUR" "$MIN" "$ROOT"
    echo "  launchd label: $LABEL  (logs: /tmp/neo-structure.log)"
    echo "  remove with: install-nightly.sh --uninstall" ;;
  *)
    line="$MIN $HOUR * * * cd $ROOT && $CLAUDE_BIN -p '/neo --nightly' >> /tmp/neo-structure.log 2>&1 # neo-structure"
    ( crontab -l 2>/dev/null | grep -v "# neo-structure"; echo "$line" ) | crontab -
    printf 'Scheduled (cron): /neo --nightly daily at %02d:%02d on %s\n' "$HOUR" "$MIN" "$ROOT"
    echo "  remove with: install-nightly.sh --uninstall" ;;
esac
