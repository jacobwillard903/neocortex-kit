#!/usr/bin/env python3
"""session-state.py: the session state board behind the /clearable skill.

People ask their agent windows "are you done / can I clear / still working" many times a
day. This answers it once for every window. Two modes:

  Stop hook (default, reads the hook JSON on stdin): writes one line per session to
  ~/.claude/run/session-state.json (owner-only, mode 600):
  session id, name (from ~/.claude/sessions/<pid>.json), cwd, surface, the last reply's
  final line, a state guess and the time. Fast (no transcript read), never blocks, never
  fails a session: any error exits 0 with no output. SESSION_STATE=off disables it.

  --board [--all] [--json]: prints the sessions grouped by state, newest first, with
  their final line. The /clearable skill runs this. T3 Code thread titles come from the
  T3 state DB (read-only, skipped when absent); archived or deleted T3 threads are hidden,
  and a session whose Claude process is busy again after its last stop shows as WORKING.

  --backfill HOURS: seeds the board once from transcripts touched in the last HOURS
  (use 72 right after installing the hook); never overwrites a row the hook wrote.

State guess, from the final line (the reply's last line carries the point):
  NEEDS_YOU           the red marker, NOT DONE / DO NOT CLEAR, a question, or a step the
                      user must take ("you need to", "your call", "log in", "approve ...").
  DONE_SAFE_TO_CLEAR  the green check, SAFE TO CLEAR, or "nothing needed / nothing left".
  WORKING             anything else: still running, or no clear signal; open it to check.
                      A "done" line with background tasks or crons still live (the Stop
                      input lists them) also counts as WORKING: clearing would kill them.

Optional owner name: set SESSION_STATE_OWNER to the user's first name (for example in the
hook command or the settings env) when agents write about the user in the third person
("needs Sam", "waiting on Sam"); it is matched case-insensitively next to "you". Empty by
default, so "you" alone still works.

Done ping: when a session's state changes to DONE_SAFE_TO_CLEAR or NEEDS_YOU, one macOS
notification: title "<session name> done" / "<name> needs you", subtitle the T3 thread
title, body the final line (120 chars). Never on WORKING; at most once per state until the
session goes back to work (a WORKING stop, or a new prompt from the user, which is a new
prompt_id); interactive CLI and T3 sessions only (subagents fire SubagentStop and
`claude -p` never gets here). The hook forks a detached child and returns; the child waits
DONE_PING_DELAY seconds (debounce: only the newest Stop of a burst may ping), skips if the
user already typed again, posts with osascript (macOS only; elsewhere it just logs a
failed post), and logs one line to ~/.claude/run/done-ping.log. Kill switch:
NEOCORTEX_DONE_PING=off or the file ~/.claude/run/done-ping.off.

Register it under hooks.Stop in ~/.claude/settings.json (and in ~/.codex/hooks.json for
Codex); the /clearable skill's SKILL.md shows the exact snippet. Python standard library only.

Manual test:
  printf '%s' '{"hook_event_name":"Stop","session_id":"t-1","cwd":"/tmp","last_assistant_message":"Shipped.\\nFixed it; nothing needed from you. ✅"}' | SESSION_STATE_FILE=/tmp/ss.json NEOCORTEX_DONE_PING=off python3 session-state.py
  SESSION_STATE_FILE=/tmp/ss.json python3 session-state.py --board --all
  Ping test (needs a pinging surface): add CLAUDE_CODE_ENTRYPOINT=cli DONE_PING_LOG=/tmp/dp.log
  DONE_PING_DELAY=1 to the first command (without NEOCORTEX_DONE_PING=off), then read
  /tmp/dp.log after 2 seconds. Add DONE_PING_DRY=1 to log the decision without posting.
"""
import json, os, re, sys, time

STATE = os.environ.get("SESSION_STATE_FILE") or os.path.expanduser("~/.claude/run/session-state.json")
SESSIONS_DIR = os.path.expanduser("~/.claude/sessions")
T3_DB = os.path.expanduser("~/.t3/userdata/state.sqlite")
T3_DB_V2 = os.path.expanduser("~/.t3/userdata/statev2.sqlite")  # T3 0.1.0 and later (Orchestrator V2)
HOME = os.path.expanduser("~")
KEEP_DAYS = 7
MAX_ROWS = 300
BOARD_HOURS = 72
PING_WORDS = {"DONE_SAFE_TO_CLEAR": "done", "NEEDS_YOU": "needs you"}
PING_OFF_FILE = os.path.expanduser("~/.claude/run/done-ping.off")
PING_LOG = os.environ.get("DONE_PING_LOG") or os.path.expanduser("~/.claude/run/done-ping.log")

FENCE = re.compile(r"```.*?```", re.S)
RED = re.compile(r"⛔|\bNOT DONE\b|\bDO NOT CLEAR\b|\bnot safe to clear\b", re.I)
GREEN_MARK = re.compile(
    r"✅|\bsafe to (?:clear|close|settle)\b|\b(?:settle|clear|close) (?:this|the) (?:thread|session|window)\b"
    r"|\bclear away\b|\bdone done\b|\bgood to (?:clear|close|settle)\b|\b(?:you can|ok to|okay to) (?:clear|close|settle)\b", re.I)
NOTHING = re.compile(
    r"\b(?:you )?(?:need|have) to do nothing\b|\bdo nothing\b|\bnothing(?: else)?(?: is)?(?: (?:needed|left|pending|waiting|open|to do|for you|from you|on your side|on you))*\b"
    r"(?: (?:from|for|on) you)?|\bno action (?:needed|required)\b|\bnothing\W*$", re.I)
# The user's first name, optional: agents that write about the user in the third person
# ("needs Sam", "waiting on Sam") are read like "you". Empty by default, so "you" alone works.
OWNER = os.environ.get("SESSION_STATE_OWNER", "").strip().lower()
WHO = "you" + ("|" + re.escape(OWNER) if OWNER else "")
# A step only the user can take: an imperative at the start of a clause ("Log in ...",
# "...; press Cmd+R"), an ask ("tell me", "your call"), or a wait on them ("until you say go").
# Only verbs whose past tense is spelled differently, so "Set up X" or "Read the logs"
# (an agent reporting what it did) is not mistaken for an order to the user.
VERBS = (r"approve|log ?in|sign (?:in|up)|scan|paste|tap|click|reply|decide|pick|choose|confirm|answer|grant|plug"
         r"|restart|reboot|enter|press|send|copy|watch|call|review|go|turn|free up|install|upload|drag|give"
         r"|download|pay|buy|ask|forward|run|check|try|look at"
         r"|delete|remove|flip|open|cancel|email|text|move|accept|allow|enable|disable|update|fill|share|book|schedule|merge|unplug")
NEED = re.compile(
    r"\?\s*$"
    r"|(?:^|[;:.!]\s+|\bthen\s+)\W*(?:please\s+)?(?:" + VERBS + r")\b"
    r"|\b(?:" + WHO + r") (?:need|needs|must|have|has|should|'ll need|will need) to\b"
    r"|\bneeds? (?:" + WHO + r"|your|his)\b"
    r"|\bwaiting (?:on|for) (?:" + WHO + r"|your)\b"
    r"|\bover to you\b|\byour (?:\w+ ){0,2}(?:call|login|ok|okay|approval|answer|go-?ahead|sign-?off|hands|password|code|turn|move|pick|decision)\b"
    r"|\b(?:i|we) need (?:you|your)\b|\b(?:needed|need) from you\b"
    r"|\bplease\s+(?:" + VERBS + r")\b"
    r"|\btype /|,\s*go to\b|\btell me\b|\blet me know\b|\bsay (?:go|yes|the word)\b|\buntil you\b|\bwhen you (?:say|are ready|get)\b|\bnext time you\b",
    re.I)
RUNNING = re.compile(
    r"\b(?:still (?:running|going|working|shipping|building)|in flight|running (?:now|on|in)|is running|are running"
    r"|(?:i'?ll|i will|will) (?:report|ping|tell you|check)|when it lands|once it lands|not (?:yet )?(?:live|landed|verified)"
    r"|waiting (?:for|on) (?:the|a) |soaking|queued|(?:then|next|later),? i (?:will |'ll )?\w+)\b", re.I)


def final_line(text):
    lines = [l.strip() for l in FENCE.sub("", text or "").splitlines() if l.strip()]
    if not lines:
        return ""
    last = re.sub(r"^(?:[-*>#]+\s*)+", "", lines[-1])
    last = last.replace("**", "").replace("`", "").strip()
    return last[:240]


def guess(line):
    """Order matters: a red marker or an ask beats everything; the green check is the
    session's own promise; work still in flight beats a bare 'nothing needed'."""
    if not line:
        return "WORKING"
    if RED.search(line):
        return "NEEDS_YOU"
    if GREEN_MARK.search(line):
        return "DONE_SAFE_TO_CLEAR"
    if NEED.search(NOTHING.sub(" ", line).strip()):
        return "NEEDS_YOU"
    if RUNNING.search(line):
        return "WORKING"
    if NOTHING.search(line):
        return "DONE_SAFE_TO_CLEAR"
    return "WORKING"


def session_meta(sid):
    """(name, pid) from ~/.claude/sessions/<pid>.json; CLAUDE_PID first, then a scan."""
    cands = []
    cp = os.environ.get("CLAUDE_PID", "")
    if cp.isdigit():
        cands.append(os.path.join(SESSIONS_DIR, cp + ".json"))
    try:
        cands += [os.path.join(SESSIONS_DIR, f) for f in os.listdir(SESSIONS_DIR) if f.endswith(".json")]
    except OSError:
        pass
    for p in cands:
        try:
            with open(p) as fh:
                d = json.load(fh)
        except Exception:
            continue
        if d.get("sessionId") == sid:
            return d.get("name") or "", d.get("pid")
    return "", None


def surface(inp):
    ep = inp.get("entrypoint") or os.environ.get("CLAUDE_CODE_ENTRYPOINT") or ""
    if ep:
        return ep
    if os.environ.get("CLAUDECODE") != "1":
        return "codex-t3" if os.environ.get("T3CODE_HOME") else "codex"
    return "unknown"


def load(path):
    try:
        with open(path) as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def dump(path, rows):
    """One session per line, still one valid JSON object."""
    items = sorted(rows.items(), key=lambda kv: kv[1].get("epoch", 0), reverse=True)
    body = ",\n".join(json.dumps(k) + ": " + json.dumps(v, ensure_ascii=False) for k, v in items)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)  # reply lines are private: owner only
    with os.fdopen(fd, "w") as fh:
        fh.write("{\n" + body + "\n}\n")
    os.replace(tmp, path)


def hook():
    if os.environ.get("SESSION_STATE", "on").lower() in ("off", "0", "false"):
        return
    raw = sys.stdin.read()
    inp = json.loads(raw)
    if os.environ.get("SESSION_STATE_SAMPLE"):  # debugging aid: record what the hook receives, no reply text
        try:
            keep = {k: (v if k not in ("last_assistant_message",) else type(v).__name__) for k, v in inp.items()}
            env = {k: os.environ.get(k) for k in ("CLAUDE_CODE_ENTRYPOINT", "CLAUDECODE", "CLAUDE_PID", "CLAUDE_CODE_SESSION_ATTENDED", "CLAUDE_CODE_CHILD_SESSION")}
            env["T3CODE_HOME_set"] = bool(os.environ.get("T3CODE_HOME"))
            with open(STATE + ".samples.jsonl", "a") as fh:
                fh.write(json.dumps({"input": keep, "env": env, "ppid": os.getppid()}) + "\n")
        except Exception:
            pass
    sid = inp.get("session_id") or ""
    if not sid:
        return
    surf = surface(inp)
    if surf == "sdk-cli":
        return  # `claude -p`: a job, not a window (a scheduled job can stop every few minutes)
    lam = inp.get("last_assistant_message")
    text = lam.get("text", "") if isinstance(lam, dict) else (lam if isinstance(lam, str) else "")
    line = final_line(text)
    name, pid = session_meta(sid)
    now = time.time()
    # Claude Code sends the session's live background tasks and crons with Stop (measured
    # 2026-10-01). Clearing the window would kill them, so the session is not done.
    bg = len(inp.get("background_tasks") or []) + len(inp.get("session_crons") or [])
    state = guess(line)
    if bg and state == "DONE_SAFE_TO_CLEAR":
        state = "WORKING"
    turn = inp.get("prompt_id") or inp.get("turn_id") or ""  # one id per prompt the user sends
    ns = time.time_ns()
    entry = {
        "session": sid, "name": name, "pid": pid, "cwd": inp.get("cwd") or os.getcwd(), "surface": surf,
        "state": state, "final": line, "background": bg,
        "time": time.strftime("%Y-%m-%d %H:%M", time.localtime(now)), "epoch": int(now),
        "turn": turn, "ns": ns,
    }
    want_ping = ping_wanted(inp, surf)
    due = False
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    import fcntl
    with open(STATE + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        rows = load(STATE)
        old = rows.get(sid) if isinstance(rows.get(sid), dict) else {}
        # The done ping fires once per state until the session goes back to work: a WORKING
        # stop or a new prompt (new turn id) re-arms it, so a repeat of the same state is quiet.
        pinged = old.get("pinged") if isinstance(old.get("pinged"), dict) else {}
        sent = list(pinged.get("states") or []) if pinged.get("turn", "") == turn else []
        if state not in PING_WORDS:
            sent = []
        entry["pinged"] = {"turn": turn, "states": sent}
        if want_ping and state in PING_WORDS and state not in sent:
            entry["ping"] = "due"
            due = True
        rows[sid] = entry
        cutoff = now - KEEP_DAYS * 86400
        rows = {k: v for k, v in rows.items() if isinstance(v, dict) and v.get("epoch", 0) >= cutoff}
        if len(rows) > MAX_ROWS:
            rows = dict(sorted(rows.items(), key=lambda kv: kv[1].get("epoch", 0), reverse=True)[:MAX_ROWS])
        dump(STATE, rows)
    if due:
        spawn_ping(sid, ns)


# ---------------------------------------------------------------- done ping

def ping_off():
    return (os.environ.get("NEOCORTEX_DONE_PING", "on").lower() in ("off", "0", "false", "no")
            or os.path.exists(PING_OFF_FILE))


def ping_wanted(inp, surf):
    """Only a window the user talks to pings: an interactive CLI or a T3 thread. Subagents fire
    SubagentStop (with agent_id), `claude -p` (sdk-cli) never reaches here, and other Agent
    SDK apps (sdk-ts without T3CODE_HOME) are jobs. Plain Codex is checked for a TTY later."""
    if ping_off():
        return False
    if inp.get("hook_event_name") not in (None, "", "Stop") or inp.get("agent_id"):
        return False
    if surf == "sdk-ts":
        return bool(os.environ.get("T3CODE_HOME"))
    return surf in ("cli", "codex-t3", "codex")


def spawn_ping(sid, ns):
    """Fork a detached child that waits, then pings; the hook itself returns at once."""
    hook_parent = os.getppid()
    try:
        if os.fork():
            return
    except OSError:
        return
    try:
        os.setsid()  # its own session: a kill of the hook's process group leaves it alone
        fd = os.open(os.devnull, os.O_RDWR)
        for i in (0, 1, 2):  # let go of Claude Code's pipes so it never waits on the child
            os.dup2(fd, i)
        ping_child(sid, ns, hook_parent)
    except Exception:
        pass
    os._exit(0)


def ping_child(sid, ns, hook_parent):
    try:
        delay = float(os.environ.get("DONE_PING_DELAY", "4"))
    except ValueError:
        delay = 4.0
    time.sleep(max(0.0, delay))
    if ping_off():
        return
    import fcntl
    with open(STATE + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        rows = load(STATE)
        r = rows.get(sid)
        if not isinstance(r, dict) or r.get("ns") != ns or r.get("ping") != "due":
            return  # a later Stop replaced this row: that one decides (the debounce)
        why = ""
        if r.get("surface") == "codex" and not tty_up(hook_parent):
            why = "headless"
        elif busy_again(r):
            why = "busy-again"  # the user already sent the next prompt: they are looking at it
        r["ping"] = why or "sent"
        if not why:
            r.setdefault("pinged", {"turn": r.get("turn", ""), "states": []}).setdefault("states", []).append(r.get("state"))
        dump(STATE, rows)
    title, sub, body = ping_text(r)
    if not why and os.environ.get("DONE_PING_DRY"):
        why = "dry-run"  # tests: every decision made, nothing shown on screen
    rc = None if why else post_notification(title, sub, body)
    try:
        fd = os.open(PING_LOG, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, "a") as fh:
            fh.write(json.dumps({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "session": sid, "name": r.get("name") or "",
                                 "state": r.get("state"), "result": why or "posted", "osascript_rc": rc,
                                 "title": title}, ensure_ascii=False) + "\n")
    except Exception:
        pass


def ping_text(r):
    sid = r.get("session") or ""
    title_t3 = t3_threads([sid]).get(sid, ("", False, 0.0))[0] if sid else ""
    who = r.get("name") or os.path.basename((r.get("cwd") or "").rstrip("/")) or sid[:8]
    title = "%s %s" % (who, PING_WORDS.get(r.get("state"), "done"))
    body = r.get("final") or "(no reply text)"
    if len(body) > 120:
        body = body[:117].rstrip() + "..."
    return title, title_t3[:80], body


def post_notification(title, sub, body):
    """osascript `display notification` (Notification Center; never System Events). The
    text goes in as argv, so quotes in a reply line cannot break the script."""
    import subprocess
    script = ["-e", "on run argv",
              "-e", "display notification (item 3 of argv) with title (item 1 of argv) subtitle (item 2 of argv)",
              "-e", "end run"]
    try:
        return subprocess.run(["/usr/bin/osascript"] + script + [title, sub, body], stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15).returncode
    except Exception:
        return -1


def busy_again(r):
    """True when the session's Claude process went busy after this stop (a new prompt)."""
    try:
        with open(os.path.join(SESSIONS_DIR, "%s.json" % r.get("pid"))) as fh:
            d = json.load(fh)
        return (d.get("sessionId") == r.get("session") and d.get("status") == "busy"
                and (d.get("statusUpdatedAt") or 0) / 1000.0 > r.get("ns", 0) / 1e9)
    except Exception:
        return False


def tty_up(pid):
    """True when the hook's parent (the Codex process) or one of its 6 ancestors has a
    terminal: an interactive Codex CLI. `codex exec` from a job has none. Fail-open."""
    try:
        import subprocess
        table = {}
        for ln in subprocess.run(["ps", "-axo", "pid=,ppid=,tty="], capture_output=True, text=True, timeout=3).stdout.splitlines():
            p = ln.split()
            if len(p) >= 3:
                table[int(p[0])] = (int(p[1]), p[2])
        for _ in range(7):
            if pid not in table:
                return False
            ppid, tty = table[pid]
            if tty not in ("", "?", "??"):
                return True
            if ppid <= 1:
                return False
            pid = ppid
        return False
    except Exception:
        return True


# ---------------------------------------------------------------- board

def _iso_epoch(s):
    try:
        import datetime
        return datetime.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0.0


def t3_threads(sids):
    """{claude session id: (title, gone, settled epoch)} from the T3 state DB, read-only.
    gone = archived or deleted; settled = the user (or T3's auto-settle) marked it settled and
    did not unsettle it. {} on any error. T3 0.1.0 (Orchestrator V2) keeps live threads in
    statev2.sqlite and Claude's session id as each provider thread's nativeThreadRef.nativeId.
    Its old provider_session_runtime table froze at the move to V2 but still maps the sessions
    from before it (V2 kept their thread ids), so it is read as an id map only. state.sqlite
    (V1) only when there is no statev2.sqlite."""
    out = {}
    if not sids:
        return out
    try:
        import sqlite3
        marks = ",".join("?" * len(sids))
        if os.path.exists(T3_DB_V2):
            con = sqlite3.connect("file:%s?mode=ro" % T3_DB_V2, uri=True, timeout=1)
            native = "json_extract(payload_json,'$.nativeThreadRef.nativeId')"
            ids = ["select %s sid, thread_id, 1 pick from orchestration_v2_projection_provider_threads"
                   " where %s in (%s)" % (native, native, marks)]
            args = list(sids)
            if con.execute("select 1 from sqlite_master where type='table' and name='provider_session_runtime'").fetchone():
                ids.append("select json_extract(resume_cursor_json,'$.resume'), thread_id, 0 from provider_session_runtime"
                           " where json_extract(resume_cursor_json,'$.resume') in (%s)" % marks)
                args += list(sids)
            q = ("select s.sid, t.title, t.archived_at is not null or t.deleted_at is not null, "
                 "json_extract(t.payload_json,'$.settledOverride'), json_extract(t.payload_json,'$.settledAt') "
                 "from (%s) s join orchestration_v2_projection_threads t using(thread_id) order by s.pick" % " union all ".join(ids))
            for sid, title, gone, override, settled in con.execute(q, args):
                se = _iso_epoch(settled) if override == "settled" and settled else 0.0
                out[sid] = (title or "", bool(gone), se)
            con.close()
            return out
        if not os.path.exists(T3_DB):
            return out
        con = sqlite3.connect("file:%s?mode=ro" % T3_DB, uri=True, timeout=1)
        q = ("select json_extract(r.resume_cursor_json,'$.resume'), t.title, "
             "t.archived_at is not null or t.deleted_at is not null, t.settled_at, t.unsettled_at "
             "from provider_session_runtime r join projection_threads t using(thread_id) "
             "where json_extract(r.resume_cursor_json,'$.resume') in (%s)" % marks)
        for sid, title, gone, settled, unsettled in con.execute(q, list(sids)):
            se = _iso_epoch(settled) if settled else 0.0
            if se and unsettled and _iso_epoch(unsettled) > se:
                se = 0.0
            out[sid] = (title or "", bool(gone), se)
        con.close()
    except Exception:
        return {}
    return out


def live_status():
    """{session id: (status, updatedAt epoch)} for Claude processes still running."""
    out = {}
    try:
        for f in os.listdir(SESSIONS_DIR):
            if not f.endswith(".json"):
                continue
            try:
                with open(os.path.join(SESSIONS_DIR, f)) as fh:
                    d = json.load(fh)
                os.kill(int(d.get("pid")), 0)
            except Exception:
                continue
            out[d.get("sessionId")] = (d.get("status") or "", (d.get("statusUpdatedAt") or d.get("updatedAt") or 0) / 1000.0)
    except OSError:
        pass
    return out


def board(show_all=False, as_json=False):
    rows = list(load(STATE).values())
    now = time.time()
    if not show_all:
        rows = [r for r in rows if r.get("epoch", 0) >= now - BOARD_HOURS * 3600]
    titles = t3_threads([r["session"] for r in rows if r.get("session")])
    live = live_status()
    shown, hidden = [], 0
    for r in rows:
        title, gone, settled = titles.get(r.get("session"), ("", False, 0.0))
        # Archived, deleted, or settled in T3 after its last stop: already off their list.
        off_list = gone or (settled and settled >= r.get("epoch", 0) - 5)
        if off_list and not show_all:
            hidden += 1
            continue
        st = r.get("state", "WORKING")
        if st not in ("DONE_SAFE_TO_CLEAR", "NEEDS_YOU", "WORKING"):
            # A row from another copy of this hook that names its owner (NEEDS_<NAME>) is
            # an ask; anything else unknown is shown as working rather than dropped.
            st = "NEEDS_YOU" if str(st).startswith("NEEDS_") else "WORKING"
        ls, lt = live.get(r.get("session"), ("", 0))
        if ls == "busy" and lt > r.get("epoch", 0):
            st = "WORKING"  # a new turn started after the last stop: the line above is stale
        shown.append(dict(r, state=st, title=title, off_list=bool(off_list), live=ls))
    shown.sort(key=lambda r: r.get("epoch", 0), reverse=True)
    if as_json:
        print(json.dumps(shown, ensure_ascii=False, indent=1))
        return
    foot = ("%d settled or archived T3 threads hidden (--all shows them)." % hidden) if hidden else ""
    if not shown:
        print("No open sessions on the board in the last %d hours. %s" % (BOARD_HOURS, foot))
        return
    # Plain text that also renders as Markdown lists in T3 (single newlines would merge there).
    today = time.strftime("%Y-%m-%d")
    labels = [("DONE_SAFE_TO_CLEAR", "DONE, SAFE TO CLEAR"), ("NEEDS_YOU", "NEEDS YOU"), ("WORKING", "WORKING OR UNCLEAR")]
    first = True
    for key, label in labels:
        group = [r for r in shown if r.get("state") == key]
        if not group:
            continue
        if not first:
            print()
        first = False
        print("%s (%d)" % (label, len(group)))
        for r in group:
            print("- " + board_line(r, today))
    if foot:
        print()
        print(foot)


def board_line(r, today):
    t = r.get("time", "")
    t = t[11:] if t.startswith(today) else t[5:]
    cwd = r.get("cwd") or ""
    where = cwd.replace(HOME + "/neocortex/", "").replace(HOME + "/neocortex", "neocortex").replace(HOME, "~")
    who = r.get("name") or (r.get("session") or "")[:8]
    title = (' "%s"' % r["title"][:48]) if r.get("title") else ""
    if r.get("background"):
        title += " [%d running]" % r["background"]
    return "%s %s%s (%s): %s" % (t, who, title, where, (r.get("final") or "(no reply text)")[:160])


def backfill(hours):
    """Seed the board from transcripts touched in the last `hours` (one-time, at install):
    the last assistant text per top-level session, same state guess. Never overwrites a
    row the hook wrote later. Skips `claude -p` sessions (entrypoint sdk-cli)."""
    import glob
    now = time.time()
    found = {}
    for f in glob.glob(os.path.join(HOME, ".claude/projects/*/*.jsonl")):
        try:
            mt = os.path.getmtime(f)
        except OSError:
            continue
        if mt < now - hours * 3600:
            continue
        sid, ep, cwd, text, user_seen = os.path.basename(f)[:-6], "", "", "", False
        with open(f, errors="replace") as fh:
            for ln in fh:
                if '"assistant"' not in ln and '"user"' not in ln:
                    continue
                try:
                    d = json.loads(ln)
                except Exception:
                    continue
                if d.get("isSidechain"):
                    continue
                ep = d.get("entrypoint") or ep
                cwd = d.get("cwd") or cwd
                if d.get("type") == "assistant":
                    c = (d.get("message") or {}).get("content")
                    if isinstance(c, list):
                        t = "\n".join(p.get("text", "") for p in c if isinstance(p, dict) and p.get("type") == "text")
                        if t.strip():
                            text = t
                elif d.get("type") == "user":
                    user_seen = True
        if ep in ("sdk-cli", "") or not user_seen or not text:
            continue
        line = final_line(text)
        name, pid = session_meta(sid)
        found[sid] = {"session": sid, "name": name, "pid": pid, "cwd": cwd, "surface": ep, "state": guess(line),
                      "final": line, "time": time.strftime("%Y-%m-%d %H:%M", time.localtime(mt)), "epoch": int(mt),
                      "backfill": True}
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    import fcntl
    with open(STATE + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        rows = load(STATE)
        added = 0
        for sid, e in found.items():
            if sid not in rows:
                rows[sid] = e
                added += 1
        dump(STATE, rows)
    print("backfilled %d sessions from the last %d hours (%d already on the board)" % (added, hours, len(found) - added))


def main():
    if "--board" in sys.argv:
        board("--all" in sys.argv, "--json" in sys.argv)
        return
    if "--backfill" in sys.argv:
        i = sys.argv.index("--backfill")
        backfill(int(sys.argv[i + 1]) if len(sys.argv) > i + 1 else BOARD_HOURS)
        return
    try:
        hook()
    except Exception:
        pass


if __name__ == "__main__":
    main()
    sys.exit(0)
