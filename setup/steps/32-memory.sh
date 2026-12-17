#!/bin/bash
# Memory: the parts of the loop that run by themselves, on by default. No AI usage, nothing to click.
#   recall      every prompt gets a short [Recall] block of the notes that match it, from your brain
#   rule cards  every prompt whose words fit one of your rules gets that rule, short, with the task
#   brain tool  graphify-brain, a tool any chat can ask (query_graph, get_node, shortest_path...)
# Wired for Claude Code and, when it is installed, Codex (memory.sh wire). Your own hooks and tools
# are kept. It also links ~/.neocortex/bin/neocortex-memory (what the apps run), puts the rule cards
# file and the working-rules folder in your system area when they are missing, and gives graphify
# the piece its full brain server needs (the mcp package; without it a smaller built-in server answers).
# Before the brain is built, recall stays quiet and the brain tool says there is no brain yet.
. "$(dirname "$0")/../lib/common.sh"

MEM="$NC_SETUP_DIR/memory.sh"
LINK="$NC_HOME/bin/neocortex-memory"
RULES_SRC="$NC_KIT/template/system/references"
RULES_DST="$NC_ESTATE/system/references"
PIECES="recall,cards,mcp"
PY=/usr/bin/python3
[ -x "$PY" ] || PY="$(command -v python3 2>/dev/null)"

linked() { [ -L "$LINK" ] && [ "$(readlink "$LINK")" = "$MEM" ]; }

# The rule files live in the system area, which the install interview makes. Until it exists there is
# nothing to add; the step adds them on its next run.
rules_ok() {
  [ -d "$NC_ESTATE/system" ] || return 0
  [ -f "$RULES_DST/rule-cards.md" ] && [ -f "$RULES_DST/working-rules/README.md" ]
}

check() {
  [ -n "$PY" ] || return 1
  linked && rules_ok && /bin/bash "$MEM" wire check "$PIECES"
}

graphify_python() {
  NEOCORTEX_ESTATE="$NC_ESTATE" "$PY" -c 'import sys; sys.path.insert(0, sys.argv[1]); import paths; print(paths.graphify_python())' "$NC_SETUP_DIR/brain" 2>/dev/null
}

# Best effort: graphify's own server needs the mcp package, which graphify does not install by default.
# mcp 2 breaks graphify's server, so it is held below 2.
server_piece() {
  local gpy; gpy=$(graphify_python)
  [ -n "$gpy" ] || return 0
  "$gpy" -c 'import mcp' >/dev/null 2>&1 && return 0
  if have uv; then uv pip install --python "$gpy" -q 'mcp<2' >&2 && return 0; fi
  "$gpy" -m pip install -q 'mcp<2' >&2 2>/dev/null || log "graphify has no mcp package; the built-in brain server answers instead"
}

run() {
  [ -n "$PY" ] || { fail "This Mac has no python3. The tools step installs it; run that step first."; return 1; }
  say "Turning on your memory: recall, rule cards and the brain tool."
  chmod +x "$MEM" 2>/dev/null
  mkdir -p "$NC_HOME/bin" && ln -sfn "$MEM" "$LINK" || { fail "Could not make $LINK."; return 1; }
  if [ -d "$NC_ESTATE/system" ] && [ -d "$RULES_SRC" ]; then
    local f rel
    while IFS= read -r f; do
      rel=${f#"$RULES_SRC"/}
      [ -e "$RULES_DST/$rel" ] && continue
      mkdir -p "$(dirname "$RULES_DST/$rel")" && cp "$f" "$RULES_DST/$rel"
    done <<EOF
$(find "$RULES_SRC" -type f ! -name .DS_Store)
EOF
  fi
  server_piece
  /bin/bash "$MEM" wire on "$PIECES" >&2 || { fail "Could not add the memory hooks to the agent apps."; return 1; }
  local brain_note=""
  [ -f "$NC_ESTATE/graphify-out/graph.json" ] || brain_note=" Recall starts once your brain is built."
  step_set_str summary "Memory is on: each prompt brings back the notes that match it and the rules that fit, and any chat can ask your brain.$brain_note New chats get it."
  return 0
}

case "${1:-}" in
  check) check ;;
  run) run ;;
  *) echo "usage: $0 check|run" >&2; exit 2 ;;
esac
