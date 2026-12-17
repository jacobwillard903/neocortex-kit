"""The one-button updater. Run through ../update.sh; see that file for the commands.

Every piece of the package is one small file in pieces/. A piece file gives its ID, NAME, ORDER,
RESTART (does updating restart something), NEEDS_IDLE (must no chat be running), and:
  installed(ctx)            the version on this Mac, or None when it is not installed (then skipped)
  newest(ctx)               the newest version out there (the test Mac follows this)
  apply(ctx, version)       update to that version; returns what happened in plain words
  since(ctx), health(ctx), up_to_date(ctx, have, want)   optional
Everyone else follows release.json, the known-good set, which only the test Mac moves (--promote).
"""
import argparse
import calendar
import fcntl
import glob
import importlib.util
import json
import os
import plistlib
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import core  # noqa: E402

UPDATE_SH = os.path.join(core.SETUP_DIR, "update.sh")
RELEASE = os.path.join(core.SETUP_DIR, "release.json")
STATUS = os.path.join(core.STATE, "update-status.json")
LOG = os.path.join(core.LOGS, "update.log")
NIGHTLY_LABEL = "com.neocortex.update"
NIGHTLY_PLIST = os.path.join(core.HOME, "Library/LaunchAgents", NIGHTLY_LABEL + ".plist")


def load_pieces():
    mods = []
    for path in sorted(glob.glob(os.path.join(HERE, "pieces", "*.py"))):
        name = "piece_" + os.path.basename(path)[:-3]
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        mods.append(mod)
    return sorted(mods, key=lambda m: m.ORDER)


class Ctx:
    def __init__(self, args):
        self.args = args
        self.config_path = os.environ.get("NEOCORTEX_UPDATE_CONFIG") or os.path.join(core.STATE, "update.json")
        self.config = core.read_json(self.config_path, {}) or {}
        self.canary = bool(self.config.get("canary"))
        self.reinstall = bool(getattr(args, "reinstall", False))
        self.allow_prompt = bool(getattr(args, "interactive", False))
        self.reload_release()
        self.release_before = dict(self.release)
        self.log = core.CanaryLog(core.expand(self.config.get("canary_log") or os.path.join(core.STATE, "canary.jsonl")))

    def reload_release(self):
        self.release = core.read_json(RELEASE, {}) or {}

    def piece_cfg(self, pid):
        return (self.config.get("pieces") or {}).get(pid) or {}

    def release_entry(self, pid):
        return (self.release.get("pieces") or {}).get(pid) or {}

    def needs_idle(self, piece):
        return bool(self.piece_cfg(piece.ID).get("needs_idle", piece.NEEDS_IDLE))

    def require_idle(self, pid):
        n = core.t3_running_chats()
        if n:
            raise core.Waiting("waiting for %d running chat%s to finish" % (n, "" if n == 1 else "s"), busy=n)

    def target(self, piece):
        """The version this Mac should have: the newest on the test Mac, the known-good set elsewhere."""
        if self.canary or getattr(piece, "FOLLOWS_NEWEST", False):
            return piece.newest(self)
        return self.release_entry(piece.ID).get("version")


# ------------------------------------------------------------------ reporting

class Reporter:
    def __init__(self, as_json):
        self.as_json = as_json

    def event(self, piece, state, message, **extra):
        row = dict({"piece": piece.ID, "name": piece.NAME, "state": state, "message": message}, **extra)
        line = json.dumps(row)
        if self.as_json:
            print(line, flush=True)
        else:
            print("%-15s %s" % (piece.NAME, message if state in ("done", "running") else "%s: %s" % (state, message)),
                  flush=True)
        _append(LOG, dict(row, at=core.iso(time.time()), pid=os.getpid()))
        status = core.read_json(STATUS, {}) or {}
        status.setdefault("pieces", {})[piece.ID] = {"state": state, "message": message, "at": core.iso(time.time())}
        core.write_json(STATUS, status)


def _append(path, row):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(row) + "\n")


# ------------------------------------------------------------------ check

def is_current(ctx, piece, have, want):
    if hasattr(piece, "up_to_date"):
        return piece.up_to_date(ctx, have, want)
    return not core.newer(want, have)


def check_one(ctx, piece):
    cfg = ctx.piece_cfg(piece.ID)
    if cfg.get("skip"):
        return {"piece": piece.ID, "name": piece.NAME, "skip": cfg["skip"]}
    try:
        have = piece.installed(ctx)
    except core.Outcome:
        have = None
    if not have:
        return None
    row = {"piece": piece.ID, "name": piece.NAME, "installed": have, "available": have,
           "restart": bool(piece.RESTART), "update": False}
    try:
        want = ctx.target(piece)
    except core.Outcome as e:
        want, row["note"] = None, e.message
    if want is None:
        row.setdefault("note", "no known-good version yet, so it stays as it is")
        return row
    row["available"] = want
    row["update"] = not is_current(ctx, piece, have, want)
    waiting = _waiter_alive(piece.ID)
    if waiting:
        row["note"] = "an update is waiting for running chats to finish"
    return row


def do_check(ctx, pieces, only, rep):
    chosen = [p for p in pieces if not only or p.ID in only]
    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(lambda p: check_one(ctx, p), chosen))
    if ctx.canary:
        by_id = {p.ID: p for p in chosen}
        for row in rows:
            if row and "installed" in row and not ctx.log.since(row["piece"], row["installed"]):
                p = by_id[row["piece"]]
                when = p.since(ctx) if hasattr(p, "since") else None
                ctx.log.add(event="seen", piece=row["piece"], version=row["installed"],
                            since_epoch=when or time.time(), since=core.iso(when or time.time()))
    out = [r for r in rows if r and "installed" in r]
    if rep.as_json:
        print(json.dumps(out, indent=None if len(out) < 2 else 1))
    else:
        for r in rows:
            if not r:
                continue
            if "skip" in r:
                print("%-15s skipped: %s" % (r["name"], r["skip"]))
                continue
            state = "update ready" if r["update"] else "up to date"
            print("%-15s %-22s -> %-22s %s%s" % (r["name"], r["installed"], r["available"], state,
                                                  "  (" + r["note"] + ")" if r.get("note") else ""))
    return out


# ------------------------------------------------------------------ apply

def apply_one(ctx, piece, rep, waited_until=0):
    cfg = ctx.piece_cfg(piece.ID)
    if cfg.get("skip"):
        rep.event(piece, "skipped", cfg["skip"])
        return "skipped"
    have = piece.installed(ctx)
    if not have:
        if ctx.args.only:
            rep.event(piece, "skipped", "not installed on this Mac")
        return "skipped"
    try:
        want = ctx.target(piece)
    except core.Outcome as e:
        rep.event(piece, "failed", "could not find the newest version: %s" % e.message)
        return "failed"
    if not want:
        rep.event(piece, "skipped", "no known-good version yet, so it stays at %s" % have)
        return "skipped"
    if is_current(ctx, piece, have, want) and not ctx.reinstall:
        rep.event(piece, "skipped", "already up to date (%s)" % have)
        return "skipped"
    if cfg.get("skip_apply"):
        rep.event(piece, "skipped", cfg["skip_apply"])
        return "skipped"
    if not getattr(ctx, "announced", False):
        rep.event(piece, "running", "updating %s -> %s" % (have, want))
        ctx.announced = ctx.args.waiter
    while True:
        try:
            res = piece.apply(ctx, want)
        except core.Waiting as w:
            if time.time() < waited_until:
                time.sleep(15)
                continue
            raise
        except core.Outcome as e:
            rep.event(piece, e.state, e.message)
            return e.state
        except Exception as e:  # noqa: BLE001 - one broken piece must not stop the others
            rep.event(piece, "failed", "%s: %s" % (e.__class__.__name__, e))
            return "failed"
        break
    msg, extra = res if isinstance(res, tuple) else (res, {})
    rep.event(piece, "done", msg, version=want, **extra)
    if ctx.canary:
        ctx.log.add(event="applied", piece=piece.ID, version=piece.installed(ctx) or want, frm=have)
    return "done"


def do_apply(ctx, pieces, only, rep):
    lock = _lock("update")
    if not lock:
        print(json.dumps({"piece": "all", "state": "failed", "message": "another update is running"})
              if rep.as_json else "Another update is running; try again when it finishes.")
        return 1
    deferred, bad = [], 0
    for piece in pieces:
        if only and piece.ID not in only:
            continue
        try:
            state = apply_one(ctx, piece, rep, waited_until=time.time() + (ctx.args.wait or 0))
        except core.Waiting as w:
            deferred.append((piece, w))
            continue
        bad += state in ("failed",)
    _unlock(lock)
    for piece, w in deferred:
        if ctx.args.no_defer:
            rep.event(piece, "waiting", "%s. Nothing was restarted; press Update again later" % w.message.capitalize(),
                      busy=w.busy)
        elif _waiter_alive(piece.ID):
            rep.event(piece, "waiting", "%s. An update already waits for them" % w.message.capitalize(), busy=w.busy)
        else:
            _spawn_waiter(piece.ID, ctx)
            rep.event(piece, "waiting", "%s. %s updates by itself when they finish" % (w.message.capitalize(), piece.NAME),
                      busy=w.busy)
    return 1 if bad else 0


# ------------------------------------------------------------------ the waiter (runs on its own)

def _pidfile(pid_name):
    return os.path.join(core.STATE, "update-waiting-%s.pid" % pid_name)


def _waiter_alive(pid_name):
    try:
        pid = int(open(_pidfile(pid_name)).read().strip())
        os.kill(pid, 0)
        return pid
    except (OSError, ValueError):
        return None


def _spawn_waiter(pid_name, ctx):
    os.makedirs(core.LOGS, exist_ok=True)
    args = [sys.executable, "-E", "-s", os.path.abspath(__file__), "--apply", "--only", pid_name, "--waiter", "--json"]
    if ctx.reinstall:
        args.append("--reinstall")
    log = open(os.path.join(core.LOGS, "update-waiter.log"), "a")
    p = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True,
                         close_fds=True)
    with open(_pidfile(pid_name), "w") as f:
        f.write(str(p.pid))


def do_waiter(ctx, pieces, only, rep):
    """Try every 30 seconds until no chat is running, then update. Gives up after --max-wait hours."""
    piece = [p for p in pieces if p.ID in only][0]
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    with open(_pidfile(piece.ID), "w") as f:
        f.write(str(os.getpid()))
    end = time.time() + ctx.args.max_wait * 3600
    try:
        while time.time() < end:
            lock = _lock("update", wait=True)
            try:
                ctx.reload_release()
                apply_one(ctx, piece, rep)
                return 0
            except core.Waiting:
                pass
            finally:
                _unlock(lock)
            time.sleep(30)
        rep.event(piece, "waiting", "chats kept running for %d hours, so it gave up; press Update again" % ctx.args.max_wait)
        return 1
    finally:
        try:
            os.remove(_pidfile(piece.ID))
        except OSError:
            pass


def _lock(name, wait=False):
    os.makedirs(core.STATE, exist_ok=True)
    f = open(os.path.join(core.STATE, "%s.lock" % name), "w")
    try:
        fcntl.flock(f, fcntl.LOCK_EX if wait else fcntl.LOCK_EX | fcntl.LOCK_NB)
        return f
    except OSError:
        f.close()
        return None


def _unlock(f):
    if f:
        fcntl.flock(f, fcntl.LOCK_UN)
        f.close()


# ------------------------------------------------------------------ test Mac: trouble and promote

def do_trouble(ctx, pieces, piece_id, note):
    piece = _piece(pieces, piece_id)
    version = piece.installed(ctx)
    ctx.log.add(event="trouble", piece=piece.ID, version=version, note=note or "")
    print("%s %s is marked as trouble; it will not move into the known-good set." % (piece.NAME, version))
    return 0


def do_promote(ctx, pieces, rep, dry):
    if not ctx.canary:
        print("Only the test Mac moves the known-good set (its settings file says canary: true).")
        return 2
    soak = float(ctx.config.get("soak_hours", 24))
    rel = core.read_json(RELEASE, {}) or {}
    rel.setdefault("pieces", {})
    now, rows, moved = time.time(), [], []
    for piece in pieces:
        if piece.ID == "kit" or getattr(piece, "FOLLOWS_NEWEST", False):
            continue  # these follow their own newest; the known-good set never holds them back
        cfg = ctx.piece_cfg(piece.ID)
        entry = rel["pieces"].setdefault(piece.ID, {})
        cur = entry.get("version")
        row = {"piece": piece.ID, "from": cur}
        try:
            if cfg.get("promote_from") == "release":
                if not entry.get("repo"):
                    row.update(result="kept", why="no release repo is set")
                    rows.append(row)
                    continue
                r = core.latest_release(entry["repo"])
                cand, since = r["version"], _utc(r.get("published"))
                healthy = True
            elif cfg.get("source"):
                row.update(result="kept", why="built from source on this Mac; nothing published to promote")
                rows.append(row)
                continue
            else:
                cand = piece.installed(ctx)
                since = ctx.log.since(piece.ID, cand) if cand else None
                if cand and not since and hasattr(piece, "since"):
                    since = piece.since(ctx)
                healthy = piece.health(ctx) if (cand and hasattr(piece, "health")) else bool(cand)
        except core.Outcome as e:
            row.update(result="kept", why=e.message)
            rows.append(row)
            continue
        row["to"] = cand
        hours = (now - since) / 3600 if since else 0
        if not cand:
            row.update(result="kept", why="not installed on the test Mac")
        elif core.same(cand, cur):
            row.update(result="kept", why="already in the set")
        elif cur and not core.newer(cand, cur):
            row.update(result="kept", why="the set already has a newer version")
        elif ctx.log.trouble(piece.ID, cand):
            row.update(result="kept", why="marked as trouble on the test Mac")
        elif hours < soak:
            row.update(result="kept", why="on the test Mac %.0f of %.0f hours" % (hours, soak))
        elif not healthy:
            row.update(result="kept", why="not working right on the test Mac right now")
        else:
            row.update(result="promoted", why="on the test Mac %.0f hours with no trouble" % hours)
            if not dry:
                entry["version"] = cand
            moved.append(row)
        rows.append(row)
    if moved and not dry:
        today = time.strftime("%Y-%m-%d")
        n = int(rel.get("set", "").split(".")[-1]) + 1 if str(rel.get("set", "")).startswith(today + ".") else 1
        old_set = rel.get("set")
        rel["set"] = "%s.%d" % (today, n)
        rel["promoted_at"] = core.iso(now)
        core.write_json(RELEASE, rel)
        for row in moved:
            ctx.log.add(event="promoted", piece=row["piece"], version=row["to"], frm=row["from"],
                        set=rel["set"], set_before=old_set, why=row["why"])
    if rep.as_json:
        print(json.dumps({"set": rel.get("set"), "dry_run": dry, "pieces": rows}))
    else:
        for r in rows:
            print("%-12s %-10s %s -> %s  %s" % (r["piece"], r["result"], r.get("from"), r.get("to"), r["why"]))
        print(("Would move" if dry else "Moved") + " %d piece(s); known-good set is %s" % (len(moved), rel.get("set")))
    return 0


# ------------------------------------------------------------------ nightly, and the short command

def do_nightly(ctx, mode):
    if mode == "status":
        print("on" if os.path.exists(NIGHTLY_PLIST) else "off")
        return 0
    subprocess.run(["/bin/launchctl", "bootout", "gui/%d/%s" % (os.getuid(), NIGHTLY_LABEL)],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if mode == "off":
        if os.path.exists(NIGHTLY_PLIST):
            os.remove(NIGHTLY_PLIST)
        print("Night updates are off.")
    else:
        os.makedirs(core.LOGS, exist_ok=True)
        with open(NIGHTLY_PLIST, "wb") as f:
            plistlib.dump({
                "Label": NIGHTLY_LABEL,
                "ProgramArguments": ["/bin/bash", UPDATE_SH, "--apply", "--json"],
                "StartCalendarInterval": {"Hour": 3, "Minute": 30},
                "RunAtLoad": False,
                "StandardOutPath": LOG.replace(".log", "-nightly.log"),
                "StandardErrorPath": LOG.replace(".log", "-nightly.log"),
            }, f)
        subprocess.run(["/bin/launchctl", "bootstrap", "gui/%d" % os.getuid(), NIGHTLY_PLIST],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("Night updates are on: every night at 3:30, and T3 still waits for running chats.")
    ctx.config["nightly"] = mode == "on"
    if os.path.exists(ctx.config_path) or ctx.config:
        core.write_json(os.path.realpath(ctx.config_path), ctx.config)
    return 0


def ensure_shortcut():
    """~/.neocortex/bin/neocortex-update always points at this kit's update.sh."""
    link = os.path.join(core.STATE, "bin", "neocortex-update")
    try:
        if os.path.realpath(link) != os.path.realpath(UPDATE_SH):
            os.makedirs(os.path.dirname(link), exist_ok=True)
            if os.path.lexists(link):
                os.remove(link)
            os.symlink(UPDATE_SH, link)
    except OSError:
        pass


def _utc(stamp):
    try:
        return calendar.timegm(time.strptime(stamp[:19], "%Y-%m-%dT%H:%M:%S"))
    except (TypeError, ValueError):
        return None


def _piece(pieces, pid):
    for p in pieces:
        if p.ID == pid:
            return p
    sys.exit("No piece called %s. Pieces: %s" % (pid, ", ".join(p.ID for p in pieces)))


def main():
    ap = argparse.ArgumentParser(prog="update.sh", description="Update every piece of NeoCortex with one command.")
    ap.add_argument("--check", action="store_true", help="list each installed piece, its version and the one to get")
    ap.add_argument("--apply", action="store_true", help="update everything that has an update")
    ap.add_argument("--only", help="just these pieces, comma separated (for example t3)")
    ap.add_argument("--json", action="store_true", help="machine output for the NeoCortex app")
    ap.add_argument("--interactive", action="store_true", help="a person is there: the Mac may ask for the password")
    ap.add_argument("--reinstall", action="store_true", help="install the target version even when it is already there")
    ap.add_argument("--wait", type=int, default=0, help="seconds to wait here for running chats before handing off")
    ap.add_argument("--no-defer", action="store_true", help="when chats run, report and stop; leave no waiter behind")
    ap.add_argument("--waiter", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--max-wait", type=float, default=12, help=argparse.SUPPRESS)
    ap.add_argument("--promote", action="store_true", help="test Mac only: move proven versions into release.json")
    ap.add_argument("--dry-run", action="store_true", help="with --promote: show what would move")
    ap.add_argument("--trouble", metavar="PIECE", help="test Mac only: mark this piece's version as trouble")
    ap.add_argument("--note", default="", help="with --trouble: what went wrong")
    ap.add_argument("--nightly", choices=["on", "off", "status"], help="apply updates by itself every night")
    ap.add_argument("--list", action="store_true", help="list the piece names")
    args = ap.parse_args()

    pieces = load_pieces()
    ctx = Ctx(args)
    rep = Reporter(args.json)
    only = [s.strip() for s in (args.only or "").split(",") if s.strip()]
    for pid in only:
        _piece(pieces, pid)
    ensure_shortcut()

    if args.list:
        for p in pieces:
            print("%-12s %s" % (p.ID, p.NAME))
        return 0
    if args.nightly:
        return do_nightly(ctx, args.nightly)
    if args.trouble:
        return do_trouble(ctx, pieces, args.trouble, args.note)
    if args.promote:
        return do_promote(ctx, pieces, rep, args.dry_run)
    if args.waiter:
        return do_waiter(ctx, pieces, only, rep)
    if args.apply:
        return do_apply(ctx, pieces, only, rep)
    do_check(ctx, pieces, only, rep)
    return 0


if __name__ == "__main__":
    sys.exit(main())
