#!/bin/bash
# Voice: a yes or no question, off unless the person says yes. With a yes, they can talk to their agent out
# loud and hear it answer: the voicemode tool server (MIT license) with speech to text (whisper.cpp, MIT)
# and a voice (Kokoro, Apache 2.0), both running on this Mac, so no audio leaves it. It downloads about
# 3.5 GB (the voice about 2.1 GB, speech to text about 1 GB, the tool about 250 MB) and builds speech to
# text on this Mac, which can take 15 minutes. It uses no AI usage of its own.
#
#   NEOCORTEX_VOICE=on  setup.sh --step voice   turn it on (the person said yes)
#   NEOCORTEX_VOICE=off setup.sh --step voice   turn it off (no, or later "turn off voice")
#   setup.sh --step voice                        with no answer: asks (needs-you)
# On: uv (the Python tool installer, into ~/.neocortex/tools when missing), voicemode pinned below, its two
# local services installed and started at login, and the voice tool added to Claude Code and Codex.
# Off: the voice tool is taken out of the agent apps and the two services stop starting at login. The
# downloads stay on the Mac; `voicemode service` can remove them.
. "$(dirname "$0")/../lib/common.sh"

GUARDS="$NC_SETUP_DIR/guards.sh"
LINK="$NC_HOME/bin/neocortex-guards"
ANSWER="${NEOCORTEX_VOICE:-}"
VOICEMODE_VERSION=8.12.0

vm() { local c; for c in "$HOME/.local/bin/voicemode" "$(command -v voicemode 2>/dev/null)"; do [ -n "$c" ] && [ -x "$c" ] && { echo "$c"; return 0; }; done; return 1; }
wired() { /bin/bash "$GUARDS" wire check voice >/dev/null 2>&1; }
ours_on() { grep -qs '"voice-mcp"' "$HOME/.claude.json" "$HOME/.codex/config.toml"; }   # our entry, not theirs

check() {
  local choice; choice=$(step_get choice)
  case "$choice" in on|off) ;; *) return 1 ;; esac
  [ -z "$ANSWER" ] || [ "$ANSWER" = "$choice" ] || return 1
  if [ "$choice" = on ]; then vm >/dev/null && wired; else ! ours_on; fi
}

get_uv() {
  have uv && return 0
  say "Installing uv, the Python tool installer."
  mkdir -p "$NC_TOOLS/uv"
  fetch "https://astral.sh/uv/install.sh" "$NC_TOOLS/uv/install.sh" \
    && env UV_UNMANAGED_INSTALL="$NC_TOOLS/uv" INSTALLER_NO_MODIFY_PATH=1 /bin/sh "$NC_TOOLS/uv/install.sh" >&2 \
    && link_bin "$NC_TOOLS/uv/uv" uv && link_bin "$NC_TOOLS/uv/uvx" uvx
  have uv
}

run() {
  case "$ANSWER" in
    on|yes)
      get_uv || { fail "Could not install uv, which the voice tool needs."; return 1; }
      if ! vm >/dev/null; then
        say "Installing the voice tool."
        uv tool install "voice-mode==$VOICEMODE_VERSION" >&2 || { fail "Could not install the voice tool (voicemode)."; return 1; }
      fi
      local V; V=$(vm) || { fail "The voice tool installed but cannot be found."; return 1; }
      say "Downloading speech to text and building it on this Mac (about 1 GB, up to 15 minutes)."
      "$V" service install whisper >&2 || { fail "Speech to text (whisper) did not install: $("$V" deps --component whisper 2>&1 | tail -1)"; return 1; }
      say "Downloading the voice (about 2.1 GB)."
      "$V" service install kokoro >&2 || { fail "The voice (Kokoro) did not install."; return 1; }
      "$V" service enable whisper >&2; "$V" service enable kokoro >&2
      "$V" service start whisper >&2; "$V" service start kokoro >&2
      mkdir -p "$NC_HOME/bin" && ln -sfn "$GUARDS" "$LINK"
      /bin/bash "$GUARDS" wire on voice >&2 || { fail "Could not add the voice tool to the agent apps."; return 1; }
      step_set_str choice on
      step_set_str summary "Voice is on: in a new chat, ask your agent to talk with you out loud. Speech to text and the voice run on this Mac. Say 'turn off voice' any time."
      return 0 ;;
    off|no)
      /bin/bash "$GUARDS" wire off voice >&2 || { fail "Could not take the voice tool out."; return 1; }
      local V
      # Only services this step turned on are stopped; a voicemode the person set up alone is left as it is.
      if [ "$(step_get choice)" = on ] && V=$(vm); then
        "$V" service disable whisper >/dev/null 2>&1; "$V" service disable kokoro >/dev/null 2>&1
        "$V" service stop whisper >/dev/null 2>&1; "$V" service stop kokoro >/dev/null 2>&1
      fi
      step_set_str choice off
      step_set_str summary "Voice is off. Typing and NeoSpeak work as before."
      return 0 ;;
    *)
      emit needs-you "Ask them: Do you want to talk to your agent out loud and hear it answer? It runs on this Mac, so your voice never leaves it, and it uses no extra AI usage. It needs a one-time download of about 3.5 GB and up to 15 minutes to set up, and keeps using that space. You can turn it off any time. If they are not sure, the answer is no."
      return "$RC_NEEDS_YOU" ;;
  esac
}

case "${1:-}" in
  check) check ;;
  run) run ;;
  *) echo "usage: $0 check|run" >&2; exit 2 ;;
esac
