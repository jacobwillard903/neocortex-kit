"""NeoCortex upkeep: three small cleaning jobs for a Mac that runs many agent chats. No AI usage, nothing
sent anywhere. Each job checks it is safe first and does nothing when a check fails or cannot run.

  upkeep.py reap [--dry]          stop leftover tool servers (MCP servers whose chat is gone)
  upkeep.py t3-compact [--dry] [--now]   shrink T3 Code's database, only while T3 Code is closed
  upkeep.py caches [--dry]        clear build caches that rebuild themselves
  upkeep.py jobs on|off|status|check [reap,t3,caches]   the background jobs (launchd on a Mac)

reap: a tool server is a small program a chat starts and talks to over a pipe. When a chat app crashes,
  its servers can be left running with no one on the other end. One is stopped only when ALL hold:
  its parent is gone (adopted by the system, parent id 1), it is yours, its command looks like a tool
  server (the word mcp, or a server named in your agent apps' settings), it is older than 10 minutes,
  no background job runs it, and the other end of its input and output pipes is held by no live
  process (lsof). If the pipe check cannot run, nothing is stopped. A polite stop first, a forced stop
  5 seconds later only for the same process if it is still there.
t3-compact: T3 Code keeps every chat in one SQLite database that grows and never gives empty room back.
  The job compacts it (SQLite's VACUUM INTO a new file, then a swap) only when T3 Code is not running,
  no process has the database open (lsof), at least 256 MB and a fifth of the file is empty room, it
  ran no compaction in the last 6 days, and the disk has room for the copy plus 2 GB. The new file must
  pass an integrity check with the same row count in every table before the swap; the old file is kept
  next to it as <name>.pre-compact for 3 days. If T3 Code starts while it works, it stops and changes
  nothing.
caches: removes only cache folders that their tools rebuild: Next.js build caches (.next/cache,
  .next/dev) and node_modules/.cache inside your NeoCortex folder and T3 Code's worktrees, where
  nothing changed for 3 days, no process works in that project and no file in it is open; Node's
  compile cache files older than 6 hours; app update downloads (~/Library/Caches/*.ShipIt/update.*)
  untouched for 3 days; Chrome's leftover code_sign_clone copies older than every running Chrome;
  uv's own cache prune; and, when the disk has under 20 GB free, Go's build cache. Every path is
  checked before it goes: a real folder (not a link), inside one of those places, with a cache name.

Settings (optional) ~/.neocortex/upkeep.json: {"off": ["reap"], "roots": ["~/code"], "keep": ["pattern"]}.
Log ~/.neocortex/logs/upkeep.log. Test knobs (the tests use them): NEOCORTEX_UPKEEP_MATCH (the only
command pattern reap may touch), NEOCORTEX_UPKEEP_MIN_AGE (seconds), NEOCORTEX_UPKEEP_INIT_PIDS,
NEOCORTEX_UPKEEP_T3_MATCH, NEOCORTEX_UPKEEP_T3_DB, NEOCORTEX_UPKEEP_T3_MIN_MB, NEOCORTEX_UPKEEP_LSOF,
NEOCORTEX_UPKEEP_LABEL_PREFIX, NEOCORTEX_UPKEEP_TMPDIR, NEOCORTEX_UPKEEP_NO_TOOLS=1 (no uv or go),
NEOCORTEX_NO_LAUNCHD=1 (write the job files, load none).
"""
import json
import os
import platform
import plistlib
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
NC_HOME = os.path.expanduser(os.environ.get("NEOCORTEX_HOME") or os.path.join(HOME, ".neocortex"))
CONF = os.path.join(NC_HOME, "upkeep.json")
LOGS = os.path.join(NC_HOME, "logs")
LOG = os.path.join(LOGS, "upkeep.log")
STATE = os.path.join(NC_HOME, "upkeep-state.json")
LINK = os.path.join(NC_HOME, "bin", "neocortex-upkeep")
DARWIN = platform.system() == "Darwin"
MB = 1 << 20
GB = 1 << 30
DAY = 86400

JOBS = {  # name: (subcommand, launchd calendar, plain words)
    "reap": ("reap", [{"Minute": 17}], "stops leftover tool servers, every hour"),
    "t3": ("t3-compact", [{"Minute": 5}, {"Minute": 35}], "shrinks T3 Code's database while it is closed, checked every 30 minutes"),
    "caches": ("caches", [{"Hour": 4, "Minute": 40}], "clears build caches, every night at 4:40"),
}


# ---------------------------------------------------------------- small helpers

def conf():
    try:
        with open(CONF) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(json.dumps(data, indent=2) + "\n")
    os.replace(tmp, path)


def state():
    try:
        with open(STATE) as f:
            return json.load(f)
    except Exception:
        return {}


def log(msg, dry=False):
    line = "%s %s%s" % (time.strftime("%Y-%m-%d %H:%M:%S"), "(dry) " if dry else "", msg)
    print(line)
    try:
        os.makedirs(LOGS, exist_ok=True)
        with open(LOG, "a") as f:
            f.write(line + "\n")
    except OSError:
        pass


def lsof_bin():
    b = os.environ.get("NEOCORTEX_UPKEEP_LSOF")
    if b:
        return b
    for c in ("/usr/sbin/lsof", "/usr/bin/lsof"):
        if os.access(c, os.X_OK):
            return c
    return shutil.which("lsof") or "/usr/sbin/lsof"


def lsof(args, timeout=120, empty_ok=False):
    """lsof -F output as a list of (pid, {field: value}) per open file, or None when lsof cannot run.
    lsof exits 1 when an asked-for file is open nowhere: fine for a file question (empty_ok), but a
    whole-user listing that comes back empty means the check did not work."""
    try:
        p = subprocess.run([lsof_bin(), "-nP", "-w"] + args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           universal_newlines=True, timeout=timeout)
    except Exception:
        return None
    if p.returncode not in (0, 1) or (not p.stdout.strip() and not (empty_ok and p.returncode == 1)):
        return None
    out, pid, cur = [], None, None
    for line in p.stdout.splitlines():
        if not line:
            continue
        k, v = line[0], line[1:]
        if k == "p":
            pid = int(v)
            cur = None
        elif k == "f":
            cur = {"f": v}
            out.append((pid, cur))
        elif cur is not None:
            cur[k] = v
    return out


def ps_rows():
    """[(pid, ppid, uid, age_seconds, command)] for every process."""
    p = subprocess.run(["ps", "-Ao", "pid=,ppid=,uid=,etime=,command="], stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, universal_newlines=True)
    rows = []
    for line in p.stdout.splitlines():
        parts = line.split(None, 4)
        if len(parts) < 5:
            continue
        try:
            rows.append((int(parts[0]), int(parts[1]), int(parts[2]), etime_s(parts[3]), parts[4]))
        except ValueError:
            continue
    return rows


def etime_s(s):
    days = 0
    if "-" in s:
        d, s = s.split("-", 1)
        days = int(d)
    nums = [int(x) for x in s.split(":")]
    while len(nums) < 3:
        nums.insert(0, 0)
    return days * DAY + nums[0] * 3600 + nums[1] * 60 + nums[2]


def free_bytes(path):
    try:
        st = os.statvfs(path)
        return st.f_bavail * st.f_frsize
    except OSError:
        return 0


# ---------------------------------------------------------------- reap: leftover tool servers

GENERIC = re.compile(r"(?i)(\bmcp\b|mcp[-_]|[-_]mcp|modelcontextprotocol)")
PLAIN_RUNNERS = {"node", "npx", "npm", "python", "python3", "uv", "uvx", "bash", "sh", "zsh", "bun", "bunx", "deno",
                 "env", "pnpm", "yarn", "docker", "java", "ruby", "go", "-y", "--yes", "run", "exec", "--from", "-m",
                 "mcp", "serve", "server", "start", "stdio", "--stdio"}


def configured_tokens():
    """Distinctive words from the tool servers named in the agent apps' settings (Claude Code, Codex)."""
    cmds = []
    try:
        with open(os.path.join(HOME, ".claude.json")) as f:
            cj = json.load(f)
        groups = [cj.get("mcpServers") or {}] + [(v or {}).get("mcpServers") or {} for v in (cj.get("projects") or {}).values()]
        for g in groups:
            for s in g.values():
                if isinstance(s, dict) and s.get("command"):
                    cmds.append([s["command"]] + [str(a) for a in s.get("args") or []])
    except Exception:
        pass
    try:
        with open(os.path.join(HOME, ".codex", "config.toml")) as f:
            text = f.read()
        for m in re.finditer(r"(?ms)^\[mcp_servers\.[^\]]+\]\s*\n(.*?)(?=^\[|\Z)", text):
            body = m.group(1)
            c = re.search(r'(?m)^\s*command\s*=\s*"([^"]+)"', body)
            a = re.search(r"(?ms)^\s*args\s*=\s*\[(.*?)\]", body)
            if c:
                cmds.append([c.group(1)] + re.findall(r'"([^"]*)"', a.group(1) if a else ""))
    except Exception:
        pass
    toks = set()
    for cmd in cmds:
        for w in cmd:
            base = os.path.basename(w.rstrip("/"))
            base = re.sub(r"@[\d.]+.*$", "", base)        # a package pin: name@1.2.3
            base = re.sub(r"\.(js|mjs|cjs|py|sh|ts)$", "", base)
            if len(base) >= 5 and base.lower() not in PLAIN_RUNNERS and not base.startswith("-") and not re.match(r"^[\d.]+$", base):
                toks.add(base)
    return toks


def launchd_pids():
    if not DARWIN:
        return set()
    try:
        p = subprocess.run(["/bin/launchctl", "list"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           universal_newlines=True, timeout=30)
    except Exception:
        return None
    if p.returncode != 0:
        return None
    pids = set()
    for line in p.stdout.splitlines()[1:]:
        f = line.split()
        if f and f[0].isdigit():
            pids.add(int(f[0]))
    return pids


def candidates(rows, me, match, init_pids, min_age, keep, skip_pids):
    """The processes that look like leftover tool servers (before the pipe check)."""
    out = []
    for pid, ppid, uid, age, cmd in rows:
        if uid != me or ppid not in init_pids or pid in skip_pids or age < min_age:
            continue
        if not match(cmd):
            continue
        if ".app/Contents/MacOS/" in cmd.split(" --")[0] and not GENERIC.search(cmd):
            continue  # an app the person opened
        if any(k and k in cmd for k in keep):
            continue
        out.append((pid, cmd))
    return out


def pipe_ends(entries):
    """From lsof rows: address -> pids holding it, and pid -> [(own, peer)] for its input and output.
    A Mac names each pipe or socket end by an address and shows the far end as ->address. Linux shows
    a pipe by one inode both ends share. peer None: the far end cannot be told (then the server is kept)."""
    held, std = {}, {}
    for pid, e in entries:
        t, name = e.get("t", ""), e.get("n", "")
        if t == "FIFO" and e.get("i"):
            own = peer = "fifo:" + e["i"]
        elif t in ("PIPE", "unix") and e.get("d", "").startswith("0x"):
            own = e["d"]
            m = re.search(r"->\s*(0x[0-9a-f]+)", name)
            # A Mac pipe with no ->address has lost its far end (the writer closed); a socket says ->(none).
            peer = m.group(1) if m else ("" if t == "PIPE" or "->(none)" in name else None)
        elif t in ("unix", "sock", "IPv4", "IPv6"):
            own, peer = None, None
        else:
            continue
        if own:
            held.setdefault(own, set()).add(pid)
        if re.sub(r"\D", "", e.get("f", "")) in ("0", "1") and e.get("f", "").isdigit():
            std.setdefault(pid, []).append((own, peer))
    return held, std


def in_use(pid, held, std, gone):
    """True when a live process other than the leftovers may hold the far end of pid's input or output."""
    for own, peer in std.get(pid, []):
        if peer is None:
            return True   # cannot tell: keep it
        if peer and held.get(peer, set()) - {pid} - gone:
            return True
    return False


def reap(dry=False):
    c = conf()
    me = os.getuid()
    test_match = os.environ.get("NEOCORTEX_UPKEEP_MATCH")
    if test_match:
        rx = re.compile(test_match)
        match = lambda cmd: rx.search(cmd) is not None
    else:
        toks = configured_tokens()
        match = lambda cmd: GENERIC.search(cmd) is not None or any(t in cmd for t in toks)
    init_pids = {1} | {int(x) for x in os.environ.get("NEOCORTEX_UPKEEP_INIT_PIDS", "").split(",") if x.strip().isdigit()}
    min_age = int(os.environ.get("NEOCORTEX_UPKEEP_MIN_AGE", "600"))
    jobs = launchd_pids()
    if jobs is None:
        log("reap: could not read the background job list; stopped nothing (safety check failed)", dry)
        return 3
    rows = ps_rows()
    cands = candidates(rows, me, match, init_pids, min_age, c.get("keep") or [], jobs | {os.getpid(), os.getppid()})
    if not cands:
        return 0
    entries = lsof(["-u", str(me), "-F", "pftdin"], timeout=300)
    if entries is None:
        log("reap: lsof could not run; stopped nothing (safety check failed)", dry)
        return 3
    held, std = pipe_ends(entries)
    gone = {p for p, _ in cands}
    victims = []
    for pid, cmd in cands:
        if pid not in std:
            log("reap: kept %d, could not see its pipes (%s)" % (pid, cmd[:120]), dry)
            continue
        if in_use(pid, held, std, gone):
            log("reap: kept %d, a live process still talks to it (%s)" % (pid, cmd[:120]), dry)
            continue
        victims.append((pid, cmd))
    for pid, cmd in victims:
        log("reap: %s %d (%s)" % ("would stop" if dry else "stopping", pid, cmd[:160]), dry)
    if dry or not victims:
        return 0
    for pid, _ in victims:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
    time.sleep(5)
    still = {r[0]: r for r in ps_rows()}
    for pid, cmd in victims:
        r = still.get(pid)
        if r and r[1] in init_pids and r[4] == cmd:
            try:
                os.kill(pid, signal.SIGKILL)
                log("reap: forced stop of %d" % pid)
            except OSError:
                pass
    log("reap: stopped %d leftover tool server(s)" % len(victims))
    return 0


# ---------------------------------------------------------------- t3-compact: T3 Code's database

T3_DEFAULT_MATCH = r"(?i)(/T3 Code[^/]*\.app/|/t3code\b|/\.t3/bin/|[/ ]t3 serve\b)"


def t3_dbs():
    if os.environ.get("NEOCORTEX_UPKEEP_T3_DB"):
        return [os.environ["NEOCORTEX_UPKEEP_T3_DB"]]
    base = os.path.join(os.environ.get("T3CODE_HOME") or os.path.join(HOME, ".t3"), "userdata")
    return [p for p in (os.path.join(base, "statev2.sqlite"), os.path.join(base, "state.sqlite")) if os.path.isfile(p)]


def t3_running():
    rx = re.compile(os.environ.get("NEOCORTEX_UPKEEP_T3_MATCH") or T3_DEFAULT_MATCH)
    me = os.getpid()
    return [(pid, cmd) for pid, _, _, _, cmd in ps_rows() if pid != me and rx.search(cmd) and "upkeep" not in cmd]


def holders(db):
    """pids with the database (or its -wal / -shm) open, or None when lsof cannot run."""
    files = [f for f in (db, db + "-wal", db + "-shm") if os.path.exists(f)]
    entries = lsof(["-F", "pfn", "--"] + files, empty_ok=True)
    if entries is None:
        return None
    return {pid for pid, _ in entries if pid != os.getpid()}


def db_info(path):
    con = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=10)
    try:
        q = lambda s: con.execute(s).fetchone()[0]
        info = {k: q("PRAGMA %s" % k) for k in ("page_size", "page_count", "freelist_count", "user_version")}
        tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        info["rows"] = {t: q('SELECT count(*) FROM "%s"' % t.replace('"', '""')) for t in tables}
        return info
    finally:
        con.close()


def safe_to_touch(db):
    run = t3_running()
    if run:
        return "T3 Code is running (pid %d)" % run[0][0]
    h = holders(db)
    if h is None:
        return "lsof could not run (safety check failed)"
    if h:
        return "the database is open in process %s" % ", ".join(str(p) for p in sorted(h))
    return None


def t3_compact(dry=False, now=False):
    st = state()
    min_mb = int(os.environ.get("NEOCORTEX_UPKEEP_T3_MIN_MB", "256"))
    rc = 0
    for db in t3_dbs():
        # old backups first: 3 days after a good compaction
        pre = db + ".pre-compact"
        if os.path.exists(pre) and time.time() - os.path.getmtime(pre) > 3 * DAY and not dry:
            for f in (pre, pre + "-wal", pre + "-shm"):
                if os.path.exists(f):
                    os.remove(f)
            log("t3-compact: removed the 3-day-old backup %s" % pre)
        last = (st.get("t3") or {}).get(db, 0)
        if not now and time.time() - last < 6 * DAY:
            continue
        why = safe_to_touch(db)
        if why:
            log("t3-compact: left %s alone: %s" % (db, why), dry)
            rc = rc or (3 if "safety" in why else 0)
            continue
        try:
            info = db_info(db)
        except sqlite3.Error as e:
            log("t3-compact: could not read %s (%s); left it alone" % (db, e), dry)
            continue
        empty = info["freelist_count"] * info["page_size"]
        total = info["page_count"] * info["page_size"]
        if empty < min_mb * MB or empty * 5 < total:
            log("t3-compact: %s has %d MB empty of %d MB; not worth it yet" % (db, empty // MB, total // MB), dry)
            continue
        need = total - empty + 2 * GB
        if free_bytes(os.path.dirname(db)) < need:
            log("t3-compact: not enough free disk for the copy (%d MB needed); left it alone" % (need // MB), dry)
            continue
        if dry:
            log("t3-compact: would compact %s (%d MB, %d MB empty)" % (db, total // MB, empty // MB), dry)
            continue
        rc = max(rc, compact(db, info, st))
    return rc


def compact(db, info, st):
    tmp = os.path.join(os.path.dirname(db), "." + os.path.basename(db) + ".compact-tmp")
    pre = db + ".pre-compact"
    if os.path.exists(tmp):
        os.remove(tmp)
    t0 = time.time()
    before_stat = os.stat(db)
    try:
        con = sqlite3.connect(db, timeout=10)
        try:
            wal = db + "-wal"
            if os.path.exists(wal) and os.path.getsize(wal) > 0:
                con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            before_stat = os.stat(db)
            con.execute("VACUUM INTO ?", (tmp,))
        finally:
            con.close()
        new = db_info(tmp)
        c2 = sqlite3.connect("file:%s?mode=ro" % tmp, uri=True)
        try:
            ic = [r[0] for r in c2.execute("PRAGMA integrity_check")]
        finally:
            c2.close()
        if ic != ["ok"]:
            raise RuntimeError("integrity check of the new file: %s" % " / ".join(ic)[:200])
        if new["rows"] != info["rows"] or new["page_size"] != info["page_size"] or new["user_version"] != info["user_version"]:
            raise RuntimeError("the new file differs (rows or versions)")
        why = safe_to_touch(db)
        now_stat = os.stat(db)
        if why or (now_stat.st_mtime, now_stat.st_size) != (before_stat.st_mtime, before_stat.st_size):
            raise RuntimeError("stopped before the swap: %s" % (why or "the database changed while copying"))
        for f in (pre, pre + "-wal", pre + "-shm"):
            if os.path.exists(f):
                os.remove(f)
        os.rename(db, pre)
        for side in ("-wal", "-shm"):
            if os.path.exists(db + side):
                os.rename(db + side, pre + side)
        os.rename(tmp, db)
    except Exception as e:
        if os.path.exists(tmp):
            os.remove(tmp)
        if not os.path.exists(db) and os.path.exists(pre):
            os.rename(pre, db)
            for side in ("-wal", "-shm"):
                if os.path.exists(pre + side):
                    os.rename(pre + side, db + side)
        log("t3-compact: changed nothing in %s: %s" % (db, e))
        return 1
    before = info["page_count"] * info["page_size"]
    log("t3-compact: %s %d MB -> %d MB in %.0f s; the old file stays as %s for 3 days"
        % (db, before // MB, os.path.getsize(db) // MB, time.time() - t0, os.path.basename(pre)))
    st.setdefault("t3", {})[db] = time.time()
    write_json(STATE, st)
    return 0


# ---------------------------------------------------------------- caches: build caches

CACHE_DIRS = (".next/cache", ".next/dev", "node_modules/.cache")
SKIP_WALK = {".git", "node_modules", ".next", "graphify-out", "_harvest", ".venv", "venv", "Library"}


def project_roots():
    roots = [os.environ.get("NEOCORTEX_ESTATE") or os.path.join(HOME, "NeoCortex"),
             os.path.join(os.environ.get("T3CODE_HOME") or os.path.join(HOME, ".t3"), "worktrees")]
    roots += [os.path.expanduser(r) for r in conf().get("roots") or []]
    out = []
    for r in roots:
        r = os.path.realpath(r)
        if os.path.isdir(r) and r != os.path.realpath(HOME) and r not in out:
            out.append(r)
    return out


def find_caches(root, depth=6):
    """(project, cache dir) for each build cache under root, not walking into node_modules or .git."""
    found = []
    for cur, dirs, _ in os.walk(root):
        rel_depth = cur[len(root):].count(os.sep)
        for c in CACHE_DIRS:
            p = os.path.join(cur, c)
            if os.path.isdir(p) or os.path.islink(p):
                found.append((cur, p))
        dirs[:] = [d for d in dirs if d not in SKIP_WALK and not d.startswith(".") and rel_depth < depth]
    return found


def newest_mtime(path):
    newest = os.lstat(path).st_mtime
    for cur, dirs, files in os.walk(path):
        for n in dirs + files:
            try:
                newest = max(newest, os.lstat(os.path.join(cur, n)).st_mtime)
            except OSError:
                pass
    return newest


def du(path):
    total = 0
    for cur, _, files in os.walk(path):
        for n in files:
            try:
                total += os.lstat(os.path.join(cur, n)).st_size
            except OSError:
                pass
    return total


def safe_cache_path(p, allowed_roots):
    """A real folder (or file) with a cache name inside one of the allowed places, never a root itself."""
    if os.path.islink(p):
        return False
    real = os.path.realpath(p)
    if real in [os.path.realpath(r) for r in allowed_roots] or real == os.path.realpath(HOME):
        return False
    if not any(real.startswith(os.path.realpath(r) + os.sep) for r in allowed_roots):
        return False
    return any(m in real for m in ("/.next/cache", "/.next/dev", "/node_modules/.cache", "node-compile-cache",
                                   ".ShipIt/", "code_sign_clone"))


def remove(p, allowed, dry, why, quiet=False):
    if not safe_cache_path(p, allowed):
        log("caches: refused %s (not a cache folder inside an allowed place)" % p, dry)
        return 0
    size = du(p) if os.path.isdir(p) else os.lstat(p).st_size
    if not quiet:
        log("caches: %s %s (%d MB, %s)" % ("would remove" if dry else "removed", p, size // MB, why), dry)
    if not dry:
        if os.path.isdir(p):
            shutil.rmtree(p, ignore_errors=True)
        else:
            os.remove(p)
    return size


def busy_paths():
    """Real paths of every open file and working folder of this user, or None when lsof cannot run."""
    entries = lsof(["-u", str(os.getuid()), "-F", "pfn"], timeout=300)
    if entries is None:
        return None
    return {os.path.realpath(e["n"]) for _, e in entries if e.get("n", "").startswith("/")}


def tmp_dir():
    if os.environ.get("NEOCORTEX_UPKEEP_TMPDIR"):
        return os.environ["NEOCORTEX_UPKEEP_TMPDIR"].rstrip("/")
    if DARWIN:
        try:
            return subprocess.run(["getconf", "DARWIN_USER_TEMP_DIR"], stdout=subprocess.PIPE,
                                  universal_newlines=True).stdout.strip().rstrip("/")
        except Exception:
            pass
    return (os.environ.get("TMPDIR") or "/tmp").rstrip("/")


def caches(dry=False):
    freed, rc = 0, 0
    now = time.time()
    busy = busy_paths()
    roots = project_roots()
    if busy is None:
        log("caches: lsof could not run; skipped the project caches (safety check failed)", dry)
        rc = 3
    else:
        for root in roots:
            for project, c in find_caches(root):
                if os.path.islink(c):
                    log("caches: refused %s (a link)" % c, dry)
                    continue
                proj = os.path.realpath(project)
                if any(b == proj or b.startswith(proj + os.sep) for b in busy):
                    continue   # a process works in this project or has a file open there
                try:
                    if now - newest_mtime(c) < 3 * DAY:
                        continue
                except OSError:
                    continue
                freed += remove(c, roots, dry, "idle 3 days")
    # Node's compile cache: one file per module path it ever loaded, never cleaned by Node.
    t = tmp_dir()
    ncc = [os.path.join(t, "node-compile-cache")] + ([os.environ["NODE_COMPILE_CACHE"]] if os.environ.get("NODE_COMPILE_CACHE") else [])
    for d in ncc:
        if busy is None or not os.path.isdir(d) or os.path.islink(d):
            continue
        for cur, _, files in os.walk(d):
            for n in files:
                f = os.path.join(cur, n)
                try:
                    if now - os.lstat(f).st_mtime > 6 * 3600 and os.path.realpath(f) not in busy:
                        freed += remove(f, [d], dry, "compile cache over 6 hours old", quiet=True)
                except OSError:
                    pass
    # App update downloads that were never cleaned up.
    lc = os.path.join(HOME, "Library", "Caches")
    if os.path.isdir(lc):
        for d in os.listdir(lc):
            if not d.endswith(".ShipIt"):
                continue
            for n in os.listdir(os.path.join(lc, d)):
                p = os.path.join(lc, d, n)
                if n.startswith("update.") and os.path.isdir(p) and not os.path.islink(p) and now - newest_mtime(p) > 3 * DAY:
                    freed += remove(p, [lc], dry, "app update download untouched 3 days")
    # Chrome's leftover copies of itself: only those older than every running Chrome.
    if DARWIN:
        clones = os.path.join(os.path.dirname(t), "X", "com.google.Chrome.code_sign_clone")
        if os.path.isdir(clones) and not os.path.islink(clones):
            ages = [age for _, _, uid, age, cmd in ps_rows()
                    if uid == os.getuid() and "Google Chrome" in cmd and "/Contents/MacOS/" in cmd]
            oldest_start = now - max(ages) if ages else now - 3600
            for n in os.listdir(clones):
                p = os.path.join(clones, n)
                try:
                    rp = os.path.realpath(p) + os.sep
                    if busy is None or any(b.startswith(rp) for b in busy):
                        continue   # a file in this copy is open, or the open-file check could not run
                    if os.path.isdir(p) and not os.path.islink(p) and os.lstat(p).st_mtime < oldest_start - 60:
                        freed += remove(p, [clones], dry, "Chrome left this copy behind")
                except OSError:
                    pass
    # uv's own cleaner (only files nothing points to). Without --force it skips while uv is busy.
    tools = not os.environ.get("NEOCORTEX_UPKEEP_NO_TOOLS")
    uv = shutil.which("uv") if tools else None
    if uv and not dry:
        subprocess.run([uv, "cache", "prune"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
        log("caches: ran uv cache prune")
    # Low disk only: Go's build cache, when no go command runs.
    go = shutil.which("go") if tools else None
    if go and free_bytes(HOME) < 20 * GB and not any(re.search(r"(^|/)go( |$)", r[4]) for r in ps_rows()):
        if dry:
            log("caches: would clear Go's build cache (under 20 GB free)", dry)
        else:
            subprocess.run([go, "clean", "-cache"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
            log("caches: cleared Go's build cache (under 20 GB free)")
    log("caches: %s %d MB" % ("would free" if dry else "freed", freed // MB), dry)
    return rc


# ---------------------------------------------------------------- the background jobs

def label(job):
    return (os.environ.get("NEOCORTEX_UPKEEP_LABEL_PREFIX") or "com.neocortex.upkeep-") + job


def plist_path(job):
    return os.path.join(HOME, "Library", "LaunchAgents", label(job) + ".plist")


def launchd(args):
    if os.environ.get("NEOCORTEX_NO_LAUNCHD"):
        return 0
    return subprocess.run(["/bin/launchctl"] + args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode


def job_on(job):
    if not os.path.exists(plist_path(job)):
        return False
    if os.environ.get("NEOCORTEX_NO_LAUNCHD") or not DARWIN:
        return True
    return launchd(["print", "gui/%d/%s" % (os.getuid(), label(job))]) == 0


def job_plist(job):
    sub, cal, _ = JOBS[job]
    path = ":".join([os.path.join(HOME, ".local", "bin"), "/opt/homebrew/bin", "/usr/local/bin",
                     "/usr/bin", "/bin", "/usr/sbin", "/sbin"])
    env = {"PATH": path, "HOME": HOME, "NEOCORTEX_HOME": NC_HOME}
    if os.environ.get("NEOCORTEX_ESTATE"):
        env["NEOCORTEX_ESTATE"] = os.environ["NEOCORTEX_ESTATE"]
    return {"Label": label(job), "ProgramArguments": ["/bin/bash", LINK, sub],
            "EnvironmentVariables": env, "StartCalendarInterval": cal if len(cal) > 1 else cal[0],
            "RunAtLoad": False, "LowPriorityIO": True, "Nice": 10, "ProcessType": "Background",
            "StandardOutPath": os.path.join(LOGS, "upkeep-launchd.log"),
            "StandardErrorPath": os.path.join(LOGS, "upkeep-launchd.log")}


def jobs(mode, names):
    if not DARWIN and not os.environ.get("NEOCORTEX_NO_LAUNCHD"):
        print("The upkeep jobs run on a Mac (launchd); nothing was changed here.")
        return 4
    c = conf()
    off = set(c.get("off") or [])
    if mode == "status":
        for j in names:
            print("%s: %s (%s)" % (j, "on" if job_on(j) else ("off by your choice" if j in off else "off"), JOBS[j][2]))
        return 0
    if mode == "check":
        return 0 if all(job_on(j) or j in off for j in names) else 1
    uid = os.getuid()
    for j in names:
        if mode == "on":
            off.discard(j)
            data = plistlib.dumps(job_plist(j))
            cur = None
            try:
                with open(plist_path(j), "rb") as f:
                    cur = f.read()
            except OSError:
                pass
            if cur != data:
                os.makedirs(os.path.dirname(plist_path(j)), exist_ok=True)
                launchd(["bootout", "gui/%d/%s" % (uid, label(j))])
                with open(plist_path(j), "wb") as f:
                    f.write(data)
            if not job_on(j) and launchd(["bootstrap", "gui/%d" % uid, plist_path(j)]) != 0:
                print("The %s job could not be loaded." % j)
                return 1
        else:
            off.add(j)
            launchd(["bootout", "gui/%d/%s" % (uid, label(j))])
            if os.path.exists(plist_path(j)):
                os.remove(plist_path(j))
    new = dict(c)
    if off:
        new["off"] = sorted(off)
    else:
        new.pop("off", None)
    if new != c:
        write_json(CONF, new)
    os.makedirs(LOGS, exist_ok=True)
    print("Upkeep jobs %s: %s." % (mode, ", ".join(names)))
    return 0


def main(argv):
    if not argv:
        print(__doc__.strip())
        return 2
    cmd, rest = argv[0], argv[1:]
    dry = "--dry" in rest
    if cmd == "reap":
        return reap(dry)
    if cmd == "t3-compact":
        return t3_compact(dry, now="--now" in rest)
    if cmd == "caches":
        return caches(dry)
    if cmd == "jobs" and rest and rest[0] in ("on", "off", "status", "check"):
        names = [n for a in rest[1:] for n in a.split(",") if n] or list(JOBS)
        bad = [n for n in names if n not in JOBS]
        if bad:
            print("unknown job: %s (jobs: %s)" % (", ".join(bad), ", ".join(JOBS)))
            return 2
        return jobs(rest[0], names)
    print(__doc__.strip())
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
