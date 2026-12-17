"""reply check: a Stop hook (Claude Code and Codex) that reads the agent's final reply against the
reply rules (system/references/reply-contract.md in your folder).

The one rule it sends back: the reply ends with one short, plain last line (25 words or fewer, the
outcome and what the person must do), because that is the line a tired person reads. A reply that
breaks it goes back to the agent once, with the reason, and the agent writes it again (it never loops:
the second reply always passes). The other checks only write a line to ~/.neocortex/logs/reply-lint.log:
asking permission for reversible work ("want me to", "shall I"), AI filler words, and pointing back
to an earlier message instead of repeating it.

Only chats a person reads are checked: a terminal chat or a T3 Code chat. A night job's own reply
(no terminal, no T3) is data and is skipped. Fail-open: any error passes the reply.

Mode, first match wins: $NEOCORTEX_REPLY_LINT, then "reply_lint" in ~/.neocortex/guards.json:
  block  (default) the last-line rule sends a reply back once; the rest is logged
  log    nothing is sent back; everything is logged
  off    nothing runs

  echo '{"last_assistant_message":"Done.","stop_hook_active":false}' | python3 reply_lint.py --test
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NC_HOME = os.path.expanduser(os.environ.get("NEOCORTEX_HOME") or "~/.neocortex")
MAX_WORDS = 30   # the contract says 25; five words of slack for paths and numbers

FENCE = re.compile(r"```.*?```", re.S)
LONG_QUOTE = re.compile(r'"[^"\n]{30,600}"|“[^”\n]{30,600}”')
GREETING = re.compile(r"^\W*(hi|hey|hello|dear|good (morning|afternoon|evening))\b[^\n.?]{0,40}[,!]?\W*$", re.I)
SIGNOFF = re.compile(r"^\W*(thanks|thank you|best|cheers|regards|best regards|talk soon|sincerely)\W*$", re.I)
ASK = re.compile(r"\b(want me to|shall i|should i (go ahead|do|run|fix|make|start)|would you like me to|"
                 r"do you want me to|if you want,? i can|let me know (if|whether|which|when) you)\b"
                 r"|\b(say|tell me|reply|type)[\s\"'*]{1,3}go\b|\byour call\s*([:.!)*]|$)", re.I | re.M)
SLOP = re.compile(r"\b(delve|delving|robust|seamless(ly)?|leverag(e|es|ed|ing)|comprehensive|crucial|pivotal|"
                  r"testament|tapestry|underscor(e|es|ing)|foster(s|ing|ed)?|streamlin(e|es|ed|ing)|"
                  r"elevat(e|es|ed|ing)|unlock(s|ed|ing)?|empower(s|ed|ing)?|holistic|synerg\w+|cutting.edge|"
                  r"game.?changer|it'?s worth noting|it is important to note|in order to|great question|"
                  r"i'?d be happy to|i hope this helps|let me know if|absolutely!|certainly!)\b", re.I)
BACKREF = re.compile(r"\b(from|in|see|per)\s+(my|our|the)\s+(last|previous|earlier|prior)\s+"
                     r"(note|message|reply|answer|update|response)\b|\bscroll\s+up\b"
                     r"|\b(as|like)\s+i\s+(said|mentioned|noted|wrote)\b"
                     r"|\bas\s+(mentioned|noted|said|stated)\s+(before|earlier|previously)\b", re.I)
NOT_LAST = ("sources", "references", "- [", "http://", "https://", "|", "#", "```")


def mode():
    m = (os.environ.get("NEOCORTEX_REPLY_LINT") or "").lower()
    if not m:
        try:
            with open(os.path.join(NC_HOME, "guards.json")) as f:
                m = str(json.load(f).get("reply_lint") or "")
        except Exception:
            m = ""
    m = m.lower()
    return m if m in ("block", "log", "off") else "block"


def t3_session(inp):
    """A T3 Code chat: T3 drives the agent app with no terminal, so it is told apart by its marks."""
    ep = (inp.get("entrypoint") if isinstance(inp, dict) else "") or os.environ.get("CLAUDE_CODE_ENTRYPOINT", "")
    if ep:
        return ep in ("t3-code", "sdk-ts")
    return bool(os.environ.get("T3CODE_HOME")) and os.environ.get("CLAUDECODE") != "1"


def interactive():
    """True when the agent app or the terminal above it has a terminal. A night job has none."""
    try:
        import subprocess
        table = {}
        out = subprocess.run(["ps", "-axo", "pid=,ppid=,tty="], capture_output=True, text=True, timeout=2).stdout
        for line in out.splitlines():
            parts = line.split()
            if len(parts) >= 3 and parts[0].isdigit() and parts[1].isdigit():
                table[int(parts[0])] = (int(parts[1]), parts[2])
        pid = os.getppid()
        for _ in range(6):
            if pid not in table:
                break
            ppid, tty = table[pid]
            if tty not in ("", "?", "??"):
                return True
            if ppid <= 1:
                break
            pid = ppid
        return False
    except Exception:
        return True


def prose(text):
    """The reply minus code blocks, quoted drafts and email drafts (other people's words)."""
    lines = FENCE.sub("", text).split("\n")
    drop = set(i for i, l in enumerate(lines) if l.lstrip().startswith(">"))
    i = 0
    while i < len(lines):
        if GREETING.match(lines[i].strip()):
            end = next((j for j in range(i + 1, min(len(lines), i + 40)) if SIGNOFF.match(lines[j].strip())), None)
            if end is not None:
                if end + 1 < len(lines) and 0 < len(lines[end + 1].split()) <= 3:
                    end += 1
                drop.update(range(i, end + 1))
                i = end
        i += 1
    return LONG_QUOTE.sub('""', "\n".join(l for i, l in enumerate(lines) if i not in drop))


def last_line_problem(text):
    """Why the last line is not one short plain line, or None."""
    lines = [l.strip() for l in FENCE.sub("", text).split("\n") if l.strip()]
    if not lines:
        return None
    last = lines[-1]
    words = len(last.split())
    if words > MAX_WORDS:
        return "the last line has %d words" % words
    if last.endswith("?"):
        return "the last line is a question"
    if last.lower().startswith(NOT_LAST):
        return "the last line is a list, a link, a table or a heading, not the bottom line"
    return None


def check(text):
    """(send back, logged): the reasons that send the reply back, and the ones only logged."""
    back, logged = [], []
    why = last_line_problem(text)
    if why:
        back.append("Last line is not the bottom line (" + why + "). The person reads only the last line: end "
                    "with one plain line of 25 words or fewer, the outcome and what they must do, or 'nothing'.")
    body = prose(text)
    m = ASK.search(body)
    if m:
        logged.append("Asked permission for reversible work ('%s'): do it, then show the result" % m.group(0).strip())
    m = SLOP.search(body)
    if m:
        logged.append("Filler word '%s': use plain words" % m.group(0))
    m = BACKREF.search(body)
    if m:
        logged.append("Pointed back to an earlier message ('%s'): repeat what they need instead" % m.group(0))
    return back, logged


def log(inp, reasons, sent_back):
    try:
        import datetime
        path = os.environ.get("NEOCORTEX_REPLY_LINT_LOG") or os.path.join(NC_HOME, "logs", "reply-lint.log")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        row = {"ts": datetime.datetime.now().isoformat(timespec="seconds"), "session": inp.get("session_id"),
               "reasons": [r.split(".")[0] for r in reasons], "sent_back": sent_back}
        with open(path, "a") as f:
            f.write(json.dumps(row) + "\n")
    except Exception:
        pass


def main(argv):
    m = mode()
    if m == "off":
        return 0
    try:
        inp = json.load(sys.stdin)
    except Exception:
        return 0
    if not isinstance(inp, dict) or inp.get("stop_hook_active"):
        return 0
    if "--test" not in argv and not (t3_session(inp) or interactive()):
        return 0
    lam = inp.get("last_assistant_message")
    text = (lam.get("text") or "") if isinstance(lam, dict) else (lam if isinstance(lam, str) else "")
    if not text.strip():
        return 0
    back, logged = check(text)
    if m == "log":
        logged, back = back + logged, []
    if back or logged:
        log(inp, back + logged, bool(back))
    if back:
        # Exit 2 with the reason on stderr is the form Claude Code and Codex both honor on Stop: the agent
        # gets one more turn with this as its instruction (stop_hook_active stops a second round).
        sys.stderr.write("Reply check: fix this, then send the whole reply again, once (not just the fix).\n- "
                         + "\n- ".join(back) + "\n")
        return 2
    return 0


if __name__ == "__main__":
    try:
        rc = main(sys.argv[1:])
    except Exception:
        rc = 0
    sys.exit(rc)
