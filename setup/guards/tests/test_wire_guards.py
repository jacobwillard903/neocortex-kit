#!/usr/bin/env python3
"""Wiring the guards and the settings defaults into Claude Code and Codex, through the kit's one
settings merger (brain/wire.py): the person's own hooks and settings are kept, a value they already set
is never changed, twice is a no-op, off takes out only ours, and Codex gets each hook its events allow.
Runs in a made-up home. Standard library only:

    python3 setup/guards/tests/test_wire_guards.py
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SETUP = Path(__file__).resolve().parents[2]
GUARDS = SETUP / "guards.sh"
HOOKS = "gates,ask,lint,reinject"
DEFAULTS = "env,style,statusline,skills"

THEIRS = {
    "hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "/usr/local/bin/my-guard.sh"}]}],
              "Stop": [{"hooks": [{"type": "command", "command": "say done"}]}]},
    "env": {"ENABLE_TOOL_SEARCH": "false", "MY_OWN": "1"},
    "skillOverrides": {"brag": "on"},
    "model": "whatever-they-chose",
}


def digest(paths) -> str:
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
        self.settings.write_text(json.dumps(THEIRS, indent=2))
        self.codex_hooks = self.home / ".codex" / "hooks.json"
        self.codex_hooks.write_text(json.dumps({"hooks": {"Stop": [{"matcher": "", "hooks": [
            {"type": "command", "command": "echo my-codex-stop"}]}]}}))
        self.style = self.home / ".claude" / "output-styles" / "plain-words.md"
        self.files = [self.settings, self.codex_hooks, self.style, self.home / ".neocortex" / "wired.json"]
        self.env = dict(os.environ, HOME=str(self.home), NEOCORTEX_HOME=str(self.home / ".neocortex"))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def wire(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["/bin/bash", str(GUARDS), "wire", *args], capture_output=True, text=True,
                              env=self.env, timeout=60)

    def claude(self) -> dict:
        return json.loads(self.settings.read_text())

    def test_on_twice_keeps_theirs_and_changes_nothing(self) -> None:
        self.assertEqual(self.wire("check", HOOKS + "," + DEFAULTS).returncode, 1)
        self.assertEqual(self.wire("on", HOOKS + "," + DEFAULTS).returncode, 0)
        first = digest(self.files)
        self.assertEqual(self.wire("on", HOOKS + "," + DEFAULTS).returncode, 0)
        self.assertEqual(first, digest(self.files), "a second run changed a file")
        self.assertEqual(self.wire("check", HOOKS + "," + DEFAULTS).returncode, 0)
        s = self.claude()
        # Their hooks and settings are kept; their own values win.
        text = json.dumps(s)
        self.assertIn("/usr/local/bin/my-guard.sh", text)
        self.assertIn("say done", text)
        self.assertEqual(s["model"], "whatever-they-chose")
        self.assertEqual(s["env"]["ENABLE_TOOL_SEARCH"], "false")
        self.assertEqual(s["env"]["MY_OWN"], "1")
        self.assertEqual(s["skillOverrides"]["brag"], "on")
        # Ours landed.
        self.assertEqual(s["env"]["CLAUDE_CODE_DISABLE_AUTO_MEMORY"], "1")
        self.assertNotIn("hai" + "ku", s["env"]["ANTHROPIC_DEFAULT_HAIKU_MODEL"])
        self.assertEqual(s["skillOverrides"]["hyperframes"], "name-only")
        self.assertNotIn("welcome", s["skillOverrides"])
        self.assertEqual(s["skillListingMaxDescChars"], 120)
        self.assertEqual(s["outputStyle"], "Plain words")
        self.assertTrue(self.style.read_text().startswith("---\nname: Plain words"))
        self.assertIn("neocortex-guards statusline", s["statusLine"]["command"])
        pre = s["hooks"]["PreToolUse"]
        self.assertTrue(any(g.get("matcher") == "AskUserQuestion" and "neocortex-guards ask" in json.dumps(g) for g in pre))
        self.assertTrue(any("Bash|Write" in (g.get("matcher") or "") and "neocortex-guards gates" in json.dumps(g) for g in pre))
        self.assertTrue(any(g.get("matcher") == "compact" for g in s["hooks"]["SessionStart"]))
        self.assertIn("neocortex-guards lint", json.dumps(s["hooks"]["Stop"]))
        # Codex: the gates with --codex (the ask gate rides in it), the reply check, PostCompact; no ask entry.
        c = json.loads(self.codex_hooks.read_text())
        self.assertIn("neocortex-guards gates --codex", json.dumps(c["hooks"]["PreToolUse"]))
        self.assertIn("neocortex-guards lint", json.dumps(c["hooks"]["Stop"]))
        self.assertIn("echo my-codex-stop", json.dumps(c["hooks"]["Stop"]))
        self.assertIn("neocortex-guards reinject", json.dumps(c["hooks"]["PostCompact"]))
        self.assertNotIn("neocortex-guards ask", json.dumps(c))
        st = json.loads(self.wire("status", HOOKS + "," + DEFAULTS).stdout)
        self.assertIsNone(st["ask"]["codex"])
        self.assertIsNone(st["style"]["codex"])

    def test_their_own_style_and_status_line_win(self) -> None:
        s = self.claude()
        s["outputStyle"] = "Explanatory"
        s["statusLine"] = {"type": "command", "command": "~/my-line.sh"}
        self.settings.write_text(json.dumps(s))
        self.assertEqual(self.wire("on", DEFAULTS).returncode, 0)
        s = self.claude()
        self.assertEqual(s["outputStyle"], "Explanatory")
        self.assertEqual(s["statusLine"]["command"], "~/my-line.sh")
        self.assertTrue(self.style.exists())   # the style is there to pick, not forced
        self.assertEqual(self.wire("check", DEFAULTS).returncode, 0)

    def test_off_takes_out_only_ours(self) -> None:
        self.wire("on", HOOKS + "," + DEFAULTS)
        self.assertEqual(self.wire("off", HOOKS + "," + DEFAULTS).returncode, 0)
        s = self.claude()
        self.assertEqual(s["hooks"], THEIRS["hooks"])
        self.assertEqual(s["env"], THEIRS["env"])
        self.assertEqual(s["skillOverrides"], THEIRS["skillOverrides"])
        self.assertNotIn("skillListingMaxDescChars", s)
        self.assertNotIn("outputStyle", s)
        self.assertNotIn("statusLine", s)
        self.assertFalse(self.style.exists())
        c = json.loads(self.codex_hooks.read_text())
        self.assertNotIn("neocortex-guards", json.dumps(c))
        self.assertIn("echo my-codex-stop", json.dumps(c))

    def test_memory_and_guards_share_the_merger(self) -> None:
        mem = SETUP / "memory.sh"
        subprocess.run(["/bin/bash", str(mem), "wire", "on"], capture_output=True, env=self.env, check=True)
        self.wire("on", HOOKS)
        subprocess.run(["/bin/bash", str(mem), "wire", "off"], capture_output=True, env=self.env, check=True)
        self.assertEqual(self.wire("check", HOOKS).returncode, 0, "taking memory out took a guard out")
        self.assertNotIn("neocortex-memory", json.dumps(self.claude()))

    def test_no_codex_folder_means_codex_untouched(self) -> None:
        for f in (self.home / ".codex").iterdir():
            f.unlink()
        (self.home / ".codex").rmdir()
        self.assertEqual(self.wire("on", HOOKS).returncode, 0)
        self.assertFalse((self.home / ".codex").exists())
        self.assertEqual(self.wire("check", HOOKS).returncode, 0)


if __name__ == "__main__":
    unittest.main()
