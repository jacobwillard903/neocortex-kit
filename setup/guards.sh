#!/bin/bash
# NeoCortex guards: the safety gates, the reply rules and the status line. The guards setup step
# links this file as ~/.neocortex/bin/neocortex-guards, and the agent apps run it through that link.
#
#   guards.sh gates [--codex]   tool hook: the message, open, focus and model gates      (on by default)
#   guards.sh ask               tool hook: the ask gate, only real questions             (on by default)
#   guards.sh lint              reply hook: the reply ends with one short plain line     (on by default)
#   guards.sh reinject          after a long chat is shortened: the reply rules again    (on by default)
#   guards.sh statusline        the status line: model, how full the chat is, the 5-hour limit
#   guards.sh board             reply hook: the session board behind /clearable          (on by default)
#   guards.sh voice-mcp         the voice tool server (voicemode), after a yes to the voice step
#   guards.sh switch <gate> on|off      one gate on or off (message, open, focus, model, ask)
#   guards.sh lint-mode block|log|off   what the reply check does (block: sends a bad last line back once)
#   guards.sh status                    what is wired and what is switched off
#   guards.sh wire on|off|status|check [gates,ask,lint,reinject,board,env,style,statusline,skills,notify,voice]
#   guards.sh test                      the guard and backup self-tests (no AI, a made-up home)
#
# Every hook is fail-open: any problem prints nothing and exits 0, so a tool call, a prompt or a
# reply is never blocked by a broken guard. Nothing here sends anything to anyone. Code: setup/guards/.
src="${BASH_SOURCE[0]}"
while [ -L "$src" ]; do
  t="$(readlink "$src")"
  case "$t" in /*) src="$t" ;; *) src="$(dirname "$src")/$t" ;; esac
done
here="$(cd "$(dirname "$src")" && pwd)"
g="$here/guards"
py=/usr/bin/python3
[ -x "$py" ] || py="$(command -v python3 2>/dev/null)"
nc_home="${NEOCORTEX_HOME:-$HOME/.neocortex}"
sub="${1:-}"; [ $# -gt 0 ] && shift

failopen() { trap 'exit 0' EXIT; }

conf() {  # conf <python expression on d, the guards.json dict>: change guards.json
  mkdir -p "$nc_home"
  "$py" -E -s -B - "$nc_home/guards.json" "$@" <<'PY'
import json, os, sys
path, expr = sys.argv[1], sys.argv[2]
try:
    d = json.load(open(path))
except Exception:
    d = {}
a = sys.argv[3:]
exec(expr)
tmp = path + ".tmp"
open(tmp, "w").write(json.dumps(d, indent=2) + "\n")
os.replace(tmp, path)
PY
}

case "$sub" in
  gates)
    failopen
    [ -x /bin/zsh ] || exit 0
    /bin/zsh -f "$g/gate-front.sh" "$@" 2>/dev/null
    exit 0 ;;
  ask)
    failopen
    [ -n "$py" ] || exit 0
    "$py" -E -s -B "$g/gates.py" "$@" 2>/dev/null
    exit 0 ;;
  lint)
    [ -n "$py" ] && [ -f "$g/reply_lint.py" ] || exit 0
    "$py" -E -s -B "$g/reply_lint.py" "$@"
    rc=$?
    [ "$rc" = 2 ] && exit 2   # the one answer that sends a reply back; anything else passes
    exit 0 ;;
  reinject)
    failopen
    f=""
    if [ -n "$py" ]; then
      est=$("$py" -E -s -B -c 'import sys; sys.path.insert(0, sys.argv[1]); import paths; print(paths.estate())' "$here/brain" 2>/dev/null)
      [ -n "$est" ] && [ -f "$est/system/references/reply-contract.md" ] && f="$est/system/references/reply-contract.md"
    fi
    [ -n "$f" ] || f="$here/../template/system/references/reply-contract.md"
    [ -f "$f" ] || exit 0
    printf '[Reply rules, put back after the chat was shortened]\n'
    awk 'f{print} /^---$/{f=1}' "$f"
    exit 0 ;;
  statusline)
    failopen
    exec /bin/bash "$g/statusline.sh" ;;
  board)
    # The clearable skill's Stop hook: one line per chat in ~/.claude/run/session-state.json, read by
    # /clearable. The person's installed skill first, else the kit's own copy. Fail-open, prints nothing.
    failopen
    [ -n "$py" ] || exit 0
    s=""
    for c in "$HOME/.claude/skills/clearable/scripts/session-state.py" "$HOME/.codex/skills/clearable/scripts/session-state.py" \
             "$here/../skills/clearable/scripts/session-state.py"; do
      [ -f "$c" ] && { s="$c"; break; }
    done
    [ -n "$s" ] || exit 0
    "$py" -E -s -B "$s" "$@" >/dev/null 2>&1
    exit 0 ;;
  voice-mcp)
    for c in "$(command -v voicemode 2>/dev/null)" "$HOME/.local/bin/voicemode" "$nc_home/tools/bin/voicemode"; do
      [ -n "$c" ] && [ -x "$c" ] && exec "$c" "$@"
    done
    echo "voicemode is not installed; the voice setup step installs it" >&2
    exit 1 ;;
  switch)
    gate="${1:-}"; onoff="${2:-}"
    case "$gate" in message|open|focus|model|ask) ;; *) echo "guards.sh switch takes message, open, focus, model or ask" >&2; exit 2 ;; esac
    case "$onoff" in on|off) ;; *) echo "guards.sh switch $gate takes on or off" >&2; exit 2 ;; esac
    conf 'off = [x for x in d.get("off", []) if x != a[0]]
if a[1] == "off": off.append(a[0])
d["off"] = sorted(off)
if not d["off"]: d.pop("off")' "$gate" "$onoff" || exit 1
    echo "The $gate gate is $onoff." ;;
  lint-mode)
    case "${1:-}" in block|log|off) ;; *) echo "guards.sh lint-mode takes block, log or off" >&2; exit 2 ;; esac
    conf 'd["reply_lint"] = a[0]' "$1" || exit 1
    echo "The reply check is set to $1." ;;
  status)
    echo "switched off: $("$py" -c 'import json,sys
try: d=json.load(open(sys.argv[1]))
except Exception: d={}
print(", ".join(d.get("off", [])) or "none"); print("reply check:", d.get("reply_lint", "block"))' "$nc_home/guards.json")"
    exec "$py" -E -s -B "$here/brain/wire.py" status gates,ask,lint,reinject,board,env,style,statusline,skills,notify,voice ;;
  wire)
    exec "$py" -E -s -B "$here/brain/wire.py" "$@" ;;
  test)
    rc=0
    for t in "$g"/tests/test_*.py "$here"/backup/tests/test_*.py; do "$py" -E -s -B "$t" -q 2>&1 | tail -3; [ "${PIPESTATUS[0]}" = 0 ] || rc=1; done
    exit $rc ;;
  *) sed -n '2,19p' "$0" | sed 's/^# \{0,1\}//'; exit 2 ;;
esac
