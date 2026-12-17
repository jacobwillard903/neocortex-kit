#!/usr/bin/env python3
"""Deterministic tests for the recall ranker (recall-query.py). Standard library only:

    python3 setup/brain/tests/test_recall_query.py
"""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "recall-query.py"


class RecallQueryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.graph_path = root / "graphify-out" / "graph.json"
        self.graph_path.parent.mkdir()
        graph = {
            "nodes": [
                {
                    "id": "corvexa_deploy",
                    "label": "Corvexa production deploy exception",
                    "source_file": "corvexa/CONTEXT.md",
                    "source_location": "Deploy exception",
                    "file_type": "document",
                },
                {
                    "id": "corvexa_auth",
                    "label": "requireShopAuth",
                    "source_file": "corvexa/app/src/lib/auth.ts",
                    "source_location": "L18",
                    "file_type": "code",
                },
                {
                    "id": "oldco_secret",
                    "label": "Oldco campaign state",
                    "source_file": "oldco/knowledge/2026-01-01-state.md",
                    "source_location": "L1",
                    "file_type": "document",
                },
                {
                    "id": "oldco_sam_noise",
                    "label": "Sam mentioned in an unrelated Oldco note",
                    "source_file": "oldco/knowledge/2026-01-02-note.md",
                    "source_location": "L1",
                    "file_type": "document",
                },
                {
                    "id": "corvexa_sam",
                    "label": "Sam partnership state",
                    "source_file": "corvexa/knowledge/2026-01-01-partnership.md",
                    "source_location": "L1",
                    "file_type": "document",
                },
                {
                    "id": "priya",
                    "label": "Priya",
                    "source_file": "personal/references/identity.md",
                    "source_location": "Contacts",
                    "file_type": "document",
                },
                {
                    "id": "dual_harness",
                    "label": "Claude Code and Codex dual harness",
                    "source_file": "system/references/dual-harness.md",
                    "source_location": "The principle",
                    "file_type": "document",
                },
                {
                    "id": "dual_skills",
                    "label": "Skills shared by Claude Code and Codex",
                    "source_file": "system/references/dual-harness.md",
                    "source_location": "Skills",
                    "file_type": "document",
                },
                {
                    "id": "generic_skill",
                    "label": "Skill",
                    "source_file": "personal/site/src/lib/skills.ts",
                    "source_location": "L6",
                    "file_type": "code",
                },
                {
                    "id": "junk_review",
                    "label": "Junk Directory",
                    "source_file": "system/reviews/2026-01-01-structure-report.md",
                    "source_location": "Junk",
                    "file_type": "document",
                },
                {
                    "id": "word_count_output",
                    "label": "Word Count Rules",
                    "source_file": "zentro/output/pitch-script.md",
                    "source_location": "Rules",
                    "file_type": "document",
                },
                {
                    "id": "archived_boot",
                    "label": "Archived Boot Sequence",
                    "source_file": "system/knowledge/2026-01-01-archived-facts.md",
                    "source_location": "Boot",
                    "file_type": "document",
                },
                {
                    "id": "ghost",
                    "label": "Ghost Entity",
                    "source_file": "general/knowledge/deleted-ghost.md",
                    "source_location": "L1",
                    "file_type": "document",
                },
                *[
                    {
                        "id": f"deploy_{suffix.lower()}",
                        "label": f"Corvexa production deployment {suffix}",
                        "source_file": f"corvexa/knowledge/deployment-{suffix.lower()}.md",
                        "source_location": "L1",
                        "file_type": "document",
                    }
                    for suffix in ("Alpha", "Beta", "Gamma", "Delta")
                ],
            ],
            "links": [],
        }
        self.graph_path.write_text(json.dumps(graph), encoding="utf-8")
        # The areas and the one name that focuses recall, as a person sets them in manifest.json.
        (root / "manifest.json").write_text(json.dumps({
            "domainFolders": ["corvexa", "oldco", "personal", "system", "school", "zentro", "general"],
            "recall": {"strong": {"corvexa": ["corvexa", "sam"]}},
        }), encoding="utf-8")
        for area in ("school",):
            (root / area).mkdir(exist_ok=True)
        # The ranker drops nodes whose source file no longer exists on disk, so
        # the fixture has to materialise the files its graph claims to describe.
        # "ghost" is deliberately left unwritten: it is the stale-node fixture.
        for node in graph["nodes"]:
            if node["id"] == "ghost":
                continue
            source = root / node["source_file"]
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_text(node["label"], encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def query(self, prompt: str, *, cwd: str | None = None, limit: int = 5) -> list[dict]:
        cmd = ["python3", str(SCRIPT), "--graph", str(self.graph_path), "--query", prompt, "--limit", str(limit)]
        if cwd:
            cmd.extend(["--cwd", cwd])
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        return json.loads(result.stdout)

    def test_pasted_document_recalls_nothing(self) -> None:
        # A paste is not a question. In a real graph its incidental tokens always
        # coincidentally anchor somewhere, which is how a pasted agent transcript
        # recalled "npm install" README fragments.
        paste = "npm install -g @openai/codex\nRan wc -l CLAUDE.md corvexa/CONTEXT.md\n" * 40
        self.assertGreater(len(paste), 1200)
        self.assertEqual(self.query(paste), [])

    def test_conversational_continuation_returns_nothing(self) -> None:
        self.assertEqual(self.query("go ahead and cook"), [])
        self.assertEqual(self.query("alright what else, anything?"), [])

    def test_real_false_positive_prompts_return_nothing(self) -> None:
        prompts = (
            "is that junk coming along too with claude code?",
            "ok so waht was that ignore list of words then?",
            "so again i ask, is this happneing with my cluade code too, or is it just you",
            "ok whats the best way to fix this issue",
            "can you explain that again?",
        )
        for prompt in prompts:
            with self.subTest(prompt=prompt):
                self.assertEqual(self.query(prompt), [])

    def test_domain_query_stays_in_domain(self) -> None:
        hits = self.query("what is the Corvexa production deploy exception?")
        self.assertTrue(hits)
        self.assertEqual(hits[0]["name"], "Corvexa production deploy exception")
        self.assertTrue(all(hit["source"].startswith("corvexa/") for hit in hits))

    def test_non_code_question_excludes_code_nodes(self) -> None:
        hits = self.query("tell me about Corvexa")
        self.assertTrue(all(not hit["source"].endswith(".ts") for hit in hits))

    def test_code_prompt_can_return_code(self) -> None:
        hits = self.query("fix the Corvexa auth.ts bug")
        self.assertTrue(any(hit["name"] == "requireShopAuth" for hit in hits))

    def test_exact_person_query(self) -> None:
        hits = self.query("who is Priya?")
        self.assertTrue(hits)
        self.assertEqual(hits[0]["name"], "Priya")

    def test_harness_query_prefers_system_docs(self) -> None:
        hits = self.query("how do Claude Code and Codex share skills?")
        self.assertTrue(hits)
        self.assertEqual(hits[0]["source"], "system/references/dual-harness.md")


    def test_manifest_alias_focuses_recall_on_its_area(self) -> None:
        hits = self.query("what do we know about Sam?")
        self.assertTrue(hits)
        self.assertTrue(all(hit["source"].startswith("corvexa/") for hit in hits))

    def test_limit_is_honored(self) -> None:
        self.assertLessEqual(len(self.query("Corvexa", limit=1)), 1)

    def test_recall_has_hard_cap_and_one_result_per_source(self) -> None:
        hits = self.query("Corvexa production deployment", limit=10)
        self.assertLessEqual(len(hits), 3)
        self.assertEqual(len({hit["source"] for hit in hits}), len(hits))

    def test_volatile_sources_require_explicit_intent(self) -> None:
        self.assertEqual(self.query("junk directory"), [])
        self.assertEqual(self.query("word count rules"), [])
        self.assertEqual(self.query("Boot Sequence"), [])
        self.assertTrue(self.query("review the junk directory"))
        self.assertTrue(self.query("show the output word count rules"))
        self.assertTrue(self.query("show the old Boot Sequence"))

    def test_deleted_graph_source_is_ignored(self) -> None:
        self.assertEqual(self.query("who is Ghost Entity?"), [])

    def test_common_english_word_alone_recalls_nothing(self) -> None:
        # One ordinary word is never enough, however rare it is in the corpus.
        self.assertEqual(self.query("what should I do next"), [])
        self.assertEqual(self.query("ok whats the best way to fix this issue"), [])

    def test_weak_alias_does_not_blindfold_recall(self) -> None:
        # "school" names an area but is also an ordinary word, so an incidental
        # use must not restrict recall to school/ or invent a match.
        self.assertEqual(self.query("old school approach to this landing page"), [])

    def test_capitalised_name_is_treated_as_an_entity(self) -> None:
        # A single capitalised name is a name; the same word lowercased is not
        # enough on its own, which is the honest limit of a lexical ranker.
        self.assertTrue(self.query("anything on Priya?"))

    def test_product_name_alone_is_enough(self) -> None:
        # Not an English word, so it counts as an entity even in lowercase.
        self.assertTrue(self.query("corvexa"))


class RecallJoinTests(unittest.TestCase):
    """Entity joins and note dates: the graphify skill joiner's entities."""

    def setUp(self) -> None:
        from datetime import date, timedelta

        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.graph_path = root / "graphify-out" / "graph.json"
        self.graph_path.parent.mkdir()
        new = (date.today() - timedelta(days=5)).isoformat()
        old = (date.today() - timedelta(days=100)).isoformat()
        self.plan = f"corvexa/knowledge/{old}-plan.md"
        self.kickoff = f"corvexa/knowledge/{new}-kickoff.md"
        self.invoice = f"corvexa/knowledge/{new}-invoice.md"
        self.widget_old = f"corvexa/knowledge/{old}-widget-a.md"
        self.widget_new = f"corvexa/knowledge/{new}-widget-b.md"

        def note(node_id: str, label: str, source: str, location: str = "L1") -> dict:
            return {"id": node_id, "label": label, "source_file": source,
                    "source_location": location, "file_type": "document"}

        def entity(node_id: str, label: str, kind: str, aliases: list[str]) -> dict:
            return {"id": node_id, "label": label, "file_type": "concept", "source_file": "",
                    "source_location": "", "added_by": "graphify-link-notes",
                    "entity_kind": kind, "aliases": aliases}

        def edge(source: str, target: str, relation: str) -> dict:
            return {"source": source, "target": target, "relation": relation,
                    "source_file": "", "added_by": "graphify-link-notes"}

        graph = {
            "nodes": [
                note("plan_doc", "Quarterly plan", self.plan),
                note("plan_fact", "Sam approved the quarterly plan", self.plan, "L5"),
                note("kickoff_doc", "Kickoff notes", self.kickoff),
                note("kickoff_fact", "Sam runs the kickoff", self.kickoff, "L4"),
                note("invoice_fact", "Sam Okafor sent the invoice", self.invoice),
                note("widget_a", "Widget rollout plan", self.widget_old),
                note("widget_b", "Widget rollout plan", self.widget_new),
                entity("entity_sam_lee", "Sam Lee (person)", "person", ["Sam Lee", "Sam"]),
                entity("entity_sam_okafor", "Sam Okafor (entity)", "entity", ["Sam Okafor"]),
            ],
            "links": [
                {"source": "plan_fact", "target": "plan_doc", "relation": "part_of", "source_file": self.plan},
                {"source": "kickoff_fact", "target": "kickoff_doc", "relation": "part_of", "source_file": self.kickoff},
                edge("plan_fact", "entity_sam_lee", "references"),
                edge("kickoff_fact", "entity_sam_lee", "references"),
                edge("entity_sam_lee", "kickoff_doc", "conceptually_related_to"),
                edge("invoice_fact", "entity_sam_okafor", "references"),
            ],
        }
        self.graph_path.write_text(json.dumps(graph), encoding="utf-8")
        # "Sam" is set as a name that nudges toward corvexa, the way a person names a partner.
        (root / "manifest.json").write_text(json.dumps({
            "domainFolders": ["corvexa", "widgets"], "recall": {"weak": {"corvexa": ["sam"]}},
        }), encoding="utf-8")
        for node in graph["nodes"]:
            if node["source_file"]:
                source = root / node["source_file"]
                source.parent.mkdir(parents=True, exist_ok=True)
                source.write_text(node["label"], encoding="utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def query(self, prompt: str) -> list[dict]:
        cmd = ["python3", str(SCRIPT), "--graph", str(self.graph_path), "--query", prompt, "--limit", "3"]
        return json.loads(subprocess.run(cmd, check=True, capture_output=True, text=True).stdout)

    def test_naming_an_entity_recalls_its_joined_notes(self) -> None:
        # "Sam" alone never clears the word gate (a weak alias with no topic
        # word). The join brings the notes about him, the newer one first.
        hits = self.query("what is going on with Sam")
        self.assertEqual([hit["source"] for hit in hits], [self.kickoff, self.plan])
        self.assertEqual(hits[0]["name"], "Sam runs the kickoff")

    def test_a_name_inside_a_longer_name_does_not_count(self) -> None:
        # "Sam Okafor" is someone else; Sam Lee's notes stay out.
        hits = self.query("what about Sam Okafor")
        self.assertEqual([hit["source"] for hit in hits], [self.invoice])

    def test_newer_note_wins_a_near_tie(self) -> None:
        hits = self.query("widget rollout plan")
        self.assertEqual([hit["source"] for hit in hits][:2], [self.widget_new, self.widget_old])

    def test_no_entity_named_no_join(self) -> None:
        self.assertEqual(self.query("what should I do next"), [])


if __name__ == "__main__":
    unittest.main()
