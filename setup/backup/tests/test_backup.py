#!/usr/bin/env python3
"""The folder backup, against a made-up folder and a local stand-in for the GitHub repository (a bare
git repository), so nothing leaves this computer. The copy carries the notes and none of the secrets,
raw chat notes, built brain or node_modules; a note with a password in it is held back; the person's
own git history and staged files are untouched; a second run with no change pushes nothing new; and
without GitHub the setup says so plainly and stops. Standard library only:

    python3 setup/backup/tests/test_backup.py
"""
from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SETUP = Path(__file__).resolve().parents[2]
BACKUP = SETUP / "backup.sh"
PW = "Zq" + "x9" + "58!kLm"                         # made-up values, built from pieces so no scanner
ENV_LINE = "API_" + "KEY=" + "abc123" + "def456\n"   # mistakes this file for a real secret
PEM = "-----BEGIN " + "PRIVATE " + "KEY-----\nx\n"


def git(*args: str, cwd: Path) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


class Backup(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.home = t / "home"
        self.folder = self.home / "NeoCortex"
        self.remote = t / "remote.git"
        subprocess.run(["git", "init", "-q", "--bare", str(self.remote)], check=True)
        (self.folder / "acme" / "knowledge").mkdir(parents=True)
        (self.folder / "acme" / "knowledge" / "2026-01-05-pricing.md").write_text("# Pricing\n\nBlue plan for wholesale.\n")
        (self.folder / "CLAUDE.md").write_text("# router\n")
        (self.folder / ".env").write_text(ENV_LINE)
        (self.folder / "acme" / "deploy.pem").write_text(PEM)
        (self.folder / "_harvest" / "sessions").mkdir(parents=True)
        (self.folder / "_harvest" / "sessions" / "chat.md").write_text("raw chat\n")
        (self.folder / "graphify-out").mkdir()
        (self.folder / "graphify-out" / "graph.json").write_text("{}\n")
        (self.folder / "tools" / "node_modules" / "x").mkdir(parents=True)
        (self.folder / "tools" / "node_modules" / "x" / "index.js").write_text("1\n")
        (self.folder / "personal" / "knowledge").mkdir(parents=True)
        (self.folder / "personal" / "knowledge" / "2026-01-06-alarm.md").write_text("The alarm password is %s for the shop.\n" % PW)
        git("init", "-q", "-b", "main", cwd=self.folder)
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "mine", cwd=self.folder)
        (self.folder / "staged.md").write_text("staged by the person\n")
        git("add", "staged.md", cwd=self.folder)
        self.env = {k: v for k, v in os.environ.items() if k not in ("GH_TOKEN", "GITHUB_TOKEN")}
        self.env.update(HOME=str(self.home), NEOCORTEX_HOME=str(self.home / ".neocortex"),
                        NEOCORTEX_ESTATE=str(self.folder), NEOCORTEX_BACKUP_REMOTE=str(self.remote),
                        NEOCORTEX_NO_LAUNCHD="1", NEOCORTEX_BACKUP_LABEL="com.neocortex.test-backup",
                        NEOCORTEX_GH=str(t / "no-gh-here"))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def backup(self, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
        return subprocess.run(["/bin/bash", str(BACKUP), *args], capture_output=True, text=True,
                              env=dict(self.env, **(env or {})), timeout=120)

    def copied(self) -> set:
        return set(git("ls-tree", "-r", "--name-only", "main", cwd=self.remote).split())

    def test_copy_carries_notes_and_no_secrets(self) -> None:
        head_before = git("rev-parse", "HEAD", cwd=self.folder)
        p = self.backup("--setup")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        files = self.copied()
        self.assertIn("acme/knowledge/2026-01-05-pricing.md", files)
        self.assertIn("CLAUDE.md", files)
        self.assertIn("staged.md", files)
        for never in (".env", "acme/deploy.pem", "_harvest/sessions/chat.md", "graphify-out/graph.json",
                      "tools/node_modules/x/index.js"):
            self.assertNotIn(never, files)
        self.assertNotIn("personal/knowledge/2026-01-06-alarm.md", files, "a note with a password was copied")
        log = (self.home / ".neocortex" / "logs" / "backup.log").read_text()
        self.assertIn("held back personal/knowledge/2026-01-06-alarm.md", log)
        # The person's own git is untouched: same HEAD, their staged file still staged, nothing else staged.
        self.assertEqual(head_before, git("rev-parse", "HEAD", cwd=self.folder))
        self.assertEqual(git("diff", "--cached", "--name-only", cwd=self.folder).split(), ["staged.md"])

    def test_second_run_pushes_nothing_new_then_a_change_goes(self) -> None:
        self.assertEqual(self.backup("--setup").returncode, 0)
        first = git("rev-parse", "main", cwd=self.remote)
        p = self.backup("--run")
        self.assertIn("Nothing changed", p.stdout)
        self.assertEqual(first, git("rev-parse", "main", cwd=self.remote))
        (self.folder / "acme" / "knowledge" / "2026-01-07-new.md").write_text("# New\n")
        self.assertEqual(self.backup("--run").returncode, 0)
        self.assertIn("acme/knowledge/2026-01-07-new.md", self.copied())
        self.assertNotEqual(first, git("rev-parse", "main", cwd=self.remote))

    def test_without_github_it_says_so_and_stops(self) -> None:
        env = {"NEOCORTEX_BACKUP_REMOTE": ""}
        p = self.backup("--setup", env=env)
        self.assertEqual(p.returncode, 4)
        self.assertIn("GitHub is not set up on this Mac", p.stdout)
        self.assertEqual(git("rev-list", "--all", cwd=self.remote).strip(), "")

    def test_daily_job_on_and_off(self) -> None:
        self.assertEqual(self.backup("--daily", "status").stdout.splitlines()[0], "off")
        self.backup("--setup")
        self.assertEqual(self.backup("--daily", "on").returncode, 0)
        if os.uname().sysname == "Darwin":
            plist = self.home / "Library" / "LaunchAgents" / "com.neocortex.test-backup.plist"
            self.assertTrue(plist.exists())
            self.assertTrue(self.backup("--daily", "status").stdout.startswith("on"))
            self.assertEqual(self.backup("--daily", "off").returncode, 0)
            self.assertFalse(plist.exists())


if __name__ == "__main__":
    unittest.main()
