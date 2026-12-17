#!/bin/bash
# NeoCortex memory: the automatic half of the loop (reading/03-the-loop.md). The memory setup step
# links this file as ~/.neocortex/bin/neocortex-memory, and the agent apps run it through that link.
#
#   memory.sh recall           prompt hook: a short [Recall] block from your brain     (on by default)
#   memory.sh cards            prompt hook: the rule cards that fit the task           (on by default)
#   memory.sh mcp              the brain tool, an MCP server named graphify-brain      (on by default)
#   memory.sh export           reply hook: each chat saved as raw notes in _harvest/   (asks first)
#   memory.sh distill --run    raw notes -> dated knowledge notes in the right area    (asks first)
#                     --drain | --check | --nightly on|off|status [--at 04:00]
#   memory.sh wire on|off|status|check [recall,cards,export,mcp]   add or take out the hooks and the tool
#   memory.sh test             the memory self-tests (no AI, nothing of yours touched)
#
# The hooks are fail-open: any problem prints nothing and exits 0, so a prompt or a reply is never
# blocked. Nothing here sends anything to anyone. Code: setup/brain/.
src="${BASH_SOURCE[0]}"
while [ -L "$src" ]; do
  t="$(readlink "$src")"
  case "$t" in /*) src="$t" ;; *) src="$(dirname "$src")/$t" ;; esac
done
here="$(cd "$(dirname "$src")" && pwd)"
brain="$here/brain"
py=/usr/bin/python3
[ -x "$py" ] || py="$(command -v python3 2>/dev/null)"
sub="${1:-}"; [ $# -gt 0 ] && shift

hook() {  # fail-open: a hook never blocks, whatever happens
  trap 'exit 0' EXIT
  [ -n "$py" ] && [ -f "$brain/$1" ] || exit 0
  "$py" -E -s -B "$brain/$1" "${@:2}" 2>/dev/null
  exit 0
}

case "$sub" in
  recall)  hook recall-query.py --hook --limit 3 --timeout 5 ;;
  cards)   hook rule-cards.py ;;
  export)  hook export-session.py ;;
  mcp)     [ -n "$py" ] || { echo "memory.sh: python3 is missing" >&2; exit 1; }
           exec "$py" -E -s -B "$brain/brain-mcp.py" "$@" ;;
  distill) exec "$py" -E -s -B "$brain/distill.py" "$@" ;;
  wire)    exec "$py" -E -s -B "$brain/wire.py" "$@" ;;
  test)    rc=0
           for t in "$brain"/tests/test_*.py; do "$py" -E -s -B "$t" -q 2>&1 | tail -3; [ "${PIPESTATUS[0]}" = 0 ] || rc=1; done
           exit $rc ;;
  *)       sed -n '2,17p' "$0" | sed 's/^# \{0,1\}//'; exit 2 ;;
esac
