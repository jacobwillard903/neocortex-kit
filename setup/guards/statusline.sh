#!/bin/bash
# The status line under the chat box: the model, how full the chat is, and how much of the 5-hour
# usage limit is used (with the time until it resets). Claude Code hands it a JSON payload on stdin.
# Reads it with jq when the Mac has it, else with python3. Prints nothing on any problem.
input=$(cat)
read_fields() {
  if command -v jq >/dev/null 2>&1; then
    printf '%s' "$input" | jq -r '[(.model.display_name // ""), (.context_window.used_percentage // ""),
      (.rate_limits.five_hour.used_percentage // ""), (.rate_limits.five_hour.resets_at // "")] | map(tostring) | join("\t")' 2>/dev/null
  else
    printf '%s' "$input" | /usr/bin/python3 -c '
import json, sys
try:
    d = json.load(sys.stdin)
except Exception:
    sys.exit(0)
g = lambda *k: (lambda v: "" if v is None else str(v))(__import__("functools").reduce(lambda a, b: (a or {}).get(b) if isinstance(a, dict) else None, k, d))
print("\t".join([g("model", "display_name"), g("context_window", "used_percentage"),
                 g("rate_limits", "five_hour", "used_percentage"), g("rate_limits", "five_hour", "resets_at")]))' 2>/dev/null
  fi
}
IFS=$'\t' read -r model used five reset <<EOF
$(read_fields)
EOF
model=$(printf '%s' "$model" | sed 's/ *([^)]*)//g')
out="$model"
if [ -n "$used" ]; then
  [ -n "$out" ] && out="$out | "
  out="${out}chat $(printf '%.0f' "$used" 2>/dev/null)% full"
fi
if [ -n "$five" ]; then
  [ -n "$out" ] && out="$out | "
  out="${out}5h: $(printf '%.0f' "$five" 2>/dev/null)%"
  case "$reset" in
    ''|*[!0-9]*) ;;
    *) left=$(( reset - $(date +%s) ))
       [ "$left" -gt 0 ] && out="$out ($((left / 3600))h $(((left % 3600) / 60))m left)" ;;
  esac
fi
printf '%s' "$out"
