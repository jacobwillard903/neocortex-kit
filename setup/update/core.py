"""Shared parts of the updater: settings, versions, the test-Mac log, downloads, app swaps,
and the check that asks T3 whether any chat is still running.

Python 3.9 standard library only (the Python that comes with the Mac's developer tools).
"""
import base64
import glob
import hashlib
import json
import os
import plistlib
import re
import shutil
import sqlite3
import subprocess
import tempfile
import time
import urllib.request

HOME = os.path.expanduser("~")
STATE = os.environ.get("NEOCORTEX_STATE") or os.path.join(HOME, ".neocortex")
SETUP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT_DIR = os.path.dirname(SETUP_DIR)
CACHE = os.path.join(STATE, "cache", "updates")
LOGS = os.path.join(STATE, "logs")
APP_DIRS = ["/Applications", os.path.join(HOME, "Applications")]
DAY = 86400


# ------------------------------------------------------------------ outcomes a piece can raise

class Outcome(Exception):
    state = "failed"

    def __init__(self, message):
        super().__init__(message)
        self.message = message


class Failed(Outcome):
    state = "failed"


class NeedsYou(Outcome):
    """The person must click or type something; the message says what, in plain words."""
    state = "needs-you"


class Skipped(Outcome):
    state = "skipped"


class Waiting(Outcome):
    """A chat is still running, so this piece must not restart yet."""
    state = "waiting"

    def __init__(self, message, busy=0):
        super().__init__(message)
        self.busy = busy


# ------------------------------------------------------------------ small helpers

def expand(p):
    return os.path.abspath(os.path.expanduser(p)) if p else p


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


def run(cmd, timeout=600, env=None, cwd=None, check=True):
    """Run a command, return its output. Raises Failed with the last lines on a non-zero exit."""
    full_env = dict(os.environ)
    full_env["PATH"] = ":".join(extra_path() + [full_env.get("PATH", "")])
    if env:
        full_env.update(env)
    try:
        p = subprocess.run(cmd, cwd=cwd, env=full_env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, universal_newlines=True, timeout=timeout)
    except FileNotFoundError:
        raise Failed("%s is not on this Mac" % cmd[0])
    except subprocess.TimeoutExpired:
        raise Failed("%s took longer than %d seconds" % (os.path.basename(cmd[0]), timeout))
    if check and p.returncode != 0:
        tail = " ".join(p.stdout.strip().splitlines()[-3:])[:300]
        raise Failed("%s stopped with an error: %s" % (os.path.basename(cmd[0]), tail or "no output"))
    return p.stdout


def extra_path():
    """Places tools live that a background job's PATH misses."""
    dirs = [os.path.join(HOME, ".local/bin"), "/opt/homebrew/bin", "/usr/local/bin"]
    dirs += sorted(glob.glob(os.path.join(HOME, ".nvm/versions/node/*/bin")), reverse=True)
    return [d for d in dirs if os.path.isdir(d)]


def find_bin(name):
    for d in os.environ.get("PATH", "").split(":") + extra_path():
        p = os.path.join(d, name)
        if d and os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return None


def first_version(text):
    m = re.search(r"\d+(?:\.\d+)+", text or "")
    return m.group(0) if m else None


def vtuple(v):
    parts = re.findall(r"\d+", re.sub(r"-[A-Za-z].*$", "", str(v or "")))
    t = [int(x) for x in parts]
    while len(t) > 1 and t[-1] == 0:
        t.pop()
    return tuple(t)


def same(a, b):
    if not a or not b:
        return False
    if re.match(r"^\d", str(a)) and re.match(r"^\d", str(b)):
        return vtuple(a) == vtuple(b)
    return str(a) == str(b)


def newer(a, b):
    """True when version a is newer than version b."""
    if not a:
        return False
    if not b:
        return True
    if re.match(r"^\d", str(a)) and re.match(r"^\d", str(b)):
        return vtuple(a) > vtuple(b)
    return str(a) != str(b)


def arch():
    return "arm64" if os.uname().machine == "arm64" else "x64"


def iso(ts):
    return time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(ts))


# ------------------------------------------------------------------ network

def http_get(url, timeout=60, headers=None):
    req = urllib.request.Request(url, headers=dict({"User-Agent": "neocortex-update"}, **(headers or {})))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read()
    except Exception as e:  # noqa: BLE001 - every network error reads the same to the person
        raise Failed("could not reach %s (%s)" % (url.split("/")[2], e.__class__.__name__))


def http_json(url, timeout=30):
    try:
        return json.loads(http_get(url, timeout).decode("utf-8"))
    except ValueError:
        raise Failed("%s did not answer with data" % url.split("/")[2])


def github(path):
    """GitHub's API: through the gh tool when it is signed in (private repos work), else public."""
    gh = find_bin("gh")
    if gh:
        p = subprocess.run([gh, "api", path], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, universal_newlines=True, timeout=60)
        if p.returncode == 0:
            return json.loads(p.stdout)
    return http_json("https://api.github.com/" + path.lstrip("/"))


def latest_release(repo):
    """Newest stable release (GitHub leaves test builds out of 'latest')."""
    r = github("repos/%s/releases/latest" % repo)
    return {"version": r["tag_name"].lstrip("v"), "published": r.get("published_at"), "tag": r["tag_name"],
            "assets": {a["name"]: a for a in r.get("assets", [])}}


def download(url, dest, sha512_b64=None, sha256=None, gh_repo=None, gh_tag=None, gh_asset=None):
    """Download once into the cache and check the file's fingerprint. Private release files go
    through the gh tool."""
    if os.path.exists(dest) and _hash_ok(dest, sha512_b64, sha256):
        return dest
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    part = dest + ".part"
    if gh_repo and find_bin("gh"):
        if os.path.exists(part):
            os.remove(part)
        run([find_bin("gh"), "release", "download", gh_tag, "--repo", gh_repo, "--pattern", gh_asset,
             "--output", part], timeout=1800)
    else:
        with open(part, "wb") as f:
            f.write(http_get(url, timeout=1800))
    if not _hash_ok(part, sha512_b64, sha256):
        os.remove(part)
        raise Failed("the download of %s did not match its fingerprint, so it was thrown away" % os.path.basename(dest))
    os.replace(part, dest)
    return dest


def _hash_ok(path, sha512_b64, sha256):
    if not sha512_b64 and not sha256:
        return os.path.getsize(path) > 0
    h = hashlib.sha512() if sha512_b64 else hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    if sha512_b64:
        return base64.b64encode(h.digest()).decode() == sha512_b64
    return h.hexdigest() == sha256.lower()


# ------------------------------------------------------------------ Mac apps

def app_info(path):
    try:
        with open(os.path.join(path, "Contents/Info.plist"), "rb") as f:
            p = plistlib.load(f)
    except (OSError, ValueError):
        return None
    return {"version": p.get("CFBundleShortVersionString"), "build": p.get("CFBundleVersion"),
            "id": p.get("CFBundleIdentifier"), "exe": p.get("CFBundleExecutable")}


def find_app(names, bundle_id=None, prefer=None):
    """The installed copy of an app: a set path first, then /Applications, then ~/Applications."""
    cands = [expand(prefer)] if prefer else []
    for d in APP_DIRS:
        cands += [os.path.join(d, n) for n in names]
    for c in cands:
        info = app_info(c) if c else None
        if info and (not bundle_id or info["id"] == bundle_id):
            return c
    return None


def app_running(bundle_id):
    out = subprocess.run(["/usr/bin/osascript", "-e", 'application id "%s" is running' % bundle_id],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True)
    return out.stdout.strip() == "true"


def quit_app(bundle_id, wait=30):
    if not app_running(bundle_id):
        return False
    subprocess.run(["/usr/bin/osascript", "-e", 'tell application id "%s" to quit' % bundle_id],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    for _ in range(wait * 2):
        if not app_running(bundle_id):
            return True
        time.sleep(0.5)
    raise Failed("the app did not close within %d seconds, so it was left as it was" % wait)


def open_app(path):
    subprocess.run(["/usr/bin/open", "-g", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def team_id(path):
    p = subprocess.run(["/usr/bin/codesign", "-dv", path], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       universal_newlines=True)
    m = re.search(r"^TeamIdentifier=(\S+)", p.stdout, re.M)
    return m.group(1) if m and m.group(1) != "not" else None


def check_signature(new_app, old_app=None):
    p = subprocess.run(["/usr/bin/codesign", "--verify", "--deep", "--strict", new_app],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    if p.returncode != 0:
        raise Failed("the new copy's signature does not check out, so it was not installed")
    if old_app:
        old, new = team_id(old_app), team_id(new_app)
        if old and new != old:
            raise Failed("the new copy is signed by someone else than the old one, so it was not installed")


def unpack_app(archive, workdir):
    """A .zip or .dmg into a folder; returns the one .app inside."""
    if os.path.isdir(workdir):
        shutil.rmtree(workdir, ignore_errors=True)
    os.makedirs(workdir)
    if archive.endswith(".zip"):
        run(["/usr/bin/ditto", "-x", "-k", archive, workdir], timeout=600)
    else:
        mnt = tempfile.mkdtemp(prefix="neocortex-dmg-")
        run(["/usr/bin/hdiutil", "attach", "-nobrowse", "-readonly", "-mountpoint", mnt, archive], timeout=300)
        try:
            apps = glob.glob(os.path.join(mnt, "*.app"))
            if not apps:
                raise Failed("the disk image holds no app")
            run(["/usr/bin/ditto", apps[0], os.path.join(workdir, os.path.basename(apps[0]))], timeout=600)
        finally:
            subprocess.run(["/usr/bin/hdiutil", "detach", mnt, "-quiet"], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
    apps = glob.glob(os.path.join(workdir, "*.app"))
    if len(apps) != 1:
        raise Failed("the download did not hold exactly one app")
    subprocess.run(["/usr/bin/xattr", "-dr", "com.apple.quarantine", apps[0]], stderr=subprocess.DEVNULL)
    return apps[0]


def swap_app(new_app, dest, allow_prompt=False):
    """Put new_app where dest is. The old copy moves aside first and comes back if anything fails.
    Returns the old copy's path (or None) so a caller can roll back after a failed start."""
    parent = os.path.dirname(dest)
    aside = os.path.join(parent, ".%s old %d" % (os.path.basename(dest)[:-4], int(time.time())))
    try:
        if os.path.exists(dest):
            os.rename(dest, aside)
        else:
            aside = None
        try:
            shutil.move(new_app, dest)
        except OSError:
            if aside:
                os.rename(aside, dest)
            raise
    except PermissionError:
        if not allow_prompt:
            raise NeedsYou("this update needs your Mac password once. Press Update in the NeoCortex app")
        script = 'set -e; [ ! -e "$1" ] || mv "$1" "$3"; /usr/bin/ditto "$2" "$1"'
        cmd = "/bin/sh -c %s _ %s %s %s" % (_q(script), _q(dest), _q(new_app), _q(aside or dest + ".none"))
        p = subprocess.run(["/usr/bin/osascript", "-e",
                            "do shell script %s with administrator privileges" % json.dumps(cmd)],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        if p.returncode != 0:
            raise NeedsYou("this update needs your Mac password, and the password box was closed")
        shutil.rmtree(new_app, ignore_errors=True)
    return aside


def drop_aside(aside):
    if aside and os.path.exists(aside):
        shutil.rmtree(aside, ignore_errors=True)
    return not (aside and os.path.exists(aside))


def undo_swap(dest, aside):
    if not aside or not os.path.exists(aside):
        return False
    broken = dest + ".broken"
    if os.path.exists(dest):
        os.rename(dest, broken)
        shutil.rmtree(broken, ignore_errors=True)
    os.rename(aside, dest)
    return True


def _q(s):
    return "'" + str(s).replace("'", "'\\''") + "'"


# ------------------------------------------------------------------ background jobs (launchd)

def launchd_job_for(app_path):
    """A launch agent that keeps this app running, if setup made one: (label, plist path)."""
    for plist in sorted(glob.glob(os.path.join(HOME, "Library/LaunchAgents/*.plist"))):
        try:
            with open(plist, "rb") as f:
                d = plistlib.load(f)
        except Exception:  # noqa: BLE001 - a plist we cannot read is not ours
            continue
        args = d.get("ProgramArguments") or [d.get("Program", "")]
        # Any argument: a launcher script may start the app (`/bin/sh -c '...' _ <app binary>`).
        if any(str(a).startswith(app_path + "/") for a in args):
            return d.get("Label"), plist
    return None, None


def launchd_stop(label):
    subprocess.run(["/bin/launchctl", "bootout", "gui/%d/%s" % (os.getuid(), label)],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)


def launchd_start(plist):
    subprocess.run(["/bin/launchctl", "bootstrap", "gui/%d" % os.getuid(), plist],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)


def _ere(s):
    """s as a literal inside pgrep's regex: app names carry brackets (T3 Code (Beta).app), and an
    unescaped bracket never matched, so a wait for T3 to stop returned at once (2026-10-22)."""
    return re.sub(r"([][\\.*^$()+?{}|])", r"\\\1", s)


def wait_gone(exe_path, seconds=40):
    for _ in range(seconds * 2):
        p = subprocess.run(["/usr/bin/pgrep", "-f", _ere(exe_path)], stdout=subprocess.DEVNULL)
        if p.returncode != 0:
            return True
        time.sleep(0.5)
    return False


def kill_left(exe_path):
    """Kill whatever still runs from exe_path. True when something was left."""
    return subprocess.run(["/usr/bin/pkill", "-9", "-f", _ere(exe_path)], stdout=subprocess.DEVNULL).returncode == 0


# ------------------------------------------------------------------ T3: is any chat running?

def t3_home():
    return os.environ.get("T3CODE_HOME") or os.path.join(HOME, ".t3")


# A chat counts as running while it has a run that has not ended, or a helper agent (subagent)
# still working: the chat's own run can end while its helper keeps going. Runs and helpers older
# than a day that T3 never closed stop counting. Read-only. T3 0.1.0 (Orchestrator V2) keeps its
# live state in statev2.sqlite; the old state.sqlite stays behind, frozen at the move, and read 0
# while chats ran.
BUSY_SQL_V2 = """select count(*) from orchestration_v2_projection_threads t where t.deleted_at is null
 and t.archived_at is null and (exists (select 1 from orchestration_v2_projection_runs r
  where r.thread_id = t.thread_id and r.status in ('preparing','queued','starting','running','waiting')
  and r.requested_at > strftime('%Y-%m-%dT%H:%M:%SZ','now','-1 day'))
  or exists (select 1 from orchestration_v2_projection_subagents s where s.thread_id = t.thread_id
  and s.status in ('pending','starting','running','waiting')
  and coalesce(s.started_at, s.updated_at) > strftime('%Y-%m-%dT%H:%M:%SZ','now','-1 day')))"""
# Before V2 (only when there is no statev2.sqlite): a session starting or running, or a turn
# waiting or running.
BUSY_SQL = """select count(*) from projection_threads t where t.deleted_at is null and t.archived_at is null
 and (exists (select 1 from projection_thread_sessions s where s.thread_id = t.thread_id
  and s.status in ('starting','running'))
  or exists (select 1 from projection_turns u where u.thread_id = t.thread_id
  and u.state in ('pending','running') and u.requested_at > strftime('%Y-%m-%dT%H:%M:%SZ','now','-1 day')))"""


def t3_running_chats():
    """How many T3 chats are running right now, read from T3's own state (read-only).
    None when T3 has no state on this Mac."""
    v2 = os.path.join(t3_home(), "userdata/statev2.sqlite")
    db, sql = (v2, BUSY_SQL_V2) if os.path.exists(v2) else (os.path.join(t3_home(), "userdata/state.sqlite"), BUSY_SQL)
    if not os.path.exists(db):
        return None
    try:
        con = sqlite3.connect("file:%s?mode=ro" % db, uri=True, timeout=15)
        try:
            return int(con.execute(sql).fetchone()[0])
        finally:
            con.close()
    except sqlite3.Error as e:
        raise Failed("could not ask T3 which chats are running (%s)" % e)


def t3_url():
    rt = read_json(os.path.join(t3_home(), "userdata/server-runtime.json"), {}) or {}
    return rt.get("origin")


def t3_answers(timeout=5):
    url = t3_url()
    if not url:
        return False
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/.well-known/t3/environment", timeout=timeout) as r:
            return r.status == 200
    except Exception:  # noqa: BLE001
        return False


# ------------------------------------------------------------------ the test-Mac log

class CanaryLog:
    """One JSON line per event on the test Mac: seen, applied, trouble, promoted."""

    def __init__(self, path):
        self.path = path

    def events(self):
        out = []
        try:
            with open(self.path) as f:
                for line in f:
                    line = line.strip()
                    if line:
                        try:
                            out.append(json.loads(line))
                        except ValueError:
                            pass
        except OSError:
            pass
        return out

    def add(self, **event):
        event.setdefault("at", iso(time.time()))
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "a") as f:
            f.write(json.dumps(event, sort_keys=True) + "\n")

    def since(self, piece, version):
        """When this version first reached the test Mac (epoch), or None."""
        best = None
        for e in self.events():
            if e.get("piece") == piece and same(e.get("version"), version) and e.get("event") in ("seen", "applied"):
                t = e.get("since_epoch") or _epoch(e.get("at"))
                best = t if best is None else min(best, t)
        return best

    def trouble(self, piece, version):
        return [e for e in self.events()
                if e.get("piece") == piece and same(e.get("version"), version) and e.get("event") == "trouble"]


def _epoch(stamp):
    try:
        return time.mktime(time.strptime(stamp[:19], "%Y-%m-%dT%H:%M:%S"))
    except (TypeError, ValueError):
        return None


def mtime(path):
    try:
        return os.path.getmtime(path)
    except OSError:
        return None
