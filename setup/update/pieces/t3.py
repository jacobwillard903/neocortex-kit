"""T3 Code, the desktop app the chats run in. Follows T3's newest stable release, never a test build.
It restarts only when no chat is running; while one runs it waits."""
import glob
import os
import shutil
import time

import core

ID = "t3"
NAME = "T3 Code"
ORDER = 10
RESTART = True
NEEDS_IDLE = True
REPO = "pingdotgg/t3code"
# T3 0.1.0 renamed the app from Alpha to Beta (2026-10-16); the old names stay for Macs not moved yet.
APP_NAMES = ["T3 Code (Beta).app", "T3 Code (Alpha).app", "T3 Code.app"]
BUNDLE_ID = "com.t3tools.t3code"


def _app(ctx):
    return core.find_app(APP_NAMES, BUNDLE_ID, prefer=ctx.piece_cfg(ID).get("app"))


def installed(ctx):
    app = _app(ctx)
    return core.app_info(app)["version"] if app else None


def since(ctx):
    app = _app(ctx)
    return core.mtime(os.path.join(app, "Contents/Info.plist")) if app else None


def newest(ctx):
    return core.latest_release(REPO)["version"]


def health(ctx):
    return core.t3_answers()


def apply(ctx, version):
    old = _app(ctx)
    new = _fetch(version)
    core.check_signature(new, old)
    old_info, new_info = core.app_info(old), core.app_info(new)
    if new_info["id"] != BUNDLE_ID:
        raise core.Failed("the download is not T3 Code, so it was not installed")
    label, plist = core.launchd_job_for(old)
    if label and new_info["exe"] != old_info["exe"]:
        raise core.NeedsYou("this T3 version renamed its app, so the setup step for T3 must run again")

    # Last look right before T3 stops: a chat that started during the download makes it wait.
    ctx.require_idle(ID)
    was_running = core.app_running(BUNDLE_ID)
    if label:
        core.launchd_stop(label)
    elif was_running:
        core.quit_app(BUNDLE_ID, wait=60)
    _gone(old)
    try:
        aside = core.swap_app(new, old, ctx.allow_prompt)
    except Exception:
        _start(label, plist, old, was_running)
        raise
    _start(label, plist, old, was_running)

    if label or was_running:
        # A new version's first start spent 86s in the macOS app check before T3 ran, then 25s
        # starting its server (measured 2026-10-22); a 90s wait rolled back a good update.
        if not _wait_up(300):
            rolled = False
            try:
                if label:
                    core.launchd_stop(label)
                else:
                    core.quit_app(BUNDLE_ID, wait=60)
                _gone(old)
                rolled = core.undo_swap(old, aside)
            finally:
                _start(label, plist, old, was_running)
            raise core.Failed("T3 %s did not start, so %s" % (
                version, "the old version %s is back" % old_info["version"] if rolled
                else "it needs a look (the old copy could not be put back)"))
    kept = "" if core.drop_aside(aside) else " (an old copy is left beside it; it needs your password to delete)"
    for f in glob.glob(os.path.join(core.CACHE, "T3-Code-*")) + glob.glob(os.path.join(core.CACHE, "t3-*")):
        shutil.rmtree(f, ignore_errors=True) if os.path.isdir(f) else os.remove(f)
    how = "restarted with no chat running" if (label or was_running) else "installed (T3 was not open)"
    return "T3 Code %s -> %s, %s%s" % (old_info["version"], version, how, kept)


def _fetch(version):
    """The release's zip for this Mac, checked against the fingerprint T3 publishes beside it."""
    asset = "T3-Code-%s-%s.zip" % (version, core.arch())
    base = "https://github.com/%s/releases/download/v%s/" % (REPO, version)
    manifest = core.http_get(base + "latest-mac.yml").decode("utf-8")
    sha = None
    lines = manifest.splitlines()
    for i, line in enumerate(lines):
        if line.strip().endswith(asset) and i + 1 < len(lines) and "sha512:" in lines[i + 1]:
            sha = lines[i + 1].split("sha512:", 1)[1].strip()
    if not sha:
        raise core.Failed("T3 %s publishes no fingerprint for %s, so it was not installed" % (version, asset))
    archive = core.download(base + asset, os.path.join(core.CACHE, asset), sha512_b64=sha)
    return core.unpack_app(archive, os.path.join(core.CACHE, "t3-%s" % version))


def _start(label, plist, app, was_running):
    if label:
        core.launchd_start(plist)
    elif was_running:
        core.open_app(app)


def _gone(app):
    """Wait for T3 and its server to stop. A T3 stopped mid-start left its server running; that
    server held ~/.t3 and no T3 could start (ServerAlreadyRunningError, 2026-10-22), so kill what is left."""
    exe = os.path.join(app, "Contents/MacOS/")
    if not core.wait_gone(exe):
        core.kill_left(exe)
        core.wait_gone(exe, 10)


def _wait_up(seconds):
    end = time.time() + seconds
    while time.time() < end:
        if core.t3_answers(timeout=3):
            return True
        time.sleep(2)
    return False
