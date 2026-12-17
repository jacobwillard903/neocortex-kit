"""The distiller: turns raw chat notes into dated knowledge notes in the area that owns each fact.
Run through ../memory.sh distill; see main() for the commands.

This is the SENSE half of the loop (reading/03-the-loop.md) done for you. The session exporter
(export-session.py) saves each chat in your NeoCortex folder as raw notes in _harvest/sessions/.
You can also drop meeting transcripts in _harvest/transcripts/ and saved emails in
_harvest/email-inbox/. Each run:

  1. The change gate: only files new or changed since the last run (size, time, then a hash) count.
     Nothing new: stop. No AI is used.
  2. The noise filter: tiny files and tool or log lines are dropped before the model sees anything.
     A run packs at most TOTAL_CHAR_CAP characters, newest first; the rest waits for the next run
     (a backlog is never marked done without being read).
  3. Your own agent (Claude Code or Codex, headless, the same sign-in your chats use; through Neo
     Router when it is installed) keeps ONLY durable facts (decisions, people and companies,
     projects, commitments, outcomes, changed facts) and routes each one to one of your areas.
  4. Each area that got facts gets <area>/knowledge/YYYY-MM-DD-distilled.md. A second run the same
     day merges into that note instead of adding a copy.
  5. Every byte written passes through secret-scan.pl first: anything shaped like a password or a
     key becomes [redacted-secret]. If the masker cannot run, nothing is written and the same
     files are read again next time.

It spends some of your AI usage, so it is off unless you said yes at setup (setup step distill).
It never sends anything to anyone. State: ~/.neocortex/distill-state.json. Log:
~/.neocortex/logs/distill.log. Works with the Python every Mac ships (3.9).
"""
import argparse
import datetime
import hashlib
import json
import os
import platform
import plistlib
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SETUP_DIR = os.path.dirname(HERE)
MEMORY_SH = os.path.join(SETUP_DIR, "memory.sh")
sys.path.insert(0, HERE)
import paths  # noqa: E402

STATE = os.path.join(paths.NC_HOME, "distill-state.json")
LOG = os.path.join(paths.LOGS, "distill.log")
AGENT_LOG = os.path.join(paths.LOGS, "distill-agent.log")
SECRET_SCAN = os.path.join(HERE, "secret-scan.pl")
REDACTED = "[redacted-secret]"
DEFAULT_LABEL = "com.neocortex.distill"
LABEL = os.environ.get("NEOCORTEX_DISTILL_LABEL") or DEFAULT_LABEL
PLIST = os.path.join(paths.HOME, "Library", "LaunchAgents", LABEL + ".plist")
CRON_TAG = "# neocortex-distill" + ("" if LABEL == DEFAULT_LABEL else ":" + LABEL)
DEFAULT_AT = "04:00"   # before the night brain update (4:30), so the new notes get into the brain
TIMEOUT = int(os.environ.get("NEOCORTEX_DISTILL_TIMEOUT") or 900)

# Where raw notes land, relative to the harvest folder, and which files count.
INPUT_SPECS = [("sessions", ("*.md", "*.txt", "*.jsonl")),
               ("transcripts", ("*.txt", "*.md", "*.jsonl")),
               ("email-inbox", ("*.md", "*.txt", "*.eml"))]
EXCLUDE_NAMES = {"knowledge.md", "secrets.env", ".env"}
EXCLUDE_DIR_NAMES = {"graphify-out", "secrets"}

MIN_CHARS = 200            # tiny stubs are never worth a model call
PER_FILE_CHAR_CAP = 24000  # one huge log cannot crowd out the rest
TOTAL_CHAR_CAP = 220000    # one run's payload
NOISE_PREFIXES = ("$ ", "> ", "[tool", "tool_use", "tool_result", "<tool", "running ",
                  "+ ", "warning:", "warn ", "debug ", "[debug", "[info", "info ")
DOMAIN_MARK = "@@@DOMAIN:"
DATE_IN_NAME = re.compile(r"(\d{4}-\d{2}-\d{2})")


def log(msg):
    os.makedirs(paths.LOGS, exist_ok=True)
    line = "%s  %s" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    if sys.stdout.isatty() or os.environ.get("NEOCORTEX_DISTILL_ECHO"):
        print(line, flush=True)


# ------------------------------------------------------------------ inputs and the change gate

def harvest():
    return paths.harvest_dir(paths.estate())


def excluded(p):
    return os.path.basename(p) in EXCLUDE_NAMES or bool(set(p.split(os.sep)) & EXCLUDE_DIR_NAMES)


def md5_file(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _recency_key(p):
    """The date in the file name beats its time stamp: a copied-in backlog all shares one mtime."""
    m = DATE_IN_NAME.search(os.path.basename(p))
    if m:
        return m.group(1)
    try:
        return datetime.date.fromtimestamp(os.path.getmtime(p)).isoformat()
    except OSError:
        return "0000-00-00"


def gather_inputs():
    """Candidate files, NEWEST FIRST, so each run spends its budget on the freshest notes."""
    import glob
    files = set()
    base = harvest()
    for sub, pats in INPUT_SPECS:
        d = os.path.join(base, sub)
        for pat in pats:
            for p in glob.glob(os.path.join(d, pat)):
                if os.path.isfile(p) and not excluded(p):
                    files.add(p)
    return sorted(files, key=lambda p: (_recency_key(p), os.path.basename(p)), reverse=True)


def load_state():
    s = paths.read_json(STATE, {})
    return s if isinstance(s, dict) else {}


def save_state(files):
    seen = {}
    for p in files:
        try:
            seen[p] = {"mtime": os.path.getmtime(p), "hash": md5_file(p)}
        except OSError:
            pass
    # Keys are file names, and a name can carry a secret (an email subject); mask before writing.
    text = redact_secrets(json.dumps(seen, indent=2))
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w", encoding="utf-8") as f:
        f.write(text)


def detect_new(files, state):
    new = []
    for p in files:
        try:
            mtime = os.path.getmtime(p)
        except OSError:
            continue
        old = state.get(p)
        if old is None:
            new.append(p)
        elif mtime > old.get("mtime", 0) and md5_file(p) != old.get("hash"):
            new.append(p)
    return new


def clean_text(raw):
    out, blanks = [], 0
    for line in raw.splitlines():
        s = line.strip()
        if not s:
            blanks += 1
            if blanks <= 1:
                out.append("")
            continue
        blanks = 0
        if any(s.lower().startswith(pre) for pre in NOISE_PREFIXES):
            continue
        out.append(line)
    return "\n".join(out).strip()


def read_input(p):
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            raw = f.read()
    except OSError:
        return ""
    if p.endswith(".jsonl"):
        texts = []
        for line in raw.splitlines():
            try:
                obj = json.loads(line)
            except ValueError:
                continue
            for fld in ("text", "content", "transcript", "note", "summary", "body"):
                v = obj.get(fld) if isinstance(obj, dict) else None
                if isinstance(v, str) and v.strip():
                    texts.append(v.strip())
        raw = "\n".join(texts)
    return clean_text(raw)


def build_payload(new_files):
    """(payload, kept, chars, consumed). Files past the cap are NOT consumed: they stay for next run."""
    chunks, total, kept, consumed = [], 0, 0, []
    for p in new_files:
        body = read_input(p)
        if len(body) < MIN_CHARS:
            consumed.append(p)
            continue
        if len(body) > PER_FILE_CHAR_CAP:
            body = body[:PER_FILE_CHAR_CAP] + "\n...[truncated]"
        if total + len(body) > TOTAL_CHAR_CAP:
            break
        chunks.append("===== SOURCE: %s/%s =====\n%s" % (os.path.basename(os.path.dirname(p)), os.path.basename(p), body))
        total += len(body)
        kept += 1
        consumed.append(p)
    return "\n\n".join(chunks), kept, total, consumed


# ------------------------------------------------------------------ routing and writing

def general_area(areas):
    return "general" if "general" in areas else (areas[0] if areas else "general")


def system_prompt(areas):
    gen = general_area(areas)
    sys_line = ("Facts about the AI setup itself (the folders, the brain, the agents, the tools) go to system. "
                if "system" in areas else "")
    return (
        "You are a strict knowledge distiller for a person's own notes system. You read raw, noisy inputs "
        "(chats with an AI agent, meeting transcripts, saved emails) and keep ONLY durable facts worth "
        "remembering for months, then ROUTE each fact to the area it belongs to.\n\n"
        "KEEP only: decisions made, new people, companies and projects, concrete outcomes, commitments and "
        "deadlines, and facts that changed (corrections, launched, cancelled, hired, moved).\n"
        "DROP: small talk, commands and tool output, passing status, guesses, anything short-lived. "
        "When unsure whether something lasts, DROP it. Never copy a password, key or code.\n\n"
        "ROUTING: put each fact in exactly ONE of these areas:\n  %s\n"
        "Use the area the fact is ABOUT. %sA fact that fits no area goes to %s. Never invent an area.\n\n"
        "OUTPUT FORMAT (strict): one block per area that HAS facts. Start each block with a line of exactly:\n"
        "  %s<area>\n"
        "then the facts under these headings (leave out a heading with no facts):\n"
        "## Decisions\n## People and Companies\n## Projects\n## Commitments\n## Outcomes\n## Changed Facts\n"
        "Then the next block. Write NOTHING outside the blocks: no preamble, no recap, no code fences.\n\n"
        "Style: terse, one fact per bullet, no em or en dashes. Do not invent facts.\n\n"
        "If EXISTING NOTES are given for an area, MERGE: update facts that changed, drop stale ones, do not "
        "repeat a fact already there, and return that area's COMPLETE merged block."
    ) % (", ".join(areas), sys_line, gen, DOMAIN_MARK)


def note_path(area, day):
    return os.path.join(paths.estate(), area, "knowledge", "%s-distilled.md" % day)


def existing_notes(areas, day):
    out = {}
    for a in areas:
        p = note_path(a, day)
        if os.path.isfile(p):
            with open(p, encoding="utf-8", errors="replace") as f:
                text = f.read()
            # Only the facts: the header is written again on save.
            out[a] = text.split("\n\n", 2)[-1] if text.startswith("# Distilled") else text
    return out


def strip_dashes(s):
    return s.replace("\u2014", " ").replace("\u2013", "-")


def redact_secrets(text):
    """Mask every credential-shaped value. Fails CLOSED: a missing or broken masker raises, so the
    caller writes nothing and the state never advances."""
    if not text:
        return text
    if not os.path.isfile(SECRET_SCAN):
        raise RuntimeError("the secret masker is missing at %s; refusing to write unmasked text" % SECRET_SCAN)
    raw = text.encode("utf-8")
    p = subprocess.run(["/usr/bin/perl", SECRET_SCAN, "--mask=" + REDACTED], input=raw,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    if p.returncode != 0:
        raise RuntimeError("the secret masker failed (%s); refusing to write unmasked text"
                           % p.stderr.decode("utf-8", "replace").strip()[:200])
    if p.stdout.count(b"\n") != raw.count(b"\n"):
        raise RuntimeError("the secret masker changed the line count; refusing to write unmasked text")
    return p.stdout.decode("utf-8", "replace")


def split_by_area(raw, areas):
    gen = general_area(areas)
    blocks = {}
    if DOMAIN_MARK not in raw:
        if raw.strip():
            blocks[gen] = raw.strip()
        return blocks
    parts = re.split(r"(?m)^" + re.escape(DOMAIN_MARK) + r"\s*(.+?)\s*$", raw)
    if parts[0].strip():
        blocks[gen] = parts[0].strip()
    valid = set(areas)
    for i in range(1, len(parts) - 1, 2):
        token, body = parts[i].strip().strip("/"), parts[i + 1].strip()
        if not body:
            continue
        dest = token if token in valid else gen
        blocks[dest] = (blocks[dest] + "\n\n" + body) if dest in blocks else body
    return blocks


def write_note(area, body, day):
    p = note_path(area, day)
    if excluded(p) or not os.path.isdir(os.path.join(paths.estate(), area)):
        log("not written: %s is not an area folder" % area)
        return None
    text = ("# Distilled facts %s\n\n_Kept from your chats and notes by the distiller: durable facts for "
            "%s only._\n\n%s\n" % (day, area, strip_dashes(body).strip()))
    clean = redact_secrets(text)
    if clean != text:
        hit = sum(1 for a, b in zip(text.splitlines(), clean.splitlines()) if a != b)
        log("masked %d line(s) that looked like a password or key in %s" % (hit, area))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(clean)
    return p


# ------------------------------------------------------------------ the model call

def search_path(extra=()):
    dirs = list(extra) + os.environ.get("PATH", "").split(os.pathsep) + [
        os.path.join(paths.HOME, ".local", "bin"), os.path.join(paths.NC_HOME, "tools", "node", "bin"),
        os.path.join(paths.NC_HOME, "tools", "npm-global", "bin"), "/opt/homebrew/bin", "/usr/local/bin",
        "/usr/bin", "/bin"]
    seen, out = set(), []
    for d in dirs:
        if d and d not in seen:
            seen.add(d)
            out.append(d)
    return os.pathsep.join(out)


def distill_conf():
    c = paths.conf().get("distill")
    return c if isinstance(c, dict) else {}


def pick_harness():
    st = paths.read_json(paths.STATE, {}) or {}
    c = distill_conf()
    want = os.environ.get("NEOCORTEX_DISTILL_HARNESS") or c.get("harness") or paths.conf().get("harness")
    if not want:
        want = "codex" if st.get("ai") == "chatgpt" else "claude"
    for h in [want] + [x for x in ("claude", "codex") if x != want]:
        p = shutil.which(h, path=search_path())
        if p:
            return h, p
    return want, None


def model_attempts(prompt_arg, sys_prompt, payload):
    """[(name, argv, stdin text, output file or None)] in the order to try."""
    override = os.environ.get("NEOCORTEX_DISTILL_CMD")
    full = sys_prompt + "\n\n----\n\n" + prompt_arg + "\n\n----\n\nRAW INPUT:\n\n" + payload
    if override:
        return [("test command", shlex.split(override), full, None)]
    model = os.environ.get("NEOCORTEX_DISTILL_MODEL") or distill_conf().get("model") or ""
    harness, prog = pick_harness()
    if not prog:
        return []
    if harness == "codex":
        out = tempfile.NamedTemporaryFile(prefix="neocortex-distill-", suffix=".md", delete=False).name
        cmd = [prog, "exec", "--skip-git-repo-check", "-s", "read-only", "-o", out]
        if model:
            cmd += ["-m", model]
        return [("codex", cmd + ["-"], full, out)]
    args = ["-p", prompt_arg, "--append-system-prompt", sys_prompt]
    if model:
        args += ["--model", model]
    tries = []
    router = shutil.which("router", path=search_path())
    if router:
        tries.append(("claude through Neo Router", [router, "run"] + args, payload, None))
    tries.append(("claude", [prog] + args, payload, None))
    return tries


def call_model(existing, payload, areas):
    parts = []
    if existing:
        parts.append("EXISTING NOTES (merge into the matching area block, full replacement per area):\n\n"
                     + "\n\n".join("%s%s\n%s" % (DOMAIN_MARK, a, b.strip()) for a, b in existing.items()))
    parts.append("Keep and route the durable facts from the RAW INPUT, following the rules. "
                 "Output ONLY the per-area blocks.")
    prompt_arg = "\n\n----\n\n".join(parts)
    tries = model_attempts(prompt_arg, system_prompt(areas), payload)
    if not tries:
        raise RuntimeError("no agent program (claude or codex) was found")
    env = dict(os.environ)
    for k in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT"):
        env.pop(k, None)   # started from inside a chat, it must still start a fresh agent
    env["NEOCORTEX_DISTILL_RUN"] = "1"   # the hooks skip this headless run
    last = "no output"
    for name, cmd, stdin, out_file in tries:
        env["PATH"] = search_path([os.path.dirname(cmd[0])])
        try:
            p = subprocess.run(cmd, input=stdin, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               universal_newlines=True, timeout=TIMEOUT, env=env, cwd=paths.estate())
            text = p.stdout
            if out_file:
                try:
                    with open(out_file, encoding="utf-8") as f:
                        text = f.read()
                finally:
                    try:
                        os.remove(out_file)
                    except OSError:
                        pass
            with open(AGENT_LOG, "w", encoding="utf-8") as f:
                f.write("%s  %s (exit %d)\n\n%s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), name, p.returncode,
                                                      (p.stderr or "")[-4000:]))
            if p.returncode == 0 and text.strip():
                out = text.strip()
                if out.startswith("```"):
                    lines = out.splitlines()[1:]
                    if lines and lines[-1].strip().startswith("```"):
                        lines = lines[:-1]
                    out = "\n".join(lines).strip()
                return strip_dashes(out)
            last = (p.stderr or p.stdout or "no output").strip()[-300:]
        except (OSError, subprocess.SubprocessError) as e:
            last = "%s: %s" % (type(e).__name__, e)
        log("%s did not answer: %s" % (name, last.replace("\n", " ")[:200]))
    raise RuntimeError("the agent did not answer (%s)" % last.replace("\n", " ")[:200])


# ------------------------------------------------------------------ one run

def take_lock():
    d = os.path.join(paths.NC_HOME, "distill.lock")
    try:
        os.makedirs(paths.NC_HOME, exist_ok=True)
        os.mkdir(d)
        return d
    except FileExistsError:
        try:
            if time.time() - os.path.getmtime(d) > 2 * TIMEOUT:
                os.rmdir(d)
                os.mkdir(d)
                return d
        except OSError:
            pass
        return None


def pending():
    return detect_new(gather_inputs(), load_state())


def run_once():
    """One pass. Returns (exit code, files consumed)."""
    folder = paths.estate()
    areas = paths.areas(folder)
    if not os.path.isdir(folder) or not areas:
        log("no NeoCortex folder with areas at %s; nothing to do" % folder)
        return 0, 0
    files = gather_inputs()
    new = detect_new(files, load_state())
    if not new:
        log("nothing new since the last run; no AI used")
        return 0, 0
    payload, kept, chars, consumed = build_payload(new)
    deferred = set(new) - set(consumed)
    processed = [p for p in files if p not in deferred]
    log("%d new file(s), %d kept (%d characters)%s" % (len(new), kept, chars,
                                                       ", %d wait for the next run" % len(deferred) if deferred else ""))
    if kept == 0:
        save_state(processed)
        log("nothing worth reading; no AI used")
        return 0, len(consumed)
    day = datetime.date.today().isoformat()
    existing = existing_notes(areas, day)
    try:
        raw = call_model(existing, payload, areas)
    except RuntimeError as e:
        log("FAILED: %s; the files stay queued" % e)
        return 1, 0
    blocks = split_by_area(raw, areas)
    if not blocks:
        log("the agent kept no facts; the files are marked read")
        save_state(processed)
        return 0, len(consumed)
    written = []
    for area, body in blocks.items():
        p = write_note(area, body, day)
        if p:
            written.append(p)
            log("wrote %s" % os.path.relpath(p, folder))
    if not written:
        log("nothing written; the files stay queued")
        return 1, 0
    save_state(processed)
    return 0, len(consumed)


def do_run(drain=False, max_passes=40):
    if os.environ.get("NEOCORTEX_DISTILL_RUN"):
        return 0
    lock = take_lock()
    if not lock:
        log("another distill run is going; skipped")
        return 0
    try:
        for _ in range(max_passes if drain else 1):
            rc, used = run_once()
            if rc or not used or not drain or not pending():
                return rc
        return 0
    finally:
        try:
            os.rmdir(lock)
        except OSError:
            pass


# ------------------------------------------------------------------ the night job

def _q(s):
    return "'" + s.replace("'", "'\\''") + "'"


def _cron(line):
    p = subprocess.run(["crontab", "-l"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True)
    keep = [l for l in p.stdout.splitlines() if not l.rstrip().endswith(CRON_TAG)]
    if line:
        keep.append(line)
    subprocess.run(["crontab", "-"], input="\n".join(keep) + "\n", universal_newlines=True, check=True)


def job_on():
    if platform.system() == "Darwin":
        return os.path.isfile(PLIST)
    p = subprocess.run(["crontab", "-l"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True)
    return any(l.rstrip().endswith(CRON_TAG) for l in p.stdout.splitlines())


def do_nightly(mode, at=None):
    c = paths.conf()
    d = distill_conf()
    if mode == "status":
        print("on, every night at %s" % d.get("at", DEFAULT_AT) if job_on() else "off")
        return 0
    uid = os.getuid()
    if platform.system() == "Darwin" and not os.environ.get("NEOCORTEX_NO_LAUNCHD"):
        subprocess.run(["/bin/launchctl", "bootout", "gui/%d/%s" % (uid, LABEL)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if mode == "off":
        if platform.system() == "Darwin":
            if os.path.exists(PLIST):
                os.remove(PLIST)
        else:
            _cron(None)
        d["nightly"] = False
        c["distill"] = d
        paths.write_json(paths.CONF, c)
        print("The night distiller is off.")
        return 0
    at = at or d.get("at") or DEFAULT_AT
    try:
        hour, minute = [int(x) for x in at.split(":")]
        assert 0 <= hour < 24 and 0 <= minute < 60
    except (ValueError, AssertionError):
        print("--at takes a time like 04:00")
        return 2
    d.update({"nightly": True, "at": "%02d:%02d" % (hour, minute)})
    c["distill"] = d
    paths.write_json(paths.CONF, c)
    os.makedirs(paths.LOGS, exist_ok=True)
    env = {"PATH": search_path(), "HOME": paths.HOME, "NEOCORTEX_HOME": paths.NC_HOME}
    if os.environ.get("NEOCORTEX_ESTATE"):
        env["NEOCORTEX_ESTATE"] = paths.estate()
    if LABEL != DEFAULT_LABEL:
        env["NEOCORTEX_DISTILL_LABEL"] = LABEL
    if platform.system() == "Darwin":
        os.makedirs(os.path.dirname(PLIST), exist_ok=True)
        with open(PLIST, "wb") as f:
            plistlib.dump({"Label": LABEL, "ProgramArguments": ["/bin/bash", MEMORY_SH, "distill", "--run"],
                           "EnvironmentVariables": env, "StartCalendarInterval": {"Hour": hour, "Minute": minute},
                           "RunAtLoad": False, "StandardOutPath": os.path.join(paths.LOGS, "distill-launchd.log"),
                           "StandardErrorPath": os.path.join(paths.LOGS, "distill-launchd.log")}, f)
        if not os.environ.get("NEOCORTEX_NO_LAUNCHD"):
            p = subprocess.run(["/bin/launchctl", "bootstrap", "gui/%d" % uid, PLIST],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
            if p.returncode != 0:
                print("The night job could not be loaded: %s" % p.stdout.strip()[:200])
                return 1
    else:
        envs = " ".join("%s=%s" % (k, _q(v)) for k, v in env.items())
        _cron("%d %d * * * %s /bin/bash %s distill --run >/dev/null 2>&1 %s" % (minute, hour, envs, _q(MEMORY_SH), CRON_TAG))
    print("The night distiller is on: every night at %d:%02d, only when there are new chat notes." % (hour, minute))
    return 0


def main():
    ap = argparse.ArgumentParser(prog="memory.sh distill", description="Turn raw chat notes into dated knowledge notes.")
    ap.add_argument("--run", action="store_true", help="one pass now (only if there are new notes)")
    ap.add_argument("--drain", action="store_true", help="pass after pass until nothing new is left")
    ap.add_argument("--check", action="store_true", help="how many files wait (no AI)")
    ap.add_argument("--nightly", choices=["on", "off", "status"], help="the night job")
    ap.add_argument("--at", help="with --nightly on: the time, like 04:00")
    args = ap.parse_args()
    if args.nightly:
        return do_nightly(args.nightly, args.at)
    if args.run or args.drain:
        return do_run(drain=args.drain)
    if args.check:
        print(len(pending()))
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
