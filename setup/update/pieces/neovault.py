"""NeoVault, your password vault. Its version is the vault server version it runs, pinned in the
known-good set."""
import steps

ID = "neovault"
NAME = "NeoVault"
ORDER = 60
RESTART = True
NEEDS_IDLE = False
STEP = "neovault"
_self = __import__("sys").modules[__name__]


def installed(ctx): return steps.installed(ctx, _self)
def newest(ctx): return steps.newest(ctx, _self)
def apply(ctx, version): return steps.apply(ctx, _self, version)
