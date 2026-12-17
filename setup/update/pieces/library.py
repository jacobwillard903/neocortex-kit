"""Shared skills: skills built for one person, cleaned of their names and data, shared with everyone.
They ride inside the kit (kit/library/), so the kit piece's pull brings them; this piece then links
them into your skills folders. Runs right after the kit.

Your own skills are never touched: shared skills arrive as links to a read-only copy, and only those
links ever change. Turn one off, pin a version or make one your own with setup/library.sh."""
import importlib.util
import os

import core

ID = "library"
NAME = "Shared skills"
ORDER = 1
RESTART = False
NEEDS_IDLE = False
FOLLOWS_NEWEST = True  # the library's own publish and rollback steps decide what everyone gets


def _sync():
    path = os.path.join(core.SETUP_DIR, "library", "sync.py")
    spec = importlib.util.spec_from_file_location("neocortex_library_sync", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _box(ctx):
    lib = core.expand(ctx.piece_cfg(ID).get("library_dir")) or os.path.join(core.KIT_DIR, "library")
    return _sync().Box(None, lib)


def installed(ctx):
    box = _box(ctx)
    if not os.path.isfile(os.path.join(box.library, "index.json")):
        return None  # a kit from before the library: nothing to do
    return box.state().get("set") or "not yet"  # never synced here, so the first update links them


def newest(ctx):
    box = _box(ctx)
    return core.read_json(os.path.join(box.library, "index.json"), {}).get("set")


def apply(ctx, version):
    try:
        st, lines = _box(ctx).sync(quiet=True)
    except SystemExit as e:
        raise core.Failed(str(e))
    changed = [l for l in lines if not l.startswith("problem:")]
    msg = "%d shared skill%s on this Mac. %s" % (
        len(st["linked"]), "" if len(st["linked"]) == 1 else "s",
        "; ".join(changed[:6]) if changed else "Nothing changed.")
    if st["problems"]:
        raise core.Failed("%s Problems: %s" % (msg, "; ".join(st["problems"][:3])))
    return msg, {"changes": lines}
