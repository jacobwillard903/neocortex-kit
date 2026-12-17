"""focus gate: no agent takes the person's mouse, keyboard or front window on this Mac.

You work at this Mac while your agents work beside you. An agent that clicks, types keys, or brings
an app to the front fights you for the screen: your typing lands in the wrong window, a click hits
the wrong button. So on the Mac you sit at, the gate refuses anything that would take the screen,
and there is no in-chat way around it. Agents work in the background instead. You can turn this one
gate off yourself (setup/README.md, "Guards"), never an agent on its own.

Where it applies: a shell command that runs on this Mac (a Mac only; elsewhere there is no screen to
take). ssh to another computer is not your screen and stays allowed.

Denied only when something runs it (a word in grep, git, echo or cat is data):
  osascript code (-e, a script file, a heredoc, a pipe) with activate, set frontmost / frontmost to
    true, keystroke, key code / key down / key up, click at, open location, or a `do shell script`
    that does one of these;
  cliclick, any use;
  python / node / swift / ruby / perl code (-c / -e, a script file, a heredoc) with NSApp.activate,
    activateIgnoringOtherApps, activateWithOptions, .activate(), CGEventPost, made-up mouse or key
    events, CGWarpMouseCursorPosition, a mouse and keyboard library, Chrome's /json/new or
    /json/activate, Target.activateTarget, bringToFront, --new-window, a Playwright or Puppeteer
    newPage() on a running Chrome, Target.createTarget with no background, NSWorkspace open,
    webbrowser.open, or AppleScript inside it that does one of the osascript things;
  curl or wget to /json/new or /json/activate; Chrome started with a window or --new-window;
  `open` of anything without -g; screencapture's mouse modes (-i -s -w -W) and -P / -U.
A script file the command runs (bash x.sh, ./x.sh, node x.mjs, python3 x.py, osascript x.applescript,
swift x.swift, a file a heredoc or echo wrote earlier in the same command) is read (256 KB) and checked
the same way.
Not caught: a compiled program, a script that builds its code at run time or reads it from elsewhere,
a package script (npm run, make, swift run), a script reached only through another script that holds
none of these words, a script run by a bare name on PATH or with no hint that it runs (FILE_HINT), an
app that brings itself forward when it starts.

gate-front.sh starts Python for this gate only when the payload holds one of its words or a script-run
word. Keep those words a superset of everything below.
"""
import json, os, re, shlex, sys

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.abspath(__file__))
REASON = (
    "Blocked by the focus gate: this would take the front window, the mouse or the keyboard on the "
    "person's Mac ({what}). The person works at this screen; their mouse and keyboard are theirs.\n"
    "Do the job in the background instead: websites through the browser tools (they make tabs in the "
    "background); a Chrome you drive yourself through Target.createTarget with background: true; "
    "`open -g` to start an app or show a file the person asked for; accessibility actions aimed at a "
    "named element, without activating the app first; the app's own command line, API or files; "
    "pictures with `screencapture -x -l <window id>`. If only hands at the screen can do it, stop and "
    "say so in your last line: the person does that part."
)
CAP = 256 * 1024          # bytes read from a script file
SHELL_PARSE_CAP = 64 * 1024  # a bigger shell file gets the word scan only (shlex is slow)
# The gate's own files hold its words as data; running them never touches the screen.
SELF = tuple(os.path.join(HERE, f) for f in ("focus_gate.py", "gates.py", "gate-front.sh"))

I = re.I
# AppleScript and JXA, the code osascript runs. AppleScript words are case-free.
APPLE = [
    (re.compile(r"\bactivate\b", I), "activate"),
    (re.compile(r"\bset\s+(?:the\s+)?frontmost\b|\bfrontmost\s+to\s+true\b|\.frontmost\s*=\s*true|setfrontmost", I),
     "set frontmost"),
    (re.compile(r"\bkeystroke\b|\bkey\s+(?:code|down|up)\b|\bkey(?:code|down|up)\s*\(", I), "keystroke or key code"),
    (re.compile(r"\bclick\s+at\b|\bclick\s*\(\s*\{\s*at\b", I), "click at a screen position"),
    (re.compile(r"cliclick", I), "cliclick"),
    (re.compile(r"\bopen\s+location\b", I), "open location, which brings the browser forward"),
]
# AppleScript inside other code (a python subprocess call, a shell file): only the sure words.
APPLE_IN = re.compile(r"osascript|system\s+events|tell\s+app", I)
APPLE_NARROW = [
    (re.compile(r"\bto\s+activate\b|\bactivate\s+app(?:lication)?\b", I), "activate"),
] + APPLE[1:4]
DO_SHELL = re.compile(r'do\s+shell\s+script\s+"((?:\\.|[^"\\])*)"', I)
DO_SHELL_JXA = re.compile(r"""doShellScript\s*\(\s*(["'])((?:\\.|(?!\1).)*)\1""")
CHROME_TAB = re.compile(r"/json/(?:activate|new)\b")
# Code in any language (python, node, swift, ruby, perl, a shell file's text).
# API calls: checked in the code with its strings and comments blanked, so a script that only edits
# a file holding these words (old and new text in strings) passes.
CODE_API = [
    (re.compile(r"NSApp(?:lication\.shared)?\s*\.\s*activate|activateIgnoringOtherApps|activateWithOptions"
                r"|\.activate\s*\(\s*(?:\)|options\s*:)"), "activate an app"),
    (re.compile(r"CGEventPost|CGEventCreate(?:Mouse|Keyboard)Event|CGEvent\s*\(\s*(?:mouse|keyboard)EventSource"
                r"|\.post\s*\(\s*tap\s*:|CGWarpMouseCursorPosition|CGDisplayMoveCursorToPoint"),
     "made-up mouse or key events"),
    (re.compile(r"\b(?:pyautogui|pynput)\b"), "a mouse and keyboard library"),
    (re.compile(r"\bbringToFront\s*\("), "bringToFront"),
    (re.compile(r"\bwebbrowser\s*\.\s*open"), "webbrowser.open, which brings the browser forward"),
]
# Words that live in strings (a URL, a CDP method, an argv): checked in the full text, but only when
# the code can run something at all (RUNS), so a pure file editor passes.
CODE_STR = [
    (CHROME_TAB, "Chrome's /json/new or /json/activate"),
    (re.compile(r"activateTarget|bringToFront"), "Target.activateTarget or bringToFront"),
    (re.compile(r"--new-window\b"), "--new-window"),
    (re.compile(r"cliclick", I), "cliclick"),
    (re.compile(r"\brobotjs\b|@nut-tree|\bnut-js\b"), "a mouse and keyboard library"),
]
# Strings and comments, leftmost first (python, js, swift, ruby; approximate).
LITERALS = re.compile(r'"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\''
                      r"|`(?:\\.|[^`\\])*`|(?<![:\w])//[^\n]*|/\*[\s\S]*?\*/|(?:^|(?<=\s))#[^\n]*", re.M)
# Code that can act: start a process, talk to the network or a browser, or call AppKit / Quartz.
RUNS = re.compile(r"\b(?:subprocess|system|popen|Popen|spawn|spawnSync|fork|fetch|WebSocket|urlopen|urllib|requests"
                  r"|http|https|net|socket|chromium|puppeteer|playwright|CDP|cdp|NSAppleScript|OSAKit|Quartz|AppKit"
                  r"|Cocoa|ctypes|objc|ObjC|NSWorkspace|NSApp\w*|NSRunningApplication|NSTask|Process|CGEvent\w*"
                  r"|webbrowser|pyautogui|pynput|robot\w*|shell_exec|IO|Open3)\b"
                  r"|\bexec(?:Sync|File|FileSync|a|ve|vp|vpe|l|lp|le)?\s*\(|`|\$\.")
CDP_NEWPAGE = re.compile(r"\bnewPage\s*\(")
CDP_ATTACH = re.compile(r"connectOverCDP|puppeteer\s*\.\s*connect|browserWSEndpoint|browserURL")
CREATE_TARGET = re.compile(r"createTarget")
BACKGROUND = re.compile(r"\bbackground\b")
NSWS_OPEN = re.compile(r"NSWorkspace[\s\S]{0,300}?\.(?:open(?:URL|Application|URLs)?|launchApplication)\s*\(")
ACTIVATES_OFF = re.compile(r"activates\s*=\s*(?:false|NO|False)|setActivates_\(\s*False")
# `open` handed to a subprocess: run(["open", ...]), spawn('open', [...]), system("open -a X").
OPEN_LIST = re.compile(r"""(?:spawn\w*|exec\w*|run|call|check_call|check_output|Popen)\s*\(\s*\[?\s*"""
                       r"""["'](?:/usr/bin/)?open["']\s*,([^\])]*)""")
OPEN_STR = re.compile(r"""(?:system|exec\w*|popen|run|call|check_output|spawn\w*|shell_exec)\s*\(\s*f?["'`]"""
                      r"""(?:/usr/bin/)?open\s+([^"'`]*)""")
G_FLAG = re.compile(r"""(?:^|[\s"',])-g(?:$|[\s"',])""")

SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
PY = re.compile(r"python(?:\d(?:\.\d+)?)?w?$")
NODES = {"node", "nodejs", "bun", "deno", "tsx", "ts-node"}
CODERS = {"ruby", "perl", "swift"}
HTTP = {"curl", "wget", "http", "https", "xh"}
SCRIPT_EXT = (".sh", ".bash", ".zsh", ".command", ".py", ".mjs", ".js", ".cjs", ".ts", ".rb", ".pl",
              ".swift", ".applescript", ".scpt", ".jxa")
SHELL_EXT = (".sh", ".bash", ".zsh", ".command")
APPLE_EXT = (".applescript", ".scpt", ".jxa")
LOCAL = {"localhost", "127.0.0.1", "::1"}
SSH_VALUE = set("bcDEeFIiJLlmOopQRSWwB")
PREFIX = {"{", "}", "!", "if", "then", "elif", "else", "do", "while", "until", "time", "command", "exec",
          "nohup", "builtin", "noglob", "xcrun"}
FLAG_PREFIX = {"nice": {"-n"}, "env": {"-u", "-S", "-C"}, "caffeinate": {"-t", "-w"},
               "sudo": {"-u", "-g", "-h", "-p", "-C"}, "arch": set(),
               "xargs": {"-I", "-n", "-P", "-L", "-s", "-d", "-E", "-J", "-R"}}
ASSIGN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")
HEREDOC = re.compile(r"(?<!<)<<(?!<)(-?)[ \t]*(['\"]?)([A-Za-z_][\w.-]*)\2([^\n]*)\n(.*?)(?:^[ \t]*\3[ \t]*$|\Z)",
                     re.S | re.M)
REDIR = {"<<", "<<-", "<<<", "<", ">", ">>", ">|", "&>", "&>>", ">&", "<&", "<>"}
# A script file is read only when the payload shows one may run (FILE_HINT), the same test gate-front.sh
# makes, so its word check stays a superset: a script name at a command start (the command's first
# word, after ; & | ( [ ` a newline, or nohup / sudo / timeout N ...), ./ or ../ there,
# an interpreter word then a space, a
# pipe into an interpreter, or osascript. ASCII spaces only, case as written (gate-front.sh matches the
# same, looser). Checked on the payload without its "tool_name":"Bash" field.
_SEP = (r'(?:"(?:command|cmd)":|[;&|(\[`]|\\[nt]|'
        r"|\b(?:nohup|time|exec|command|then|do|else|sudo|caffeinate|env) |\btimeout [0-9.]+[smh]? )")
_GAP = r"(?:[ \t\r\n\f\v\"']|\\[nt\"])*"
_INTERP = r"(?:node|nodejs|bun|deno|tsx|ts-node|python[0-9.]*w?|bash|sh|zsh|dash|ksh|ruby|perl|swift)"
_WS = r"(?:[ \t\r\n\f\v]|\\[nt])"
# Settings in front of a script (NO_LAUNCH=1 ./build.sh) do not hide it (2026-11-13: the HomeBase build
# with NO_LAUNCH=1 skipped the file read). gate-front.sh's fh_asg is the same test.
_ASG = r"(?:[A-Za-z_][A-Za-z0-9_]*=[^ \t\r\n\f\v\"'\\]*" + _WS + r"+)*"
FILE_HINT = re.compile(
    _SEP + _GAP + _ASG + r"(?:\.\.?/|[^ \t\r\n\f\v\"'\\]*\.(?:sh|bash|zsh|command|py|mjs|js|cjs|ts|rb|pl|swift|applescript|scpt|jxa)"
    r"(?![A-Za-z0-9_]))"
    r"|(?:[^A-Za-z0-9_.\-]|\\[nt])" + _INTERP + _WS + r"+(?:-[^ \t\r\n\f\v\\]*" + _WS + r"+)*(?:[^ \t\r\n\f\v\\\-]|\\\")"
    r"|\|" + _WS + r"*(?:[^ \t\r\n\f\v]*/)?" + _INTERP + r"(?![A-Za-z0-9_])"
    r"|(?i:osascript)")
NO_TOOL = re.compile(r'"tool_name": ?"Bash"')
READ_OK = True  # verdict() sets it from the payload
PUNCT = set(";&|()<>\n")


def on_this_mac():
    """The gate guards a Mac's screen. NEOCORTEX_FOCUS_GATE=on|off overrides (tests, or the person's
    own off switch, which guards.json also holds)."""
    v = (os.environ.get("NEOCORTEX_FOCUS_GATE") or "").lower()
    if v in ("on", "off"):
        return v == "on"
    return sys.platform == "darwin"


def resolve(here, word):
    if not word or "$" in word or "`" in word:
        return None
    word = os.path.expanduser(word)
    if not os.path.isabs(word):
        if here is None:
            return None
        word = os.path.join(here, word)
    return os.path.normpath(word)


def read(here, word, written, files=True):
    """The text of a script file (written earlier in this command, or on disk), or None.
    files=False (off this Mac): only what this command wrote, since gate-front.sh's words see only the payload."""
    if word in written:
        return written[word]
    p = resolve(here, word)
    if p is None:
        return None
    if p in written:
        return written[p]
    if not files or not READ_OK:
        return None
    if p in SELF or p.startswith(SELF[-1]):
        return None
    try:
        with open(p, "rb") as f:
            b = f.read(CAP)
    except OSError:
        return None
    if b"\0" in b[:8192]:
        if not b.startswith(b"FasdUAS"):
            return None  # a compiled program: not readable here
        # A compiled AppleScript keeps each command as a 4-letter event code.
        words = [w for c, w in ((b"actv", "activate"), (b"kprs", "keystroke"), (b"kcod", "key code"),
                                (b"GURL", "open location")) if c in b]
        return b.decode("latin-1") + "\n" + "\n".join(words)
    return b.decode("utf-8", "replace")


def segments(cmd, bodies):
    """The simple commands in cmd, in order: words, where stdin comes from, where stdout goes."""
    lex = shlex.shlex(cmd, posix=True, punctuation_chars=";&|()<>")
    lex.whitespace = " \t\r"  # a newline ends a command
    lex.commenters = ""
    lex.wordchars += ":@%+,^[]{}!#$"
    segs, cur, pending, comment, piped = [], None, None, False, False

    def new(p):
        return {"words": [], "stdin": None, "out": None, "piped": p}
    cur = new(False)
    for t in lex:
        if comment:
            if "\n" in t:
                comment = False
                segs.append(cur)
                cur = new(False)
            continue
        if pending:
            op, pending = pending, None
            if op in ("<<", "<<-"):
                cur["stdin"] = ("text", bodies.get(t, ""))
            elif op == "<<<":
                cur["stdin"] = ("text", t)
            elif op == "<":
                cur["stdin"] = ("file", t)
            elif op in (">", ">>", ">|", "&>", "&>>"):
                cur["out"] = t
            continue
        if t in REDIR:
            if cur["words"] and cur["words"][-1].isdigit():
                cur["words"].pop()  # the 2 of 2>&1
            pending = t
            continue
        if set(t) <= PUNCT:  # only shell punctuation: ; && | ( ) and the like
            segs.append(cur)
            cur = new(t in ("|", "|&"))
            continue
        if t.startswith("#") and not t.startswith("#!"):
            comment = True
            continue
        cur["words"].append(t)
    segs.append(cur)
    return [s for s in segs if s["words"] or s["stdin"]]


def strip_prefix(w):
    i = 0
    while i < len(w):
        x = w[i]
        if x in PREFIX or ASSIGN.match(x):
            i += 1
        elif os.path.basename(x) in FLAG_PREFIX:
            vals = FLAG_PREFIX[os.path.basename(x)]
            i += 1
            while i < len(w) and (w[i].startswith("-") or ASSIGN.match(w[i])):
                i += 2 if w[i] in vals else 1
        elif x in ("timeout", "gtimeout"):
            i += 1
            while i < len(w) and w[i].startswith("-"):
                i += 1
            i += 1  # the duration
        else:
            break
    return w[i:]


def first_plain(args, value_flags=()):
    skip = False
    for a in args:
        if skip:
            skip = False
        elif a in value_flags:
            skip = True
        elif a == "-" or not a.startswith("-"):
            return a
    return None


def out_text(seg, here, written, files=True):
    """What a command in a pipe hands to the next one, as far as it can be known."""
    w = strip_prefix(seg["words"])
    if not w:
        return None
    head = os.path.basename(w[0]).lower()
    if head in ("echo", "printf"):
        return " ".join(x for x in w[1:] if not (head == "echo" and x in ("-n", "-e", "-E")))
    if head == "cat":
        if seg["stdin"]:
            return stdin_text(seg, None, here, written, files)
        return "\n".join(filter(None, (read(here, x, written, files) for x in w[1:] if not x.startswith("-"))))
    return " ".join(w)


def stdin_text(seg, prev, here, written, files=True):
    st = seg["stdin"]
    if st:
        kind, v = st
        return v if kind == "text" else read(here, v, written, files)
    if seg["piped"] and prev is not None:
        return out_text(prev, here, written, files)
    return None


def apple(text, depth):
    for rx, what in APPLE:
        if rx.search(text):
            return "osascript: " + what
    for rx, g in ((DO_SHELL, 1), (DO_SHELL_JXA, 2)):
        for m in rx.finditer(text):
            inner = m.group(g).replace('\\"', '"').replace("\\'", "'").replace("\\\\", "\\")
            why = scan(inner, True, None, depth + 1)
            if why:
                return "do shell script: " + why
    return None


# Every word code() can act on, lowercased: a file holding none of them is passed in one quick look
# (a 100 KB script costs well under a millisecond instead of tens).
MIGHT = ("activate", "frontmost", "keystroke", "keycode", "keydown", "keyup", "click", "cgevent", "cgwarp",
         "cgdisplaymove", ".post", "pyautogui", "pynput", "bringtofront", "webbrowser", "newpage", "nsworkspace",
         "/json/", "new-window", "robotjs", "nut-tree", "nut-js", "createtarget", 'open"', "open'", '"open ',
         "'open ", "`open ", "bin/open")
KEY_WORDS = re.compile(r"key\s+(?:code|down|up)", re.I)


def might(text):
    low = text.lower()
    return any(w in low for w in MIGHT) or bool(KEY_WORDS.search(text))


def code(text, depth, shell=False):
    if not might(text):
        return None
    bare = LITERALS.sub(lambda m: '""' if m.group(0)[0] in "\"'`" else " ", text)  # no strings, no comments
    text = LITERALS.sub(lambda m: m.group(0) if m.group(0)[0] in "\"'`" else " ", text)  # no comments
    for rx, what in CODE_API:
        if rx.search(bare):
            return what
    if CDP_NEWPAGE.search(bare) and CDP_ATTACH.search(bare):
        return "a Playwright or Puppeteer newPage() on a running Chrome"
    if NSWS_OPEN.search(bare) and not ACTIVATES_OFF.search(text):
        return "NSWorkspace open, which brings the app forward"
    if not shell and not RUNS.search(bare):
        return None  # it only reads and writes files: its words are data
    for rx, what in CODE_STR:
        if rx.search(text):
            return what
    if CREATE_TARGET.search(text) and not BACKGROUND.search(text):
        return "Target.createTarget without background: true"
    for rx in (OPEN_LIST, OPEN_STR):
        for m in rx.finditer(text):
            if not G_FLAG.search(m.group(1)):
                return "open without -g, from code"
    if APPLE_IN.search(text):
        for rx, what in APPLE_NARROW:
            if rx.search(text):
                return "AppleScript: " + what
    return None


# A shell file is parsed only when it holds a word its commands could act on (code()'s words, or a
# command this gate checks); a script that only calls other scripts is not followed.
SHELL_MIGHT = ("osascript", "open", "screencapture", "chrom", "ssh", "eval")


def shell_file(text, local, here, depth):
    low = text.lower()
    if not (might(text) or any(w in low for w in SHELL_MIGHT)):
        return None
    why = scan(text, local, here, depth + 1) if len(text) <= SHELL_PARSE_CAP else None
    if why or not local:
        return why
    return code(text, depth, shell=True)


def open_call(args):
    """Why an `open` call takes the front, or None."""
    bg = target = chrome = False
    after = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--args":
            after = args[i + 1:]
            break
        if a in ("-g", "--background") or (a.startswith("-") and not a.startswith("--") and a[1:].isalpha()
                                            and "g" in a[1:]):
            bg = True
        if a in ("-a", "-b") and i + 1 < len(args):
            target = True
            chrome = chrome or "chrom" in args[i + 1].lower()
            i += 1
        elif a in ("--env", "--stdout", "--stderr", "--stdin", "-s", "-u"):
            i += 1
        elif not a.startswith("-"):
            target = True
            chrome = chrome or "chrom" in a.lower()
        i += 1
    if chrome and not {"--no-startup-window", "--headless", "--headless=new"} & set(after):
        return "starting Chrome with a window (Chrome brings itself forward)"
    if "--new-window" in after:
        return "--new-window"
    if target and not bg:
        return "open without -g"
    return None


def screencapture(args):
    for a in args:
        if a.startswith("-") and not a.startswith("--"):
            for ch in a[1:]:
                if ch in "lRtTDVGBk":
                    break  # a flag that takes a value; the rest of the word is the value
                if ch in "isWwPU":
                    return "screencapture -%s (takes the mouse or brings a window forward)" % ch
    return None


def ssh_split(args):
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--":
            i += 1
            break
        if a.startswith("-") and len(a) > 1:
            i += 2 if len(a) == 2 and a[1] in SSH_VALUE else 1
            continue
        break
    return (args[i], args[i + 1:]) if i < len(args) else (None, [])


def segment(s, prev, local, st, depth):
    w = strip_prefix(s["words"])
    here, written = st["here"], st["written"]
    if not w:
        return None
    head = os.path.basename(w[0]).lower()
    args = w[1:]
    if head in ("cd", "pushd"):
        to = [x for x in args if x == "-" or not x.startswith("-")]
        st["here"] = HOME if not to else (None if to[0] == "-" else resolve(here, to[0]))
        return None
    if head in ("cat", "tee", "echo", "printf") and (s["out"] or head == "tee"):
        text = out_text(s, here, written) if head != "tee" else stdin_text(s, prev, here, written)
        for dest in ([s["out"]] if s["out"] else []) + ([x for x in args if not x.startswith("-")] if head == "tee" else []):
            if text is not None:
                written[dest] = text
                p = resolve(here, dest)
                if p:
                    written[p] = text
        return None
    if head == "ssh":
        host, rest = ssh_split(args)
        name = (host or "").rsplit("@", 1)[-1]
        if rest and local and name in LOCAL:
            return scan(" ".join(rest), True, None, depth + 1)
        return None  # another computer is not this screen
    if head == "eval":
        return scan(" ".join(args), local, here, depth + 1, written)
    if head in SHELLS:
        if "-n" in args:
            return None  # syntax check only
        for i, x in enumerate(args):
            if x.startswith("-") and not x.startswith("--") and "c" in x[1:]:
                return scan(args[i + 1], local, here, depth + 1, written) if i + 1 < len(args) else None
        f = first_plain(args, {"-o", "+o", "-O", "+O", "--rcfile", "--init-file"})
        if f and f != "-":
            text = read(here, f, written, local)
            return shell_file(text, local, here, depth) if text else None
        text = stdin_text(s, prev, here, written, local)
        return scan(text, local, here, depth + 1, written) if text else None
    if not local:
        return None
    if head == "cliclick":
        return "cliclick"
    if head == "osascript":
        snippets, f, i = [], None, 0
        while i < len(args):
            a = args[i]
            if a == "-e":
                snippets.append(args[i + 1] if i + 1 < len(args) else "")
                i += 2
            elif a in ("-l", "-s"):
                i += 2
            elif a.startswith("-") and a != "-":
                i += 1
            else:
                if not snippets:
                    f = a
                break
        if snippets:
            text = "\n".join(snippets)
        elif f and f != "-":
            text = read(here, f, written)
        else:
            text = stdin_text(s, prev, here, written)
        return apple(text, depth) if text else None
    if PY.match(head) or head in NODES or head in CODERS:
        text = None
        a = list(args)
        if head in ("deno", "bun") and a and a[0] in ("run", "x"):
            a = a[1:]
        if head == "deno" and a and a[0] == "eval":
            text = " ".join(a[1:])
        if head == "swift" and a and a[0] in ("run", "build", "test", "package", "repl"):
            return None
        if head in NODES and ("--check" in a or "-c" in a):
            return None  # syntax check only
        for i, x in enumerate(a):
            if text is not None:
                break
            if PY.match(head):
                if x == "-m":
                    return None  # a module: not followed
                if x.startswith("-") and not x.startswith("--") and x.endswith("c"):
                    text = a[i + 1] if i + 1 < len(a) else ""
            elif x in ("-e", "--eval", "-p", "--print") or (head in ("ruby", "perl") and x.startswith("-") and x.endswith("e")):
                text = a[i + 1] if i + 1 < len(a) else ""
            elif x.startswith("--eval="):
                text = x.split("=", 1)[1]
            if text is None and not x.startswith("-"):
                break
        if text is None:
            vals = ({"-W", "-X", "--check-hash-based-pycs"} if PY.match(head) else
                    {"-I", "-C", "-r", "-x"} if head in ("ruby", "perl") else
                    {"-r", "--require", "--import", "--loader", "--experimental-loader", "--input-type"})
            f = first_plain(a, vals)
            if f and f != "-":
                text = read(here, f, written)
            else:
                text = stdin_text(s, prev, here, written)
        return code(text, depth) if text else None
    if head == "open":
        return open_call(args)
    if head in HTTP:
        hit = next((m.group(0) for m in map(CHROME_TAB.search, args) if m), None)
        return "%s to Chrome's %s" % (head, hit) if hit else None
    if head == "screencapture":
        return screencapture(args)
    if "chrom" in head:
        if "--new-window" in args:
            return "--new-window"
        if not {"--no-startup-window", "--headless", "--headless=new", "--version"} & set(args):
            return "starting Chrome with a window (Chrome brings itself forward)"
        return None
    if "/" in w[0] and (w[0].startswith(("./", "../")) or w[0].endswith(SCRIPT_EXT)):
        text = read(here, w[0], written)
        if not text:
            return None
        first = text.split("\n", 1)[0]
        if w[0].endswith(APPLE_EXT) or (first.startswith("#!") and "osascript" in first):
            return apple(text, depth)
        if w[0].endswith(SHELL_EXT) or (first.startswith("#!") and re.search(r"\b(?:ba|z|k|da)?sh\b", first)) \
                or not first.startswith("#!") and not w[0].endswith(SCRIPT_EXT):
            return shell_file(text, local, here, depth)
        return code(text, depth)
    return None


def strip_comments(cmd):
    """cmd without its shell comments (an unquoted # at a word start, to the end of the line), so an
    apostrophe in a comment cannot open a quote."""
    out, i, n, q = [], 0, len(cmd), None
    while i < n:
        c = cmd[i]
        if c == "\\" and q != "'":
            out.append(cmd[i:i + 2])
            i += 2
            continue
        if q:
            q = None if c == q else q
        elif c in "'\"":
            q = c
        elif c == "#" and (i == 0 or cmd[i - 1] in " \t\n;&|()"):
            j = cmd.find("\n", i)
            i = n if j < 0 else j
            continue
        out.append(c)
        i += 1
    return "".join(out)


def substitutions(cmd):
    """The commands inside $( ) and backticks, outside single quotes (the shell runs those too)."""
    out, i, n, q = [], 0, len(cmd), None
    while i < n:
        c = cmd[i]
        if c == "\\" and q != "'":
            i += 2
            continue
        if q == "'":
            q = None if c == "'" else q
        elif c == "'" and q is None:
            q = "'"
        elif c == '"':
            q = None if q == '"' else '"'
        elif c == "`":
            j = i + 1
            while j < n and cmd[j] != "`":
                j += 2 if cmd[j] == "\\" else 1
            out.append(cmd[i + 1:j])
            i = j
        elif c == "$" and cmd[i + 1:i + 2] == "(" and cmd[i + 2:i + 3] != "(":
            depth, j, qq = 1, i + 2, None
            while j < n and depth:
                d = cmd[j]
                if d == "\\" and qq != "'":
                    j += 2
                    continue
                if qq:
                    qq = None if d == qq else qq
                elif d in "'\"":
                    qq = d
                elif d == "(":
                    depth += 1
                elif d == ")":
                    depth -= 1
                j += 1
            out.append(cmd[i + 2:j - 1])
            i = j
            continue
        i += 1
    return out


def scan(cmd, local, here, depth=0, written=None):
    """The first reason cmd takes this Mac's front window, mouse or keyboard, or None."""
    if not cmd or depth > 4:
        return None
    bodies = {}

    def body(m):
        k = "__FGHD%d__" % len(bodies)
        bodies[k] = m.group(5)
        return "<< " + k + m.group(4) + "\n"
    cmd = strip_comments(HEREDOC.sub(body, cmd))
    st = {"here": here, "written": {} if written is None else written}
    try:
        segs = segments(cmd, bodies)
    except ValueError:
        # Quotes this reader cannot pair ($'...' and the like): check the words loosely instead.
        return code(cmd, depth, shell=True) if local else None
    prev = None
    for s in segs:
        why = segment(s, prev, local, st, depth)
        if why:
            return why
        prev = s
    if "$(" in cmd or "`" in cmd:
        for inner in substitutions(cmd):
            why = scan(inner, local, st["here"], depth + 1, st["written"])
            if why:
                return why
    return None


def verdict(inp, raw=None):
    """The reason this call would take the screen, or None. raw: the payload text gate-front.sh saw
    (files are read only when it shows a script may run); None reads freely (tests)."""
    global READ_OK
    READ_OK = raw is None or bool(FILE_HINT.search(NO_TOOL.sub("", raw)))
    ti = inp.get("tool_input") or {}
    if not isinstance(ti, dict):
        ti = {"command": str(ti)}
    cmd = ti.get("command") or ti.get("cmd") or ""
    # Codex may send argv as a list (["bash", "-lc", "osascript ..."]).
    cmd = " ".join(shlex.quote(str(c)) for c in cmd) if isinstance(cmd, list) else str(cmd)
    if not cmd or "*** Begin Patch" in cmd:
        return None
    cwd = str(ti.get("workdir") or ti.get("cwd") or inp.get("cwd") or "")
    return scan(cmd, on_this_mac(), os.path.normpath(cwd) if os.path.isabs(cwd) else None)
