"""Neo Browser, the signed-in browser agents use. Updating it closes the agents' browser windows,
so it waits until no chat is running."""
import steps

ID = "neo-browser"
NAME = "Neo Browser"
ORDER = 70
RESTART = True
NEEDS_IDLE = True
STEP = "neo-browser"
_self = __import__("sys").modules[__name__]


def installed(ctx): return steps.installed(ctx, _self)
def newest(ctx): return steps.newest(ctx, _self)
def apply(ctx, version): return steps.apply(ctx, _self, version)
