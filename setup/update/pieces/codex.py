"""Codex, the second agent. Updating it never stops a chat that is running."""
import os

import core

ID = "codex"
NAME = "Codex"
ORDER = 30
RESTART = False
NEEDS_IDLE = False


def _bin():
    return core.find_bin("codex")


def installed(ctx):
    b = _bin()
    return core.first_version(core.run([b, "--version"], timeout=30, check=False)) if b else None


def since(ctx):
    b = _bin()
    if not b:
        return None
    pkg = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(b))), "package.json")
    return core.mtime(pkg) or core.mtime(os.path.realpath(b))


def newest(ctx):
    return core.http_json("https://registry.npmjs.org/@openai/codex/latest")["version"]


def health(ctx):
    return bool(installed(ctx))


def apply(ctx, version):
    real = os.path.realpath(_bin())
    if "/Caskroom/" in real or "/Cellar/" in real:
        core.run([core.find_bin("brew") or "brew", "upgrade", "codex"], timeout=1800)
    else:
        prefix = real.split("/lib/node_modules/")[0]
        npm = os.path.join(prefix, "bin", "npm")
        env = {"PATH": os.path.join(prefix, "bin") + ":" + os.environ.get("PATH", "")}
        core.run([npm if os.path.exists(npm) else "npm", "install", "-g", "@openai/codex@%s" % version],
                 env=env, timeout=1800)
    now = installed(ctx)
    if not core.same(now, version):
        raise core.Failed("Codex reports %s after the update, not %s" % (now, version))
    return "Codex %s installed" % version
