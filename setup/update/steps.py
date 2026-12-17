"""Pieces that a setup step installs (NeoVault, Neo Browser). The step reports the version it put in
place in the setup state file, and updating means running the same step again with the version the
known-good set names (NEOCORTEX_WANT_VERSION). Steps are safe to run twice, so this is too."""
import os

import core

STATE_FILE = os.path.join(core.STATE, "setup-state.json")


def installed(ctx, piece):
    over = ctx.piece_cfg(piece.ID).get("version_cmd")
    if over:
        return core.first_version(core.run(over, timeout=60, check=False))
    state = core.read_json(STATE_FILE, {}) or {}
    v = (state.get("versions") or {}).get(piece.ID)
    if not v:
        step = (state.get("steps") or {}).get(piece.STEP) or {}
        v = step.get("version") if isinstance(step, dict) else None
    return v


def newest(ctx, piece):
    # These pieces have no outside source to follow: the known-good set is the newest there is.
    return ctx.release_entry(piece.ID).get("version")


def apply(ctx, piece, version):
    if ctx.needs_idle(piece):
        ctx.require_idle(piece.ID)
    setup = os.path.join(core.SETUP_DIR, "setup.sh")
    if not os.path.exists(setup):
        raise core.Skipped("the setup script is not on this Mac yet")
    core.run(["/bin/bash", setup, "--step", piece.STEP], timeout=3600,
             env={"NEOCORTEX_WANT_VERSION": version, "NEOCORTEX_UPDATING": "1"})
    now = installed(ctx, piece)
    if not core.same(now, version):
        raise core.Failed("%s reports %s after the update, not %s" % (piece.NAME, now, version))
    return "%s %s in place" % (piece.NAME, version)
