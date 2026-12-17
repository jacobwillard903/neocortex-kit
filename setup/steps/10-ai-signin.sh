#!/bin/bash
# AI sign-in. The person signs in with the AI plan they already pay for:
# a ChatGPT plan signs in to Codex with the ChatGPT login, a Claude plan signs
# in to Claude Code. Both are fine. The choice lives in the state file as "ai"
# (setup.sh --ai chatgpt|claude|both); with no choice yet, a login that already
# exists decides it, else the step asks.
. "$(dirname "$0")/../lib/common.sh"

claude_in() { claude auth status --json 2>/dev/null | jeval 'd && d.loggedIn ? "yes" : undefined' >/dev/null 2>&1; }
chatgpt_in() { codex login status >/dev/null 2>&1; }

choice() {
  local ai; ai=$(state_get ai)
  if [ -z "$ai" ]; then
    if claude_in && chatgpt_in; then ai=both
    elif chatgpt_in; then ai=chatgpt
    elif claude_in; then ai=claude
    fi
  fi
  echo "$ai"
}

signed_in() {
  case "$1" in
    chatgpt) chatgpt_in ;;
    claude) claude_in ;;
    both) chatgpt_in && claude_in ;;
    *) return 1 ;;
  esac
}

check() { signed_in "$(choice)"; }

# sign_in <label> <test> <command...>: start the browser sign-in and wait for it.
sign_in() {
  local label=$1 test=$2 pid; shift 2
  "$test" && return 0
  emit needs-you "A browser window opens. Sign in with your $label account there, then come back here."
  "$@" >&2 2>&1 &
  pid=$!
  if wait_until "${NEOCORTEX_WAIT_LOGIN:-600}" "$test"; then
    kill "$pid" 2>/dev/null; wait "$pid" 2>/dev/null
    return 0
  fi
  kill "$pid" 2>/dev/null; wait "$pid" 2>/dev/null
  emit needs-you "The $label sign-in did not finish. Say when you are ready and it opens again."
  return "$RC_NEEDS_YOU"
}

run() {
  local ai; ai=$(choice)
  if [ -z "$ai" ]; then
    emit needs-you "Which AI do you pay for: ChatGPT, Claude, or both?"
    return "$RC_NEEDS_YOU"
  fi
  [ -n "$(state_get ai)" ] || state_set_str ai "$ai"
  case "$ai" in
    chatgpt|both) sign_in ChatGPT chatgpt_in codex login || return $? ;;
  esac
  case "$ai" in
    claude|both) sign_in Claude claude_in claude auth login --claudeai || return $? ;;
  esac
  case "$ai" in
    chatgpt) step_set_str summary "You are signed in with ChatGPT." ;;
    claude) step_set_str summary "You are signed in with Claude." ;;
    both) step_set_str summary "You are signed in with ChatGPT and Claude." ;;
  esac
  return 0
}

case "${1:-}" in
  check) check ;;
  run) run ;;
  *) echo "usage: $0 check|run" >&2; exit 2 ;;
esac
