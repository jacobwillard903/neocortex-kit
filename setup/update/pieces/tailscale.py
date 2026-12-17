"""Tailscale, the private network that lets the phone reach this Mac. Updating it drops the phone's
connection for a few seconds; chats keep running on the Mac."""
import os

import core

ID = "tailscale"
NAME = "Tailscale"
ORDER = 90
RESTART = True
NEEDS_IDLE = False
APP = "/Applications/Tailscale.app"


def _bin():
    for p in (os.path.join(APP, "Contents/MacOS/Tailscale"), core.find_bin("tailscale")):
        if p and os.path.exists(p):
            return p
    return None


def installed(ctx):
    b = _bin()
    return core.first_version(core.run([b, "version"], timeout=30, check=False)) if b else None


def since(ctx):
    b = _bin()
    return core.mtime(os.path.realpath(b)) if b else None


def newest(ctx):
    out = core.run([_bin(), "version", "--upstream"], timeout=60, check=False)
    for line in out.splitlines():
        if "upstream:" in line:
            return core.first_version(line)
    raise core.Failed("Tailscale did not say what its newest version is")


def health(ctx):
    b = _bin()
    return bool(b) and core.run([b, "status"], timeout=30, check=False).strip() != ""


def apply(ctx, version):
    if os.path.isdir(os.path.join(APP, "Contents/_MASReceipt")):
        raise core.NeedsYou("open the App Store and update Tailscale there (it came from the App Store)")
    if not os.path.isdir(APP):
        raise core.NeedsYou("this Tailscale was not installed from its Mac app, so update it the way it was installed")
    try:
        core.run([_bin(), "update", "--yes", "--version=%s" % version], timeout=1800)
    except core.Failed:
        raise core.NeedsYou("Tailscale needs your Mac password to update: open Tailscale from the menu bar and choose Update")
    return "Tailscale %s installed" % version
