#!/bin/bash
# The first chat: open T3 Code, add the NeoCortex folder as a T3 project, and
# start a chat whose first message is first-message.md, so the person lands in
# a chat that is already talking. How a fresh install gets in: the app's own
# command line issues a 20 minute sign-in for this script only (kept in a
# private file, never printed), the chat is made over T3's local web API, and
# the sign-in is revoked at the end.
. "$(dirname "$0")/../lib/common.sh"

TITLE="Welcome to NeoCortex"
STUB="Hi! I just installed NeoCortex and this is my first chat. Please read INSTALL-PROMPT.md in the kit (the kit folder is the \"kit\" entry in ~/.neocortex/setup-state.json) and set it up with me. I have only used AI chat apps before, so use plain words, ask me one thing at a time, and do the technical work yourself."

check() { [ -n "$(step_get threadId)" ] && [ "$(step_get talking)" = true ]; }

desktop_running() { [ -z "${NEOCORTEX_NO_OPEN:-}" ] && t3_desktop_running; }

start_t3() {
  t3_up && return 0
  [ -z "${NEOCORTEX_NO_OPEN:-}" ] || { fail "T3 Code is not running."; return 1; }
  local app; app=$(t3_app) || { fail "T3 Code is not installed. Run the T3 step first."; return 1; }
  say "Opening T3 Code."
  open -a "$app" || { fail "T3 Code did not open."; return 1; }
  wait_until 120 t3_up || { fail "T3 Code opened but did not start. Quit it and open it again."; return 1; }
}

realdir() { (cd "$1" 2>/dev/null && pwd -P); }

project_id() {
  local root; root=$(realdir "$NC_ESTATE")
  t3_api GET /api/orchestration/shell | jeval \
    '(d.projects.find(function(p){return !p.deletedAt && (p.workspaceRoot===a[0] || p.workspaceRoot===a[1])})||{}).id' "$root" "$NC_ESTATE"
}

# The models to try, best first, for the AI this person signed in with.
candidates() {
  local ai m; ai=$(state_get ai)
  if [ -n "${NEOCORTEX_MODEL:-}" ]; then echo "${NEOCORTEX_FIRST_CHAT_PROVIDER:-claudeAgent} $NEOCORTEX_MODEL"; return; fi
  case "$ai" in
    claude|both|"") echo "claudeAgent claude-opus-5-5"; echo "claudeAgent claude-opus-5" ;;
  esac
  case "$ai" in
    chatgpt|both|"")
      m=$(sed -n 's/^model *= *"\(.*\)"/\1/p' "${CODEX_HOME:-$HOME/.codex}/config.toml" 2>/dev/null | head -1)
      [ -n "$m" ] && echo "codex $m"
      if [ -f "${CODEX_HOME:-$HOME/.codex}/models_cache.json" ]; then
        jeval < "${CODEX_HOME:-$HOME/.codex}/models_cache.json" \
          '(d.models||[]).filter(function(x){return x.visibility==="list"}).sort(function(x,y){return x.priority-y.priority}).map(function(x){return "codex "+x.slug}).join("\n")' 2>/dev/null
      fi
      echo "codex gpt-5.5" ;;
  esac
}

dispatch() {
  local f="$NC_PRIVATE/command.$$.json" out
  ( umask 077; printf '%s' "$1" > "$f" )
  out=$(t3_api POST /api/orchestration/dispatch "$f"); local rc=$?
  rm -f "$f"
  [ $rc = 0 ] || log "dispatch failed: $out"
  return $rc
}

# thread_state <id>: talking | running | ready | error:<why>
thread_state() {
  t3_api GET "/api/orchestration/threads/$1" | jeval '
    (function(t){
      var said=(t.messages||[]).some(function(m){return m.role==="assistant" && m.text && m.text.trim()});
      if (said) return "talking";
      var s=t.session||{};
      if (s.lastError) return "error:" + (typeof s.lastError==="string" ? s.lastError : JSON.stringify(s.lastError));
      return s.status || "starting";
    })(d.thread)'
}

try_model() {
  local provider=$1 model=$2 pid=$3 text=$4 tid now st start
  tid=$(uuid); now=$(date -u +%Y-%m-%dT%H:%M:%S.000Z)
  dispatch "{\"type\":\"thread.create\",\"commandId\":\"$(uuid)\",\"threadId\":\"$tid\",\"projectId\":\"$pid\",\"title\":$(jstr "$TITLE"),\"modelSelection\":{\"instanceId\":\"$provider\",\"model\":$(jstr "$model")},\"runtimeMode\":\"full-access\",\"interactionMode\":\"default\",\"branch\":null,\"worktreePath\":null,\"createdAt\":\"$now\"}" || return 1
  dispatch "{\"type\":\"thread.turn.start\",\"commandId\":\"$(uuid)\",\"threadId\":\"$tid\",\"message\":{\"messageId\":\"$(uuid)\",\"role\":\"user\",\"text\":$(jstr "$text"),\"attachments\":[]},\"runtimeMode\":\"full-access\",\"interactionMode\":\"default\",\"createdAt\":\"$now\"}" || return 1
  start=$(date +%s)
  while :; do
    sleep 3
    st=$(thread_state "$tid" 2>/dev/null)
    case "$st" in
      talking) break ;;
      error:*) log "model $model: ${st#error:}"
        dispatch "{\"type\":\"thread.delete\",\"commandId\":\"$(uuid)\",\"threadId\":\"$tid\"}"
        return 1 ;;
    esac
    # Still thinking after a while counts: the chat is open and working.
    [ $(( $(date +%s) - start )) -ge "${NEOCORTEX_TALK_WAIT:-150}" ] && { [ "$st" = running ] && break; log "model $model: no answer ($st)"; return 1; }
  done
  step_set_str threadId "$tid"
  step_set_str projectId "$pid"
  step_set_str model "$provider/$model"
  step_set_str firstState "$st"
  step_set talking true
}

run() {
  local pid text c provider model
  mkdir -p "$NC_PRIVATE"; chmod 700 "$NC_PRIVATE"
  [ -d "$NC_ESTATE" ] || { fail "The NeoCortex folder is missing. Run the folder step first."; return 1; }
  start_t3 || return 1
  t3_token_begin || { fail "Could not sign this script in to T3 Code."; return 1; }

  pid=$(project_id)
  if [ -z "$pid" ]; then
    say "Adding your folder to T3 Code."
    t3_cli project add "$NC_ESTATE" --title NeoCortex >&2 || { fail "Could not add your folder to T3 Code."; return 1; }
    pid=$(project_id) || { fail "T3 Code did not list your folder."; return 1; }
  fi

  if [ -f "$NC_SETUP_DIR/first-message.md" ]; then text=$(cat "$NC_SETUP_DIR/first-message.md"); else text=$STUB; fi

  say "Starting your first chat."
  while read -r provider model; do
    [ -n "$model" ] || continue
    try_model "$provider" "$model" "$pid" "$text" && break
  done <<EOF
$(candidates)
EOF
  [ "$(step_get talking)" = true ] || { fail "The first chat did not start. Check that you are signed in to your AI."; return 1; }

  desktop_running && open -a "$(t3_app)"
  step_set_str summary "Your first chat is open in T3 Code."
  return 0
}

case "${1:-}" in
  check) check ;;
  run) run ;;
  *) echo "usage: $0 check|run" >&2; exit 2 ;;
esac
