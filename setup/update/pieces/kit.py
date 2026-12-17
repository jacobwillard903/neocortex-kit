"""The kit itself: its skills and its folder template, plus the known-good set (release.json) that
says which version of every other piece to use. Runs first, so the rest follow the newest set.

Your own files are never overwritten. A kit file you changed stays as you left it, and the report
names it; only files still exactly as the kit shipped them are replaced."""
import hashlib
import os
import subprocess

import core

ID = "kit"
NAME = "NeoCortex kit"
ORDER = 0
RESTART = False
NEEDS_IDLE = False
FOLLOWS_NEWEST = True  # the newest kit release carries the known-good set, so it is always the target


def _git(*args, check=True):
    p = subprocess.run(["git", "-C", core.KIT_DIR] + list(args), stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, universal_newlines=True, timeout=300)
    if check and p.returncode != 0:
        raise core.Failed("git: %s" % (p.stderr.strip().splitlines() or ["failed"])[-1][:200])
    return p.stdout


def _is_clone():
    return os.path.isdir(os.path.join(core.KIT_DIR, ".git"))


def installed(ctx):
    return (core.read_json(os.path.join(core.SETUP_DIR, "release.json"), {}) or {}).get("set")


def newest(ctx):
    if _is_clone():
        _git("fetch", "--quiet")
        import json
        try:
            return json.loads(_git("show", "@{u}:setup/release.json")).get("set")
        except ValueError:
            raise core.Failed("the kit's newest release list could not be read")
    url = ctx.release.get("kit_url")
    if url:
        return core.http_json(url).get("set")
    return installed(ctx)


def apply(ctx, version):
    if not _is_clone():
        raise core.Skipped("this copy of the kit is updated by the NeoCortex app")
    old = _git("rev-parse", "HEAD").strip()
    if _git("status", "--porcelain", "--untracked-files=no").strip():
        raise core.NeedsYou("files inside the kit folder itself were changed, so it was not updated. "
                            "Ask your agent to move your changes out of the kit folder")
    _git("pull", "--ff-only", "--quiet")
    new = _git("rev-parse", "HEAD").strip()
    ctx.reload_release()
    if old == new:
        return "the kit is already the newest"
    report = _sync(ctx, old, new)
    log = [l for l in _git("log", "--format=%s", "%s..%s" % (old, new)).splitlines() if l][:10]
    msg = "kit %s -> %s. %s" % (ctx.release_before.get("set") or "?", version, report["summary"])
    return msg, {"changes": log, "files": report["files"]}


def _sync(ctx, old, new):
    cfg = ctx.piece_cfg(ID)
    state = core.read_json(os.path.join(core.STATE, "setup-state.json"), {}) or {}
    folder = core.expand(cfg.get("folder") or ctx.config.get("folder") or state.get("folder"))
    skills_dir = core.expand(cfg.get("skills_dir") or "~/.claude/skills")
    files = {"updated": [], "added": [], "kept": [], "gone": []}
    names = _git("diff", "--name-status", "--no-renames", old, new, "--", "skills", "template").splitlines()
    for line in names:
        status, path = line.split("\t", 1)
        if path.startswith("skills/") and path.count("/") >= 2:
            dest = os.path.join(skills_dir, path[len("skills/"):])
        elif path.startswith("template/") and folder:
            dest = os.path.join(folder, path[len("template/"):])
        else:
            continue
        old_blob = _blob(old, path) if status != "A" else None
        if status == "D":
            files["gone"].append(dest)
            continue
        new_bytes = subprocess.run(["git", "-C", core.KIT_DIR, "show", "%s:%s" % (new, path)],
                                   stdout=subprocess.PIPE, timeout=60).stdout
        exe = _git("ls-tree", new, "--", path).startswith("100755")
        if not os.path.exists(dest):
            if status == "A" or path.startswith("skills/"):
                _write(dest, new_bytes, exe)
                files["added"].append(dest)
            else:
                files["kept"].append(dest)  # you deleted it; it stays deleted
            continue
        mine = _sha(open(dest, "rb").read())
        if mine == _sha(new_bytes):
            continue
        if old_blob is not None and mine == _sha(old_blob):
            _write(dest, new_bytes, exe)
            files["updated"].append(dest)
        else:
            files["kept"].append(dest)
    summary = "%d files updated, %d added" % (len(files["updated"]), len(files["added"]))
    if files["kept"]:
        summary += ", %d kept as you changed them: %s" % (
            len(files["kept"]), ", ".join(os.path.basename(p) for p in files["kept"][:5]))
    if not folder:
        summary += ". Template changes were not applied: the updater does not know your NeoCortex folder"
    return {"summary": summary, "files": files}


def _blob(rev, path):
    p = subprocess.run(["git", "-C", core.KIT_DIR, "show", "%s:%s" % (rev, path)],
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60)
    return p.stdout if p.returncode == 0 else None


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def _write(dest, data, exe=False):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".neocortex-new"
    with open(tmp, "wb") as f:
        f.write(data)
    os.chmod(tmp, 0o755 if exe else 0o644)
    os.replace(tmp, dest)
