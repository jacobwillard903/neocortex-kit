#!/bin/zsh -f
# gate-front.sh: the fast front of the safety gates (a PreToolUse hook for Claude Code and Codex).
#
# Almost no tool call can trip a gate, and each gate can trip only when the call holds one of its
# trigger words. This zsh script (a few milliseconds) looks for those words. No word: done, no Python.
# A word: ONE Python process (gates.py) runs every gate and prints its deny, if any.
#
# The checks below must stay a superset of what the gates match, or a bad call slips past:
#   model    the banned model's name, any case (Python's ignore-case also matches 4 odd letters,
#            U+0130 U+0131 U+017F U+212A, so those bytes go to Python too)
#   message  ichat, mobilesms, imessage, sms:, or "messages" or "mail" with "app", any case
#   open     "open" then a space, a control or non-ASCII byte, \ ' or <
#   ask      AskUserQuestion, request_user_input
#   focus    on a Mac only (NEOCORTEX_FOCUS_GATE=on|off overrides): activate, frontmost, "key" then a
#            space, control, non-ASCII byte, \ or c d u s, click, open then a space, control, non-ASCII
#            byte, \ ' " or <, osascript, screencapture, chrom, CGEvent CGWarp MoveCursor .post(
#            pyautogui pynput robotjs nut-tree nut-js json/new bringToFront new-window newPage
#            createTarget NSWorkspace webbrowser, and the hints that a script file may run (fh_*,
#            focus_gate.py's FILE_HINT, matched a little looser). These run on the payload minus its
#            "tool_name":"Bash" field ($q).
#   any \u escape (it could spell a word), or a payload over 64 KB.
# Fail-open: any error prints nothing.
#
#   gate-front.sh [--codex] < payload.json      (--codex: every gate sees every tool)
unsetopt multibyte
zmodload zsh/system 2>/dev/null
p=''
while sysread -s 65536 -i 0 c 2>/dev/null; do p+=$c; done
q=${p//\"tool_name\":\"Bash\"/}
q=${q//\"tool_name\": \"Bash\"/}
focus=0
case ${NEOCORTEX_FOCUS_GATE:-} in
  on) focus=1 ;;
  off) focus=0 ;;
  *) [[ $OSTYPE == darwin* ]] && focus=1 ;;
esac
fh_sep='("(command|cmd)":|[;&|(\[`]|\\[nt]|nohup |time |exec |command |then |do |else |sudo |caffeinate |env |timeout [0-9.smh]# )'
fh_gap='([[:space:]"'\'']|\\[nt"])#'
fh_asg='([A-Za-z_][A-Za-z0-9_]#=[^[:space:]"'\''\\]#([[:space:]]|\\[nt])##)#'
fh_ext='.(sh|bash|zsh|command|py|mjs|js|cjs|ts|rb|pl|swift|applescript|scpt|jxa)[^A-Za-z0-9_]'
fh_int='(node|nodejs|bun|deno|tsx|ts-node|python[0-9.]#w#|bash|sh|zsh|dash|ksh|ruby|perl|swift)'
# The word check runs in a subshell: if zsh ever errors on odd bytes, the subshell exits non-zero
# and the call goes to Python, never past it.
if ! ( setopt extendedglob; (( ${#p} <= 65536 )) \
  && [[ $p != *'\u'* && $p != *($'\xc4\xb0'|$'\xc4\xb1'|$'\xc5\xbf'|$'\xe2\x84\xaa')* ]] \
  && [[ $p != *[Hh][Aa][Ii][Kk][Uu]* ]] \
  && [[ $p != *[Ii][Cc][Hh][Aa][Tt]* && $p != *[Mm][Oo][Bb][Ii][Ll][Ee][Ss][Mm][Ss]* ]] \
  && [[ $p != *[Ii][Mm][Ee][Ss][Ss][Aa][Gg][Ee]* && $p != *[Ss][Mm][Ss]:* ]] \
  && [[ ( $p != *[Mm][Ee][Ss][Ss][Aa][Gg][Ee][Ss]* && $p != *[Mm][Aa][Ii][Ll]* ) || $p != *[Aa][Pp][Pp]* ]] \
  && [[ $p != *open([^!-~]|[\\\'\<])* ]] \
  && [[ $p != *AskUserQuestion* && $p != *request_user_input* ]] \
  && [[ $focus == 0 \
        || ( $q != *[Aa][Cc][Tt][Ii][Vv][Aa][Tt][Ee]* && $q != *[Ff][Rr][Oo][Nn][Tt][Mm][Oo][Ss][Tt]* \
             && $q != *[Kk][Ee][Yy]([^!-~]|[\\CcDdUuSs])* && $q != *[Cc][Ll][Ii][Cc][Kk]* \
             && $q != *[Oo][Pp][Ee][Nn]([^!-~]|[\\\'\"\<])* \
             && $q != *[Oo][Ss][Aa][Ss][Cc][Rr][Ii][Pp][Tt]* \
             && $q != *[Ss][Cc][Rr][Ee][Ee][Nn][Cc][Aa][Pp][Tt][Uu][Rr][Ee]* && $q != *[Cc][Hh][Rr][Oo][Mm]* \
             && $q != *(CGEvent|CGWarp|MoveCursor|pyautogui|pynput|robotjs|nut-tree|nut-js|json/new)* \
             && $q != *(bringToFront|new-window|newPage|createTarget|NSWorkspace|webbrowser)* \
             && $q != *.post([^!-~]|[\\\(])* \
             && $q != *${~fh_sep}${~fh_gap}${~fh_asg}(..|.)/* \
             && $q != *${~fh_sep}${~fh_gap}${~fh_asg}[^[:space:]\"\'\\]#${~fh_ext}* \
             && $q != *([^A-Za-z0-9_.-]|\\[nt])${~fh_int}([[:space:]]|\\[nt])* \
             && $q != *\|([[:space:]]|\\[nt])#([^[:space:]]#/)#${~fh_int}[^A-Za-z0-9_]* ) ]] ); then
  py=/usr/bin/python3
  [[ -x $py ]] || py=$(command -v python3 2>/dev/null)
  [[ -n $py ]] || exit 0
  out=$(print -rn -- "$p" | $py -E -s -B ${0:A:h}/gates.py "$@" 2>/dev/null)
  [[ -n $out ]] && print -r -- "$out"
fi
exit 0
