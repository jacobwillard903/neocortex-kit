"""Claude Code, the agent most chats run on. Updating it never stops a chat: a running chat keeps
the copy it started with, and the next chat uses the new one."""
import os

import core

ID = "claude-code"
NAME = "Claude Code"
ORDER = 20
RESTART = False
NEEDS_IDLE = False
CHANNEL = "https://storage.googleapis.com/claude-code-dist-86c565f3-f756-42ad-8dfa-d59b1c096819/claude-code-releases/latest"


def _bin():
    return core.find_bin("claude")


def installed(ctx):
    b = _bin()
    return core.first_version(core.run([b, "--version"], timeout=30, check=False)) if b else None


def since(ctx):
    b = _bin()
    return core.mtime(os.path.realpath(b)) if b else None


def newest(ctx):
    v = core.http_get(CHANNEL, timeout=30).decode("utf-8").strip()
    if not core.first_version(v):
        raise core.Failed("the Claude Code release list gave no version")
    return v


def health(ctx):
    return bool(installed(ctx))


def apply(ctx, version):
    b = _bin()
    if "/node_modules/" in os.path.realpath(b):
        npm = os.path.join(os.path.dirname(os.path.realpath(b)).split("/lib/node_modules/")[0], "bin", "npm")
        core.run([npm if os.path.exists(npm) else "npm", "install", "-g", "@anthropic-ai/claude-code@%s" % version])
    else:
        core.run([b, "install", version] + (["--force"] if ctx.reinstall else []), timeout=900)
    now = installed(ctx)
    if not core.same(now, version):
        raise core.Failed("Claude Code still reports %s after the update" % now)
    return "Claude Code %s installed; chats that are running keep going" % version
