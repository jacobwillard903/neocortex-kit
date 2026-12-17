#!/usr/bin/env python3
"""The distiller: its backlog accounting, its secret masking, and one whole run from raw chat notes to
a dated note in the right area. The model is a stand-in command (NEOCORTEX_DISTILL_CMD), so no AI
usage is spent. Standard library only:

    python3 setup/brain/tests/test_distill.py

The fake secrets are built from pieces at run time, so no line of this file is itself shaped like one.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

BRAIN = Path(__file__).resolve().parents[1]
MEMORY = BRAIN.parent / "memory.sh"
SPEC = importlib.util.spec_from_file_location("distill", BRAIN / "distill.py")
distill = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(distill)

PROSE_VALUE = "Xx" + "x23" + "!"
PROSE_LINE = " ".join(["the shop login", "pass" + "word", PROSE_VALUE, "was set on both tills"])
KEY_VALUE = "sk-" + "ant-" + "api03" + "-" + "A1" * 12
KEY_LINE = "the sync runs on " + KEY_VALUE + " until the plan changes"
PIN_VALUE = "43" + "21"
PIN_LINE = " ".join(["the alarm", "P" + "IN", "was changed to", PIN_VALUE, "last week"])
CLEAN_LINE = "Sam moved the Acme pager to a new line on 2026-08-20."
CLEAN_KEYWORD_LINE = "The token budget for the import is 200,000 per night."
FAKES = (PROSE_VALUE, KEY_VALUE, PIN_VALUE)


class Backlog(unittest.TestCase):
    """Files past the payload cap stay queued: a backlog is never marked done unread."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def make(self, name: str, size: int) -> str:
        p = self.root / name
        p.write_text("word " * (size // 5), encoding="utf-8")
        return str(p)

    def test_files_past_the_cap_are_not_consumed(self) -> None:
        # Each file is cut to PER_FILE_CHAR_CAP, so enough of them overflow TOTAL_CHAR_CAP and the
        # rest must stay in the backlog.
        per = distill.PER_FILE_CHAR_CAP
        count = (distill.TOTAL_CHAR_CAP // per) + 3
        files = [self.make(f"big-{i:03d}.md", per + 500) for i in range(count)]
        payload, kept, total, consumed = distill.build_payload(files)
        self.assertTrue(payload.strip())
        self.assertLess(len(consumed), len(files), "the cap must leave something for the next run")
        self.assertEqual(kept, len(consumed))
        self.assertLessEqual(total, distill.TOTAL_CHAR_CAP + count * 20)
        deferred = set(files) - set(consumed)
        processed = [p for p in files if p not in deferred]
        self.assertEqual(set(processed), set(consumed))

    def test_stubs_are_consumed_so_they_do_not_reprocess_forever(self) -> None:
        stub = self.make("stub.md", distill.MIN_CHARS // 4)
        real = self.make("real.md", distill.MIN_CHARS * 4)
        payload, kept, _, consumed = distill.build_payload([stub, real])
        self.assertEqual(kept, 1)
        self.assertIn(stub, consumed)
        self.assertIn("real.md", payload)
        self.assertNotIn("stub.md", payload)

    def test_everything_fits_means_everything_consumed(self) -> None:
        files = [self.make(f"s-{i}.md", distill.MIN_CHARS * 3) for i in range(4)]
        _, kept, _, consumed = distill.build_payload(files)
        self.assertEqual(kept, 4)
        self.assertEqual(set(consumed), set(files))

    def test_newest_first(self) -> None:
        old = self.root / "sessions"
        old.mkdir()
        for n in ("claude-session-2026-01-01-a.md", "claude-session-2026-03-01-b.md"):
            (old / n).write_text("x")
        saved = distill.harvest
        distill.harvest = lambda: str(self.root)
        try:
            names = [os.path.basename(p) for p in distill.gather_inputs()]
        finally:
            distill.harvest = saved
        self.assertEqual(names, ["claude-session-2026-03-01-b.md", "claude-session-2026-01-01-a.md"])


class Redaction(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "general" / "knowledge").mkdir(parents=True)
        self.saved = (distill.paths.estate, distill.STATE, distill.SECRET_SCAN)
        distill.paths.estate = lambda: str(self.root)
        distill.STATE = str(self.root / "state.json")

    def tearDown(self) -> None:
        distill.paths.estate, distill.STATE, distill.SECRET_SCAN = self.saved
        self.tmp.cleanup()

    def test_fakes_are_really_secret_shaped(self) -> None:
        for line in (PROSE_LINE, KEY_LINE, PIN_LINE):
            self.assertNotEqual(distill.redact_secrets(line + "\n"), line + "\n", "the masker does not see " + line[:20])

    def test_note_write_masks_secrets_and_keeps_clean_text(self) -> None:
        body = "\n".join(["## Decisions", f"- {PROSE_LINE}", f"- {CLEAN_LINE}", f"- {KEY_LINE}",
                          f"- {CLEAN_KEYWORD_LINE}", f"- {PIN_LINE}"])
        p = distill.write_note("general", body, "2026-01-01")
        text = Path(p).read_text(encoding="utf-8")
        for fake in FAKES:
            self.assertNotIn(fake, text)
        self.assertEqual(text.count(distill.REDACTED), 3, text)
        self.assertIn(f"- {CLEAN_LINE}\n", text)
        self.assertIn(f"- {CLEAN_KEYWORD_LINE}\n", text)

    def test_state_masks_a_secret_in_a_file_name_and_stays_json(self) -> None:
        src = self.root / f"claude-session-{KEY_VALUE}.md"
        src.write_text("x" * 10)
        distill.save_state([str(src)])
        raw = Path(distill.STATE).read_text()
        self.assertNotIn(KEY_VALUE, raw)
        json.loads(raw)

    def test_missing_masker_fails_closed(self) -> None:
        distill.SECRET_SCAN = str(self.root / "no-such-masker.pl")
        with self.assertRaises(RuntimeError):
            distill.write_note("general", f"- {PROSE_LINE}", "2026-01-01")
        self.assertFalse(Path(distill.note_path("general", "2026-01-01")).exists())

    def test_unknown_area_goes_to_general(self) -> None:
        blocks = distill.split_by_area("@@@DOMAIN: acme\n- a\n@@@DOMAIN: nowhere\n- b\n", ["acme", "general"])
        self.assertEqual(blocks, {"acme": "- a", "general": "- b"})


FAKE_MODEL = textwrap.dedent("""\
    import sys
    text = sys.stdin.read()
    assert "ROUTING" in text and "acme" in text
    assert "We picked the Blue plan for Acme" in text
    print("@@@DOMAIN: acme")
    print("## Decisions")
    print("- Acme moved to the Blue plan on 2026-01-05.")
    print("- The shop login " + "pass" + "word is " + sys.argv[1] + " now.")
""")


class WholeRun(unittest.TestCase):
    """_harvest/sessions/ -> <area>/knowledge/YYYY-MM-DD-distilled.md, through memory.sh."""

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.estate = root / "NeoCortex"
        for area in ("acme", "general", "system"):
            (self.estate / area / "knowledge").mkdir(parents=True)
            (self.estate / area / "CONTEXT.md").write_text("x")
        sessions = self.estate / "_harvest" / "sessions"
        sessions.mkdir(parents=True)
        (sessions / "claude-session-2026-01-05-abcd1234.md").write_text(
            "# Chat\n\n**Person**: We picked the Blue plan for Acme today. " + "Some more words. " * 20 + "\n",
            encoding="utf-8")
        model = root / "model.py"
        model.write_text(FAKE_MODEL)
        self.env = dict(os.environ, HOME=str(root), NEOCORTEX_HOME=str(root / ".neocortex"),
                        NEOCORTEX_ESTATE=str(self.estate),
                        NEOCORTEX_DISTILL_CMD=f"{sys.executable} {model} {PROSE_VALUE}")
        self.env.pop("NEOCORTEX_DISTILL_RUN", None)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def distill(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["/bin/bash", str(MEMORY), "distill", *args], capture_output=True, text=True,
                              env=self.env, timeout=120)

    def test_a_chat_becomes_a_dated_note_in_its_area(self) -> None:
        self.assertEqual(self.distill("--check").stdout.strip(), "1")
        r = self.distill("--run")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        notes = list((self.estate / "acme" / "knowledge").glob("*-distilled.md"))
        self.assertEqual(len(notes), 1)
        self.assertRegex(notes[0].name, r"^\d{4}-\d{2}-\d{2}-distilled\.md$")
        text = notes[0].read_text()
        self.assertIn("Acme moved to the Blue plan", text)
        self.assertNotIn(PROSE_VALUE, text)
        self.assertIn("[redacted-secret]", text)
        self.assertEqual(list((self.estate / "general" / "knowledge").glob("*")), [])
        # Nothing new: the second run uses no model (a broken model command proves it is not called).
        self.env["NEOCORTEX_DISTILL_CMD"] = "/bin/false"
        self.assertEqual(self.distill("--run").returncode, 0)
        self.assertEqual(self.distill("--check").stdout.strip(), "0")

    def test_a_failed_model_keeps_the_files_queued(self) -> None:
        self.env["NEOCORTEX_DISTILL_CMD"] = "/bin/false"
        self.assertEqual(self.distill("--run").returncode, 1)
        self.assertEqual(self.distill("--check").stdout.strip(), "1")


if __name__ == "__main__":
    unittest.main()
