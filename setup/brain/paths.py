"""Where a person's NeoCortex lives. Shared by the memory pieces (recall, rule cards, the session
exporter, the distiller, the brain tool and the wiring). Standard library only; works with the
Python every Mac ships (3.9).

The folder, first match wins:
  $NEOCORTEX_ESTATE, ~/.neocortex/brain.json "folder", ~/.neocortex/setup-state.json "estate",
  ~/NeoCortex.
The brain: manifest.json "brain.graphPath" when it names a file that exists, else
  <folder>/graphify-out/graph.json.
The raw chat notes: manifest.json "brain.harvestDir" when it is an absolute path, else
  <folder>/_harvest.
The areas (organs): manifest.json "domainFolders" that exist as folders, else every top folder that
  holds a CONTEXT.md (never _template-organ, graphify-out, _harvest, scripts or a dot folder).
"""
import json
import os

HOME = os.path.expanduser("~")
NC_HOME = os.path.expanduser(os.environ.get("NEOCORTEX_HOME") or os.path.join(HOME, ".neocortex"))
STATE = os.path.join(NC_HOME, "setup-state.json")
CONF = os.path.join(NC_HOME, "brain.json")
LOGS = os.path.join(NC_HOME, "logs")
NOT_AREAS = {"_template-organ", "graphify-out", "_harvest", "_runtime", "scripts", "node_modules"}


def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.tmp%d" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def conf():
    return read_json(CONF, {}) or {}


def estate():
    st = read_json(STATE, {}) or {}
    f = os.environ.get("NEOCORTEX_ESTATE") or conf().get("folder") or st.get("estate") \
        or os.path.join(HOME, "NeoCortex")
    return os.path.abspath(os.path.expanduser(f))


def manifest(folder=None):
    m = read_json(os.path.join(folder or estate(), "manifest.json"), {})
    return m if isinstance(m, dict) else {}


def _abs_existing(value, want_dir=False):
    if not isinstance(value, str) or not value.startswith(("/", "~")):
        return None
    p = os.path.expanduser(value)
    ok = os.path.isdir(p) if want_dir else os.path.isfile(p)
    return p if ok else None


def graph_path(folder=None):
    folder = folder or estate()
    brain = manifest(folder).get("brain") or {}
    return _abs_existing(brain.get("graphPath")) or os.path.join(folder, "graphify-out", "graph.json")


def harvest_dir(folder=None):
    folder = folder or estate()
    brain = manifest(folder).get("brain") or {}
    h = brain.get("harvestDir")
    if isinstance(h, str) and h.startswith(("/", "~")) and " " not in h:
        return os.path.expanduser(h)
    return os.path.join(folder, "_harvest")


def areas(folder=None):
    """The person's areas (organs), as folder names relative to the estate."""
    folder = folder or estate()
    listed = manifest(folder).get("domainFolders") or []
    out = [d.strip("/") for d in listed
           if isinstance(d, str) and d.strip("/") and os.path.isdir(os.path.join(folder, d.strip("/")))]
    if out:
        return out
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return []
    return [n for n in names
            if not n.startswith((".", "_")) and n not in NOT_AREAS
            and os.path.isfile(os.path.join(folder, n, "CONTEXT.md"))]


def owner(folder=None):
    o = manifest(folder).get("owner")
    if isinstance(o, str) and o.strip() and "(" not in o and o.strip() != "OWNER_NAME":
        return o.strip()
    return ""


def inside(path, folder=None):
    """True when path is the estate or inside it."""
    if not path:
        return False
    try:
        root = os.path.realpath(folder or estate())
        p = os.path.realpath(path)
    except OSError:
        return False
    return p == root or p.startswith(root.rstrip("/") + "/")


def graphify_python(folder=None):
    """The Python that has graphify installed: the brain's own record first, then the usual installs."""
    folder = folder or estate()
    rec = os.path.join(os.path.dirname(graph_path(folder)), ".graphify_python")
    cands = []
    try:
        with open(rec, encoding="utf-8") as f:
            cands.append(f.read().strip())
    except OSError:
        pass
    cands += [os.path.join(HOME, ".local", "share", "uv", "tools", "graphifyy", "bin", "python"),
              os.path.join(HOME, ".local", "pipx", "venvs", "graphifyy", "bin", "python")]
    for c in cands:
        if c and os.access(c, os.X_OK):
            return c
    return ""
