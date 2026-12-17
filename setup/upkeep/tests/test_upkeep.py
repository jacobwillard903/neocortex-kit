"""Self-tests for upkeep.py, on made-up data in a made-up home. No real tool server, database, cache or
background job is touched: every process the tests stop is one they started, with a name only they use.

  python3 setup/upkeep/tests/test_upkeep.py [-q]
"""
import hashlib
import json
import os
import plistlib
import random
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
UPKEEP = os.path.join(os.path.dirname(HERE), "upkeep.py")
sys.path.insert(0, os.path.dirname(HERE))
import upkeep  # noqa: E402

PY = sys.executable
OLD = time.time() - 5 * 86400


def sha(path):
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def alive(pid):
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    st = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], stdout=subprocess.PIPE, universal_newlines=True).stdout.strip()
    return bool(st) and not st.startswith("Z")


def ppid_of(pid):
    out = subprocess.run(["ps", "-o", "ppid=", "-p", str(pid)], stdout=subprocess.PIPE, universal_newlines=True).stdout.strip()
    return int(out) if out else None


def orphan(marker, keep_writer):
    """Start a made-up tool server whose parent is gone. Its input is a pipe; with keep_writer this test
    process holds the other end (a live chat still talks to it), else nobody does. Returns (pid, writer fd)."""
    r, w = os.pipe()
    pidfile = tempfile.mktemp()
    if os.fork() == 0:
        os.setsid()
        if os.fork() == 0:
            os.dup2(r, 0)
            null = os.open(os.devnull, os.O_RDWR)
            os.dup2(null, 1)
            os.dup2(null, 2)
            os.closerange(3, 4096)
            os.execv(PY, [PY, "-c", "import time; time.sleep(120)", marker, "mcp-server"])
        with open(pidfile, "w") as f:
            f.write("%d" % 0)
        os._exit(0)
    os.close(r)
    os.wait()
    pid = None
    for _ in range(50):
        out = subprocess.run(["pgrep", "-f", marker], stdout=subprocess.PIPE, universal_newlines=True).stdout.split()
        if out:
            pid = int(out[0])
            break
        time.sleep(0.1)
    if not keep_writer:
        os.close(w)
        w = None
    try:
        os.remove(pidfile)
    except OSError:
        pass
    return pid, w


class Base(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.mkdtemp(prefix="nc-upkeep-test.")
        self.home = os.path.join(self.t, "home")
        os.makedirs(self.home)
        self.env = dict(os.environ, HOME=self.home, NEOCORTEX_HOME=os.path.join(self.home, ".neocortex"),
                        NEOCORTEX_ESTATE=os.path.join(self.home, "NeoCortex"), NEOCORTEX_NO_LAUNCHD="1",
                        NEOCORTEX_UPKEEP_LABEL_PREFIX="com.neocortex.test-upkeep-",
                        NEOCORTEX_UPKEEP_TMPDIR=os.path.join(self.t, "tmp"), NEOCORTEX_UPKEEP_NO_TOOLS="1",
                        T3CODE_HOME=os.path.join(self.home, ".t3"))
        for k in ("NODE_COMPILE_CACHE", "NEOCORTEX_UPKEEP_LSOF", "NEOCORTEX_UPKEEP_MATCH"):
            self.env.pop(k, None)
        self.procs = []

    def tearDown(self):
        for p in self.procs:
            try:
                p.kill()
                p.wait()
            except Exception:
                pass
        shutil.rmtree(self.t, ignore_errors=True)

    def run_up(self, *args, **env):
        e = dict(self.env, **env)
        return subprocess.run([PY, UPKEEP] + list(args), env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              universal_newlines=True, timeout=600)


class Reap(Base):
    def test_picks_only_orphaned_tool_servers(self):
        rows = [
            (101, 1, 501, 9999, "node /x/mcp-server-notes/index.js"),        # orphan tool server: yes
            (102, 555, 501, 9999, "node /x/mcp-server-notes/index.js"),      # parent alive (a chat): no
            (103, 1, 502, 9999, "node /x/mcp-server-notes/index.js"),        # someone else's: no
            (104, 1, 501, 30, "node /x/mcp-server-notes/index.js"),          # 30 seconds old: no
            (105, 1, 501, 9999, "node /x/mcp-server-notes/index.js"),        # a background job runs it: no
            (106, 1, 501, 9999, "/usr/bin/python3 -m http.server"),          # not a tool server: no
            (107, 1, 501, 9999, "/Applications/Notes.app/Contents/MacOS/Notes"),  # an app: no
            (108, 1, 501, 9999, "uvx some-server-mcp"),                      # orphan tool server: yes
        ]
        got = upkeep.candidates(rows, 501, lambda c: upkeep.GENERIC.search(c) is not None, {1}, 600, [], {105})
        self.assertEqual([p for p, _ in got], [101, 108])
        got = upkeep.candidates(rows, 501, lambda c: upkeep.GENERIC.search(c) is not None, {1}, 600, ["notes"], {105})
        self.assertEqual([p for p, _ in got], [108], "the keep list protects a server")

    def test_pipe_check(self):
        mac = [(10, {"f": "0", "t": "PIPE", "d": "0xa1", "n": "->0xb1"}), (10, {"f": "1", "t": "PIPE", "d": "0xa2", "n": "->0xb2"}),
               (20, {"f": "5", "t": "PIPE", "d": "0xb1", "n": "->0xa1"}),                       # a live chat holds the far end
               (30, {"f": "0", "t": "PIPE", "d": "0xc1", "n": "->0xd1"}),                       # far end held by nobody
               (40, {"f": "0", "t": "unix", "d": "0xe1", "n": "->(none)"}),                     # far end closed
               (45, {"f": "0", "t": "PIPE", "d": "0xe2", "n": ""}),                             # a pipe whose writer closed
               (50, {"f": "0", "t": "unix", "d": "0", "n": "type=STREAM"})]                    # cannot tell
        held, std = upkeep.pipe_ends(mac)
        self.assertTrue(upkeep.in_use(10, held, std, set()))
        self.assertFalse(upkeep.in_use(10, held, std, {20}), "the far end held only by another leftover")
        self.assertFalse(upkeep.in_use(30, held, std, set()))
        self.assertFalse(upkeep.in_use(40, held, std, set()))
        self.assertFalse(upkeep.in_use(45, held, std, set()))
        self.assertTrue(upkeep.in_use(50, held, std, set()), "a socket whose far end cannot be told is kept")
        linux = [(60, {"f": "0", "t": "FIFO", "i": "77", "n": "pipe"}), (61, {"f": "9", "t": "FIFO", "i": "77", "n": "pipe"}),
                 (70, {"f": "0", "t": "FIFO", "i": "88", "n": "pipe"})]
        held, std = upkeep.pipe_ends(linux)
        self.assertTrue(upkeep.in_use(60, held, std, set()))
        self.assertFalse(upkeep.in_use(70, held, std, set()))

    def test_live_orphans(self):
        marker = "nc-upkeep-fake-%d" % random.randint(10 ** 6, 10 ** 7)
        used, w = orphan(marker + "-used", keep_writer=True)
        left, _ = orphan(marker + "-left", keep_writer=False)
        self.assertTrue(used and left, "the made-up servers did not start")
        try:
            inits = "1,%d,%d" % (ppid_of(used) or 1, ppid_of(left) or 1)   # Linux may adopt them by a helper, not pid 1
            env = dict(NEOCORTEX_UPKEEP_MATCH=marker, NEOCORTEX_UPKEEP_MIN_AGE="0", NEOCORTEX_UPKEEP_INIT_PIDS=inits)
            r = self.run_up("reap", "--dry", **env)
            self.assertIn("would stop %d" % left, r.stdout, r.stdout)
            self.assertTrue(alive(left), "a dry run stopped something")
            r = self.run_up("reap", NEOCORTEX_UPKEEP_LSOF="/nonexistent/lsof", **env)
            self.assertEqual(r.returncode, 3, r.stdout)
            self.assertIn("safety check failed", r.stdout)
            self.assertTrue(alive(left), "the reaper stopped a server without its pipe check")
            r = self.run_up("reap", **env)
            self.assertEqual(r.returncode, 0, r.stdout)
            for _ in range(70):
                if not alive(left):
                    break
                time.sleep(0.1)
            self.assertFalse(alive(left), "the leftover server is still running:\n" + r.stdout)
            self.assertTrue(alive(used), "the server a live process still talks to was stopped:\n" + r.stdout)
            self.assertIn("kept %d" % used, r.stdout)
        finally:
            for p in (used, left):
                try:
                    os.kill(p, 9)
                except Exception:
                    pass
            if w is not None:
                os.close(w)


class T3Compact(Base):
    def make_db(self, empty=True):
        d = os.path.join(self.home, ".t3", "userdata")
        os.makedirs(d, exist_ok=True)
        db = os.path.join(d, "statev2.sqlite")
        con = sqlite3.connect(db)
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("CREATE TABLE threads (id INTEGER PRIMARY KEY, body TEXT)")
        con.executemany("INSERT INTO threads (body) VALUES (?)", [("x" * 2000,) for _ in range(3000)])
        con.commit()
        if empty:
            con.execute("DELETE FROM threads WHERE id % 5 != 0")
            con.commit()
        con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        con.close()
        return db

    def env3(self, db, **kw):
        return dict(dict(NEOCORTEX_UPKEEP_T3_DB=db, NEOCORTEX_UPKEEP_T3_MIN_MB="1",
                         NEOCORTEX_UPKEEP_T3_MATCH="nc-fake-t3-app-%d" % os.getpid()), **kw)

    def test_refuses_while_open_or_running_or_unchecked(self):
        db = self.make_db()
        h = sha(db)
        holder = subprocess.Popen([PY, "-c", "import sqlite3,sys,time; c=sqlite3.connect(sys.argv[1]); c.execute('select 1 from threads').fetchall(); time.sleep(60)", db])
        self.procs.append(holder)
        time.sleep(1)
        r = self.run_up("t3-compact", **self.env3(db))
        self.assertIn("the database is open", r.stdout)
        self.assertEqual(sha(db), h)
        holder.kill()
        holder.wait()
        app = subprocess.Popen([PY, "-c", "import time; time.sleep(60)", "nc-fake-t3-app-%d" % os.getpid()])
        self.procs.append(app)
        time.sleep(0.5)
        r = self.run_up("t3-compact", **self.env3(db))
        self.assertIn("T3 Code is running", r.stdout)
        self.assertEqual(sha(db), h)
        app.kill()
        app.wait()
        r = self.run_up("t3-compact", **self.env3(db, NEOCORTEX_UPKEEP_LSOF="/nonexistent/lsof"))
        self.assertEqual(r.returncode, 3, r.stdout)
        self.assertIn("safety check failed", r.stdout)
        self.assertEqual(sha(db), h)
        self.assertFalse(os.path.exists(db + ".pre-compact"))

    def test_compacts_when_closed_and_keeps_every_row(self):
        db = self.make_db()
        before = os.path.getsize(db)
        r = self.run_up("t3-compact", "--dry", **self.env3(db))
        self.assertIn("would compact", r.stdout)
        self.assertEqual(os.path.getsize(db), before)
        r = self.run_up("t3-compact", **self.env3(db))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertLess(os.path.getsize(db), before / 2, r.stdout)
        con = sqlite3.connect(db)
        self.assertEqual(con.execute("select count(*) from threads").fetchone()[0], 600)
        self.assertEqual(con.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        con.close()
        self.assertTrue(os.path.exists(db + ".pre-compact"), "the old file is kept for 3 days")
        h = sha(db)
        r = self.run_up("t3-compact", **self.env3(db))
        self.assertEqual(sha(db), h, "a second run within 6 days changed the database")

    def test_leaves_a_full_database_alone(self):
        db = self.make_db(empty=False)
        h = sha(db)
        r = self.run_up("t3-compact", **self.env3(db))
        self.assertIn("not worth it", r.stdout)
        self.assertEqual(sha(db), h)


class Caches(Base):
    def put(self, path, old=True, size=4096):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(b"x" * size)
        if old:
            os.utime(path, (OLD, OLD))
            d = os.path.dirname(path)
            while d.startswith(self.home):
                os.utime(d, (OLD, OLD))
                d = os.path.dirname(d)

    def test_clears_only_idle_caches(self):
        E = self.env["NEOCORTEX_ESTATE"]
        self.put(os.path.join(E, "idle", ".next", "cache", "webpack", "a.pack"))
        self.put(os.path.join(E, "idle", "src", "page.tsx"))
        self.put(os.path.join(E, "worked-in", ".next", "cache", "a.pack"))
        self.put(os.path.join(E, "file-open", "node_modules", ".cache", "babel", "b.json"))
        self.put(os.path.join(E, "fresh", ".next", "dev", "c.pack"), old=False)
        outside = os.path.join(self.t, "outside")
        self.put(os.path.join(outside, "precious.txt"))
        os.makedirs(os.path.join(E, "linked", ".next"))
        os.symlink(outside, os.path.join(E, "linked", ".next", "cache"))
        shipit = os.path.join(self.home, "Library", "Caches", "com.example.app.ShipIt")
        self.put(os.path.join(shipit, "update.abc", "App.zip"))
        self.put(os.path.join(shipit, "ShipItState.plist"))
        ncc = os.path.join(self.t, "tmp", "node-compile-cache", "v22")
        self.put(os.path.join(ncc, "old.bin"))
        self.put(os.path.join(ncc, "new.bin"), old=False)
        cwd = subprocess.Popen([PY, "-c", "import time; time.sleep(60)"], cwd=os.path.join(E, "worked-in"))
        opn = subprocess.Popen([PY, "-c", "import sys,time; f=open(sys.argv[1]); time.sleep(60)",
                                os.path.join(E, "file-open", "node_modules", ".cache", "babel", "b.json")])
        self.procs += [cwd, opn]
        time.sleep(1)
        files = lambda: sorted(os.path.join(a, f) for a, _, fs in os.walk(self.t) for f in fs
                                if "/.neocortex/" not in a + "/" and "/com.apple.python/" not in a)   # logs, Python's own caches
        snap = files()
        r = self.run_up("caches", "--dry")
        self.assertIn("would remove", r.stdout)
        self.assertEqual(files(), snap, "a dry run removed files")
        r = self.run_up("caches", NEOCORTEX_UPKEEP_LSOF="/nonexistent/lsof")
        self.assertEqual(r.returncode, 3, r.stdout)
        self.assertTrue(os.path.exists(os.path.join(E, "idle", ".next", "cache")), "removed a project cache without its busy check")
        self.assertTrue(os.path.exists(os.path.join(ncc, "old.bin")))
        r = self.run_up("caches")
        self.assertEqual(r.returncode, 0, r.stdout)
        gone = lambda p: not os.path.exists(p)
        self.assertTrue(gone(os.path.join(E, "idle", ".next", "cache")), r.stdout)
        self.assertTrue(os.path.exists(os.path.join(E, "idle", "src", "page.tsx")), "removed a source file")
        self.assertTrue(os.path.exists(os.path.join(E, "worked-in", ".next", "cache", "a.pack")), "removed a cache a process works in")
        self.assertTrue(os.path.exists(os.path.join(E, "file-open", "node_modules", ".cache", "babel", "b.json")), "removed an open file")
        self.assertTrue(os.path.exists(os.path.join(E, "fresh", ".next", "dev", "c.pack")), "removed a fresh cache")
        self.assertTrue(os.path.exists(os.path.join(outside, "precious.txt")), "followed a link out of the folder")
        self.assertTrue(os.path.islink(os.path.join(E, "linked", ".next", "cache")))
        self.assertIn("refused", r.stdout)
        self.assertTrue(gone(os.path.join(shipit, "update.abc")))
        self.assertTrue(os.path.exists(os.path.join(shipit, "ShipItState.plist")))
        self.assertTrue(gone(os.path.join(ncc, "old.bin")))
        self.assertTrue(os.path.exists(os.path.join(ncc, "new.bin")))

    def test_path_guard(self):
        root = os.path.join(self.t, "r")
        os.makedirs(os.path.join(root, "p", ".next", "cache"))
        os.makedirs(os.path.join(root, "p", "src"))
        self.assertTrue(upkeep.safe_cache_path(os.path.join(root, "p", ".next", "cache"), [root]))
        self.assertFalse(upkeep.safe_cache_path(os.path.join(root, "p", "src"), [root]))
        self.assertFalse(upkeep.safe_cache_path(root, [root]))
        self.assertFalse(upkeep.safe_cache_path(os.path.join(self.t, "elsewhere", ".next", "cache"), [root]))


class Jobs(Base):
    def test_jobs_on_off_twice(self):
        la = os.path.join(self.home, "Library", "LaunchAgents")
        r = self.run_up("jobs", "on")
        self.assertEqual(r.returncode, 0, r.stdout)
        files = sorted(os.listdir(la))
        self.assertEqual(files, ["com.neocortex.test-upkeep-caches.plist", "com.neocortex.test-upkeep-reap.plist",
                                 "com.neocortex.test-upkeep-t3.plist"])
        with open(os.path.join(la, files[1]), "rb") as f:
            p = plistlib.load(f)
        self.assertEqual(p["ProgramArguments"], ["/bin/bash", os.path.join(self.env["NEOCORTEX_HOME"], "bin", "neocortex-upkeep"), "reap"])
        self.assertEqual(p["StartCalendarInterval"], {"Minute": 17})
        stamp = {f: (os.path.getmtime(os.path.join(la, f)), sha(os.path.join(la, f))) for f in files}
        time.sleep(1.1)
        self.run_up("jobs", "on")
        self.assertEqual(stamp, {f: (os.path.getmtime(os.path.join(la, f)), sha(os.path.join(la, f))) for f in files},
                         "a second run rewrote a job file")
        self.assertEqual(self.run_up("jobs", "check").returncode, 0)
        self.run_up("jobs", "off", "reap")
        self.assertFalse(os.path.exists(os.path.join(la, files[1])))
        with open(os.path.join(self.env["NEOCORTEX_HOME"], "upkeep.json")) as f:
            self.assertEqual(json.load(f)["off"], ["reap"])
        self.assertEqual(self.run_up("jobs", "check").returncode, 0, "a job the person switched off counts as done")
        self.run_up("jobs", "on", "reap")
        self.assertTrue(os.path.exists(os.path.join(la, files[1])))


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]] + [a for a in sys.argv[1:] if a == "-q"], verbosity=1 if "-q" in sys.argv else 2)
