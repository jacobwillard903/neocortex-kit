"""The brain tool: an MCP server named graphify-brain that every chat (Claude Code and Codex) can ask.

Run through ../memory.sh mcp, which the memory setup step registers for both agent apps. Stdio, one
copy per chat, nothing listens on a port.

  1. When the brain exists and the Python that built it has graphify's server (graphify.serve and
     the mcp package): become that server. Its tools: query_graph, get_node, get_neighbors,
     get_community, god_nodes, graph_stats, shortest_path. It reloads graph.json when the file
     changes, so a chat never answers from an old brain.
  2. Otherwise: a small server from the Python standard library with the same tool names for the
     basics (query_graph, get_node, get_neighbors, graph_stats, shortest_path). It reads graph.json
     on each call that needs it, so it starts answering as soon as the brain is built. With no brain
     yet, each tool says so in plain words instead of failing.

Never fails a chat: a broken brain is a plain-words answer, never a crashed tool.
  --fallback   always use the small server (tests)
"""
import json
import os
import sys
import time
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths  # noqa: E402

VERSION = "1.0"
NO_BRAIN = ("There is no brain yet: nothing has been indexed in {folder}. Ask the chat to build it "
            "(the graphify skill), then ask again. Until then, read the area's knowledge/ folder directly.")


def full_server(py, graph):
    """exec graphify's own server when it can run here. Returns only if it cannot."""
    if not (py and os.path.isfile(graph)):
        return
    import subprocess
    try:
        ok = subprocess.run([py, "-c", "import graphify.serve, mcp"], stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, timeout=60).returncode == 0
    except (OSError, subprocess.SubprocessError):
        ok = False
    if ok:
        os.execv(py, [py, "-m", "graphify.serve", graph])


# ---------------------------------------------------------------- the small server

class Brain:
    def __init__(self, folder, graph):
        self.folder, self.graph = folder, graph
        self.key, self.nodes, self.by_id, self.adj = None, [], {}, {}

    def load(self):
        try:
            st = os.stat(self.graph)
        except OSError:
            return False
        key = (st.st_mtime, st.st_size)
        if key == self.key:
            return True
        with open(self.graph, encoding="utf-8") as f:
            g = json.load(f)
        nodes = [n for n in g.get("nodes") or [] if isinstance(n, dict) and n.get("id") is not None]
        by_id = {str(n["id"]): n for n in nodes}
        adj = {}
        for e in g.get("links") or g.get("edges") or []:
            a, b = str(e.get("source")), str(e.get("target"))
            if a in by_id and b in by_id:
                rel = e.get("relation") or "related"
                adj.setdefault(a, []).append((b, rel))
                adj.setdefault(b, []).append((a, rel))
        self.key, self.nodes, self.by_id, self.adj = key, nodes, by_id, adj
        return True

    @staticmethod
    def line(n):
        src = n.get("source_file") or ""
        loc = n.get("source_location") or ""
        where = ("%s %s" % (src, loc)).strip()
        return "%s%s" % (n.get("label") or n.get("id"), " (%s)" % where if where else "")

    def find(self, label):
        want = (label or "").strip().lower()
        if not want:
            return None
        if want in self.by_id:
            return self.by_id[want]
        exact = [n for n in self.nodes if str(n.get("label") or "").lower() == want]
        if exact:
            return exact[0]
        part = [n for n in self.nodes if want in str(n.get("label") or "").lower()]
        part.sort(key=lambda n: len(str(n.get("label") or "")))
        return part[0] if part else None

    def query(self, question, limit=10):
        """Recall's own ranking first (the same code as the recall hook), then a plain word search."""
        out, seen = [], set()
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("recall_query", os.path.join(HERE, "recall-query.py"))
            rq = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(rq)
            from pathlib import Path
            index = rq.load_index(Path(self.graph).resolve())
            if index is not None:
                for hit in rq.rank_index(index, question, limit=limit, estate_root=Path(self.folder)):
                    out.append("%s (%s)" % (hit["name"], hit["source"]) if hit.get("source") else hit["name"])
                    seen.add(hit["name"].lower())
        except Exception:  # noqa: BLE001  the word search below still answers
            pass
        words = [w for w in "".join(c.lower() if c.isalnum() else " " for c in question).split() if len(w) > 2]
        if words:
            scored = []
            for n in self.nodes:
                text = ("%s %s" % (n.get("label") or "", n.get("source_file") or "")).lower()
                s = sum(1 for w in words if w in text)
                if s:
                    scored.append((-s, len(str(n.get("label") or "")), n))
            scored.sort(key=lambda x: (x[0], x[1]))
            for _, _, n in scored:
                if len(out) >= limit:
                    break
                if str(n.get("label") or "").lower() in seen:
                    continue
                seen.add(str(n.get("label") or "").lower())
                out.append(self.line(n))
        return out[:limit]

    def path(self, a, b, max_hops=8):
        na, nb = self.find(a), self.find(b)
        if not na or not nb:
            return None, na, nb
        start, goal = str(na["id"]), str(nb["id"])
        prev, q = {start: None}, deque([start])
        while q:
            cur = q.popleft()
            if cur == goal:
                break
            for nxt, rel in self.adj.get(cur, []):
                if nxt not in prev:
                    prev[nxt] = (cur, rel)
                    q.append(nxt)
        if goal not in prev:
            return [], na, nb
        hops, cur = [], goal
        while prev[cur] is not None:
            p, rel = prev[cur]
            hops.append((p, rel, cur))
            cur = p
        return list(reversed(hops))[:max_hops], na, nb


TOOLS = [
    {"name": "query_graph", "description": "Search the brain (the knowledge graph over your NeoCortex folder) for what is known about a question. Returns the most relevant notes with where they live.",
     "inputSchema": {"type": "object", "properties": {"question": {"type": "string"}, "limit": {"type": "integer"}}, "required": ["question"]}},
    {"name": "get_node", "description": "Full details of one thing in the brain, found by its label.",
     "inputSchema": {"type": "object", "properties": {"label": {"type": "string"}}, "required": ["label"]}},
    {"name": "get_neighbors", "description": "What one thing in the brain is joined to.",
     "inputSchema": {"type": "object", "properties": {"label": {"type": "string"}}, "required": ["label"]}},
    {"name": "graph_stats", "description": "How big the brain is: things, joins, and when it was last built.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "shortest_path", "description": "How two things in the brain connect, hop by hop.",
     "inputSchema": {"type": "object", "properties": {"source": {"type": "string"}, "target": {"type": "string"}}, "required": ["source", "target"]}},
]


def call(brain, name, args):
    if name not in {t["name"] for t in TOOLS}:
        raise KeyError(name)
    try:
        have = brain.load()
    except (OSError, ValueError) as e:
        return "The brain file could not be read (%s). Ask the chat to rebuild the brain." % str(e)[:120]
    if not have:
        return NO_BRAIN.format(folder=brain.folder)
    if name == "graph_stats":
        edges = sum(len(v) for v in brain.adj.values()) // 2
        when = time.strftime("%Y-%m-%d %H:%M", time.localtime(brain.key[0]))
        return "Nodes: %d\nEdges: %d\nBuilt: %s\nFile: %s" % (len(brain.nodes), edges, when, brain.graph)
    if name == "query_graph":
        q = str(args.get("question") or args.get("query") or "")
        lines = brain.query(q, int(args.get("limit") or 10))
        return "\n".join("- " + l for l in lines) if lines else "Nothing in the brain matches that."
    if name in ("get_node", "get_neighbors"):
        n = brain.find(str(args.get("label") or args.get("node") or ""))
        if not n:
            return "Nothing in the brain has that label."
        nid = str(n["id"])
        near = brain.adj.get(nid, [])
        if name == "get_node":
            keep = {k: v for k, v in n.items() if k in ("id", "label", "source_file", "source_location",
                                                        "file_type", "community", "entity_kind", "aliases")}
            return json.dumps(keep, ensure_ascii=False, indent=2) + "\nJoined to %d things." % len(near)
        rows = ["- %s: %s" % (rel, brain.line(brain.by_id[o])) for o, rel in near[:50]]
        return "\n".join(rows) if rows else "It is not joined to anything yet."
    hops, na, nb = brain.path(str(args.get("source") or ""), str(args.get("target") or ""))
    if hops is None:
        return "Could not find %s in the brain." % ("the first" if not na else "the second")
    if not hops:
        return "Those two are not connected in the brain."
    return "\n".join("%s --%s--> %s" % (brain.by_id[a].get("label"), rel, brain.by_id[b].get("label"))
                     for a, rel, b in hops)


def serve(brain):
    out = sys.stdout
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            msg = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(msg, dict) or "id" not in msg:
            continue  # a notification: nothing to answer
        mid, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}
        resp = {"jsonrpc": "2.0", "id": mid}
        if method == "initialize":
            resp["result"] = {"protocolVersion": params.get("protocolVersion") or "2024-11-05",
                              "capabilities": {"tools": {}},
                              "serverInfo": {"name": "graphify-brain", "version": VERSION}}
        elif method == "ping":
            resp["result"] = {}
        elif method == "tools/list":
            resp["result"] = {"tools": TOOLS}
        elif method == "tools/call":
            try:
                text = call(brain, params.get("name"), params.get("arguments") or {})
                resp["result"] = {"content": [{"type": "text", "text": text}], "isError": False}
            except KeyError:
                resp["error"] = {"code": -32602, "message": "unknown tool %s" % params.get("name")}
            except Exception as e:  # noqa: BLE001
                resp["result"] = {"content": [{"type": "text", "text": "The brain tool hit a problem: %s" % str(e)[:200]}],
                                  "isError": True}
        elif method in ("resources/list", "prompts/list"):
            resp["result"] = {method.split("/")[0]: []}
        else:
            resp["error"] = {"code": -32601, "message": "method not found"}
        out.write(json.dumps(resp, ensure_ascii=False) + "\n")
        out.flush()


def main():
    folder = paths.estate()
    graph = paths.graph_path(folder)
    if "--fallback" not in sys.argv:
        full_server(paths.graphify_python(folder), graph)
    serve(Brain(folder, graph))


if __name__ == "__main__":
    main()
