#!/bin/bash
# Update every piece of NeoCortex with one command. The NeoCortex app's Update button runs this.
#
#   update.sh --check [--json]              each installed piece: the version you have and the one to get
#   update.sh --apply [--only t3,codex]     update; T3 restarts only when no chat is running, else it waits
#   update.sh --nightly on|off              apply updates by itself every night at 3:30
#   update.sh --list                        the piece names
#   update.sh --promote [--dry-run]         test Mac only: move versions that held a day into release.json
#   update.sh --trouble <piece> --note ...  test Mac only: keep a bad version out of release.json
#
# Everyone gets the versions in release.json (the known-good set). The test Mac (its settings file,
# ~/.neocortex/update.json, says "canary": true) takes each new version first instead.
set -euo pipefail
here="$(cd "$(dirname "$(readlink "${BASH_SOURCE[0]}" || echo "${BASH_SOURCE[0]}")")" && pwd)"
py=/usr/bin/python3
[ -x "$py" ] || py="$(command -v python3)"
exec "$py" -E -s "$here/update/updater.py" "$@"
