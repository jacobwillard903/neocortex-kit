"""open gate: nothing opens on the person's screen unless they asked for it.

An agent that runs `open report.pdf` puts a window in front of whatever you are doing. Inside T3
Code the file belongs in the thread's side panel; in a terminal, the agent prints the file's full
path and you open it when you want. So a shell `open <file or link>` is refused.

Allowed: `open -a <App>` with no file (starts an app), and any `open` the person asked for in this
chat: then the agent adds `open-gate: ok` to the command. (The focus gate still wants `open -g`, so
even an asked-for file opens behind your front window.)
"""
import os
import re
import shlex

TOOLS = {"Bash"}
# `open` at the start of a command: line start, or after ; & | ( && || $( or `
OPEN_CALL = re.compile(r"(?:^|[;&|(`\n]|\$\()\s*(?:command\s+|exec\s+)?open\s+([^;&|\n]*)")
# Text that is data, not commands: heredoc bodies and quoted strings (commit messages, echo text,
# python -c code). A quoted string becomes one placeholder word, so `open "a b.pdf"` still has a
# target and `open -a "Some App"` still has none.
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?^\s*\2\s*$", re.S | re.M)
QUOTED = re.compile(r'"(?:\\.|[^"\\])*"|\'[^\']*\'')
VALUE_FLAGS = {"-a", "-b", "--env", "--stdout", "--stderr", "--stdin", "-s"}
REASON_T3 = (
    "Blocked by the open gate: this chat runs inside T3 Code, so nothing opens on the person's screen. "
    "Show it in the T3 side panel instead: a web page or local app, open it with the T3 preview tool; "
    "an image or video, embed ![name](<absolute path>) in the reply; any other file, write its absolute "
    "path as inline code (one click opens it in T3's file viewer). Only if the person asked in this "
    "chat to open it on their Mac, add `# open-gate: ok` to the command (and use `open -g`)."
)
REASON_TTY = (
    "Blocked by the open gate: an agent never opens a file or page on the person's screen on its own. "
    "Print the file's absolute path (or the link) in the reply instead; the person opens it when they "
    "want. Only if the person asked in this chat to open it, add `# open-gate: ok` to the command (and "
    "use `open -g`, so it opens behind their front window)."
)


def targets(args):
    """The non-flag arguments of one `open` call."""
    try:
        words = shlex.split(args, comments=True)
    except ValueError:
        words = args.split()
    out, skip = [], False
    for w in words:
        if skip:
            skip = False
            continue
        if w in VALUE_FLAGS:
            skip = True
            continue
        if w == "--" or w.startswith("-"):
            continue
        out.append(w)
    return out


def in_t3():
    """True when T3 Code started this agent: its home is set, or a T3 process is above us."""
    if os.environ.get("T3CODE_HOME"):
        return True
    ep = os.environ.get("CLAUDE_CODE_ENTRYPOINT", "")
    if ep in ("t3-code", "sdk-ts"):
        return True
    import subprocess
    try:
        out = subprocess.run(["ps", "-axo", "pid=,ppid=,command="], capture_output=True, text=True, timeout=2).stdout
    except Exception:
        return False
    table = {}
    for line in out.splitlines():
        f = line.split(None, 2)
        if len(f) >= 2 and f[0].isdigit() and f[1].isdigit():
            table[int(f[0])] = (int(f[1]), f[2] if len(f) > 2 else "")
    pid = os.getppid()
    for _ in range(8):
        if pid <= 1 or pid not in table:
            return False
        ppid, command = table[pid]
        if "T3 Code" in command or "/t3/dist/bin.mjs" in command:
            return True
        pid = ppid
    return False


def command_parts(inp):
    ti = inp.get("tool_input") or {}
    if not isinstance(ti, dict):
        ti = {"command": str(ti)}
    cmd = ti.get("command") or ti.get("cmd") or ""
    # Codex may send argv as a list (["bash", "-lc", "open x.pdf"]): check each part.
    return [str(c) for c in cmd] if isinstance(cmd, list) else [str(cmd)]


def verdict(inp):
    """The reason text when the call opens something on the screen, else None."""
    parts = command_parts(inp)
    if any("open-gate: ok" in c for c in parts):
        return None
    for c in parts:
        c = QUOTED.sub(" Q ", HEREDOC.sub(" ", c))
        if any(targets(m.group(1)) for m in OPEN_CALL.finditer(c)):
            return REASON_T3 if in_t3() else REASON_TTY
    return None
