"""Night brain update. Run through ../brain-update.sh; see that file for the commands.

The brain (graphify-out/graph.json in the person's NeoCortex folder) is built once at install. This
job keeps it current, and only if the person said yes at setup (setup step brain-nightly):

  1. No brain yet, or a chat is building it right now (graphify's work files changed in the last 3
     hours): stop, nothing touched.
  2. Take the brain's lock (graphify-out/link-notes.lock, the joiner's own lock), so two runs never
     overlap and no chat's joiner writes while this runs. Held by someone else: stop.
  3. The change gate (graphify.detect.detect_incremental, the gate in the graphify skill's
     references/maintenance.md). Nothing changed: stop. No AI is used.
  4. Only code changed: graphify's own code update, no AI.
     Notes changed: back up graph.json and manifest.json, then the person's own agent (Claude Code
     or Codex), headless, runs the graphify skill's --update. A night job has no chat to borrow a
     sign-in from, so with Neo Router installed Claude Code goes through it (`router run`, the same
     accounts the chats use) and falls back to its own saved sign-in if that does not start.
  5. Check by code, never by what the agent said: the graph still loads, it did not lose half its
     nodes, and the files that were waiting were learned. A broken graph goes back to the backup.
  6. The joiner (the graphify skill's scripts/link-notes.py) adds the joins between notes, no AI.

It never sends anything to anyone. Logs: <home>/logs/brain-update.log (short, one line per event)
and <home>/logs/brain-update-agent.log (the agent's own words, last run only).
Works with the Python every Mac ships (3.9).
"""
import argparse
import gzip
import json
import os
import platform
import plistlib
import shutil
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SETUP_DIR = os.path.dirname(HERE)
KIT_DIR = os.path.dirname(SETUP_DIR)
BRAIN_SH = os.path.join(SETUP_DIR, "brain-update.sh")
HOME = os.path.expanduser("~")
NC_HOME = os.path.expanduser(os.environ.get("NEOCORTEX_HOME") or os.path.join(HOME, ".neocortex"))
STATE = os.path.join(NC_HOME, "setup-state.json")
CONF = os.path.join(NC_HOME, "brain.json")
LOGS = os.path.join(NC_HOME, "logs")
LOG = os.path.join(LOGS, "brain-update.log")
AGENT_LOG = os.path.join(LOGS, "brain-update-agent.log")
DEFAULT_LABEL = "com.neocortex.brain-update"
LABEL = os.environ.get("NEOCORTEX_BRAIN_LABEL") or DEFAULT_LABEL
PLIST = os.path.join(HOME, "Library", "LaunchAgents", LABEL + ".plist")
CRON_TAG = "# neocortex-brain-update" + ("" if LABEL == DEFAULT_LABEL else ":" + LABEL)
DEFAULT_AT = "04:30"   # after the package's own night update (3:30), before morning
LOG_KEEP = 400         # lines
BACKUPS_KEEP = 2
BUSY_HOURS = 3         # graphify work files this fresh mean a chat is building the brain now
TIMEOUT = int(os.environ.get("NEOCORTEX_BRAIN_TIMEOUT") or 3 * 3600)

# graphify writes these while it builds or updates, and deletes them when it finishes.
WORK_FILES = (".graphify_detect.json", ".graphify_extract.json", ".graphify_ast.json",
              ".graphify_semantic.json", ".graphify_analysis.json", ".graphify_old.json",
              ".graphify_uncached.txt", ".graphify_cached.json", ".graphify_semantic_new.json")

# The gate from the graphify skill's references/maintenance.md, run with the brain's own interpreter.
GATE = r"""
import json, sys
from pathlib import Path
from graphify.detect import detect_incremental
r = detect_incremental(Path(sys.argv[1]))
code_exts = {'.py','.ts','.tsx','.js','.jsx','.mjs','.go','.rs','.java','.cpp','.c','.rb','.swift','.kt','.cs','.scala','.php','.cc','.cxx','.hpp','.h','.kts','.lua','.sh'}
changed = sorted(f for files in (r.get('new_files') or {}).values() for f in files)
print(json.dumps({'total': r.get('new_total', 0), 'files': changed,
                  'code_only': bool(changed) and all(Path(f).suffix.lower() in code_exts for f in changed),
                  'deleted': len(r.get('deleted_files') or [])}))
"""

PROMPT = (
    'automated night update, nobody is watching: run the --update flow (references/maintenance.md, its gate first), '
    'honor the .graphifyignore in "{folder}", skip the size warning since this is incremental, and do not ask for '
    'confirmation. When labeling groups, keep each old name from graphify-out/.graphify_labels.json for the group that '
    'holds most of its old members, and only name groups that are new or changed a lot. This job holds the brain\'s '
    'lock, so the "Join the notes" step exits 75: that is expected, skip it; the job runs the joiner after you. Change '
    'nothing outside "{folder}/graphify-out". Never send a message, an email or a text to anyone. When done, say in '
    'one line what changed.'
)


# ------------------------------------------------------------------ small helpers

def read_json(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def log(msg):
    """One short line in the log (and on screen when a person ran it)."""
    os.makedirs(LOGS, exist_ok=True)
    line = "%s  %s" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg)
    with open(LOG, "a") as f:
        f.write(line + "\n")
    if sys.stdout.isatty() or os.environ.get("NEOCORTEX_BRAIN_ECHO"):
        print(line, flush=True)


def trim_log():
    try:
        with open(LOG) as f:
            lines = f.readlines()
        if len(lines) > LOG_KEEP:
            with open(LOG, "w") as f:
                f.writelines(lines[-LOG_KEEP:])
    except OSError:
        pass


def conf():
    return read_json(CONF, {}) or {}


def folder_of(args=None):
    c, st = conf(), read_json(STATE, {}) or {}
    f = (getattr(args, "folder", None) or os.environ.get("NEOCORTEX_ESTATE") or c.get("folder")
         or st.get("estate") or os.path.join(HOME, "NeoCortex"))
    return os.path.abspath(os.path.expanduser(f))


def search_path(extra=()):
    dirs = list(extra) + os.environ.get("PATH", "").split(os.pathsep) + [
        os.path.join(HOME, ".local", "bin"), os.path.join(NC_HOME, "tools", "node", "bin"),
        os.path.join(NC_HOME, "tools", "npm-global", "bin"), "/opt/homebrew/bin", "/usr/local/bin",
        "/usr/bin", "/bin"]
    seen, out = set(), []
    for d in dirs:
        if d and d not in seen:
            seen.add(d)
            out.append(d)
    return os.pathsep.join(out)


def pick_harness(args=None):
    """(harness, program): the person's own agent. Their setup answer decides, else whichever is installed."""
    c, st = conf(), read_json(STATE, {}) or {}
    want = getattr(args, "harness", None) or os.environ.get("NEOCORTEX_BRAIN_HARNESS") or c.get("harness")
    if not want:
        want = "codex" if st.get("ai") == "chatgpt" else "claude"
    given = getattr(args, "bin", None) or (c.get("bin") if c.get("harness") == want else None)
    if given and os.access(given, os.X_OK):
        return want, os.path.abspath(given)
    for h in [want] + [x for x in ("claude", "codex") if x != want]:
        p = shutil.which(h, path=search_path())
        if p:
            return h, p
    return want, None


def graph_size(graph):
    """(nodes, edges), or None when graph.json does not load."""
    g = read_json(graph)
    if not isinstance(g, dict):
        return None
    return len(g.get("nodes") or []), len(g.get("links") or g.get("edges") or [])


def run_gate(py, folder):
    p = subprocess.run([py, "-c", GATE, folder], cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       universal_newlines=True, timeout=1800)
    for line in reversed(p.stdout.splitlines()):
        if line.startswith("{"):
            try:
                return json.loads(line)
            except ValueError:
                break
    err = (p.stderr.strip().splitlines() or ["no output"])[-1]
    raise RuntimeError("the change check could not run (%s)" % err[:200])


def busy_file(out):
    """A graphify work file changed in the last BUSY_HOURS: a chat is building the brain now."""
    now = time.time()
    try:
        names = os.listdir(out)
    except OSError:
        return None
    for n in names:
        if n in WORK_FILES or (n.startswith(".graphify_chunk_") and n.endswith(".json")):
            try:
                age = now - os.path.getmtime(os.path.join(out, n))
            except OSError:
                continue
            if age < BUSY_HOURS * 3600:
                return n, int(age // 60)
    return None


def clean_work_files(out, since):
    """graphify's work files written during this run (we hold the lock; the agent has exited). An agent that
    skips graphify's own clean-up step would leave them, and the busy check would then skip the next run."""
    n = 0
    for name in os.listdir(out):
        if name in WORK_FILES or (name.startswith(".graphify_chunk_") and name.endswith(".json")):
            path = os.path.join(out, name)
            try:
                if os.path.getmtime(path) >= since:
                    os.remove(path)
                    n += 1
            except OSError:
                pass
    return n


def take_lock(lockdir):
    """mkdir lock, the same one the joiner uses. Our own owner file lets the next run clear a dead one."""
    for _ in range(2):
        try:
            os.mkdir(lockdir)
            with open(os.path.join(lockdir, "owner"), "w") as f:
                f.write("%d brain-update %s\n" % (os.getpid(), time.strftime("%Y-%m-%dT%H:%M:%S")))
            return True
        except FileExistsError:
            pass
        owner = os.path.join(lockdir, "owner")
        stale = False
        try:
            pid = int(open(owner).read().split()[0])
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                stale = True
            except PermissionError:
                pass
        except (OSError, ValueError, IndexError):
            # No owner file: a joiner run. It takes seconds, so one this old was stopped midway.
            try:
                stale = time.time() - os.path.getmtime(lockdir) > 6 * 3600
            except OSError:
                stale = False
        if not stale:
            return False
        log("cleared a lock left by a run that stopped midway")
        try:
            if os.path.exists(owner):
                os.remove(owner)
            os.rmdir(lockdir)
        except OSError:
            return False
    return False


def drop_lock(lockdir):
    try:
        os.remove(os.path.join(lockdir, "owner"))
    except OSError:
        pass
    try:
        os.rmdir(lockdir)
    except OSError:
        pass


def backup(out):
    """gzip copies of graph.json and manifest.json; keeps the last BACKUPS_KEEP of each."""
    bdir = os.path.join(out, "backups")
    os.makedirs(bdir, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    made = {}
    for name in ("graph", "manifest"):
        src = os.path.join(out, name + ".json")
        if not os.path.exists(src):
            continue
        dst = os.path.join(bdir, "%s.%s.before-night-update.json.gz" % (name, stamp))
        with open(src, "rb") as fi, gzip.open(dst, "wb", compresslevel=6) as fo:
            shutil.copyfileobj(fi, fo, 1 << 20)
        made[name] = dst
        old = sorted(x for x in os.listdir(bdir)
                     if x.startswith(name + ".") and x.endswith(".before-night-update.json.gz"))
        for x in old[:-BACKUPS_KEEP]:
            os.remove(os.path.join(bdir, x))
    return made


def restore(out, made):
    for name, src in made.items():
        dst = os.path.join(out, name + ".json")
        tmp = dst + ".restore.tmp"
        with gzip.open(src, "rb") as fi, open(tmp, "wb") as fo:
            shutil.copyfileobj(fi, fo, 1 << 20)
        os.replace(tmp, dst)


def find_joiner():
    for p in (os.path.join(HOME, ".claude", "skills", "graphify", "scripts", "link-notes.py"),
              os.path.join(HOME, ".codex", "skills", "graphify", "scripts", "link-notes.py"),
              os.path.join(KIT_DIR, "skills", "graphify", "scripts", "link-notes.py")):
        if os.path.isfile(p):
            return p
    return None


def find_router():
    """Neo Router's command, when the package's Neo Router is installed (`router run` = the agent on the pool)."""
    p = conf().get("router")
    if p and os.access(p, os.X_OK):
        return p
    return shutil.which("router", path=search_path())


def agent_attempts(harness, prog, folder, model):
    """[(name, command)] in the order to try. A background job has no chat to borrow a sign-in from, so with
    Neo Router installed the agent goes through it first (the same accounts the chats use); the agent's own
    saved sign-in is the fallback."""
    core = PROMPT.format(folder=folder)
    if harness == "codex":
        cmd = [prog, "exec", "--skip-git-repo-check", "-C", folder, "-s", "workspace-write"]
        if model:
            cmd += ["-m", model]
        return [("codex", cmd + ['Use the graphify skill ($graphify) to run /graphify "%s" --update (%s)' % (folder, core)])]
    args = ["-p", '/graphify "%s" --update (%s)' % (folder, core), "--permission-mode", "bypassPermissions"]
    if model:
        args += ["--model", model]
    out = []
    router = find_router()
    if router:
        out.append(("claude through Neo Router", [router, "run"] + args))
    out.append(("claude", [prog] + args))
    return out


def run_agent(cmd, folder, first=True):
    """Run the agent headless with a time limit. Its words go to AGENT_LOG. Returns (exit code, last line, secs)."""
    env = dict(os.environ)
    for k in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT"):
        env.pop(k, None)   # a run started from inside a chat must still start a fresh agent
    env["PATH"] = search_path([os.path.dirname(cmd[0])])
    env["NEOCORTEX_BRAIN_NIGHT"] = "1"
    os.makedirs(LOGS, exist_ok=True)
    t0 = time.time()
    with open(AGENT_LOG, "w" if first else "a") as out:
        out.write("%s%s  %s\n\n" % ("" if first else "\n", time.strftime("%Y-%m-%d %H:%M:%S"), " ".join(cmd[:2])))
        out.flush()
        p = subprocess.Popen(cmd, cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=out,
                             stderr=subprocess.STDOUT, start_new_session=True)
        try:
            rc = p.wait(timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            for sig in (signal.SIGTERM, signal.SIGKILL):
                try:
                    os.killpg(p.pid, sig)
                except OSError:
                    pass
                try:
                    p.wait(timeout=30)
                    break
                except subprocess.TimeoutExpired:
                    continue
            rc = 124
    last = ""
    try:
        with open(AGENT_LOG) as f:
            lines = [l.strip() for l in f if l.strip()]
        last = lines[-1][:240] if len(lines) > 1 else ""
    except OSError:
        pass
    return rc, last, time.time() - t0


def signin_hint(last):
    l = (last or "").lower()
    if any(w in l for w in ("logged in", "authenticate", "/login", "auth login", "keychain", "sign in")):
        return " The agent is not signed in for jobs that run on their own: sign in to it again, and the next night picks up."
    return ""


# ------------------------------------------------------------------ the update

def do_run(args):
    trim_log()
    folder = folder_of(args)
    out = os.path.join(folder, "graphify-out")
    graph = os.path.join(out, "graph.json")
    if not os.path.isfile(graph):
        log("no brain yet in %s; nothing to update" % folder)
        return 0
    py = (open(os.path.join(out, ".graphify_python")).read().strip()
          if os.path.isfile(os.path.join(out, ".graphify_python")) else "")
    if not (py and os.access(py, os.X_OK)):
        log("FAILED: the brain does not say which Python built it (graphify-out/.graphify_python); "
            "ask any chat to rebuild the brain")
        return 1
    busy = busy_file(out)
    if busy:
        log("a chat is building the brain right now (%s changed %d min ago); skipped, nothing touched" % busy)
        return 0
    lockdir = os.path.join(out, "link-notes.lock")
    if not take_lock(lockdir):
        log("another run or a chat holds the brain's lock (%s); skipped, nothing touched" % lockdir)
        return 0
    try:
        return update(args, folder, out, graph, py, lockdir)
    finally:
        drop_lock(lockdir)


def update(args, folder, out, graph, py, lockdir):
    try:
        gate = run_gate(py, folder)
    except Exception as e:  # noqa: BLE001
        log("FAILED: %s; skipped to be safe, no AI used" % e)
        return 1
    total = int(gate.get("total") or 0)
    if total == 0:
        log("no changes since the last update; no AI used")
        return 0
    waiting = set(gate.get("files") or [])
    before = graph_size(graph)
    made = backup(out)
    t0 = time.time()
    if gate.get("code_only"):
        log("%d code file(s) changed; graphify's own code update (no AI)" % total)
        p = subprocess.run([py, "-m", "graphify", "update", folder], cwd=folder, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, universal_newlines=True, timeout=3600)
        rc, last = p.returncode, ((p.stdout.strip().splitlines() or [""])[-1])[:240]
        how = "code update"
    else:
        harness, prog = pick_harness()
        if not prog:
            log("FAILED: %d file(s) changed but no agent program (claude or codex) was found; no AI used" % total)
            return 1
        model = conf().get("model", "sonnet" if harness == "claude" else "")
        attempts = agent_attempts(harness, prog, folder, model)
        for i, (how, cmd) in enumerate(attempts):
            log("%d file(s) changed; %s updates the brain" % (total, how))
            rc, last, secs = run_agent(cmd, folder, first=(i == 0))
            if rc == 0 or secs > 90 or i == len(attempts) - 1:
                break
            # It stopped before it could do any work (a sign-in or a missing key): try the next way in.
            log("%s did not start (exit %d in %.0f s: %s); trying %s" % (how, rc, secs, last or "no output",
                                                                        attempts[i + 1][0]))
    cleaned = clean_work_files(out, t0 - 5)
    if cleaned:
        log("removed %d work file(s) graphify left from this run" % cleaned)
    after = graph_size(graph)
    mins = (time.time() - t0) / 60
    if after is None or (before and before[0] and after[0] < before[0] / 2):
        restore(out, made)
        log("FAILED: after the %s run the brain %s; put it back from the backup (%s nodes). Last words: %s"
            % (how, "did not load" if after is None else "lost half its nodes (%d -> %d)" % (before[0], after[0]),
               before[0] if before else "?", last or "none"))
        return 1
    try:
        still = waiting & set(run_gate(py, folder).get("files") or [])
    except Exception:  # noqa: BLE001
        still = waiting
    learned = len(waiting) - len(still)
    size = "graph %s -> %s nodes, %s -> %s edges" % (before[0] if before else "?", after[0],
                                                      before[1] if before else "?", after[1])
    if learned == 0:
        log("FAILED: the %s run took %.0f min (exit %d) but none of the %d changed file(s) got in; %s. Last words: %s.%s"
            % (how, mins, rc, len(waiting), size, last or "none", signin_hint(last)))
        return 1
    log("learned %d of %d changed file(s) in %.0f min (%s, exit %d); %s%s"
        % (learned, len(waiting), mins, how, rc, size,
           "; %d wait for the next night" % len(still) if still else ""))
    joiner = find_joiner()
    if not joiner:
        log("joiner: not found (the graphify skill's scripts/link-notes.py); notes not joined this run")
        return 0
    p = subprocess.run([py, joiner, "--lock-held"], cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       universal_newlines=True, timeout=1800)
    lines = [l.strip() for l in p.stdout.splitlines() if l.strip()]
    if p.returncode != 0:
        log("joiner: FAILED (exit %d), the brain is as the update left it: %s"
            % (p.returncode, lines[-1][:200] if lines else ""))
        return 0
    for l in lines[:2]:
        log("joiner: " + l.replace("link-notes: ", ""))
    return 0


def do_check(args):
    folder = folder_of(args)
    out = os.path.join(folder, "graphify-out")
    pyf = os.path.join(out, ".graphify_python")
    if not os.path.isfile(os.path.join(out, "graph.json")) or not os.path.isfile(pyf):
        print("No brain yet in %s." % folder)
        return 0
    g = run_gate(open(pyf).read().strip(), folder)
    print(json.dumps(g) if args.json else
          "%d file(s) changed since the last brain update%s." % (g["total"], " (code only)" if g["code_only"] else ""))
    return 0


# ------------------------------------------------------------------ the night job

def job_is_on():
    if platform.system() == "Darwin":
        return os.path.exists(PLIST)
    p = subprocess.run(["crontab", "-l"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True)
    return any(l.rstrip().endswith(CRON_TAG) for l in p.stdout.splitlines())


def do_nightly(args):
    c = conf()
    if args.nightly == "status":
        on = job_is_on()
        last = ""
        try:
            with open(LOG) as f:
                last = [l.strip() for l in f if l.strip()][-1]
        except (OSError, IndexError):
            pass
        print("on, every night at %s with %s" % (c.get("at", DEFAULT_AT), c.get("harness", "?")) if on else "off")
        if last:
            print("last: " + last)
        return 0
    uid = os.getuid()
    if platform.system() == "Darwin":
        subprocess.run(["/bin/launchctl", "bootout", "gui/%d/%s" % (uid, LABEL)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if args.nightly == "off":
        if platform.system() == "Darwin":
            if os.path.exists(PLIST):
                os.remove(PLIST)
        else:
            _cron(None)
        c["nightly"] = False
        c["changed_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        write_json(CONF, c)
        print("Night brain updates are off. Your brain still updates when you ask a chat to update it.")
        return 0

    folder = folder_of(args)
    if not os.path.isdir(folder):
        print("There is no NeoCortex folder at %s, so the night update was not turned on." % folder)
        return 2
    harness, prog = pick_harness(args)
    if not prog:
        print("No agent program (claude or codex) was found, so the night update was not turned on.")
        return 2
    at = args.at or c.get("at") or DEFAULT_AT
    try:
        hour, minute = [int(x) for x in at.split(":")]
        assert 0 <= hour < 24 and 0 <= minute < 60
    except (ValueError, AssertionError):
        print("--at takes a time like 04:30")
        return 2
    if c.get("harness") != harness or "model" not in c:
        c["model"] = "sonnet" if harness == "claude" else ""   # a lighter model for a routine job
    c.pop("router", None)
    c.update({"nightly": True, "folder": folder, "harness": harness, "bin": prog, "at": "%02d:%02d" % (hour, minute),
              "router": (find_router() or "") if harness == "claude" else "",
              "changed_at": time.strftime("%Y-%m-%dT%H:%M:%S")})
    write_json(CONF, c)
    os.makedirs(LOGS, exist_ok=True)
    env = {"PATH": search_path([os.path.dirname(prog)]), "HOME": HOME, "NEOCORTEX_HOME": NC_HOME}
    if LABEL != DEFAULT_LABEL:
        env["NEOCORTEX_BRAIN_LABEL"] = LABEL
    if platform.system() == "Darwin":
        os.makedirs(os.path.dirname(PLIST), exist_ok=True)
        with open(PLIST, "wb") as f:
            plistlib.dump({
                "Label": LABEL,
                "ProgramArguments": ["/bin/bash", BRAIN_SH, "--run"],
                "EnvironmentVariables": env,
                "StartCalendarInterval": {"Hour": hour, "Minute": minute},
                "RunAtLoad": False,
                "StandardOutPath": os.path.join(LOGS, "brain-update-launchd.log"),
                "StandardErrorPath": os.path.join(LOGS, "brain-update-launchd.log"),
            }, f)
        p = subprocess.run(["/bin/launchctl", "bootstrap", "gui/%d" % uid, PLIST],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        if p.returncode != 0:
            print("The night job could not be loaded: %s" % p.stdout.strip()[:200])
            return 1
    else:
        envs = " ".join("%s=%s" % (k, _q(v)) for k, v in env.items())
        _cron("%d %d * * * %s /bin/bash %s --run >/dev/null 2>&1 %s" % (minute, hour, envs, _q(BRAIN_SH), CRON_TAG))
    graph_note = "" if os.path.isfile(os.path.join(folder, "graphify-out", "graph.json")) else \
        " Your brain is not built yet; the night update starts once it is."
    print("Night brain updates are on: every night at %d:%02d, only when your notes changed, with %s.%s"
          % (hour, minute, harness, graph_note))
    return 0


def _q(s):
    return "'" + s.replace("'", "'\\''") + "'"


def _cron(line):
    p = subprocess.run(["crontab", "-l"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True)
    keep = [l for l in p.stdout.splitlines() if not l.rstrip().endswith(CRON_TAG)]
    if line:
        keep.append(line)
    subprocess.run(["crontab", "-"], input="\n".join(keep) + "\n", universal_newlines=True, check=True)


def main():
    ap = argparse.ArgumentParser(prog="brain-update.sh", description="Keep your brain up to date.")
    ap.add_argument("--run", action="store_true", help="update the brain now, only if notes changed")
    ap.add_argument("--check", action="store_true", help="how many files changed since the last update (no AI)")
    ap.add_argument("--nightly", choices=["on", "off", "status"], help="turn the night update on or off, or show it")
    ap.add_argument("--at", help="with --nightly on: the time, like 04:30")
    ap.add_argument("--harness", choices=["claude", "codex"], help="with --nightly on: which agent runs it")
    ap.add_argument("--bin", help=argparse.SUPPRESS)
    ap.add_argument("--folder", help="the NeoCortex folder (default: the one setup made)")
    ap.add_argument("--json", action="store_true", help="with --check: machine output")
    args = ap.parse_args()
    if args.nightly:
        return do_nightly(args)
    if args.run:
        return do_run(args)
    if args.check:
        return do_check(args)
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
