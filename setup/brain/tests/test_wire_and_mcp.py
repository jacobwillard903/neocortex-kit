#!/usr/bin/env python3
"""Wiring the hooks and the brain tool into Claude Code and Codex settings (kept, merged, twice is a
no-op, off takes out only ours), and the built-in brain server answering over stdio. Runs in a
made-up home; nothing of yours is touched. Standard library only:

    python3 setup/brain/tests/test_wire_and_mcp.py
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

BRAIN = Path(__file__).resolve().parents[1]
MEMORY = BRAIN.parent / "memory.sh"

USER_HOOK = {"hooks": {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": "/usr/local/bin/my-own-hook.sh"}]}],
                       "Stop": [{"hooks": [{"type": "command", "command": "say done"}]}]},
             "model": "whatever-they-chose"}


def digest(paths: list[Path]) -> str:
    h = hashlib.sha256()
    for p in paths:
        h.update(p.read_bytes() if p.exists() else b"-")
    return h.hexdigest()


class Wire(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        (self.home / ".claude").mkdir()
        (self.home / ".codex").mkdir()
        self.settings = self.home / ".claude" / "settings.json"
        self.settings.write_text(json.dumps(USER_HOOK, indent=2))
        self.claude_json = self.home / ".claude.json"
        self.claude_json.write_text(json.dumps({"numStartups": 3, "mcpServers": {"theirs": {"command": "x"}}}))
        self.codex_cfg = self.home / ".codex" / "config.toml"
        self.codex_cfg.write_text('model = "m"\n\n[mcp_servers.theirs]\ncommand = "y"\n')
        self.codex_hooks = self.home / ".codex" / "hooks.json"
        self.files = [self.settings, self.claude_json, self.codex_cfg, self.codex_hooks]
        self.env = dict(os.environ, HOME=str(self.home), NEOCORTEX_HOME=str(self.home / ".neocortex"))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def wire(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["/bin/bash", str(MEMORY), "wire", *args], capture_output=True, text=True,
                              env=self.env, timeout=60)

    def test_on_twice_is_a_no_op_and_keeps_their_hooks(self) -> None:
        self.assertEqual(self.wire("check").returncode, 1)
        self.assertEqual(self.wire("on").returncode, 0)
        first = digest(self.files)
        self.assertEqual(self.wire("on").returncode, 0)
        self.assertEqual(digest(self.files), first, "a second run changed something")
        self.assertEqual(self.wire("check").returncode, 0)
        s = json.loads(self.settings.read_text())
        cmds = [h["command"] for g in s["hooks"]["UserPromptSubmit"] for h in g["hooks"]]
        self.assertIn("/usr/local/bin/my-own-hook.sh", cmds)
        self.assertEqual(sum("neocortex-memory recall" in c for c in cmds), 1)
        self.assertEqual(sum("neocortex-memory cards" in c for c in cmds), 1)
        self.assertEqual(s["model"], "whatever-they-chose")
        self.assertEqual([h["command"] for g in s["hooks"]["Stop"] for h in g["hooks"]], ["say done"])
        cj = json.loads(self.claude_json.read_text())
        self.assertEqual(cj["numStartups"], 3)
        self.assertIn("theirs", cj["mcpServers"])
        self.assertEqual(cj["mcpServers"]["graphify-brain"]["args"][-1], "mcp")
        cx = json.loads(self.codex_hooks.read_text())
        self.assertEqual(len(cx["hooks"]["UserPromptSubmit"]), 2)
        cfg = self.codex_cfg.read_text()
        self.assertIn("[mcp_servers.theirs]", cfg)
        self.assertEqual(cfg.count("[mcp_servers.graphify-brain]"), 1)

    def test_off_takes_out_only_ours(self) -> None:
        self.wire("on", "recall,cards,export,mcp")
        self.assertEqual(self.wire("off", "recall,cards,export,mcp").returncode, 0)
        self.assertEqual(json.loads(self.settings.read_text()), USER_HOOK)
        cj = json.loads(self.claude_json.read_text())
        self.assertEqual(cj, {"numStartups": 3, "mcpServers": {"theirs": {"command": "x"}}})
        self.assertNotIn("graphify-brain", self.codex_cfg.read_text())
        self.assertIn("[mcp_servers.theirs]", self.codex_cfg.read_text())
        self.assertNotIn("neocortex-memory", self.codex_hooks.read_text())

    def test_their_own_brain_server_is_kept(self) -> None:
        self.claude_json.write_text(json.dumps({"mcpServers": {"graphify-brain": {"type": "http", "url": "u"}}}))
        r = self.wire("on", "mcp")
        self.assertIn("kept yours", r.stdout)
        self.assertEqual(json.loads(self.claude_json.read_text())["mcpServers"]["graphify-brain"]["url"], "u")

    def test_no_codex_means_codex_is_skipped(self) -> None:
        for p in (self.codex_cfg, self.codex_hooks):
            if p.exists():
                p.unlink()
        (self.home / ".codex").rmdir()
        self.assertEqual(self.wire("on").returncode, 0)
        st = json.loads(self.wire("status").stdout)
        self.assertEqual(st["recall"], {"claude": True, "codex": None})
        self.assertFalse((self.home / ".codex").exists())
        self.assertEqual(self.wire("check").returncode, 0)


class BrainServer(unittest.TestCase):
    """The built-in server (memory.sh mcp --fallback): initialize, tools/list, query_graph."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.estate = root / "NeoCortex"
        note = "acme/knowledge/2026-01-05-blue-plan.md"
        (self.estate / "acme" / "knowledge").mkdir(parents=True)
        (self.estate / note).write_text("# Acme moved to the Blue plan\n")
        self.graph = {"nodes": [
            {"id": "n1", "label": "Acme moved to the Blue plan", "source_file": note, "source_location": "L1", "file_type": "document"},
            {"id": "n2", "label": "Sam Lee", "source_file": note, "source_location": "L3", "file_type": "document"}],
            "links": [{"source": "n2", "target": "n1", "relation": "decided"}]}
        self.env = dict(os.environ, HOME=str(root), NEOCORTEX_HOME=str(root / ".neocortex"), NEOCORTEX_ESTATE=str(self.estate))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def ask(self, *calls: dict) -> list[dict]:
        msgs = [{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}]
        msgs += [{"jsonrpc": "2.0", "id": i + 2, "method": "tools/call", "params": c} for i, c in enumerate(calls)]
        r = subprocess.run(["/bin/bash", str(MEMORY), "mcp", "--fallback"], input="\n".join(json.dumps(m) for m in msgs) + "\n",
                           capture_output=True, text=True, env=self.env, timeout=60)
        return [json.loads(l) for l in r.stdout.splitlines() if l.strip()]

    def test_no_brain_yet_answers_in_plain_words(self) -> None:
        out = self.ask({"name": "query_graph", "arguments": {"question": "blue plan"}})
        self.assertEqual(out[0]["result"]["serverInfo"]["name"], "graphify-brain")
        self.assertIn("query_graph", [t["name"] for t in out[1]["result"]["tools"]])
        self.assertIn("no brain yet", out[2]["result"]["content"][0]["text"])

    def test_query_graph_and_friends(self) -> None:
        (self.estate / "graphify-out").mkdir()
        (self.estate / "graphify-out" / "graph.json").write_text(json.dumps(self.graph))
        out = self.ask({"name": "query_graph", "arguments": {"question": "what plan is Acme on"}},
                       {"name": "get_neighbors", "arguments": {"label": "Sam Lee"}},
                       {"name": "shortest_path", "arguments": {"source": "Sam Lee", "target": "Blue plan"}},
                       {"name": "graph_stats", "arguments": {}})
        texts = [o["result"]["content"][0]["text"] for o in out[2:]]
        self.assertIn("Acme moved to the Blue plan (acme/knowledge/2026-01-05-blue-plan.md", texts[0])
        self.assertIn("decided: Acme moved to the Blue plan", texts[1])
        self.assertIn("Sam Lee --decided--> Acme moved to the Blue plan", texts[2])
        self.assertIn("Nodes: 2", texts[3])


if __name__ == "__main__":
    unittest.main()
