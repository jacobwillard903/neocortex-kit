"""Shared skills: keep this computer's shared skills in step with the library.

The library (kit/library/) holds skills built for one person, cleaned of their names and data,
and shared with everyone. This file puts them where your agent finds them, without ever touching
your own skills:

  - Each shared skill is copied, read-only, into ~/.neocortex/shared-skills/<name>@<version>/.
  - Your skills folder gets a LINK to that copy, never a real folder. Your own skills are real
    folders, so the two can never be confused.
  - The sync only ever changes or removes links that point into ~/.neocortex/shared-skills/.
    A real folder, a file, or a link that points anywhere else is yours and is never touched.
  - If you already have a skill with the same name, yours wins and the shared one is skipped.

Your choices live in ~/.neocortex/shared-skills.json:
  {"off": ["name"], "pin": {"name": "v2"}}
"off" turns a shared skill off on this computer. "pin" holds it at one version.

Python 3.9 standard library only.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SETUP_DIR = os.path.dirname(HERE)
KIT_DIR = os.path.dirname(SETUP_DIR)
STORE_MARK = "@v"
NAME_OK = re.compile(r"^[a-z0-9][a-z0-9-]{1,48}$")
VERSION_OK = re.compile(r"^v[0-9]{1,5}$")


def _read_json(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def folder_hash(d):
    """The same fingerprint promote.mjs records when it publishes a version."""
    rows = []
    for root, _dirs, names in os.walk(d):
        for n in names:
            p = os.path.join(root, n)
            rel = os.path.relpath(p, d).replace(os.sep, "/")
            rows.append((rel, p))
    h = hashlib.sha256()
    for rel, p in sorted(rows):
        ex = "x" if os.stat(p).st_mode & 0o111 else "-"
        with open(p, "rb") as f:
            fh = hashlib.sha256(f.read()).hexdigest()
        h.update(("%s\0%s\0%s\n" % (rel, ex, fh)).encode("utf-8"))
    return h.hexdigest()


def _make_writable(d):
    for root, dirs, names in os.walk(d):
        os.chmod(root, 0o755)
        for n in dirs:
            os.chmod(os.path.join(root, n), 0o755)
        for n in names:
            p = os.path.join(root, n)
            if not os.path.islink(p):
                os.chmod(p, 0o644 | (os.stat(p).st_mode & 0o111))


def _lock_read_only(d):
    for root, dirs, names in os.walk(d, topdown=False):
        for n in names:
            p = os.path.join(root, n)
            os.chmod(p, 0o555 if os.stat(p).st_mode & 0o111 else 0o444)
        os.chmod(root, 0o555)


def _vnum(v):
    try:
        return int(str(v).lstrip("v"))
    except ValueError:
        return 0


class Box:
    """One computer: its home folder, its library, its shared-skills store and its choices."""

    def __init__(self, home=None, library=None):
        self.home = os.path.abspath(home or os.path.expanduser("~"))
        self.state_dir = os.environ.get("NEOCORTEX_STATE") or os.path.join(self.home, ".neocortex")
        if home:
            self.state_dir = os.path.join(self.home, ".neocortex")
        self.library = os.path.abspath(library or os.environ.get("NEOCORTEX_LIBRARY") or os.path.join(KIT_DIR, "library"))
        self.store = os.path.join(self.state_dir, "shared-skills")
        self.settings_path = os.path.join(self.state_dir, "shared-skills.json")
        self.state_path = os.path.join(self.store, "state.json")

    # ---------------------------------------------------------------- settings and state

    def settings(self):
        s = _read_json(self.settings_path, {}) or {}
        s.setdefault("off", [])
        s.setdefault("pin", {})
        return s

    def save_settings(self, s):
        _write_json(self.settings_path, s)

    def state(self):
        return _read_json(self.state_path, {}) or {}

    def index(self):
        ix = _read_json(os.path.join(self.library, "index.json"), None)
        if ix is None:
            raise SystemExit("The shared skills library is missing or unreadable at %s" % self.library)
        ix.setdefault("skills", {})
        bad = [n for n in ix["skills"] if not NAME_OK.match(n)]
        for n in bad:  # a name that could reach outside the skills folder is never used
            del ix["skills"][n]
        for e in ix["skills"].values():
            e["versions"] = {v: x for v, x in (e.get("versions") or {}).items() if VERSION_OK.match(v)}
        return ix

    def targets(self):
        """The skills folders this computer's agents read. One folder per agent app that is set up."""
        s = self.settings()
        if s.get("targets"):
            return [os.path.expanduser(t) for t in s["targets"]]
        out = []
        for app in (".claude", ".codex"):
            if os.path.isdir(os.path.join(self.home, app)):
                out.append(os.path.join(self.home, app, "skills"))
        return out

    # ---------------------------------------------------------------- what is ours

    def ours(self, path):
        """True only for a link that points into the shared-skills store. Nothing else is ours."""
        if not os.path.islink(path):
            return False
        t = os.readlink(path)
        if not os.path.isabs(t):
            t = os.path.join(os.path.dirname(path), t)
        t = os.path.normpath(t)
        return t.startswith(self.store + os.sep)

    def linked_version(self, path):
        if not self.ours(path):
            return None
        base = os.path.basename(os.path.normpath(os.readlink(path)))
        return "v" + base.split(STORE_MARK, 1)[1] if STORE_MARK in base else None

    # ---------------------------------------------------------------- the sync

    def want(self, ix, s):
        """name -> (version or None, note) for every skill in the library on this computer."""
        out = {}
        for name, e in ix["skills"].items():
            pulled = e.get("pulled") or {}
            if name in s["off"]:
                out[name] = (None, "turned off here")
                continue
            v = s["pin"].get(name) or e.get("current")
            note = "pinned at %s" % v if name in s["pin"] else ""
            if v in pulled or v not in (e.get("versions") or {}):
                why = "was pulled (%s)" % pulled[v] if v in pulled else "is not in the library"
                v, note = e.get("current"), "%s %s, so it follows %s" % (s["pin"].get(name), why, e.get("current"))
                if v in pulled:
                    v, note = None, "every version is pulled"
            out[name] = (v, note)
        return out

    def materialize(self, name, v, expect_hash):
        src = os.path.join(self.library, "skills", name, v)
        if not os.path.isfile(os.path.join(src, "SKILL.md")):
            raise RuntimeError("%s %s is missing from the library" % (name, v))
        if expect_hash and folder_hash(src) != expect_hash:
            raise RuntimeError("%s %s in the library does not match what was published, so it was not used" % (name, v))
        dest = os.path.join(self.store, "%s%s%s" % (name, STORE_MARK, v.lstrip("v")))
        if os.path.isdir(dest):
            if not expect_hash or folder_hash(dest) == expect_hash:
                return dest
            _make_writable(dest)
            shutil.rmtree(dest)
        tmp = dest + ".incoming-%d" % os.getpid()
        if os.path.exists(tmp):
            _make_writable(tmp)
            shutil.rmtree(tmp)
        shutil.copytree(src, tmp, symlinks=False)
        _lock_read_only(tmp)
        os.chmod(tmp, 0o755)
        os.rename(tmp, dest)
        os.chmod(dest, 0o555)
        return dest

    def _link(self, path, target):
        tmp = path + ".shared-new"
        if os.path.islink(tmp):
            os.remove(tmp)
        os.symlink(target, tmp)
        os.replace(tmp, path)

    def sync(self, quiet=False):
        ix = self.index()
        s = self.settings()
        os.makedirs(self.store, exist_ok=True)
        want = self.want(ix, s)
        report, kept, problems, linked = [], [], [], {}
        targets = self.targets()
        for t in targets:
            os.makedirs(t, exist_ok=True)

        for name, (v, note) in sorted(want.items()):
            paths = [os.path.join(t, name) for t in targets]
            yours = [p for p in paths if os.path.lexists(p) and not self.ours(p)]
            free = [p for p in paths if p not in yours]
            if yours:
                # You have your own skill by this name: yours wins in every agent app, and any
                # shared link by the same name elsewhere comes out so both apps see the same skill.
                if v:
                    kept.append(name)
                for p in free:
                    if os.path.lexists(p):
                        os.remove(p)  # ours: free holds only links into the store
                continue
            if not v:
                for p in free:
                    if os.path.lexists(p):
                        os.remove(p)
                        report.append("removed %s (%s)" % (name, note or "off"))
                continue
            try:
                target = self.materialize(name, v, ix["skills"][name]["versions"][v].get("hash"))
            except (RuntimeError, OSError) as e:
                problems.append(str(e))
                have = next((self.linked_version(p) for p in free if self.linked_version(p)), None)
                if have:
                    linked[name] = have  # the link stays as it was, so its copy must stay too
                continue
            if name in s["pin"] and s["pin"][name] != v:
                report.append("%s: %s" % (name, note))  # a pin that could not be kept, said every time
            for path in free:
                have = self.linked_version(path)
                if have == v and os.path.realpath(path) == os.path.realpath(target):
                    continue
                self._link(path, target)
                if not have:
                    report.append("added %s %s%s" % (name, v, " (%s)" % note if note else ""))
                elif _vnum(v) < _vnum(have):
                    report.append("rolled back %s %s -> %s%s" % (name, have, v, " (%s)" % note if note else ""))
                else:
                    report.append("updated %s %s -> %s%s" % (name, have, v, " (%s)" % note if note else ""))
            linked[name] = v

        # Links of ours for skills the library no longer has.
        for t in targets:
            if not os.path.isdir(t):
                continue
            for n in sorted(os.listdir(t)):
                p = os.path.join(t, n)
                if n not in want and self.ours(p):
                    os.remove(p)
                    report.append("removed %s (no longer in the library)" % n)

        self.prune(linked)
        st = {"set": ix.get("set"), "synced_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "linked": linked,
              "kept_yours": kept, "off": [n for n in s["off"] if n in want], "problems": problems}
        _write_json(self.state_path, st)
        # A report line names each change once, even with two agent apps.
        seen, lines = set(), []
        for r in report:
            if r not in seen:
                seen.add(r)
                lines.append(r)
        lines += ["kept your own %s (a shared skill has the same name; yours wins)" % n for n in kept]
        lines += ["problem: %s" % p for p in problems]
        if not quiet:
            print("Shared skills: library set %s, %d on this computer." % (ix.get("set"), len(linked)))
            for l in lines:
                print("  " + l)
            if not lines:
                print("  nothing changed")
        return st, lines

    def prune(self, linked):
        """Remove old copies in the store, keeping the one in use and the one before it."""
        by_name = {}
        for n in os.listdir(self.store):
            p = os.path.join(self.store, n)
            if STORE_MARK in n and os.path.isdir(p) and ".incoming-" not in n:
                name, num = n.rsplit(STORE_MARK, 1)
                by_name.setdefault(name, []).append((_vnum(num), p))
        for name, rows in by_name.items():
            cur = _vnum(linked.get(name, "v0"))
            keep = {cur}
            older = sorted([x for x, _ in rows if x < cur], reverse=True)
            if older:
                keep.add(older[0])
            if name not in linked:
                keep = set()
            for num, p in rows:
                if num not in keep:
                    _make_writable(p)
                    shutil.rmtree(p)

    # ---------------------------------------------------------------- the person's choices

    def set_off(self, name, off=True):
        s = self.settings()
        if off and name not in s["off"]:
            s["off"].append(name)
        if not off and name in s["off"]:
            s["off"].remove(name)
        self.save_settings(s)

    def set_pin(self, name, v):
        s = self.settings()
        if v:
            e = self.index()["skills"].get(name)
            if not e or v not in e.get("versions", {}):
                raise SystemExit("%s has no version %s. It has: %s" % (name, v, ", ".join((e or {}).get("versions", {})) or "none"))
            s["pin"][name] = v
        else:
            s["pin"].pop(name, None)
        self.save_settings(s)

    def fork(self, name):
        """Turn a shared skill into your own: an editable copy in your skills folder, and the shared
        one turned off here so it never comes back over it."""
        targets = self.targets()
        if not targets:
            raise SystemExit("No skills folder on this computer.")
        main = os.path.join(targets[0], name)
        if not self.ours(main):
            raise SystemExit("%s is not a shared skill on this computer, so there is nothing to make your own." % name)
        src = os.path.realpath(main)
        tmp = main + ".yours-%d" % os.getpid()
        shutil.copytree(src, tmp, symlinks=False)
        _make_writable(tmp)
        self.set_off(name, True)
        for t in targets:
            p = os.path.join(t, name)
            if self.ours(p):
                os.remove(p)
        os.rename(tmp, main)
        for t in targets[1:]:
            p = os.path.join(t, name)
            if not os.path.lexists(p):
                os.symlink(main, p)
        print("%s is now your own skill at %s. The shared one is off on this computer." % (name, main))

    def status(self):
        ix, s, st = self.index(), self.settings(), self.state()
        print("Library set %s. This computer last synced %s (set %s)." % (
            ix.get("set"), st.get("synced_at", "never"), st.get("set", "none")))
        targets = self.targets()
        for name, e in sorted(ix["skills"].items()):
            path = os.path.join(targets[0], name) if targets else None
            here = self.linked_version(path) if path else None
            if path and os.path.lexists(path) and not self.ours(path):
                where = "yours wins (you have your own %s)" % name
            elif name in s["off"]:
                where = "off here"
            elif here:
                where = "on, %s" % here + (" (pinned)" if name in s["pin"] else "")
            else:
                where = "not linked yet (run sync)"
            print("  %-28s newest %-4s %s" % (name, e.get("current"), where))
        if not ix["skills"]:
            print("  (the library is empty)")


def _pull():
    if not os.path.isdir(os.path.join(KIT_DIR, ".git")):
        return
    p = subprocess.run(["git", "-C", KIT_DIR, "pull", "--ff-only", "--quiet"], stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, universal_newlines=True, timeout=300)
    if p.returncode != 0:
        raise SystemExit("Could not get the newest library: %s" % (p.stdout.strip().splitlines() or ["git failed"])[-1])


LAUNCH_LABEL = "com.neocortex.shared-skills"


def schedule(box, mode, dry=False):
    """For a computer with only the skills (no full NeoCortex updater): pull and sync every day at 4:15."""
    script = os.path.join(SETUP_DIR, "library.sh")
    if sys.platform == "darwin":
        plist = os.path.join(box.home, "Library/LaunchAgents", LAUNCH_LABEL + ".plist")
        body = ('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
                '<plist version="1.0"><dict>\n'
                '  <key>Label</key><string>%s</string>\n'
                '  <key>ProgramArguments</key><array><string>/bin/bash</string><string>%s</string>'
                '<string>sync</string><string>--pull</string></array>\n'
                '  <key>StartCalendarInterval</key><dict><key>Hour</key><integer>4</integer>'
                '<key>Minute</key><integer>15</integer></dict>\n'
                '  <key>StandardOutPath</key><string>%s</string>\n'
                '  <key>StandardErrorPath</key><string>%s</string>\n'
                '</dict></plist>\n') % (LAUNCH_LABEL, script, os.path.join(box.state_dir, "logs/shared-skills.log"),
                                        os.path.join(box.state_dir, "logs/shared-skills.log"))
        if dry:
            print(body if mode == "on" else "would remove %s" % plist)
            return
        uid = str(os.getuid())
        subprocess.run(["launchctl", "bootout", "gui/%s/%s" % (uid, LAUNCH_LABEL)], stderr=subprocess.DEVNULL)
        if mode == "off":
            if os.path.exists(plist):
                os.remove(plist)
            print("Shared skills will no longer update by themselves.")
            return
        os.makedirs(os.path.dirname(plist), exist_ok=True)
        os.makedirs(os.path.join(box.state_dir, "logs"), exist_ok=True)
        with open(plist, "w") as f:
            f.write(body)
        subprocess.run(["launchctl", "bootstrap", "gui/" + uid, plist], check=False)
        print("Shared skills now update by themselves every day at 4:15.")
        return
    line = "15 4 * * * /bin/bash %s sync --pull >/dev/null 2>&1  # %s" % (script, LAUNCH_LABEL)
    if dry:
        print(line if mode == "on" else "would remove the line marked %s from the crontab" % LAUNCH_LABEL)
        return
    cur = subprocess.run(["crontab", "-l"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True).stdout
    rows = [l for l in cur.splitlines() if LAUNCH_LABEL not in l]
    if mode == "on":
        rows.append(line)
    subprocess.run(["crontab", "-"], input="\n".join(rows) + "\n", universal_newlines=True, check=True)
    print("Shared skills now update by themselves every day at 4:15." if mode == "on"
          else "Shared skills will no longer update by themselves.")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="library.sh", description="Shared skills on this computer.")
    ap.add_argument("--home", help=argparse.SUPPRESS)
    ap.add_argument("--library", help="the library folder (default: the kit's library)")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("sync", help="make this computer's shared skills match the library")
    p.add_argument("--pull", action="store_true", help="get the newest library first")
    sub.add_parser("status", help="each shared skill: on, off, pinned, or yours wins")
    for c, h in (("off", "turn a shared skill off on this computer"), ("on", "turn it back on"),
                 ("unpin", "follow the newest version again"),
                 ("fork", "make a shared skill your own editable copy (and turn the shared one off here)")):
        sub.add_parser(c, help=h).add_argument("name")
    p = sub.add_parser("pin", help="hold a shared skill at one version (v1, v2, ...)")
    p.add_argument("name")
    p.add_argument("version")
    p = sub.add_parser("schedule", help="update by itself every day (only for a computer without the NeoCortex updater)")
    p.add_argument("mode", choices=["on", "off"])
    p.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    box = Box(a.home, a.library)
    if a.cmd == "sync":
        if a.pull:
            _pull()
        box.sync()
    elif a.cmd == "status":
        box.status()
    elif a.cmd in ("off", "on"):
        if a.name not in box.index()["skills"]:
            raise SystemExit("%s is not in the shared library." % a.name)
        box.set_off(a.name, a.cmd == "off")
        box.sync()
    elif a.cmd == "pin":
        box.set_pin(a.name, a.version if a.version.startswith("v") else "v" + a.version)
        box.sync()
    elif a.cmd == "unpin":
        box.set_pin(a.name, None)
        box.sync()
    elif a.cmd == "fork":
        box.fork(a.name)
    elif a.cmd == "schedule":
        schedule(box, a.mode, a.dry_run)
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
