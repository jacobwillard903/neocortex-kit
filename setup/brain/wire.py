"""Wire NeoCortex into the agent apps, or take pieces out. The one settings merger of the kit: the
memory step runs it as ../memory.sh wire, the guards and defaults steps as ../guards.sh wire.

  wire.py on  <pieces>          add these pieces (none named: the memory set recall,cards,mcp)
  wire.py off <pieces>          take pieces out
  wire.py status [pieces]       JSON: for each piece, each app: true, false, or null (app not here or
                                the piece does not exist for that app)
  wire.py check [pieces]        exit 0 when every named piece is in every app that is here

Memory pieces (the neocortex-memory link):
  recall    a prompt hook: the [Recall] block from your brain        Claude Code and Codex (UserPromptSubmit)
  cards     a prompt hook: the rule cards that fit the task          Claude Code and Codex (UserPromptSubmit)
  export    a reply hook: each chat saved as raw notes for the distiller   Claude Code and Codex (Stop)
  mcp       the brain tool (graphify-brain) Claude Code (~/.claude.json) and Codex (~/.codex/config.toml)
Guard pieces (the neocortex-guards link):
  gates     a tool hook: the message, open, focus and model gates    Claude Code and Codex (PreToolUse)
  ask       a tool hook: the ask gate on the question popup          Claude Code (AskUserQuestion); in Codex
                                                                    the gates hook carries it
  lint      a reply hook: the reply ends with one short plain line   Claude Code and Codex (Stop)
  reinject  the reply rules again after a long chat is shortened     Claude Code (SessionStart, compact) and
                                                                    Codex (PostCompact)
  board     a reply hook: the session board behind /clearable (which  Claude Code and Codex (Stop)
            chats are done, which need you), from the clearable skill
  voice     the voice tool (voicemode): talk to the agent out loud   Claude Code (~/.claude.json) and Codex
            (only after the person said yes to the voice step)      (~/.codex/config.toml)
Settings defaults (Claude Code; Codex only where it has the same setting, the status line):
  env         auto memory off (the folders are the memory), the small background model on Sonnet
              instead of the cheapest model, tool search on
  style       the Plain words talk style in ~/.claude/output-styles/, set as the output style
  statusline  the status line: model, how full the chat is, the 5-hour usage limit. Codex gets the same
              three built-in items in [tui] status_line (when it has none of its own)
  notify      the phone pings: one when a chat waits on your answer, and the agent may push one
  skills      the rarely used kit skills listed by name only, and each description cut to 120
              characters, so the skill list stays short

Where: Claude Code in ~/.claude/settings.json (and ~/.claude.json for the brain tool), Codex in
~/.codex/hooks.json and ~/.codex/config.toml. Codex is touched only when ~/.codex exists. Your own
hooks, servers and settings are never changed or removed: our hooks are the entries whose command runs
one of our links, and a setting is added only when you have none for that key (what we added is noted
in ~/.neocortex/wired.json, so off takes out only that). Running it twice changes nothing the second
time. Codex asks you once to trust new hooks before they run (its own safety check).
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths  # noqa: E402

MARK = "neocortex-memory"
LINK = os.path.join(paths.NC_HOME, "bin", MARK)
GUARDS = "neocortex-guards"
GUARDS_LINK = os.path.join(paths.NC_HOME, "bin", GUARDS)
LINKS = {MARK: LINK, GUARDS: GUARDS_LINK}
SERVER = "graphify-brain"
# The tools the safety gates look at in Claude Code (T3 Code's tools that take a model included).
GATE_MATCHER = ("Bash|Write|Edit|MultiEdit|NotebookEdit|Agent|Task|Workflow|"
                "mcp__t3[-_]code__(delegate_task|t3_thread_launch|create_threads|t3_thread_configure|"
                "schedule_task|update_scheduled_task)")
# piece: link, subcommand, Claude event, Claude matcher (None: no matcher), timeout, Codex (event,
# extra args) or None when Codex has no place for it, the status line Codex shows while it runs.
HOOKS = {
    "recall": (MARK, "recall", "UserPromptSubmit", None, 15, ("UserPromptSubmit", ""), "recalling from your brain"),
    "cards": (MARK, "cards", "UserPromptSubmit", None, 10, ("UserPromptSubmit", ""), None),
    "export": (MARK, "export", "Stop", None, 30, ("Stop", ""), None),
    "gates": (GUARDS, "gates", "PreToolUse", GATE_MATCHER, 10, ("PreToolUse", "--codex"), None),
    "ask": (GUARDS, "ask", "PreToolUse", "AskUserQuestion", 10, None, None),
    "lint": (GUARDS, "lint", "Stop", None, 15, ("Stop", ""), None),
    "reinject": (GUARDS, "reinject", "SessionStart", "compact", 10, ("PostCompact", ""), None),
    "board": (GUARDS, "board", "Stop", None, 10, ("Stop", ""), None),
}
SETTINGS = ("env", "style", "statusline", "skills", "notify")
MCPS = ("mcp", "voice")
ALL = ("recall", "cards", "export", "mcp") + ("gates", "ask", "lint", "reinject", "board", "voice") + SETTINGS
DEFAULT_ON = ("recall", "cards", "mcp")
DEFAULT_ENV = {
    "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL": "claude-sonnet-5-5",
    "ANTHROPIC_SMALL_FAST_MODEL": "claude-sonnet-5-5",
    "ENABLE_TOOL_SEARCH": "true",
}
DEFAULT_NOTIFY = {"inputNeededNotifEnabled": True, "agentPushNotifEnabled": True}
# Codex's own status line items that match the Claude Code one (model | how full the chat is | 5-hour limit).
CODEX_STATUS = ["model-with-reasoning", "context-used", "five-hour-limit"]
STYLE_NAME = "Plain words"
STYLE_SRC = os.path.join(os.path.dirname(HERE), "guards", "plain-words.md")
DESC_CHARS = 120   # each skill's description in the list the agent sees, cut to this many characters
# Kit skills most people use rarely: listed by name only (the agent can still use each one by name).
NAME_ONLY = (
    "blueprint", "brag", "business-doctor", "babysit-pr", "bro", "clearable", "code-doctor", "file-pr",
    "findable", "fleet", "general-video", "grill-me", "harvest", "hyperframes", "hyperframes-animation",
    "hyperframes-audio", "hyperframes-cli", "hyperframes-core", "hyperframes-creative",
    "hyperframes-keyframes", "hyperframes-registry", "hyperframes-studio", "id", "live", "media-use",
    "modernize", "neocortex-design", "not-ai-design", "offload", "post-repurposer", "presentable",
    "receipt-to-books", "resy", "reverse-any-video", "style-sampling", "switch", "takeover", "teach",
    "tutor", "voice-builder", "whoami",
)
CLAUDE_SETTINGS = os.path.join(paths.HOME, ".claude", "settings.json")
CLAUDE_JSON = os.path.join(paths.HOME, ".claude.json")
CODEX_DIR = os.path.join(paths.HOME, ".codex")
CODEX_HOOKS = os.path.join(CODEX_DIR, "hooks.json")
CODEX_CONFIG = os.path.join(CODEX_DIR, "config.toml")
STYLE_DIR = os.path.join(paths.HOME, ".claude", "output-styles")
STYLE_FILE = os.path.join(STYLE_DIR, "plain-words.md")
WIRED = os.path.join(paths.NC_HOME, "wired.json")
BEGIN = "# >>> neocortex memory (managed) >>>"
END = "# <<< neocortex memory (managed) <<<"
TUI_BEGIN = "# >>> neocortex status line (managed) >>>"
TUI_END = "# <<< neocortex status line (managed) <<<"
TUI_MARK = "# neocortex status line (managed)"
# The tool servers we register: name, the link that marks ours, its args, the Codex block markers.
SERVERS = {
    "mcp": (SERVER, MARK, [LINK, "mcp"], BEGIN, END),
    "voice": ("voicemode", GUARDS, [GUARDS_LINK, "voice-mcp"],
              "# >>> neocortex voice (managed) >>>", "# <<< neocortex voice (managed) <<<"),
}


def q(s):
    return "'" + s.replace("'", "'\\''") + "'" if re.search(r"[^A-Za-z0-9_./-]", s) else s


def command(piece, codex=False):
    link, sub, _, _, _, cx, _ = HOOKS[piece]
    extra = cx[1] if (codex and cx and cx[1]) else ""
    return "/bin/bash %s %s%s" % (q(LINKS[link]), sub, " " + extra if extra else "")


def ours(cmd, piece):
    link, sub = HOOKS[piece][0], HOOKS[piece][1]
    return isinstance(cmd, str) and link in cmd and re.search(r"\s%s(\s|$)" % sub, cmd) is not None


def load(path):
    d = paths.read_json(path, None)
    if d is None and os.path.exists(path):
        raise SystemExit("%s is not valid JSON; left it alone" % path)
    return d if isinstance(d, dict) else {}


def save(path, data, before):
    if json.dumps(data, sort_keys=True) == json.dumps(before, sort_keys=True):
        return False
    paths.write_json(path, data)
    return True


# ---------------------------------------------------------------- hooks (both apps, same shape)

def where(piece, codex):
    """(event, matcher) for this app, or None when the app has no place for the piece."""
    _, _, event, matcher, _, cx, _ = HOOKS[piece]
    if codex:
        return (cx[0], "") if cx else None
    return (event, matcher)


def hooks_set(data, piece, on, codex):
    w = where(piece, codex)
    if w is None:
        return
    event, matcher = w
    timeout, msg = HOOKS[piece][4], HOOKS[piece][6]
    hooks = data.setdefault("hooks", {})
    groups = hooks.get(event) or []
    want = command(piece, codex)
    found = False
    for g in groups:
        same = g.get("matcher") == matcher if matcher is not None else g.get("matcher") in (None, "")
        for h in g.get("hooks") or []:
            if ours(h.get("command"), piece):
                if on and not found and same:
                    h["command"], h["timeout"], found = want, timeout, True
                    if codex and msg:
                        h["statusMessage"] = msg
                else:
                    h["_drop"] = True
        g["hooks"] = [h for h in g.get("hooks") or [] if not h.get("_drop")]
    groups = [g for g in groups if g.get("hooks")]
    if on and not found:
        h = {"type": "command", "command": want, "timeout": timeout}
        if codex and msg:
            h["statusMessage"] = msg
        g = {"hooks": [h]} if matcher is None else {"matcher": matcher, "hooks": [h]}
        groups.append(g)
    if groups:
        hooks[event] = groups
    else:
        hooks.pop(event, None)
    if not hooks:
        data.pop("hooks", None)


def hooks_has(data, piece, codex=False):
    w = where(piece, codex)
    if w is None:
        return None
    return any(ours(h.get("command"), piece) for g in (data.get("hooks") or {}).get(w[0]) or []
               for h in g.get("hooks") or [])


# ---------------------------------------------------------------- settings defaults (Claude Code)

def style_text():
    try:
        with open(STYLE_SRC, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def style_is_ours(path):
    try:
        with open(path, encoding="utf-8") as f:
            head = f.read(400)
    except OSError:
        return False
    return ("name: %s" % STYLE_NAME) in head


def settings_set(data, piece, on, wired):
    """Add (or take out) a settings default in the Claude Code settings dict. Never a value the person set."""
    mine = wired.setdefault(piece, {})
    if piece == "env":
        env = data.setdefault("env", {})
        for k, v in DEFAULT_ENV.items():
            if on and k not in env:
                env[k], mine[k] = v, v
            elif not on and k in mine:
                if env.get(k) == mine[k]:
                    env.pop(k, None)
                mine.pop(k, None)
        if not env:
            data.pop("env", None)
    elif piece == "notify":
        for k, v in DEFAULT_NOTIFY.items():
            if on and k not in data:
                data[k], mine[k] = v, v
            elif not on and k in mine:
                if data.get(k) == mine[k]:
                    data.pop(k, None)
                mine.pop(k, None)
    elif piece == "skills":
        ov = data.setdefault("skillOverrides", {})
        for k in NAME_ONLY:
            if on and k not in ov:
                ov[k], mine[k] = "name-only", "name-only"
            elif not on and k in mine:
                if ov.get(k) == "name-only":
                    ov.pop(k, None)
                mine.pop(k, None)
        if not ov:
            data.pop("skillOverrides", None)
        if on and "skillListingMaxDescChars" not in data:
            data["skillListingMaxDescChars"], mine["skillListingMaxDescChars"] = DESC_CHARS, DESC_CHARS
        elif not on and "skillListingMaxDescChars" in mine:
            if data.get("skillListingMaxDescChars") == mine["skillListingMaxDescChars"]:
                data.pop("skillListingMaxDescChars", None)
            mine.pop("skillListingMaxDescChars", None)
    elif piece == "statusline":
        cur = data.get("statusLine")
        if on and cur is None:
            data["statusLine"] = {"type": "command", "command": "/bin/bash %s statusline" % q(GUARDS_LINK)}
        elif not on and isinstance(cur, dict) and GUARDS in str(cur.get("command") or ""):
            data.pop("statusLine", None)
    elif piece == "style":
        if on:
            text = style_text()
            if text and (not os.path.exists(STYLE_FILE) or style_is_ours(STYLE_FILE)):
                cur = None
                try:
                    with open(STYLE_FILE, encoding="utf-8") as f:
                        cur = f.read()
                except OSError:
                    pass
                if cur != text:
                    os.makedirs(STYLE_DIR, exist_ok=True)
                    with open(STYLE_FILE, "w", encoding="utf-8") as f:
                        f.write(text)
            if "outputStyle" not in data:
                data["outputStyle"], mine["outputStyle"] = STYLE_NAME, STYLE_NAME
        else:
            if mine.get("outputStyle") and data.get("outputStyle") == mine["outputStyle"]:
                data.pop("outputStyle", None)
            mine.pop("outputStyle", None)
            if style_is_ours(STYLE_FILE):
                os.remove(STYLE_FILE)
    if not mine:
        wired.pop(piece, None)


def settings_has(data, piece):
    if piece == "env":
        env = data.get("env") or {}
        return all(k in env for k in DEFAULT_ENV)
    if piece == "skills":
        ov = data.get("skillOverrides") or {}
        return all(k in ov for k in NAME_ONLY) and "skillListingMaxDescChars" in data
    if piece == "statusline":
        return data.get("statusLine") is not None
    if piece == "notify":
        return all(k in data for k in DEFAULT_NOTIFY)
    if piece == "style":
        return "outputStyle" in data and (os.path.exists(STYLE_FILE) or data.get("outputStyle") != STYLE_NAME)
    return False


# ---------------------------------------------------------------- tool servers (the brain tool, the voice tool)

def _ours_server(cur, piece):
    mark, sub = SERVERS[piece][1], SERVERS[piece][2][-1]
    blob = json.dumps(cur) if isinstance(cur, dict) else ""
    return mark in blob and sub in blob


def claude_mcp_set(on, piece="mcp"):
    name, _, args, _, _ = SERVERS[piece]
    before = load(CLAUDE_JSON)
    data = json.loads(json.dumps(before))
    servers = data.setdefault("mcpServers", {})
    cur = servers.get(name)
    mine = _ours_server(cur, piece)
    if on and (cur is None or mine):
        servers[name] = {"type": "stdio", "command": "/bin/bash", "args": list(args), "env": {}}
    elif not on and mine:
        servers.pop(name, None)
    if not servers:
        data.pop("mcpServers", None)
    save(CLAUDE_JSON, data, before)
    return "kept yours" if (on and cur is not None and not mine) else None


def claude_mcp_has(piece="mcp"):
    cur = (load(CLAUDE_JSON).get("mcpServers") or {}).get(SERVERS[piece][0])
    return isinstance(cur, dict)


def codex_text():
    try:
        with open(CODEX_CONFIG, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def codex_write(text):
    os.makedirs(CODEX_DIR, exist_ok=True)
    tmp = CODEX_CONFIG + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, CODEX_CONFIG)


def codex_strip(text, begin=BEGIN, end=END):
    return re.sub(r"\n?%s\n.*?%s\n?" % (re.escape(begin), re.escape(end)), "\n", text, flags=re.S)


def codex_mcp_set(on, piece="mcp"):
    name, _, args, begin, end = SERVERS[piece]
    text = codex_text()
    rest = codex_strip(text, begin, end)
    theirs = re.search(r"(?m)^\[mcp_servers\.(\"?)%s\1\]" % re.escape(name), rest)
    new = rest.rstrip("\n") + "\n" if rest.strip() else ""
    note = None
    if on and theirs:
        note = "kept yours"
    elif on:
        block = "%s\n[mcp_servers.%s]\ncommand = \"/bin/bash\"\nargs = [%s]\n%s\n" % (
            begin, name, ", ".join(json.dumps(a) for a in args), end)
        new = (new + "\n" if new else "") + block
    if new != text and not (not on and text == rest):
        codex_write(new)
    return note


def codex_mcp_has(piece="mcp"):
    return re.search(r"(?m)^\[mcp_servers\.(\"?)%s\1\]" % re.escape(SERVERS[piece][0]), codex_text()) is not None


# ---------------------------------------------------------------- the Codex status line ([tui] status_line)

def _tui_scan(text):
    """Where the person's own Codex status line is. Returns (theirs, tui_header_line_index or None,
    inline): theirs is True when a status_line is already set (or tui is an inline table we cannot add to)."""
    table, header, theirs, inline = None, None, False, False
    for i, line in enumerate(text.split("\n")):
        m = re.match(r"^\s*\[\s*([^\[\]]+?)\s*\]\s*(#.*)?$", line)
        if m:
            table = m.group(1).strip().strip('"')
            if table == "tui" and header is None:
                header = i
            continue
        if re.match(r"^\s*\[\[", line):
            table = "[array]"
            continue
        if table == "tui" and re.match(r"^\s*status_line\s*=", line):
            theirs = True
        if table is None and re.match(r"^\s*tui\.status_line\s*=", line):
            theirs = True
        if table is None and re.match(r"^\s*tui\s*=", line):
            inline = True
    return theirs, header, inline


def codex_tui_strip(text):
    text = codex_strip(text, TUI_BEGIN, TUI_END)
    return "\n".join(l for l in text.split("\n") if not l.rstrip().endswith(TUI_MARK))


def codex_tui_set(on):
    text = codex_text()
    rest = codex_tui_strip(text)
    note = None
    new = rest
    if on:
        theirs, header, inline = _tui_scan(rest)
        items = "[%s]" % ", ".join(json.dumps(x) for x in CODEX_STATUS)
        if theirs or inline:
            note = "kept yours"
        elif header is not None:
            lines = rest.split("\n")
            lines.insert(header + 1, "status_line = %s  %s" % (items, TUI_MARK))
            new = "\n".join(lines)
        else:
            base = rest.rstrip("\n") + "\n" if rest.strip() else ""
            new = (base + "\n" if base else "") + "%s\n[tui]\nstatus_line = %s\n%s\n" % (TUI_BEGIN, items, TUI_END)
    if new != text:
        codex_write(new)
    return note


def codex_tui_has():
    theirs, _, inline = _tui_scan(codex_tui_strip(codex_text()))
    return theirs or inline or TUI_MARK in codex_text() or TUI_BEGIN in codex_text()


# ---------------------------------------------------------------- commands

def apply(pieces, on):
    notes = []
    before = load(CLAUDE_SETTINGS)
    data = json.loads(json.dumps(before))
    wired_before = paths.read_json(WIRED, {}) or {}
    wired = json.loads(json.dumps(wired_before))
    for p in pieces:
        if p in HOOKS:
            hooks_set(data, p, on, codex=False)
        elif p in SETTINGS:
            settings_set(data, p, on, wired)
    save(CLAUDE_SETTINGS, data, before)
    if wired != wired_before:
        paths.write_json(WIRED, wired)
    for p in MCPS:
        if p in pieces and claude_mcp_set(on, p):
            notes.append("Claude Code already had a %s server; kept yours" % SERVERS[p][0])
    if os.path.isdir(CODEX_DIR):
        before = load(CODEX_HOOKS)
        data = json.loads(json.dumps(before))
        for p in pieces:
            if p in HOOKS:
                hooks_set(data, p, on, codex=True)
        if data or os.path.exists(CODEX_HOOKS):
            save(CODEX_HOOKS, data, before)
        for p in MCPS:
            if p in pieces and codex_mcp_set(on, p):
                notes.append("Codex already had a %s server; kept yours" % SERVERS[p][0])
        if "statusline" in pieces and codex_tui_set(on):
            notes.append("Codex already has a status line; kept yours")
    return notes


def status(pieces):
    claude = load(CLAUDE_SETTINGS)
    codex = load(CODEX_HOOKS) if os.path.isdir(CODEX_DIR) else None
    out = {}
    for p in pieces:
        if p in MCPS:
            out[p] = {"claude": claude_mcp_has(p), "codex": codex_mcp_has(p) if codex is not None else None}
        elif p == "statusline":
            out[p] = {"claude": settings_has(claude, p), "codex": codex_tui_has() if codex is not None else None}
        elif p in SETTINGS:
            out[p] = {"claude": settings_has(claude, p), "codex": None}
        else:
            out[p] = {"claude": hooks_has(claude, p), "codex": hooks_has(codex, p, codex=True) if codex is not None else None}
    return out


def main(argv):
    if not argv or argv[0] not in ("on", "off", "status", "check"):
        print(__doc__.strip())
        return 2
    pieces = [p for a in argv[1:] for p in a.split(",") if p] or (list(DEFAULT_ON) if argv[0] != "status" else list(ALL))
    bad = [p for p in pieces if p not in ALL]
    if bad:
        print("unknown piece: %s (pieces: %s)" % (", ".join(bad), ", ".join(ALL)))
        return 2
    if argv[0] in ("on", "off"):
        for n in apply(pieces, argv[0] == "on"):
            print(n)
        return 0
    st = status(pieces)
    if argv[0] == "status":
        print(json.dumps(st, indent=2))
        return 0
    return 0 if all(v is not False for row in st.values() for v in row.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
