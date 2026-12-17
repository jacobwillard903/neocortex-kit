#!/bin/bash
# Shared skills: skills built for one person, cleaned of their names and data, shared with everyone.
#
#   library.sh sync [--pull]        make this computer's shared skills match the library
#   library.sh status               each shared skill: on, off, pinned, or "yours wins"
#   library.sh off <name>           turn a shared skill off on this computer (on <name> turns it back on)
#   library.sh pin <name> <v2>      hold a shared skill at one version; unpin <name> follows the newest again
#   library.sh fork <name>          make a shared skill your own editable copy (the shared one goes off here)
#   library.sh schedule on|off      update by itself every day at 4:15 (only on a computer without the
#                                   NeoCortex updater; the updater already does this every night)
#
# Your own skills are never changed or removed: the shared ones arrive as links to a read-only copy in
# ~/.neocortex/shared-skills/, and only those links are ever changed. See ../library/README.md.
set -euo pipefail
here="$(cd "$(dirname "$(readlink "${BASH_SOURCE[0]}" || echo "${BASH_SOURCE[0]}")")" && pwd)"
py=/usr/bin/python3
[ -x "$py" ] || py="$(command -v python3)"
exec "$py" -E -s "$here/library/sync.py" "$@"
