#!/usr/bin/env python3
"""The two prompt hooks and the chat saver, run the way the agent apps run them (a JSON payload on
stdin, through memory.sh), in a made-up home and NeoCortex folder. Standard library only:

    python3 setup/brain/tests/test_hooks.py
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

BRAIN = Path(__file__).resolve().parents[1]
MEMORY = BRAIN.parent / "memory.sh"
KIT = BRAIN.parents[1]
TEMPLATE_RULES = KIT / "template" / "system" / "references"

# Built in pieces so no line of this file is itself shaped like a secret.
FAKE_PASSWORD = "Qz" + "x7" + "41!"
FAKE_KEY = "sk-" + "ant-" + "api03" + "-" + "B2" * 12


class HookTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.home = root / "home"
        self.estate = root / "home" / "NeoCortex"
        self.nc_home = self.home / ".neocortex"
        for area in ("acme", "system", "general"):
            (self.estate / area / "knowledge").mkdir(parents=True)
            (self.estate / area / "CONTEXT.md").write_text(f"# {area}\n", encoding="utf-8")
        shutil.copytree(TEMPLATE_RULES, self.estate / "system" / "references")
        (self.estate / "manifest.json").write_text(json.dumps({"domainFolders": ["acme", "system", "general"]}))
        self.env = dict(os.environ, HOME=str(self.home), NEOCORTEX_HOME=str(self.nc_home),
                        NEOCORTEX_ESTATE=str(self.estate))
        self.env.pop("NEOCORTEX_DISTILL_RUN", None)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_hook(self, sub: str, payload) -> subprocess.CompletedProcess:
        data = payload if isinstance(payload, str) else json.dumps(payload)
        return subprocess.run(["/bin/bash", str(MEMORY), sub], input=data, capture_output=True, text=True,
                              env=self.env, timeout=60)

    # ---- rule cards

    def test_card_fires_on_its_trigger_words(self) -> None:
        r = self.run_hook("cards", {"prompt": "remember this for next time: invoices go out on Fridays"})
        self.assertEqual(r.returncode, 0)
        ctx = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertTrue(ctx.startswith("Rules for this task: Filing:"), ctx)
        self.assertIn("system/references/working-rules/", ctx)

    def test_card_matches_at_word_start_only(self) -> None:
        (self.estate / "system" / "references" / "rule-cards.md").write_text(
            "- kw: ui | UI rule.\n- kw: calendar | Calendar rule.\n", encoding="utf-8")
        self.assertEqual(self.run_hook("cards", {"prompt": "build the thing"}).stdout, "")
        out = self.run_hook("cards", {"prompt": "check my calendars please"}).stdout
        self.assertIn("Calendar rule.", out)

    def test_no_card_for_unrelated_prompt_or_agent_notice(self) -> None:
        self.assertEqual(self.run_hook("cards", {"prompt": "what is the weather like"}).stdout, "")
        self.assertEqual(self.run_hook("cards", {"prompt": "<task-notification> remember this rule"}).stdout, "")

    def test_cards_fail_open(self) -> None:
        for bad in ("", "not json", "[1,2]", json.dumps({"prompt": 5})):
            r = self.run_hook("cards", bad)
            self.assertEqual((r.returncode, r.stdout), (0, ""))
        (self.estate / "system" / "references" / "rule-cards.md").unlink()
        r = self.run_hook("cards", {"prompt": "remember this rule"})
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_card_from_the_last_turns(self) -> None:
        tr = self.home / "t.jsonl"
        tr.write_text(json.dumps({"type": "user", "message": {"role": "user", "content": "please remember this rule"}}) + "\n")
        out = self.run_hook("cards", {"prompt": "ok go", "transcript_path": str(tr)}).stdout
        self.assertIn("Filing:", out)

    # ---- recall

    def test_recall_fails_open_without_a_brain(self) -> None:
        r = self.run_hook("recall", {"prompt": "what did we decide about acme pricing"})
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        r = self.run_hook("recall", "garbage")
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_recall_names_a_matching_note(self) -> None:
        note = "acme/knowledge/2026-01-05-pricing-decision.md"
        (self.estate / note).write_text("# Acme pricing decision\n", encoding="utf-8")
        out = self.estate / "graphify-out"
        out.mkdir()
        (out / "graph.json").write_text(json.dumps({"nodes": [
            {"id": "n1", "label": "Acme pricing decision", "source_file": note, "source_location": "L1",
             "file_type": "document"}], "links": []}))
        r = self.run_hook("recall", {"prompt": "what did we decide about Acme pricing?", "cwd": str(self.estate)})
        self.assertEqual(r.returncode, 0)
        ctx = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertTrue(ctx.startswith("[Recall]\n- Acme pricing decision (" + note + ")"), ctx)
        self.assertEqual(self.run_hook("recall", {"prompt": "go ahead"}).stdout, "")

    # ---- the chat saver

    def claude_transcript(self) -> Path:
        tr = self.home / ".claude" / "projects" / "x" / "abcdef12-0000.jsonl"
        tr.parent.mkdir(parents=True)
        rows = [
            {"type": "user", "timestamp": "2026-01-05T10:00:00Z",
             "message": {"role": "user", "content": f"the router password is {FAKE_PASSWORD} and we picked plan B"}},
            {"type": "assistant", "timestamp": "2026-01-05T10:00:05Z",
             "message": {"role": "assistant", "content": [{"type": "text", "text": "Noted: plan B for Acme."},
                                                           {"type": "tool_use", "name": "Bash", "input": {}}]}},
            {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "content": "x"}]}},
        ]
        tr.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
        return tr

    def test_export_saves_a_masked_chat(self) -> None:
        tr = self.claude_transcript()
        r = self.run_hook("export", {"session_id": "abcdef12-0000", "transcript_path": str(tr), "cwd": str(self.estate / "acme")})
        self.assertEqual(r.returncode, 0)
        files = list((self.estate / "_harvest" / "sessions").glob("claude-session-*-abcdef12.md"))
        self.assertEqual(len(files), 1)
        text = files[0].read_text(encoding="utf-8")
        self.assertNotIn(FAKE_PASSWORD, text)
        self.assertIn("[redacted-secret]", text)
        self.assertIn("**Agent** (", text)
        self.assertIn("Noted: plan B for Acme.", text)
        self.assertNotIn("tool_result", text)

    def test_export_reads_codex_sessions(self) -> None:
        tr = self.home / ".codex" / "sessions" / "rollout-2026-01-05-xyz.jsonl"
        tr.parent.mkdir(parents=True)
        rows = [{"type": "session_meta", "payload": {"id": "c0dex"}},
                {"type": "response_item", "payload": {"type": "message", "role": "developer", "content": [{"type": "input_text", "text": "sys"}]}},
                {"type": "response_item", "payload": {"type": "message", "role": "user", "content": [{"type": "input_text", "text": "We hired Dana for Acme support."}]}},
                {"type": "response_item", "payload": {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": "Got it."}]}}]
        tr.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
        self.run_hook("export", {"session_id": "c0dex123", "transcript_path": str(tr), "cwd": str(self.estate)})
        text = next((self.estate / "_harvest" / "sessions").glob("codex-session-*.md")).read_text()
        self.assertIn("We hired Dana", text)
        self.assertNotIn("sys", text.split("\n", 1)[1])

    def test_export_skips_chats_outside_the_folder_and_headless_runs(self) -> None:
        tr = self.claude_transcript()
        self.run_hook("export", {"session_id": "a", "transcript_path": str(tr), "cwd": str(self.home)})
        self.env["NEOCORTEX_DISTILL_RUN"] = "1"
        self.run_hook("export", {"session_id": "b", "transcript_path": str(tr), "cwd": str(self.estate)})
        self.assertFalse((self.estate / "_harvest").exists())


if __name__ == "__main__":
    unittest.main()
