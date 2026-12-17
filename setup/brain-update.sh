#!/bin/bash
# Keep your brain up to date. The night job runs this; so can you.
#
#   brain-update.sh --run                   update the brain now, only if your notes changed
#   brain-update.sh --check                 how many files changed since the last update (no AI)
#   brain-update.sh --nightly on|off|status turn the night update on or off, or show it
#                   [--at 04:30] [--harness claude|codex] [--folder ~/NeoCortex]
#
# Off unless the person said yes at setup (setup step brain-nightly). A night with no changed notes
# spends no AI usage. It never sends anything to anyone. Log: ~/.neocortex/logs/brain-update.log
set -euo pipefail
here="$(cd "$(dirname "$(readlink "${BASH_SOURCE[0]}" || echo "${BASH_SOURCE[0]}")")" && pwd)"
py=/usr/bin/python3
[ -x "$py" ] || py="$(command -v python3)"
exec "$py" -E -s -B "$here/brain/nightly.py" "$@"
