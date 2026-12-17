"""Mac apps of the package (Neo Router, NeoSpeak, NeoTracker): installed from their release's disk
image, or, on a Mac that builds them itself, rebuilt from their source folder.

A piece file names its app and calls these. The settings file decides which way a piece goes:
a "source" folder plus a "build" command means build it here; otherwise the release image.
"""
import os
import subprocess
import time

import core


def _cfg(ctx, piece):
    return ctx.piece_cfg(piece.ID)


def installed_app(ctx, piece):
    return core.find_app(piece.APP_NAMES, piece.BUNDLE_ID, prefer=_cfg(ctx, piece).get("app"))


def installed(ctx, piece):
    app = installed_app(ctx, piece)
    if not app:
        return None
    info = core.app_info(app)
    if _cfg(ctx, piece).get("source"):
        return "%s (%s)" % (info["version"], _stamp(app, info))
    return info["version"]


def since(ctx, piece):
    app = installed_app(ctx, piece)
    return core.mtime(os.path.join(app, "Contents/Info.plist")) if app else None


def newest(ctx, piece):
    cfg = _cfg(ctx, piece)
    if cfg.get("source"):
        head = _source_head(cfg["source"])
        return "source %s" % head[0][:9] if head else None
    entry = ctx.release_entry(piece.ID)
    if not entry.get("repo"):
        return None
    return core.latest_release(entry["repo"])["version"]


def up_to_date(ctx, piece, have, want):
    cfg = _cfg(ctx, piece)
    if not cfg.get("source"):
        return core.same(have, want)
    app = installed_app(ctx, piece)
    head = _source_head(cfg["source"])
    if not app or not head:
        return False
    stamp = _stamp(app, core.app_info(app))
    src = core.expand(cfg["source"])
    if stamp and not stamp.startswith("built "):
        r = subprocess.run(["git", "-C", src, "merge-base", "--is-ancestor", head[0], stamp],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if r.returncode in (0, 1):
            return r.returncode == 0
    # The build carries no commit: compare when the app was built with the last change.
    return (core.mtime(_exe(app)) or 0) >= head[1]


def apply(ctx, piece, version):
    cfg = _cfg(ctx, piece)
    if cfg.get("source"):
        return _build_from_source(ctx, piece, cfg)
    return _install_release(ctx, piece, version)


# ------------------------------------------------------------------ from a release image

def _install_release(ctx, piece, version):
    entry = ctx.release_entry(piece.ID)
    if not entry.get("repo") and not entry.get("url"):
        raise core.Skipped("no published copy of %s yet" % piece.NAME)
    asset = entry.get("asset", "").replace("{version}", version)
    tag = entry.get("tag", "v{version}").replace("{version}", version)
    url = (entry.get("url") or "https://github.com/%s/releases/download/%s/%s" % (entry["repo"], tag, asset)) \
        .replace("{version}", version)
    archive = core.download(url, os.path.join(core.CACHE, "%s-%s-%s" % (piece.ID, version, asset)),
                            sha256=(entry.get("sha256") or {}).get(version),
                            gh_repo=entry.get("repo"), gh_tag=tag, gh_asset=asset)
    old = installed_app(ctx, piece)
    new = core.unpack_app(archive, os.path.join(core.CACHE, "%s-%s" % (piece.ID, version)))
    core.check_signature(new, None)
    if core.app_info(new)["id"] != piece.BUNDLE_ID:
        raise core.Failed("the download is not %s, so it was not installed" % piece.NAME)
    dest = old or os.path.join(core.APP_DIRS[0], piece.APP_NAMES[0])
    if ctx.needs_idle(piece):
        ctx.require_idle(piece.ID)
    was_running = core.quit_app(piece.BUNDLE_ID)
    aside = core.swap_app(new, dest, ctx.allow_prompt)
    core.drop_aside(aside)
    if was_running:
        core.open_app(dest)
    return "%s %s installed%s" % (piece.NAME, version, ", reopened" if was_running else "")


# ------------------------------------------------------------------ from source, on a Mac that builds it

def _build_from_source(ctx, piece, cfg):
    src = core.expand(cfg["source"])
    build = cfg.get("build")
    if not build:
        raise core.Skipped("no build command is set for %s" % piece.NAME)
    if ctx.needs_idle(piece):
        ctx.require_idle(piece.ID)
    was_running = core.app_running(piece.BUNDLE_ID)
    cmd = build if isinstance(build, list) else ["/bin/bash", "-c", build]
    if cmd and not os.path.isabs(cmd[0]) and os.path.exists(os.path.join(src, cmd[0])):
        cmd = ["/bin/bash", os.path.join(src, cmd[0])] + cmd[1:]
    core.run(cmd, cwd=src, timeout=3600)
    app = installed_app(ctx, piece)
    if not app:
        raise core.Failed("the build finished but %s is not in Applications" % piece.NAME)
    if was_running:
        if core.app_running(piece.BUNDLE_ID):
            core.quit_app(piece.BUNDLE_ID)
        time.sleep(1)
        core.open_app(app)
    return "%s rebuilt from source%s" % (piece.NAME, ", reopened" if was_running else "")


def _source_head(src):
    """Last commit that touched the source folder: (hash, epoch)."""
    src = core.expand(src)
    p = subprocess.run(["git", "-C", src, "log", "-1", "--format=%H %ct", "--", "."],
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True)
    parts = p.stdout.split()
    return (parts[0], int(parts[1])) if len(parts) == 2 else None


def _exe(app):
    info = core.app_info(app) or {}
    return os.path.join(app, "Contents/MacOS", info.get("exe") or "")


def _stamp(app, info):
    build = str(info.get("build") or "")
    if len(build) >= 7 and all(c in "0123456789abcdef" for c in build):
        return build
    t = core.mtime(_exe(app))
    return "built %s" % time.strftime("%Y-%m-%d %H:%M", time.localtime(t)) if t else "built ?"
