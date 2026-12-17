"""Neo Router, the app that holds your AI accounts. Chats talk through it, so it restarts only when
no chat is running."""
import apps

ID = "neo-router"
NAME = "Neo Router"
ORDER = 40
RESTART = True
NEEDS_IDLE = True
APP_NAMES = ["Neo Router.app"]
BUNDLE_ID = "com.neocortex.neo-router.app"
_self = __import__("sys").modules[__name__]


def installed(ctx): return apps.installed(ctx, _self)
def since(ctx): return apps.since(ctx, _self)
def newest(ctx): return apps.newest(ctx, _self)
def up_to_date(ctx, have, want): return apps.up_to_date(ctx, _self, have, want)
def apply(ctx, version): return apps.apply(ctx, _self, version)
