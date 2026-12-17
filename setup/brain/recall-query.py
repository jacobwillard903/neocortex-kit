#!/usr/bin/env python3
"""Return a few relevant notes from your NeoCortex brain (graphify's graph.json).

This is the automatic recall behind the recall hook: on each prompt it ranks the graph's nodes by
code, with no AI, and returns nothing when the prompt has no strong match. Deep graph exploration
still belongs to the brain tool (query_graph, get_node, shortest_path).

Speed: parsing a big graph.json on every prompt is too slow, so the ranker reads a compact index
(`.recall-index.bin`, next to graph.json) that holds only the fields ranking reads, already
normalized. The index is keyed by graph.json's size and mtime plus this script's own hash, and is
rebuilt lazily: a small graph inline, a big one by a detached builder while the previous index keeps
answering.

Joins and dates: the graphify skill's joiner (scripts/link-notes.py) gives each real person, company
and product one entity node, joined to the notes about it. When a prompt names an entity (its name
or an alias), a note joined to it ranks higher, and a note about it can be recalled with no word
match at all. On near-ties a newer note ranks above an older one.

Your areas: each top folder named in manifest.json "domainFolders" (else each top folder with a
CONTEXT.md) is an area. An area whose name is not an everyday word (a made-up company name) focuses
recall on that area alone when a prompt names it; an everyday word ("personal") stays an ordinary
word. Tune it in manifest.json:

  "recall": {
    "strong": {"acme": ["acme", "acme corp"]},   names that focus recall on that area alone
    "weak":   {"personal": ["my family"]},       names that only nudge toward it
    "skipNames": ["your company name"]           names on nearly every note, never used for joins
  }
"""

from __future__ import annotations

import time

_T0 = time.time()

import argparse
import hashlib
import json
import marshal
import math
import os
import re
import signal
import stat
import struct
import sys
from array import array
from bisect import bisect_right
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any


MAX_RESULTS = 3

# Prompts longer than this are pastes, not questions. Real prompts run
# well under it; a pasted transcript or log runs far over.
PASTE_THRESHOLD = 1200

STOPWORDS = {
    "a", "about", "again", "all", "also", "am", "an", "and", "any", "anything", "are",
    "as", "at", "back", "be", "been", "before", "being", "but", "by", "can",
    "could", "did", "do", "does", "doing", "done", "for", "from", "get", "go",
    "else", "going", "got", "had", "has", "have", "having", "he", "help", "her", "here",
    "him", "his", "how", "i", "if", "in", "into", "is", "it", "its", "just",
    "know", "let", "like", "make", "me", "more", "my", "need", "now", "of",
    "okay", "on", "or", "other", "our", "please", "really", "recently", "right", "she",
    "should", "so", "some", "something", "supposed", "than", "that", "the",
    "their", "them", "then", "there", "these", "they", "thing", "things", "this",
    "through", "to", "too", "up", "us", "use", "used", "using", "very", "want",
    "was", "we", "were", "what", "when", "where", "which", "who", "why", "will",
    "whatever", "with", "work", "working", "would", "you", "your",
    # Graph-generic labels that otherwise dominate exact-match scoring.
    "brain", "budget", "context", "data", "file", "folder", "graph", "important",
    "index", "information", "page", "path", "query", "readme", "setup", "skill",
    "system",
    # Short conversational continuations should recall nothing.
    "ahead", "alright", "cook", "cool", "great", "thanks", "yep",
}

GENERIC_LABELS = {
    "app", "args", "budget", "context", "data", "file", "files", "folder", "graph",
    "index", "index.ts", "index.tsx", "page", "page.tsx", "path", "query", "readme",
    "readme.md", "skill", "structure", "system", "types", "types.ts",
}

CODE_HINTS = {
    "api", "auth", "bug", "build", "class", "component", "database",
    "debug", "error", "function", "import", "method", "module", "route", "script",
    "stack", "test", "tests", "typescript", "javascript", "python", "tsx", "jsx",
}

CODE_SUFFIXES = {
    ".c", ".cc", ".cpp", ".cs", ".go", ".h", ".hpp", ".java", ".js", ".jsx",
    ".kt", ".lua", ".mjs", ".php", ".py", ".rb", ".rs", ".sh", ".swift",
    ".ts", ".tsx", ".vue",
}

# STRONG aliases are distinctive names that will not appear by accident. A
# strong match restricts recall to that area, which also keeps one company's
# name from pulling a neighbouring area's material into the block.
# WEAK aliases are ordinary words that happen to name an area. "old school
# approach" or "the system is slow" must not blindfold recall to one folder, so
# these only boost their area's score.
# Both are set per estate by _configure() from manifest.json (see the docstring).
STRONG_DOMAIN_ALIASES: tuple[tuple[str, tuple[str, ...]], ...] = ()
WEAK_DOMAIN_ALIASES: tuple[tuple[str, tuple[str, ...]], ...] = ()
DOMAIN_ALIASES: tuple[tuple[str, tuple[str, ...]], ...] = ()
KNOWN_AREAS: set[str] = set()
_CONFIGURED: str | None = None
SYSTEM_WORDS = ("neocortex", "codex", "claude code", "graphify", "dual harness")
NOT_AREAS = {"_template-organ", "graphify-out", "_harvest", "_runtime", "scripts", "node_modules"}

ROOT_SYSTEM_SOURCES = {"CLAUDE.md", "AGENTS.md", "CONTEXT.md", "ICM-CONVENTIONS.md"}
TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
REVIEW_INTENT = {"audit", "doctor", "report", "review", "reviews"}
OUTPUT_INTENT = {"artifact", "deliverable", "draft", "output", "report"}
ARCHIVE_INTENT = {"archive", "archived", "historical", "history", "old"}
SOURCE_ROUTES: tuple[tuple[str, tuple[tuple[str, ...], ...]], ...] = ()

# The compact index. Bump INDEX_FORMAT when the file layout changes; any edit
# to this script already makes old indexes stale through the script hash.
INDEX_NAME = ".recall-index.bin"
INDEX_MAGIC = b"NCRECAL1"
INDEX_FORMAT = 2  # 2 (2026-11-11): entity joins and note dates. A format 1 index still answers while 2 builds.
INDEX_HEADER = struct.Struct("<8sQQ")
# Graphs up to this size (test fixtures, small estates) index inline; a bigger
# one is indexed by a detached builder so no prompt ever waits on it.
INLINE_BUILD_MAX_BYTES = 32 * 1024 * 1024
BUILD_LOCK_STALE_SECONDS = 600
BUILD_RETRY_SECONDS = 30

# Entities (the joiner's nodes: no source_file, id entity_<name>). Naming one in a
# prompt does two things:
# 1. A line that matched the prompt's words gets points when its note is joined
#    to the entity. This lifts "the booking page" note for "sam says the
#    booking thing broke" over booking notes Sam is not in.
# 2. When no line clears the bar by words ("what is going on with Sam"), the
#    notes joined to the entity are recalled by the join alone.
# A joined note gets ENTITY_JOIN_POINTS, plus up to ENTITY_DEPTH_POINTS by how
# many of its lines name the entity (1 line: none, ENTITY_DEPTH_LINES or more:
# all). Flat points (depth 0 for word matches) gave 1 on-topic line fewer on
# the test set, so depth counts for both.
ENTITY_JOIN_POINTS = 6.0
ENTITY_DEPTH_POINTS = 4.0
ENTITY_DEPTH_LINES = 8
# A broad entity says less: a company joined to 2,000 notes says less than a
# supplier joined to 17. Points scale by sqrt(ENTITY_BREADTH / notes joined), at most 1.
ENTITY_BREADTH = 300
# Tools (T3, Slack, Claude Code) are named in passing ("is this happening with
# claude code too?"), so naming one never brings a note by the join alone, and
# its joins give flat points (no depth): depth put a note deep about a tool
# over the line that answers a passing question about it.
ENTITY_BOOST_ONLY_KINDS = {"tool"}
# Kinds whose one-word names are often ordinary words (Slack, Stripe, Codex):
# those must be written with a capital letter to count.
ENTITY_CAPITAL_KINDS = {"tool", "entity"}
# The owner and the estate itself are named in nearly every note.
ENTITY_SKIP_NAMES = {"neocortex"}  # plus the owner and "skipNames" (_configure)
# Join-only candidates read per prompt, best first (each costs a record read and a stat).
ENTITY_READ_MAX = 24
# Newer notes win near-ties: a note dated today gets RECENCY_MAX points, falling
# to 0 at RECENCY_DAYS old. Notes with no YYYY-MM-DD in their path get 0.
RECENCY_MAX = 2.0
RECENCY_DAYS = 120
DAY0 = date(2020, 1, 1).toordinal()
DATE_RE = re.compile(r"(20\d\d)-(\d\d)-(\d\d)")
DOC_ID_RE = re.compile(r"_(?:doc|document)$")
LINE1_RE = re.compile(r"(?:L|line |lines )?1(?:\s*-\s*\d+)?")

HOOK_NAME = "recall-hook"
HOOK_TIMING_LOG = Path(os.path.expanduser(os.environ.get("NEOCORTEX_HOME") or "~/.neocortex")) / "logs" / "hook-timing.jsonl"

# The system dictionary, used to tell an estate entity (a company or product
# name, graphify) from an ordinary English word (next, best, possible,
# problem). This replaces guessing from corpus frequency, which cannot separate
# them: an everyday word can sit in one node and a company name in hundreds.
# The list is one bare ASCII word per line, so a "\nword\n" search over the
# lowered bytes answers the same question as a 235k-entry set in 2 ms, not 80.
_DICT_TEXT: bytes | None = None
DICT_PATHS = ("/usr/share/dict/words", "/usr/dict/words")


def _dictionary_text() -> bytes:
    global _DICT_TEXT
    if _DICT_TEXT is None:
        text = b""
        for path in DICT_PATHS:
            try:
                text = b"\n" + Path(path).read_bytes().lower() + b"\n"
                break
            except OSError:
                continue
        _DICT_TEXT = text
    return _DICT_TEXT


def _is_estate_entity(term: str) -> bool:
    """True when a term reads as a name the estate owns, not an English word."""
    words = _dictionary_text()
    if not words.strip():
        return False  # no dictionary: fall back to requiring two anchors
    return f"\n{term.lower()}\n".encode() not in words


def _configure(estate_root: Path) -> None:
    """Load this estate's areas and names from manifest.json, once per estate."""
    global STRONG_DOMAIN_ALIASES, WEAK_DOMAIN_ALIASES, DOMAIN_ALIASES, KNOWN_AREAS, _CONFIGURED
    key = str(estate_root)
    if _CONFIGURED == key:
        return
    _CONFIGURED = key
    try:
        manifest = json.loads((estate_root / "manifest.json").read_text(encoding="utf-8"))
        if not isinstance(manifest, dict):
            manifest = {}
    except (OSError, ValueError):
        manifest = {}
    areas = [
        str(d).strip("/") for d in (manifest.get("domainFolders") or [])
        if isinstance(d, str) and d.strip("/") and (estate_root / d.strip("/")).is_dir()
    ]
    if not areas:
        try:
            areas = sorted(
                p.name for p in estate_root.iterdir()
                if p.is_dir() and not p.name.startswith((".", "_")) and p.name not in NOT_AREAS
                and (p / "CONTEXT.md").is_file()
            )
        except OSError:
            areas = []
    recall = manifest.get("recall") if isinstance(manifest.get("recall"), dict) else {}
    strong: dict[str, list[str]] = {}
    weak: dict[str, list[str]] = {}
    for area in areas:
        name = area.rsplit("/", 1)[-1].lower()
        names = list(dict.fromkeys([name, name.replace("-", " ").replace("_", " ")]))
        # An everyday word ("personal", "acme") stays an ordinary topic word: making it an alias would
        # take it out of the words a note must match. A made-up name focuses recall on its area.
        if len(name) >= 4 and _is_estate_entity(name.replace("-", "").replace("_", "")):
            strong.setdefault(area, []).extend(names)
    if "system" in areas:
        # The system area is about the setup itself, so naming the tools nudges toward it.
        weak.setdefault("system", []).extend(SYSTEM_WORDS)
    for table, key_name in ((strong, "strong"), (weak, "weak")):
        given = recall.get(key_name) if isinstance(recall.get(key_name), dict) else {}
        for area, words in given.items():
            if isinstance(words, str):
                words = [words]
            if isinstance(area, str) and isinstance(words, list):
                table.setdefault(area.strip("/"), []).extend(str(w).lower() for w in words if str(w).strip())
    STRONG_DOMAIN_ALIASES = tuple((a, tuple(dict.fromkeys(w))) for a, w in strong.items())
    WEAK_DOMAIN_ALIASES = tuple((a, tuple(dict.fromkeys(w))) for a, w in weak.items())
    DOMAIN_ALIASES = STRONG_DOMAIN_ALIASES + WEAK_DOMAIN_ALIASES
    KNOWN_AREAS = {a.split("/", 1)[0] for a in areas}
    skip = recall.get("skipNames") if isinstance(recall.get("skipNames"), list) else []
    owner = manifest.get("owner")
    if isinstance(owner, str) and owner.strip() and "(" not in owner and owner.strip() != "OWNER_NAME":
        skip = list(skip) + [owner]
    ENTITY_SKIP_NAMES.update(_normalize(str(n)) for n in skip if str(n).strip())


def _prompt_proper_nouns(prompt: str) -> set[str]:
    """Words the user capitalised mid-sentence, i.e. names they meant as names.

    Graph labels are title-cased, so capitalisation there proves nothing ("Next
    steps" looks exactly like "Sam Lee"). The prompt is the one place a capital
    still carries intent, which is what lets a bare "who is Sam" recall while
    "what should I do next" stays silent.
    """
    proper: set[str] = set()
    for sentence in re.split(r"[.!?\n]+", prompt):
        words = re.findall(r"[A-Za-z][A-Za-z0-9'-]*", sentence)
        for index, word in enumerate(words):
            if index == 0 or len(word) < 3:
                continue
            if word[0].isupper() and word.lower() not in STOPWORDS:
                proper.add(word.lower())
    return proper


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def _tokens(text: str, *, keep_stopwords: bool = False) -> list[str]:
    found: list[str] = []
    for raw in TOKEN_RE.findall(text):
        token = raw.lower().removesuffix("'s")
        pieces = [token, *re.split(r"[._-]+", token)]
        for piece in pieces:
            piece = piece.strip("._-")
            if len(piece) < 3 or piece.isdigit():
                continue
            if not keep_stopwords and piece in STOPWORDS:
                continue
            if piece not in found:
                found.append(piece)
    return found


def _matched_aliases(
    prompt: str,
    table: tuple[tuple[str, tuple[str, ...]], ...],
) -> list[tuple[str, str]]:
    lowered = _normalize(prompt)
    matches: list[tuple[str, str]] = []
    for domain, aliases in table:
        for alias in aliases:
            if re.search(rf"\b{re.escape(_normalize(alias))}\b", lowered):
                matches.append((domain, alias))
    return matches


def _match_aliases(prompt: str, table: tuple[tuple[str, tuple[str, ...]], ...]) -> list[str]:
    return list(dict.fromkeys(domain for domain, _ in _matched_aliases(prompt, table)))


def _matched_alias_terms(
    prompt: str,
    table: tuple[tuple[str, tuple[str, ...]], ...],
) -> set[str]:
    return {
        token
        for _, alias in _matched_aliases(prompt, table)
        for token in _tokens(alias, keep_stopwords=True)
    }


def _prompt_domains(prompt: str) -> list[str]:
    """Domains named distinctly enough to restrict recall to them."""
    return _match_aliases(prompt, STRONG_DOMAIN_ALIASES)


def _prompt_hints(prompt: str) -> list[str]:
    """Domains merely hinted at. These boost, they never exclude."""
    return _match_aliases(prompt, WEAK_DOMAIN_ALIASES)


def _corroborated_hints(prompt: str) -> list[str]:
    """Weak domains safe to restrict after two distinct alias matches."""
    counts = Counter(domain for domain, _ in _matched_aliases(prompt, WEAK_DOMAIN_ALIASES))
    return [domain for domain, count in counts.items() if count >= 2]


def _cwd_domain(cwd: str | None, estate_root: Path) -> str | None:
    if not cwd:
        return None
    try:
        rel = Path(cwd).resolve().relative_to(estate_root.resolve())
    except (OSError, ValueError):
        return None
    parts = rel.parts
    known = {domain.split("/", 1)[0] for domain, _ in DOMAIN_ALIASES} | KNOWN_AREAS
    return parts[0] if parts and parts[0] in known else None


def _source_allowed(source: str, domains: list[str]) -> bool:
    if not domains:
        return True
    if source in ROOT_SYSTEM_SOURCES and "system" in domains:
        return True
    return any(source == domain or source.startswith(f"{domain}/") for domain in domains)


def _source_exists(estate_root: Path, source: str) -> bool:
    """Reject stale graph nodes whose source was moved or deleted."""
    if not source:
        return False
    try:
        root = estate_root.resolve()
        source_path = Path(source)
        candidate = source_path.resolve() if source_path.is_absolute() else (root / source_path).resolve()
        candidate.relative_to(root)
        return candidate.is_file()
    except (OSError, ValueError):
        return False


class _SourceExists:
    """_source_exists with each folder resolved once per query.

    A plain file's real path is its folder's real path plus its name, so only
    folders need the slow symlink walk. Symlinked files and ".." paths take
    the full check.
    """

    def __init__(self, estate_root: Path) -> None:
        self.estate_root = estate_root
        self.root = str(estate_root.resolve())
        self.folders: dict[str, str] = {}

    def __call__(self, source: str) -> bool:
        if not source:
            return False
        path = source if os.path.isabs(source) else os.path.join(self.root, source)
        folder, name = os.path.split(path)
        if name in ("", ".", "..") or ".." in source.split("/"):
            return _source_exists(self.estate_root, source)
        try:
            mode = os.lstat(path).st_mode
        except OSError:
            return False
        if stat.S_ISLNK(mode):
            return _source_exists(self.estate_root, source)
        real = self.folders.get(folder)
        if real is None:
            real = self.folders[folder] = os.path.realpath(folder)
        inside = real == self.root or real.startswith(self.root.rstrip("/") + "/")
        return inside and stat.S_ISREG(mode)


def _source_type_allowed(source: str, prompt_terms: set[str]) -> bool:
    """Keep volatile or historical rooms opt-in for automatic recall."""
    parts = tuple(part.lower() for part in Path(source).parts)
    if any("archive" in part for part in parts) and not prompt_terms.intersection(ARCHIVE_INTENT):
        return False
    if "reviews" in parts and not prompt_terms.intersection(REVIEW_INTENT):
        return False
    if "output" in parts and not prompt_terms.intersection(OUTPUT_INTENT):
        return False
    return True


def _routed_sources(terms: set[str]) -> set[str]:
    return {
        source
        for source, alternatives in SOURCE_ROUTES
        if any(set(required).issubset(terms) for required in alternatives)
    }


def _looks_like_code_prompt(prompt: str, terms: list[str]) -> bool:
    lowered = prompt.lower()
    if any(term in CODE_HINTS for term in terms):
        return True
    if re.search(r"(?:^|[\s/])[\w.-]+\.(?:ts|tsx|js|jsx|mjs|py|go|rs|java|rb|php|vue|sh)(?:\b|$)", lowered):
        return True
    return "/src/" in lowered or "stack trace" in lowered


def _is_code_node(node: dict[str, Any]) -> bool:
    if str(node.get("file_type") or "").lower() == "code":
        return True
    return Path(str(node.get("source_file") or "")).suffix.lower() in CODE_SUFFIXES


def _source_quality(source: str) -> float:
    if (
        source in ROOT_SYSTEM_SOURCES
        or source.endswith("/CLAUDE.md")
        or source.endswith("/AGENTS.md")
        or source.endswith("/CONTEXT.md")
    ):
        return 5.0
    if "/knowledge/" in f"/{source}":
        return 4.0
    if "/references/" in f"/{source}" or "/voice/" in f"/{source}":
        return 3.0
    if "/reviews/" in f"/{source}":
        return 2.0
    if "/output/" in f"/{source}":
        return -1.5
    return 0.0


# --- the compact index -------------------------------------------------------
#
# Nodes are grouped by source file. Each node keeps one marshalled record, read
# only when the node is a candidate (the header holds the small parts; node
# lists and records stay in the file body and are sliced out on demand):
#   record = (label, label_norm, label_terms, rationale_norm, source_location)
# Candidates come from three word lists, each word pointing at its nodes:
#   tokens = the label's tokens            (exact hits for short terms)
#   words  = tokens plus every word of label_norm and rationale_norm
#                                           (substring hits for 4+ letter terms)
#   firsts = the first word of label_norm   (prefix hits: the startswith bonus)
# A node can only match a term through those or through its source path, which
# is checked once per group. So nodes outside the candidates are matched through
# their source alone, score the same as each other bar the generic-label
# penalty, and are counted without being read.
#
# Format 2 adds, in the header:
#   group_day = each source's date (days since 2020-01-01, 0 = none in its path)
#   entities  = one row per joiner entity:
#       (label, kind, names, gids, strength, nodes)
#     names = ((normalized name, needs a capital), ...)
#     gids/strength/nodes = each joined note's group, how many of its lines
#       name the entity (1 to 255), and the line to show for it (the most
#       joined line that names it, else the note's main node).


def _word_list(postings: dict[str, list[int]]) -> tuple[tuple[bytes, bytes, bytes], bytes]:
    """Pack word -> nodes as ((blob, word starts, node list offsets), node ids)."""
    words = sorted(postings)
    blob = ("\n" + "\n".join(words) + "\n").encode("utf-8")
    starts = array("I")
    offsets = array("I", [0])
    nodes = array("I")
    position = 1
    for word in words:
        starts.append(position)
        position += len(word.encode("utf-8")) + 1
        nodes.extend(postings[word])
        offsets.append(len(nodes))
    starts.append(position)  # sentinel: one past the blob's last newline
    return (blob, starts.tobytes(), offsets.tobytes()), nodes.tobytes()


class _WordList:
    def __init__(self, packed: tuple[bytes, bytes, bytes], buf: Any, base: int) -> None:
        self.blob = packed[0]
        self.starts = array("I")
        self.starts.frombytes(packed[1])
        self.offsets = array("I")
        self.offsets.frombytes(packed[2])
        self.buf = buf
        self.base = base

    def find(self, needle: bytes, hits: set[int]) -> None:
        """Add the nodes of every word the needle lands in."""
        lead = 1 if needle.startswith(b"\n") else 0
        blob, starts, offsets = self.blob, self.starts, self.offsets
        pos = blob.find(needle)
        while pos != -1:
            word = bisect_right(starts, pos + lead) - 1
            nodes = array("I")
            nodes.frombytes(self.buf[self.base + 4 * offsets[word]:self.base + 4 * offsets[word + 1]])
            hits.update(nodes)
            pos = blob.find(needle, starts[word + 1] - lead)


def _path_day(source: str) -> int:
    """The last YYYY-MM-DD in a path, as days since 2020-01-01 (0 = none)."""
    for year, month, day in reversed(DATE_RE.findall(source)):
        try:
            return max(0, date(int(year), int(month), int(day)).toordinal() - DAY0)
        except ValueError:
            continue
    return 0


def _entity_names(label: str, kind: str, aliases: Any) -> tuple[tuple[str, bool], ...]:
    """The prompt forms of an entity: its name without "(kind)", plus its aliases."""
    raw = [re.sub(r"\s*\([^)]*\)\s*$", "", label)]
    if isinstance(aliases, list):
        raw.extend(str(alias) for alias in aliases)
    names: dict[str, bool] = {}
    for name in raw:
        norm = _normalize(name)
        if not norm or norm in names:
            continue
        # A one-word tool name that is also an English word must be capitalised.
        names[norm] = kind in ENTITY_CAPITAL_KINDS and " " not in norm and not _is_estate_entity(norm)
    return tuple(names.items())


def _names_in(names: tuple[tuple[str, bool], ...], label_norm: str) -> bool:
    """True when a normalized label holds one of an entity's names as words."""
    padded = f" {label_norm} "
    return any(f" {name} " in padded for name, _ in names)


def _entity_rows(
    graph: dict[str, Any],
    entities: dict[str, tuple[str, str, Any]],
    pos_of: dict[str, int],
    node_ids: list[str],
    node_locs: list[str],
    label_norms: list[str],
    node_group: array,
    members: list[list[int]],
) -> list[tuple]:
    """Each entity's joined notes, from the joiner's edges."""
    joins: dict[str, dict[int, int | None]] = {}  # entity -> gid -> the joiner's main node, if it named one
    degree: Counter = Counter()
    for edge in graph.get("links") or graph.get("edges") or []:
        source, target = str(edge.get("source")), str(edge.get("target"))
        ps, pt = pos_of.get(source), pos_of.get(target)
        if ps is not None and pt is not None:
            if node_group[ps] == node_group[pt]:
                degree[ps] += 1
                degree[pt] += 1
        elif pt is None and ps is not None and target in entities:
            joins.setdefault(target, {}).setdefault(node_group[ps], None)
        elif ps is None and pt is not None and source in entities:
            joins.setdefault(source, {})[node_group[pt]] = pt

    def main_node(gid: int) -> int:
        # The joiner's rule: the document node, else a node on line 1, else the
        # node most joined inside the file.
        ids = members[gid]
        docs = (
            [i for i in ids if DOC_ID_RE.search(node_ids[i])]
            or [i for i in ids if LINE1_RE.fullmatch(node_locs[i])]
            or ids
        )
        return max(docs, key=lambda i: degree[i])

    rows = []
    for entity_id, (label, kind, aliases) in entities.items():
        names = _entity_names(label, kind, aliases)
        notes = joins.get(entity_id)
        if not notes or not names or any(name in ENTITY_SKIP_NAMES for name, _ in names):
            continue
        bare = {name for name, _ in names}
        gids, strength, shown = array("I"), bytearray(), array("I")
        for gid in sorted(notes):
            # How much the note is about the entity: its lines that name it.
            naming = [i for i in members[gid] if _names_in(names, label_norms[i])]
            # The line to show: the most joined line that names it in a sentence
            # (not a bare "Sam"), else the note's main node.
            telling = [i for i in naming if label_norms[i] not in bare]
            if telling:
                node = max(telling, key=lambda i: (degree[i], len(label_norms[i]), -i))
            else:
                main = notes[gid]
                node = main if main is not None else main_node(gid)
            gids.append(gid)
            strength.append(min(255, max(1, len(naming))))
            shown.append(node)
        rows.append((label, kind, names, gids.tobytes(), bytes(strength), shown.tobytes()))
    return rows


def build_index_bytes(graph: dict[str, Any], key: str) -> bytes:
    groups: dict[str, int] = {}
    members: list[list[int]] = []
    sort_keys: list[str] = []
    node_group = array("I")
    is_code = bytearray()
    rec_offsets = array("Q", [0])
    rec_parts: list[bytes] = []
    rec_len = 0
    tokens: dict[str, list[int]] = {}
    words: dict[str, list[int]] = {}
    firsts: dict[str, list[int]] = {}
    pos_of: dict[str, int] = {}
    node_ids: list[str] = []
    node_locs: list[str] = []
    label_norms: list[str] = []
    entities: dict[str, tuple[str, str, Any]] = {}

    for node in graph.get("nodes", []):
        source = str(node.get("source_file") or "")
        label = str(node.get("label") or node.get("id") or "").strip()
        node_id = str(node.get("id"))
        if not source:
            # A node with no source file can never be shown. The joiner's
            # entities are such nodes; they are kept as join rows instead.
            if label and (node.get("entity_kind") or node_id.startswith("entity_")):
                entities[node_id] = (label, str(node.get("entity_kind") or "entity"), node.get("aliases"))
            continue
        # The root routers are already in every session's context and a node
        # with no label can never be shown, so neither enters the index.
        if source in ROOT_SYSTEM_SOURCES or not label:
            continue
        label_norm = _normalize(label)
        label_terms = _tokens(label, keep_stopwords=True)
        rationale_norm = _normalize(str(node.get("rationale") or ""))
        gid = groups.get(source)
        if gid is None:
            gid = groups[source] = len(members)
            members.append([])
        index = len(node_group)
        pos_of[node_id] = index
        node_ids.append(node_id)
        node_locs.append(str(node.get("source_location") or "").strip())
        label_norms.append(label_norm)
        members[gid].append(index)
        sort_keys.append(label.lower())
        node_group.append(gid)
        is_code.append(1 if _is_code_node(node) else 0)
        for word in label_terms:
            tokens.setdefault(word, []).append(index)
        for word in set(label_terms) | set(label_norm.split()) | set(rationale_norm.split()):
            words.setdefault(word, []).append(index)
        if label_norm:
            firsts.setdefault(label_norm.split(" ", 1)[0], []).append(index)
        record = marshal.dumps((label, label_norm, tuple(label_terms), rationale_norm, node.get("source_location")))
        rec_parts.append(record)
        rec_len += len(record)
        rec_offsets.append(rec_len)

    entity_rows = _entity_rows(graph, entities, pos_of, node_ids, node_locs, label_norms, node_group, members)
    group_day = array("H", (min(_path_day(source), 65535) for source in groups))

    group_rows = []
    for source, gid in groups.items():
        ids = members[gid]
        order = array("I", sorted(ids, key=lambda i: (sort_keys[i], i)))
        group_rows.append(
            (
                source,
                _normalize(source),
                frozenset(_tokens(source, keep_stopwords=True)),
                order.tobytes(),
                len(ids),
                sum(1 for i in ids if not is_code[i]),
            )
        )

    body: list[bytes] = []
    blocks: dict[str, int] = {}
    body_len = 0
    lists = {}
    for name, postings in (("tokens", tokens), ("words", words), ("firsts", firsts)):
        lists[name], nodes = _word_list(postings)
        blocks[name] = body_len
        body.append(nodes)
        body_len += len(nodes)
    blocks["records"] = body_len
    body.extend(rec_parts)
    body_len += rec_len

    header = marshal.dumps(
        {
            "format": INDEX_FORMAT,
            "key": key,
            "rec_offsets": rec_offsets.tobytes(),
            "node_group": node_group.tobytes(),
            "is_code": bytes(is_code),
            "groups": group_rows,
            "group_day": group_day.tobytes(),
            "entities": entity_rows,
            "lists": lists,
            "blocks": blocks,
        }
    )
    return b"".join([INDEX_HEADER.pack(INDEX_MAGIC, len(header), body_len), header, *body])


class RecallIndex:
    """Read side of the compact index, over bytes or an mmap of the file."""

    def __init__(self, buf: Any) -> None:
        magic, header_len, body_len = INDEX_HEADER.unpack_from(buf, 0)
        if magic != INDEX_MAGIC:
            raise ValueError("not a recall index")
        start = INDEX_HEADER.size
        header = marshal.loads(buf[start:start + header_len])
        if header.get("format") not in (1, INDEX_FORMAT):
            raise ValueError("unknown recall index format")
        self.buf = buf
        self.key: str = header["key"]
        body = start + header_len
        if body + body_len > len(buf):
            raise ValueError("truncated recall index")
        blocks = header["blocks"]
        self.rec_start = body + blocks["records"]
        self.rec_offsets = array("Q")
        self.rec_offsets.frombytes(header["rec_offsets"])
        self.node_group = array("I")
        self.node_group.frombytes(header["node_group"])
        self.is_code: bytes = header["is_code"]
        self.groups: list[tuple] = header["groups"]
        # Format 1 has no dates or joins: it ranks as before until 2 is built.
        self.group_day = array("H")
        self.group_day.frombytes(header.get("group_day") or bytes(2 * len(self.groups)))
        self.entities: list[tuple] = header.get("entities") or []
        lists = header["lists"]
        self.tokens = _WordList(lists["tokens"], buf, body + blocks["tokens"])
        self.words = _WordList(lists["words"], buf, body + blocks["words"])
        self.firsts = _WordList(lists["firsts"], buf, body + blocks["firsts"])

    def candidates(self, terms: list[str]) -> set[int]:
        """Every node whose label or rationale could match a term."""
        hits: set[int] = set()
        for term in terms:
            if len(term) >= 4 and term.isalnum():
                # Inside any word of the label or rationale (a token with
                # punctuation still lies inside label_norm's words).
                self.words.find(term.encode(), hits)
            else:
                # Short or punctuated terms only count as whole label tokens.
                self.tokens.find(f"\n{term}\n".encode(), hits)
            if len(term) < 4:
                # ...or as the start of the label (the startswith bonus).
                self.firsts.find(f"\n{term}".encode(), hits)
        if len(terms) > 1 and all(len(term) < 4 for term in terms):
            # The whole-phrase bonus: the second term opens a label word.
            self.words.find(f"\n{terms[1]}".encode(), hits)
        return hits

    def record(self, node: int) -> tuple:
        base = self.rec_start
        return marshal.loads(self.buf[base + self.rec_offsets[node]:base + self.rec_offsets[node + 1]])

    def order(self, gid: int) -> array:
        order = array("I")
        order.frombytes(self.groups[gid][3])
        return order


def _script_hash() -> str:
    try:
        return hashlib.sha1(Path(__file__).read_bytes()).hexdigest()[:16]
    except OSError:
        return "unknown"


def _index_key(graph_stat: os.stat_result) -> str:
    return f"{INDEX_FORMAT}:{graph_stat.st_size}:{graph_stat.st_mtime_ns}:{_script_hash()}"


def _open_index(path: Path) -> RecallIndex | None:
    import mmap

    try:
        with open(path, "rb") as handle:
            mapped = mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ)
        return RecallIndex(mapped)
    except (OSError, ValueError, EOFError, TypeError, KeyError, struct.error):
        return None


def write_index(graph_path: Path) -> bytes | None:
    """Build the index from graph.json and swap it in atomically."""
    try:
        key = _index_key(graph_path.stat())
        graph = json.loads(graph_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    data = build_index_bytes(graph, key)
    index_path = graph_path.with_name(INDEX_NAME)
    tmp = graph_path.with_name(f"{INDEX_NAME}.{os.getpid()}.tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, index_path)
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass
    return data


def _lock_path(graph_path: Path) -> Path:
    return graph_path.with_name(INDEX_NAME + ".lock")


def _spawn_build(graph_path: Path) -> None:
    """Start one detached index build unless one is already running."""
    lock = _lock_path(graph_path)
    try:
        if time.time() - lock.stat().st_mtime < BUILD_LOCK_STALE_SECONDS:
            return
        lock.unlink()
    except FileNotFoundError:
        pass
    except OSError:
        return
    try:
        os.close(os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644))
    except OSError:
        return
    try:
        import subprocess

        subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), "--build-index", "--graph", str(graph_path)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            close_fds=True,
        )
    except OSError:
        try:
            lock.unlink()
        except OSError:
            pass


def _build_from_lock(graph_path: Path) -> int:
    """The detached builder: build, then release the lock (or retry soon)."""
    lock = _lock_path(graph_path)
    try:
        os.nice(10)
    except OSError:
        pass
    built = write_index(graph_path) is not None
    try:
        if built:
            lock.unlink()
        else:
            # graph.json may be mid-write; let the next prompt retry shortly
            # instead of every prompt starting a fresh 224 MB parse.
            retry_at = time.time() - BUILD_LOCK_STALE_SECONDS + BUILD_RETRY_SECONDS
            os.utime(lock, (retry_at, retry_at))
    except OSError:
        pass
    return 0 if built else 1


def load_index(graph_path: Path) -> RecallIndex | None:
    """The current index, a stale one while a rebuild runs, or None."""
    try:
        graph_stat = graph_path.stat()
    except OSError:
        return None
    index = _open_index(graph_path.with_name(INDEX_NAME))
    if index is not None and index.key == _index_key(graph_stat):
        return index
    if graph_stat.st_size <= INLINE_BUILD_MAX_BYTES:
        data = write_index(graph_path)
        return RecallIndex(data) if data is not None else None
    _spawn_build(graph_path)
    return index


def rank_nodes(
    graph: dict[str, Any],
    prompt: str,
    *,
    limit: int = MAX_RESULTS,
    cwd: str | None = None,
    estate_root: Path | None = None,
) -> list[dict[str, Any]]:
    """Rank a parsed graph. Builds the index in memory; kept for importers."""
    index = RecallIndex(build_index_bytes(graph, "memory"))
    return rank_index(index, prompt, limit=limit, cwd=cwd, estate_root=estate_root)


def _prompt_entities(index: RecallIndex, prompt: str) -> list[int]:
    """The entities a prompt names. A name inside a longer matched name of
    another entity does not count ("Sam" in "Sam Lee")."""
    text = f" {_normalize(prompt)} "
    capitalised = {word.lower() for word in re.findall(r"[A-Za-z0-9]+", prompt) if word[0].isupper()}
    spans: list[tuple[int, int, int]] = []
    for entity, row in enumerate(index.entities):
        for name, needs_capital in row[2]:
            start = text.find(f" {name} ")
            if start < 0 or (needs_capital and name not in capitalised):
                continue
            spans.append((start, start + len(name) + 1, entity))
    found: list[int] = []
    for start, end, entity in spans:
        if entity in found:
            continue
        inside = any(
            other != entity and s <= start and end <= e and e - s > end - start
            for s, e, other in spans
        )
        if not inside:
            found.append(entity)
    return found


def rank_index(
    index: RecallIndex,
    prompt: str,
    *,
    limit: int = MAX_RESULTS,
    cwd: str | None = None,
    estate_root: Path | None = None,
) -> list[dict[str, Any]]:
    """Rank graph nodes for lightweight recall and return only strong matches."""
    if not prompt.strip() or limit <= 0:
        return []

    # A pasted document is not a question. Above this length the prompt is an
    # article, transcript, log, or error dump, and its incidental tokens will
    # always coincidentally anchor two terms somewhere in a 14k-node graph. That
    # is exactly how a pasted agent transcript recalled "npm install" README
    # fragments. The context the user needs is already inside their paste; if the
    # graph is genuinely wanted here, the agent should query it deliberately.
    if len(prompt) > PASTE_THRESHOLD:
        return []

    terms = _tokens(prompt)
    if not terms:
        return []
    terms = terms[:12]

    root = estate_root or Path.cwd()
    _configure(root)
    prompt_terms = set(_tokens(prompt, keep_stopwords=True))
    routed_sources = _routed_sources(set(terms))
    explicit_domains = _prompt_domains(prompt)
    weak_alias_matches = _matched_aliases(prompt, WEAK_DOMAIN_ALIASES)
    corroborated_hints = _corroborated_hints(prompt)
    cwd_match = _cwd_domain(cwd, root)
    domains = explicit_domains or corroborated_hints or ([cwd_match] if cwd_match else [])
    hinted = [d for d in _prompt_hints(prompt) if d not in domains]
    strong_alias_terms = _matched_alias_terms(prompt, STRONG_DOMAIN_ALIASES)
    weak_alias_terms = {
        token
        for _, alias in weak_alias_matches
        for token in _tokens(alias, keep_stopwords=True)
    }
    code_prompt = _looks_like_code_prompt(prompt, terms)
    domain_terms = {
        token
        for domain in domains
        for token in _tokens(domain.replace("/", " "), keep_stopwords=True)
    }
    routing_terms = domain_terms | strong_alias_terms | weak_alias_terms
    topic_terms = [term for term in terms if term not in routing_terms]
    query_phrase = " ".join(terms)

    # Candidate nodes: every node whose label or rationale could hold a match.
    hits = index.candidates(terms)
    hits_by_group: dict[int, list[int]] = {}
    for node in hits:
        hits_by_group.setdefault(index.node_group[node], []).append(node)

    def too_thin(matched: set[str], source: str) -> bool:
        # A single generic match in live code or a product spec is usually the
        # noise that polluted old Recall blocks. Keep one-term matches when the
        # source is durable knowledge, a router/reference, or the prompt is
        # explicitly about code; otherwise require two topical terms.
        return (
            not code_prompt
            and len(topic_terms) >= 2
            and len(matched.intersection(topic_terms)) < 2
            and _source_quality(source) < 2.0
        )

    def make_record(
        node: int, source: str, source_norm: str, source_terms: frozenset, *, require_match: bool = True
    ) -> dict[str, Any] | None:
        label, label_norm, label_tokens, rationale_norm, location = index.record(node)
        label_terms = set(label_tokens)
        # Anchored = the term is a whole word in the node's own label or in its
        # file path. Everything else (substrings, prose in the rationale) is
        # supporting evidence for scoring but can never justify a recall on its
        # own: that is how "problem" in some rationale pulled up unrelated links.
        anchored = {term for term in terms if term in label_terms or term in source_terms}
        matched = anchored | {
            term
            for term in terms
            if len(term) >= 4
            and (term in label_norm or term in source_norm or term in rationale_norm)
        }
        if not matched and require_match:
            return None
        return {
            "node": node,
            "location": location,
            "label": label,
            "label_norm": label_norm,
            "label_terms": label_terms,
            "source": source,
            "source_norm": source_norm,
            "source_terms": source_terms,
            "rationale_norm": rationale_norm,
            "matched": matched,
            "anchored": anchored,
        }

    source_exists = _SourceExists(root)
    records: list[dict[str, Any]] = []
    # Source-only matches: (gid, count, matched, anchored, nodes read already).
    bundles: list[tuple[int, int, set[str], set[str], set[int]]] = []
    document_frequency = Counter({term: 0 for term in terms})

    for gid, (source, source_norm, source_terms, _order, n_all, n_noncode) in enumerate(index.groups):
        if not _source_allowed(source, domains):
            continue
        group_anchored = {term for term in terms if term in source_terms}
        group_matched = group_anchored | {term for term in terms if len(term) >= 4 and term in source_norm}
        group_hits = hits_by_group.get(gid)
        if not group_matched and not group_hits:
            continue
        if not (_source_type_allowed(source, prompt_terms) and source_exists(source)):
            continue
        read: set[int] = set()
        for node in sorted(group_hits or ()):
            if not code_prompt and index.is_code[node]:
                continue
            read.add(node)
            record = make_record(node, source, source_norm, source_terms)
            if record is None or too_thin(record["matched"], source):
                continue
            for term in record["matched"]:
                document_frequency[term] += 1
            records.append(record)
        if group_matched:
            count = (n_all if code_prompt else n_noncode) - len(read)
            if count > 0 and not too_thin(group_matched, source):
                for term in group_matched:
                    document_frequency[term] += count
                bundles.append((gid, count, group_matched, group_anchored, read))

    named_entities = _prompt_entities(index, prompt) if index.entities else []
    if not records and not bundles and not named_entities:
        return []

    # Relevance gate. A prompt earns recall by naming something the estate knows
    # distinctly, not by sharing a common word with 900 nodes. A record survives
    # only if it matched a rare term, or matched two query terms in its own label
    # (so "cart recovery" still lands even though neither word is rare).
    entity_terms = (
        {t for t in terms if _is_estate_entity(t)}
        | set(domain_terms)
        | (_prompt_proper_nouns(prompt) & set(terms))
    )
    distinct_weak_aliases = len(set(weak_alias_matches))

    def keep(source: str, matched: set[str], anchored: set[str]) -> bool:
        topic_evidence = matched.intersection(topic_terms)
        if source in routed_sources:
            return True
        if strong_alias_terms:
            return (
                bool(anchored.intersection(strong_alias_terms))
                if not topic_terms
                else bool(topic_evidence)
            )
        if weak_alias_terms:
            needed = 1 if distinct_weak_aliases >= 2 else 2
            return len(topic_evidence) >= needed
        return len(anchored) >= 2 or bool(anchored & entity_terms)

    gated = [r for r in records if keep(r["source"], r["matched"], r["anchored"])]
    population = len(gated)
    for gid, count, matched, anchored, read in bundles:
        source, source_norm, source_terms = index.groups[gid][:3]
        if not keep(source, matched, anchored):
            continue
        population += count
        # These nodes differ only by label, which costs a generic label 12
        # points and otherwise just orders them. Only the first one per source
        # can ever be shown, so read labels in sort order until it is found.
        best = None
        for node in index.order(gid):
            if node in read or (not code_prompt and index.is_code[node]):
                continue
            record = make_record(node, source, source_norm, source_terms)
            if record is None:
                continue
            bare = record["label_norm"]
            if not (bare in GENERIC_LABELS and bare not in terms):
                best = record
                break
            if best is None:
                best = record
        if best is not None:
            gated.append(best)
    if not gated and not named_entities:
        return []
    # Graph order, so equal scores tie-break exactly as a full scan would.
    records = sorted(gated, key=lambda r: r["node"])

    population = max(population, 1)
    idf = {
        term: math.log((population + 1) / (document_frequency[term] + 1)) + 1.0
        for term in terms
    }
    ranked: list[tuple[float, dict[str, Any]]] = []

    def text_score(record: dict[str, Any], weights: dict[str, float] = idf) -> float:
        score = _source_quality(record["source"])
        for term in record["matched"]:
            weight = weights[term]
            if record["label_norm"] == term:
                score += 10.0 * weight
            elif term in record["label_terms"]:
                score += 6.0 * weight
            elif record["label_norm"].startswith(term):
                score += 4.0 * weight
            elif len(term) >= 4 and term in record["label_norm"]:
                score += 2.5 * weight

            if term in record["source_terms"]:
                score += 1.5 * weight
            elif len(term) >= 4 and term in record["source_norm"]:
                score += 0.75 * weight
            if len(term) >= 4 and term in record["rationale_norm"]:
                score += 1.0 * weight

        coverage = len(record["matched"]) / len(terms)
        score += 6.0 * coverage
        if len(terms) > 1 and query_phrase in record["label_norm"]:
            score += 10.0
        if domains:
            score += 3.0
        if hinted and _source_allowed(record["source"], hinted):
            score += 4.0
        if record["source"] in routed_sources:
            score += 20.0

        bare_label = record["label_norm"]
        if bare_label in GENERIC_LABELS and bare_label not in terms:
            score -= 12.0
        return score

    # Notes joined to an entity the prompt names:
    # gid -> [(join points, depth points, may come by the join alone, line to show)].
    joined: dict[int, list[tuple]] = {}
    for entity in named_entities:
        _label, kind, _names, gids_raw, strength, nodes_raw = index.entities[entity]
        gids = array("I")
        gids.frombytes(gids_raw)
        shown = array("I")
        shown.frombytes(nodes_raw)
        breadth = min(1.0, math.sqrt(ENTITY_BREADTH / max(len(gids), 1)))
        alone = kind not in ENTITY_BOOST_ONLY_KINDS
        for gid, lines, node in zip(gids, strength, shown):
            # A tool's depth says little about the question (every line of a
            # prompt about a tool names the tool), so a tool gives flat points.
            depth = (min(lines, ENTITY_DEPTH_LINES) - 1) / (ENTITY_DEPTH_LINES - 1) if alone else 0.0
            joined.setdefault(gid, []).append(
                (ENTITY_JOIN_POINTS * breadth, ENTITY_DEPTH_POINTS * depth * breadth, alone, node)
            )

    today = date.today().toordinal() - DAY0

    def recency(gid: int) -> float:
        day = index.group_day[gid] if gid < len(index.group_day) else 0
        if not day:
            return 0.0
        return RECENCY_MAX * max(0.0, 1.0 - max(0, today - day) / RECENCY_DAYS)

    for record in records:
        joins = joined.get(index.node_group[record["node"]], ())
        ranked.append((text_score(record) + sum(join[0] + join[1] for join in joins), record))

    # No line cleared the bar by its words: recall the notes about a named
    # person, company or product by the join alone. They are ordered by what is
    # known without reading them; the best few are read and scored like any
    # other line, plus the join.
    if joined and max((score for score, _ in ranked), default=0.0) < 8.0:
        entity_words = {
            word for entity in named_entities for name, _ in index.entities[entity][2] for word in name.split()
        }.intersection(terms)
        # idf counts every line that holds the name, but the gate kept none, so
        # the name's weight can drop below zero. Here it counts at least once.
        join_weights = {**idf, **{word: max(idf[word], 1.0) for word in entity_words}}
        pending: list[tuple[float, int, int, float]] = []
        for gid, joins in joined.items():
            lead = [join for join in joins if join[2]]
            if not lead:
                continue
            source = index.groups[gid][0]
            if not _source_allowed(source, domains):
                continue
            points = sum(join[0] + join[1] for join in joins)
            node = max(lead, key=lambda join: join[0] + join[1])[3]
            hint = 4.0 if hinted and _source_allowed(source, hinted) else 0.0
            pending.append((points + _source_quality(source) + recency(gid) + hint, gid, node, points))
        pending.sort(key=lambda item: (-item[0], item[1]))
        read = 0
        for _first_guess, gid, node, points in pending:
            if read >= ENTITY_READ_MAX:
                break
            source, source_norm, source_terms = index.groups[gid][:3]
            if not code_prompt and index.is_code[node]:
                continue
            if not (_source_type_allowed(source, prompt_terms) and source_exists(source)):
                continue
            read += 1
            record = make_record(node, source, source_norm, source_terms, require_match=False)
            record["matched"] |= entity_words
            record["anchored"] |= entity_words
            ranked.append((text_score(record, join_weights) + points, record))

    if not ranked:
        return []
    # The bar a record must clear ignores its date: a date only reorders the
    # records that already earned a place, so a newer note wins a near-tie.
    top = max(score for score, _ in ranked)
    if top < 8.0:
        return []
    floor = max(8.0, top * 0.65)
    ranked = [
        (score + recency(index.node_group[record["node"]]), score, record)
        for score, record in ranked
        if score >= floor
    ]
    ranked.sort(key=lambda item: (-item[0], item[2]["label"].lower(), item[2]["source"]))

    results: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    seen_sources: set[str] = set()
    for score, _base, record in ranked:
        key = (record["label"].lower(), record["source"])
        if key in seen or record["source"] in seen_sources:
            continue
        seen.add(key)
        seen_sources.add(record["source"])
        results.append(
            {
                "name": record["label"],
                "source": record["source"],
                "location": record["location"],
                "score": round(score, 2),
            }
        )
        if len(results) >= min(limit, MAX_RESULTS):
            break
    return results


# --- hook mode -----------------------------------------------------------------
#
# recall-hook.sh runs this once per prompt. One process reads the payload,
# ranks, formats the [Recall] block and logs its timing; it used to be five jq
# calls, a temp file and a 0.1 s sleep poll around a 3 to 5 s query.


def _log_timing(outcome: str) -> None:
    try:
        from datetime import datetime, timezone

        line = json.dumps(
            {
                "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
                "hook": HOOK_NAME,
                "ms": int(round((time.time() - _T0) * 1000)),
                "outcome": outcome,
            }
        )
        target = os.environ.get("HOOK_TIMING_LOG") or HOOK_TIMING_LOG
        os.makedirs(os.path.dirname(str(target)), exist_ok=True)
        with open(target, "a", encoding="utf-8") as handle:
            handle.write(line + "\n")
    except Exception:
        pass


def _shell_text(value: Any) -> str:
    """What `$(jq -r '.x // empty')` gives bash: no NULs, no trailing newlines."""
    if not isinstance(value, str):
        return ""
    return value.replace("\x00", "").rstrip("\n")


def _jq_compact(value: Any) -> str:
    """The bytes `jq -cn` prints for value (jq also escapes DEL)."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("\x7f", "\\u007f")


def hook_main(graph: str, limit: int, timeout: int, estate: str | None = None) -> int:
    def on_alarm(_signum: int, _frame: Any) -> None:
        _log_timing("error")
        os._exit(0)

    outcome = "error"
    output = ""
    try:
        if timeout > 0:
            signal.signal(signal.SIGALRM, on_alarm)
            signal.alarm(timeout)
        try:
            payload = json.loads(sys.stdin.read() or "null")
        except ValueError:
            payload = None
        if not isinstance(payload, dict):
            payload = {}
        prompt = _shell_text(payload.get("prompt"))
        # jq's `//` only skips null and false, so an empty cwd stays empty.
        cwd = payload.get("cwd")
        cwd = _shell_text(payload.get("working_directory") if cwd is None or cwd is False else cwd)
        graph_path = Path(graph).resolve()
        estate_root = Path(estate).resolve() if estate else graph_path.parent.parent
        _configure(estate_root)
        # Prompts with nothing rankable (empty, "ok", a paste) skip the index.
        rankable = bool(prompt.strip()) and len(prompt) <= PASTE_THRESHOLD and bool(_tokens(prompt))
        index = load_index(graph_path) if rankable else None
        if index is None:
            outcome = "skip"
        else:
            results = rank_index(index, prompt, limit=max(0, limit), cwd=cwd, estate_root=estate_root)
            entries = [
                str(hit["name"]) if (hit.get("source") or "") == "" else f"{hit['name']} ({hit['source']})"
                for hit in results
            ]
            lines = "\n".join(entries).split("\n")[:limit] if entries else []
            text = "\n".join(lines).rstrip("\n")
            if text:
                block = "\n".join(f"- {line}" for line in text.split("\n"))
                context = f"[Recall]\n{block}\n[End recall]"
                output = _jq_compact(
                    {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": context}}
                ) + "\n"
            outcome = "ok"
        signal.alarm(0)
    except Exception:
        output = ""
        outcome = "error"
        signal.alarm(0)
    if output:
        sys.stdout.write(output)
        sys.stdout.flush()
    _log_timing(outcome)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Return relevant graphify nodes for lightweight recall")
    parser.add_argument("--graph", help="graph.json (default: your NeoCortex brain, from setup's settings)")
    parser.add_argument("--query")
    parser.add_argument("--limit", type=int, default=MAX_RESULTS)
    parser.add_argument("--cwd")
    parser.add_argument("--debug", action="store_true")
    parser.add_argument("--hook", action="store_true", help="read a UserPromptSubmit payload on stdin, print hook JSON")
    parser.add_argument("--timeout", type=int, default=0, help="hook mode: give up after this many seconds")
    parser.add_argument("--build-index", action="store_true", help="build the compact index now")
    parser.add_argument("--estate", help="the NeoCortex folder (default: the folder that holds graphify-out)")
    args = parser.parse_args()
    if not args.graph:
        try:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            import paths

            args.estate = args.estate or paths.estate()
            args.graph = paths.graph_path(args.estate)
        except Exception:
            if args.hook:
                return 0
            raise

    if args.hook:
        return hook_main(args.graph, args.limit, args.timeout, args.estate)
    graph_path = Path(args.graph).resolve()
    _configure(Path(args.estate).resolve() if args.estate else graph_path.parent.parent)
    if args.build_index:
        return _build_from_lock(graph_path)

    query = args.query if args.query is not None else sys.stdin.read()
    index = load_index(graph_path)
    if index is None:
        print("[]")
        return 0

    estate_root = Path(args.estate).resolve() if args.estate else graph_path.parent.parent
    results = rank_index(index, query, limit=max(0, args.limit), cwd=args.cwd, estate_root=estate_root)
    if args.debug:
        debug_domains = (
            _prompt_domains(query)
            or _corroborated_hints(query)
            or ([d] if (d := _cwd_domain(args.cwd, estate_root)) else [])
        )
        payload: Any = {
            "terms": _tokens(query)[:12],
            "domains": debug_domains,
            "entities": [index.entities[entity][0] for entity in _prompt_entities(index, query)],
            "results": results,
        }
    else:
        payload = results
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
