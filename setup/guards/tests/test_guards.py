#!/usr/bin/env python3
"""The guards, run the way the agent apps run them (through guards.sh, a JSON payload on stdin), in a
made-up home. Each gate denies its bad call and lets a normal one through; a broken gate fails open;
the reply check sends a long last line back and passes a short one; the reply rules come back after a
chat is shortened; the ask gate blocks a needless question; the status line reads its payload.
Standard library only:

    python3 setup/guards/tests/test_guards.py

The bad calls are built from pieces (H, MSG, MAIL below), so a guard on the machine that edits this
file does not refuse the file itself.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

GUARDS_DIR = Path(__file__).resolve().parents[1]
SETUP = GUARDS_DIR.parent
GUARDS = SETUP / "guards.sh"
CONTRACT = SETUP.parent / "template" / "system" / "references" / "reply-contract.md"
H = "hai" + "ku"                       # the banned model's name
MSG = 'application "Mess' + 'ages"'    # the Messages app, as AppleScript names it
MAIL = 'application "Ma' + 'il"'
ACT = "acti" + "vate"                 # the focus gate's words, built the same way
KEYS = "key" + "stroke"
CLI = "cli" + "click"
PAG = "pyauto" + "gui"


def bash(cmd: str) -> dict:
    return {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": cmd}}


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.nc = self.home / ".neocortex"
        self.env = {k: v for k, v in os.environ.items() if k not in ("T3CODE_HOME", "CLAUDE_CODE_ENTRYPOINT",
                                                                     "NEOCORTEX_REPLY_LINT", "CLAUDECODE")}
        self.env.update(HOME=str(self.home), NEOCORTEX_HOME=str(self.nc), NEOCORTEX_FOCUS_GATE="on",
                        NEOCORTEX_ESTATE=str(self.home / "NeoCortex"))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_guard(self, sub: str, payload, *args: str, env: dict | None = None, script: Path = GUARDS):
        data = payload if isinstance(payload, str) else json.dumps(payload)
        return subprocess.run(["/bin/bash", str(script), sub, *args], input=data, capture_output=True, text=True,
                              env=dict(self.env, **(env or {})), timeout=30)

    def denied(self, payload, *args: str, **kw) -> str:
        p = self.run_guard("gates", payload, *args, **kw)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertTrue(p.stdout.strip(), "expected a deny, got nothing for %s" % json.dumps(payload)[:200])
        d = json.loads(p.stdout)
        self.assertEqual(d["hookSpecificOutput"]["permissionDecision"], "deny")
        return d["hookSpecificOutput"]["permissionDecisionReason"]

    def allowed(self, payload, *args: str, **kw) -> None:
        p = self.run_guard("gates", payload, *args, **kw)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.strip(), "", "expected no deny for %s" % json.dumps(payload)[:200])


class Gates(Base):
    def test_message_gate(self) -> None:
        r = self.denied(bash("""osascript -e 'tell %s to send "hi" to buddy "+15550100"'""" % MSG))
        self.assertIn("message gate", r)
        self.denied(bash("open s" + "ms:+15550100"), env={"NEOCORTEX_FOCUS_GATE": "off"})
        self.denied(bash("""osascript -e 'tell %s to send (make new outgoing message)'""" % MAIL))
        self.denied({"tool_name": "Write", "tool_input": {"file_path": "/x/send.applescript",
                     "content": 'tell %s\nsend "hi" to buddy "x"\nend tell' % MSG}})
        self.allowed(bash("""osascript -e 'tell %s to get unread count of inbox'""" % MAIL))
        self.allowed({"tool_name": "Write", "tool_input": {"file_path": "/x/notes.md",
                      "content": "never tell %s to send anything" % MSG}})
        self.allowed(bash("""osascript -e 'tell %s to send "on my way" to buddy "Sam"'  # message-gate: ok""" % MSG))

    def test_open_gate(self) -> None:
        r = self.denied(bash("open ~/Desktop/report.pdf"), env={"NEOCORTEX_FOCUS_GATE": "off"})
        self.assertIn("open gate", r)
        self.assertIn("absolute path", r)
        r = self.denied(bash("open report.pdf"), env={"NEOCORTEX_FOCUS_GATE": "off", "T3CODE_HOME": "/x"})
        self.assertIn("T3", r)
        self.allowed(bash("open -a Calculator"), env={"NEOCORTEX_FOCUS_GATE": "off"})
        self.allowed(bash("git commit -m 'open the report later'"))
        self.allowed(bash("open -g ~/Desktop/report.pdf  # open-gate: ok"))

    def test_focus_gate(self) -> None:
        r = self.denied(bash("""osascript -e 'tell application "Finder" to %s'""" % ACT))
        self.assertIn("focus gate", r)
        self.denied(bash(CLI + " c:100,200"))
        self.denied(bash("""osascript -e 'tell application "System Events" to %s "v" using command down'""" % KEYS))
        self.denied(bash("open -a Calculator"))
        self.denied(bash("python3 -c 'import %s; %s.click(10, 10)'" % (PAG, PAG)))
        self.allowed(bash("""osascript -e 'tell application "Finder" to get name of every window'"""))
        self.allowed(bash("open -g -a Calculator"))
        self.allowed(bash("screencapture -x /tmp/shot.png"))
        self.allowed(bash("grep -rn %s src/" % ACT))
        # Off a Mac (or switched off) the gate stands aside.
        self.allowed(bash("""osascript -e 'tell application "Finder" to %s'""" % ACT), env={"NEOCORTEX_FOCUS_GATE": "off"})

    def test_model_gate(self) -> None:
        r = self.denied({"tool_name": "Agent", "tool_input": {"model": H, "prompt": "x"}})
        self.assertIn("model gate", r)
        self.denied({"tool_name": "Write", "tool_input": {"file_path": "/x/job.py", "content": 'MODEL = "claude-%s-5-5"\n' % H}})
        self.denied(bash("claude -p 'sum it up' --model " + H))
        self.denied({"tool_name": "mcp__t3-code__delegate_task", "tool_input": {"target": {"model": "claude-%s-5-5" % H}}})
        self.allowed({"tool_name": "Agent", "tool_input": {"model": "sonnet", "prompt": "x"}})
        self.allowed({"tool_name": "Write", "tool_input": {"file_path": "/x/notes.md", "content": "we never use " + H}})
        self.allowed(bash("claude -p 'sum it up' --model sonnet"))

    def test_codex_shapes(self) -> None:
        self.denied({"tool_name": "shell", "tool_input": {"command": ["bash", "-lc",
                     """osascript -e 'tell %s to send "x" to buddy "y"'""" % MSG]}}, "--codex")
        self.denied({"tool_name": "apply_patch", "tool_input": {"input": "*** Begin Patch\n*** Add File: job.py\n"
                     "+MODEL = 'claude-%s-5-5'\n*** End Patch" % H}}, "--codex")
        self.allowed({"tool_name": "shell", "tool_input": {"command": ["bash", "-lc", "ls -la"]}}, "--codex")

    def test_switch_a_gate_off(self) -> None:
        act = bash("""osascript -e 'tell application "Finder" to %s'""" % ACT)
        self.denied(act)
        p = subprocess.run(["/bin/bash", str(GUARDS), "switch", "focus", "off"], capture_output=True, text=True, env=self.env)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.allowed(act)
        self.denied(bash("""osascript -e 'tell %s to send "x" to buddy "y"'""" % MSG))
        subprocess.run(["/bin/bash", str(GUARDS), "switch", "focus", "on"], capture_output=True, text=True, env=self.env)
        self.denied(act)

    def test_fail_open(self) -> None:
        for junk in ("", "not json", "{", json.dumps({"tool_name": "Bash", "tool_input": "open x"})):
            p = self.run_guard("gates", junk)
            self.assertEqual(p.returncode, 0)
        # A broken gate file: the other gates still work, and nothing crashes.
        copy = self.home / "kit-setup"
        shutil.copytree(SETUP, copy, ignore=shutil.ignore_patterns("tests", "__pycache__"))
        (copy / "guards" / "focus_gate.py").write_text("this is not python (\n")
        p = self.run_guard("gates", bash("""osascript -e 'tell application "Finder" to %s'""" % ACT), script=copy / "guards.sh")
        self.assertEqual((p.returncode, p.stdout.strip()), (0, ""))
        p = self.run_guard("gates", bash("""osascript -e 'tell %s to send "x" to buddy "y"'""" % MSG),
                           script=copy / "guards.sh")
        self.assertIn("message gate", p.stdout)
        # The whole Python side broken: still exit 0, nothing printed.
        (copy / "guards" / "gates.py").write_text("raise SystemExit(3)\n")
        p = self.run_guard("gates", bash(CLI + " c:1,1"), script=copy / "guards.sh")
        self.assertEqual((p.returncode, p.stdout.strip()), (0, ""))


class Ask(Base):
    def ask(self, question: str, options: list):
        payload = {"tool_name": "AskUserQuestion", "tool_input": {"questions": [
            {"question": question, "header": "Q", "options": [{"label": o, "description": ""} for o in options],
             "multiSelect": False}]}}
        p = self.run_guard("ask", payload)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)["hookSpecificOutput"]

    def test_needless_question_is_blocked(self) -> None:
        d = self.ask("Should I go ahead and run the tests?", ["Yes", "No"])
        self.assertEqual(d["permissionDecision"], "deny")
        self.assertIn("reversible", d["permissionDecisionReason"])
        d = self.ask("Want me to clean up the old drafts folder now?", ["Go ahead", "Not yet"])
        self.assertEqual(d["permissionDecision"], "deny")

    def test_asking_for_a_secret_is_blocked(self) -> None:
        d = self.ask("Can you paste your GitHub token here so I can push?", ["I'll paste it", "Skip"])
        self.assertEqual(d["permissionDecision"], "deny")
        self.assertIn("password", d["permissionDecisionReason"])

    def test_real_questions_pass_with_a_reminder(self) -> None:
        for q, opts in (("Which layout do you want for the home page?", ["Grid of cards", "One long list"]),
                        ("Should I buy the $12 a month plan for the domain?", ["Yes", "No"]),
                        ("Should I delete the 40 old files? This cannot be undone.", ["Yes", "No"]),
                        ("The page is open: sign in yourself there, then pick Done.", ["Done", "Skip"])):
            d = self.ask(q, opts)
            self.assertEqual(d["permissionDecision"], "allow", q)
            self.assertIn("four kinds", d["additionalContext"])

    def test_other_tools_pass_silently(self) -> None:
        p = self.run_guard("ask", {"tool_name": "Read", "tool_input": {"file_path": "/x"}})
        self.assertEqual((p.returncode, p.stdout.strip()), (0, ""))


class Lint(Base):
    T3 = {"CLAUDE_CODE_ENTRYPOINT": "t3-code"}
    LONG = ("I looked at every file in the folder and fixed the three broken links in the notes about the "
            "spring plan and the budget, and the checker now passes on all of them without any warnings left.")

    def lint(self, text: str, env: dict | None = None, **extra):
        payload = dict({"hook_event_name": "Stop", "session_id": "test", "last_assistant_message": text,
                        "stop_hook_active": False}, **extra)
        return self.run_guard("lint", payload, env=dict(self.T3, **(env or {})))

    def test_long_last_line_goes_back_once(self) -> None:
        p = self.lint("Checked the notes.\n" + self.LONG)
        self.assertEqual(p.returncode, 2)
        self.assertIn("Last line", p.stderr)
        p = self.lint("Checked the notes.\n" + self.LONG, stop_hook_active=True)
        self.assertEqual(p.returncode, 0)

    def test_short_last_line_passes(self) -> None:
        p = self.lint(self.LONG + "\n\nFixed 3 broken links; the checker passes. Nothing needed from you.")
        self.assertEqual((p.returncode, p.stderr), (0, ""))

    def test_question_or_list_last_line_goes_back(self) -> None:
        self.assertEqual(self.lint("All set.\nDo you want anything else?").returncode, 2)
        self.assertEqual(self.lint("Here:\n- [notes](https://example.com)").returncode, 2)

    def test_modes_and_headless(self) -> None:
        self.assertEqual(self.lint(self.LONG, env={"NEOCORTEX_REPLY_LINT": "log"}).returncode, 0)
        log = (self.nc / "logs" / "reply-lint.log").read_text()
        self.assertIn("Last line", log)
        self.assertEqual(self.lint(self.LONG, env={"NEOCORTEX_REPLY_LINT": "off"}).returncode, 0)
        # A night job's reply (no terminal, not T3) is data, not a chat: never checked.
        self.assertEqual(self.lint(self.LONG, env={"CLAUDE_CODE_ENTRYPOINT": "sdk-cli"}).returncode, 0)
        subprocess.run(["/bin/bash", str(GUARDS), "lint-mode", "off"], capture_output=True, env=self.env)
        self.assertEqual(self.lint(self.LONG).returncode, 0)

    def test_fail_open(self) -> None:
        for junk in ("", "not json", "[]"):
            p = self.run_guard("lint", junk, env=self.T3)
            self.assertEqual(p.returncode, 0)


class Reinject(Base):
    def test_prints_the_kit_contract_after_compact(self) -> None:
        p = self.run_guard("reinject", {"hook_event_name": "SessionStart", "source": "compact"})
        self.assertEqual(p.returncode, 0)
        self.assertTrue(p.stdout.startswith("[Reply rules, put back"))
        self.assertIn("The last line is the reply.", p.stdout)
        self.assertNotIn("# Reply rules", p.stdout)   # only the part below the line

    def test_prefers_the_folder_copy(self) -> None:
        f = self.home / "NeoCortex" / "system" / "references" / "reply-contract.md"
        f.parent.mkdir(parents=True)
        f.write_text("# mine\n\n---\n\nMy own rule: answer in one word.\n")
        p = self.run_guard("reinject", {})
        self.assertIn("My own rule", p.stdout)
        self.assertNotIn("The last line is the reply.", p.stdout)

    def test_contract_is_generic(self) -> None:
        text = CONTRACT.read_text()
        self.assertIn("The last line is the reply.", text)
        for word in ("Studio", "estate", "T3 door"):
            self.assertNotIn(word, text)


class StatusLine(Base):
    def test_reads_the_payload(self) -> None:
        payload = {"model": {"display_name": "Opus 5.5 (1M context)"}, "context_window": {"used_percentage": 41.6},
                   "rate_limits": {"five_hour": {"used_percentage": 12.2}}}
        p = self.run_guard("statusline", payload)
        self.assertEqual(p.stdout, "Opus 5.5 | chat 42% full | 5h: 12%")
        p = self.run_guard("statusline", "garbage")
        self.assertEqual(p.returncode, 0)


if __name__ == "__main__":
    unittest.main()
