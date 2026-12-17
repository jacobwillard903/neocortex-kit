"""NeoSpeak, talk to type."""
import apps

ID = "neospeak"
NAME = "NeoSpeak"
ORDER = 50
RESTART = True
NEEDS_IDLE = False
APP_NAMES = ["NeoSpeak.app"]
BUNDLE_ID = "com.neocortex.neospeak"
_self = __import__("sys").modules[__name__]


def installed(ctx): return apps.installed(ctx, _self)
def since(ctx): return apps.since(ctx, _self)
def newest(ctx): return apps.newest(ctx, _self)
def up_to_date(ctx, have, want): return apps.up_to_date(ctx, _self, have, want)
def apply(ctx, version): return apps.apply(ctx, _self, version)
