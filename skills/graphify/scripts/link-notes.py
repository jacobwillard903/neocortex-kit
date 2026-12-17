#!/usr/bin/env python3
"""link-notes: join a graphify brain's notes to each other, by code, with no AI tokens.

Why: graphify extracts each file on its own. The same person, company or tool then sits in
graph.json once per file that names it, and two notes that point at each other by path share no
edge, so recall cannot walk from one note to the related ones. This pass runs AFTER a full build
or an --update and adds two kinds of link to graphify-out/graph.json:

1. Entities. One node per name (id `entity_<name>`, label `<Name> (<kind>)`, file_type `concept`).
   Names come from proper-name labels that graphify nodes carry in two or more files, and from an
   optional names list the person keeps (default `system/references/brain-names.md` under the
   folder that holds graphify-out/; one line per name, `- Name | kind | alias, alias`, plus
   `| copies only` for a name that sits in nearly every note).
   - every node whose whole label IS the name (a "copy")
       copy --semantically_similar_to--> entity
   - for a names-list entity, a note with no copy whose facts name it: ONE fact per note
       fact --references--> entity
   - the entity back to the notes most about it, at most OUT_CAP of them
       entity --conceptually_related_to--> note's main node
2. Notes that name each other: when file A's text gives file B's path
       A's main node --references--> B's main node   (at most OUT_CAP per file)
   A path named by more than POPULAR_CAP files (a router, a rules index) is common knowledge,
   like a stop word, and gets no edges.

Hub shape: graphify recall walks edges forward and stops at very busy nodes, so facts point INTO
an entity (a big entity is a dead end in a walk, not a flood) and an entity points OUT to at most
OUT_CAP notes. Entity labels carry a "(person)" style suffix so an exact query for the name still
starts on the notes' own copies.

Safety:
- Nothing graphify made is changed or removed. Copies are KEPT; this adds nodes and edges only, so
  no id is ever gone and no file's node count moves.
- Every node and edge it adds has source_file "" and added_by "graphify-link-notes". An --update
  re-extracts by source_file, so it keeps them.
- One edge per node pair at most, never a pair graphify already joined (graphify's merge is
  undirected and would fold the two).
- dedup_safe() drops any entity label graphify's own dedup could fold into another node.
- A re-run removes every added_by item first and rebuilds, so it is idempotent: two runs give the
  same file byte for byte.
- Writes graph.json only under a lock (graphify-out/link-notes.lock, mkdir), after a gzip backup in
  graphify-out/backups (keeps KEEP_BACKUPS), through a temp file and a rename. It refuses to write
  if graph.json changed while it worked.

Run it from the folder that holds graphify-out/, with the brain's interpreter:
  "$(cat graphify-out/.graphify_python)" link-notes.py
      [--graph PATH] [--names PATH] [--out PATH] [--dry-run] [--stats] [--report PATH]
      [--lock-held] [--wait SECS]
Exit 75: another run holds the lock; nothing was touched.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
import shutil
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

TAG = "graphify-link-notes"
OUT_CAP = 40        # entity -> notes, and file -> files it names
POPULAR_CAP = 60    # a path named by more files than this gets no names-it edges
KEEP_BACKUPS = 2    # this script's own gzip backups
NAMES_FILE = Path("system") / "references" / "brain-names.md"   # under the brain's root folder

# graphify's relation list. Nothing else is written.
ALLOWED_RELATIONS = {"calls", "implements", "references", "cites", "conceptually_related_to",
                     "shares_data_with", "semantically_similar_to", "rationale_for", "part_of",
                     "contains", "depends_on", "causes", "contradicts", "measured_by", "supersedes"}

# Auto groups: generic headings that look like names but are not one thing.
AUTO_STOP_LAST = {"source", "sources", "section", "notes", "summary", "scorecard", "overview",
                  "checklist", "page", "feature", "features", "table", "pattern", "skill"}

# Paths in a note's text: split on characters a path does not hold (linear; one regex for
# "a path" backtracks on long notes).
WORD = re.compile(r"[^\s`'\"()\[\]<>{},;|*]+")
TEXT_EXT = {".md", ".txt", ".mjs", ".js", ".ts", ".tsx", ".py", ".sh", ".json", ".html",
            ".sql", ".swift", ".yaml", ".yml", ".csv"}

E = lambda **k: k  # noqa: E731


# --------------------------------------------------------------------------------------------
def norm(label) -> str:
    """graphify.dedup._norm: the key graphify's own dedup compares."""
    label = unicodedata.normalize("NFKC", "" if label is None else str(label))
    return re.sub(r"[\W_]+", " ", label.casefold(), flags=re.UNICODE).strip()


def strip_diacritics(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", strip_diacritics(text).lower()).strip("_")


_WORDS: set[str] | None = None


def _common(word: str) -> bool:
    """A dictionary word (macOS and most Linux systems ship /usr/share/dict/words)."""
    global _WORDS
    if _WORDS is None:
        try:
            _WORDS = {w.strip() for w in open("/usr/share/dict/words") if w.strip().islower()}
        except OSError:
            _WORDS = set()
    t = word.lower()
    forms = {t}
    if t.endswith("s"): forms.add(t[:-1])
    if t.endswith(("es", "ed")): forms.add(t[:-2])
    if t.endswith("d"): forms.add(t[:-1])
    if t.endswith("ing"): forms |= {t[:-3], t[:-3] + "e"}
    if t.endswith("ies"): forms.add(t[:-3] + "y")
    return any(f in _WORDS for f in forms)


def looks_like_a_name(label: str) -> bool:
    """A proper name (Acme Corp, Ada Lovelace, University of Somewhere), not a heading (Findings)."""
    if len(label) > 48 or any(c in label for c in ":(),/"):
        return False
    if re.search(r"\d{5,}|\.(md|py|js|ts|json|html)$", label, re.I):
        return False
    if sum(c.isdigit() for c in label) > 0.3 * len(label):
        return False
    toks = re.findall(r"[\w'’.&-]+", label)
    if not 1 <= len(toks) <= 5 or toks[-1].lower() in AUTO_STOP_LAST:
        return False
    if len(toks) == 1 and len(toks[0]) < 4:
        return False
    proper = 0
    for t in toks:
        if t.lower() in {"of", "and", "the", "for", "at", "de", "in", "on", "&", "by", "to", "a", "an"}:
            continue
        if not (t[0].isupper() or t[0].isdigit() or any(c.isupper() for c in t[1:])):
            return False
        core = re.sub(r"[’'.-]s?$", "", t)
        parts = [p for p in re.split(r"[-.&’']", core) if p]
        if len(toks) == 1 and len(parts) == 1 and not any(c.isupper() for c in core[1:]):
            # one plain word: a compound of two dictionary words is a heading (Worktree, Timestamp)
            w = core.lower()
            if any(_common(w[:i]) and _common(w[i:]) for i in range(3, len(w) - 2)):
                return False
        for p in parts:
            if any(c.isupper() for c in p[1:]) or (len(p) >= 3 and not p.isdigit() and not _common(p)):
                proper += 1
                break
    return proper >= 1


def names_from_list(path: Path) -> list[dict]:
    """The person's names list: `- Name | kind | alias, alias [| copies only]`, one per line."""
    out = []
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return out
    fenced = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("```"):
            fenced = not fenced
            continue
        if fenced or not re.match(r"[-*]\s+\S", s):
            continue
        cells = [c.strip() for c in s[1:].strip().split("|")]
        name = cells[0]
        if not name:
            continue
        kind = re.sub(r"[^\w -]", "", cells[1]).strip().lower() if len(cells) > 1 else ""
        aliases = [a.strip() for a in cells[2].split(",")] if len(cells) > 2 else []
        flags = " ".join(cells[3:]).lower()
        copy = [name] + [a for a in aliases if a and a != name]
        # a fact names it when its label holds the name or an alias of 3+ characters, as a word
        names = [r"(?<![\w])" + re.escape(strip_diacritics(a)) + r"(?![\w])" for a in copy if len(a) >= 3]
        key = slug(name) or "n" + hashlib.md5(name.encode("utf-8")).hexdigest()[:8]
        out.append(E(key=key, name=name, kind=kind or "entity", copy=copy, names=names,
                     facts="copies only" not in flags, about="From the names list."))
    return out


# --------------------------------------------------------------------------------------------
def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def links_key(g: dict) -> str:
    return "links" if "links" in g else "edges"


def strip_own(g: dict) -> tuple[int, int]:
    lk = links_key(g)
    n0, e0 = len(g["nodes"]), len(g[lk])
    g["nodes"] = [n for n in g["nodes"] if n.get("added_by") != TAG]
    g[lk] = [e for e in g[lk] if e.get("added_by") != TAG]
    return n0 - len(g["nodes"]), e0 - len(g[lk])


def date_in(path: str) -> str:
    m = re.search(r"(20\d\d-\d\d-\d\d)", path)
    return m.group(1) if m else ""


def names_paths(files: set[str], root: Path) -> dict[str, list[str]]:
    """file -> the brain files its text names by path, in text order (kept directed).
    source_file values may be relative to the root (usual) or absolute; both are matched."""
    rel_of: dict[str, str] = {}
    for f in files:
        p = Path(f)
        if p.is_absolute():
            try:
                rel_of[str(p.relative_to(root))] = f
            except ValueError:
                rel_of[f] = f
        else:
            rel_of[f] = f
    prefixes = [str(root) + "/", "./"]
    try:
        prefixes.insert(1, "~/" + str(root.relative_to(Path.home())) + "/")
    except ValueError:
        pass
    out: dict[str, list[str]] = {}
    for f in sorted(files):
        p = Path(f) if Path(f).is_absolute() else root / f
        if p.suffix.lower() not in TEXT_EXT:
            continue
        try:
            if p.stat().st_size > 1_500_000:
                continue
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        seen: dict[str, None] = {}
        for tok in WORD.findall(text):
            if "/" not in tok:
                continue
            for pre in prefixes:
                if tok.startswith(pre):
                    tok = tok[len(pre):]
            tok = tok.rstrip(".,:")
            t = rel_of.get(tok)
            if t and t != f:
                seen.setdefault(t)
        if seen:
            out[f] = list(seen)
    return out


def dedup_safe(nodes: list[dict], new_ids: set[str]) -> tuple[list[tuple[str, str, float]], str]:
    """Joiner nodes graphify's dedup could fold into another node, and how that was checked.
    1. graphify's own pass-2 rules run on every label (a superset of its LSH neighbours);
    2. else (another graphify version) graphify's deduplicate_entities on the whole graph, and any
       joiner id that does not come back;
    3. else graphify has no dedup step here and nothing can fold."""
    try:
        from graphify import dedup as D
    except ImportError:
        return [], "graphify has no dedup module; nothing can fold"
    try:
        from rapidfuzz import process
        from rapidfuzz.distance import Jaro, JaroWinkler
        need = ("_entropy", "_ENTROPY_THRESHOLD", "_is_variant_pair", "_short_label_blocked",
                "_numeric_tokens_differ", "_crossfile_fileanchored_blocked", "_MERGE_THRESHOLD")
        if not all(hasattr(D, x) for x in need):
            raise ImportError("dedup internals differ")
    except ImportError:
        if not hasattr(D, "deduplicate_entities"):
            return [], "graphify has no dedup step; nothing can fold"
        def gone(ns):
            kept, _ = D.deduplicate_entities([dict(n) for n in ns], [], communities={})
            return {n.get("id") for n in ns} - {n.get("id") for n in kept}
        old = [n for n in nodes if n["id"] not in new_ids]
        new = [n for n in nodes if n["id"] in new_ids]
        try:
            base = gone(old)
            if not (gone(nodes) - base):
                return [], "graphify deduplicate_entities"
            # a fold either way round (the joiner node lost, or it won over another node), found by
            # adding the joiner nodes one at a time; a node whose arrival folds anything is left out
            bad, cur, cur_gone = [], list(old), base
            for n in new:
                g2 = gone(cur + [n])
                extra = g2 - cur_gone
                if extra:
                    bad.append((n["id"], sorted(extra - {n["id"]})[0] if extra - {n["id"]} else "?", 0.0))
                else:
                    cur.append(n); cur_gone = g2
            return bad, "graphify deduplicate_entities"
        except ValueError as err:   # e.g. nodes from more than one repo: graphify will not dedup them
            return [], f"graphify deduplicate_entities refused ({err}); nothing it would fold"
    cand, seen = [], set()
    for n in nodes:   # pass 2 takes the FIRST node of each normalized label, in graph order
        if n.get("file_type") == "code":
            continue
        k = norm(n.get("label", n.get("id", "")))
        if k and k not in seen:
            seen.add(k)
            if D._entropy(n.get("label", "")) >= D._ENTROPY_THRESHOLD:
                cand.append(n)
    keys = [norm(n.get("label", "")) for n in cand]
    bad = []
    for i, n in enumerate(cand):
        if n["id"] not in new_ids:
            continue
        a = keys[i]
        for _, score, j in process.extract(a, keys, scorer=JaroWinkler.normalized_similarity,
                                           score_cutoff=0.87, limit=None):
            m, b = cand[j], keys[j]
            if j == i or a == b:
                continue
            xfile = (n.get("source_file") or "") != (m.get("source_file") or "")
            s = (Jaro if xfile and max(len(a), len(b)) >= 12 else JaroWinkler).normalized_similarity(a, b) * 100
            lo, hi = sorted((a, b), key=len)
            if (D._is_variant_pair(a, b) or D._short_label_blocked(a, b, s) or (hi.startswith(lo) and hi != lo)
                    or D._numeric_tokens_differ(a, b) or D._crossfile_fileanchored_blocked(n, m)):
                continue
            # a build calls deduplicate_entities with communities={}, so the community boost never applies
            if s >= D._MERGE_THRESHOLD:
                bad.append((n["id"], m["id"], round(s, 1)))
    return bad, "graphify pass-2 rules"


# --------------------------------------------------------------------------------------------
def join(g: dict, root: Path, names_file: Path) -> dict:
    """Strip old joiner work, then add it back from the current graph. Returns a report."""
    # an entity node keeps the group the last clustering gave it
    kept_comm = {n["id"]: (n["community"], n.get("community_name")) for n in g["nodes"]
                 if n.get("added_by") == TAG and n.get("community") is not None}
    removed_n, removed_e = strip_own(g)
    lk = links_key(g)
    nodes, links = g["nodes"], g[lk]
    by_id = {n["id"]: n for n in nodes}
    sf = {n["id"]: (n.get("source_file") or "") for n in nodes}

    pair_taken = set()
    deg_in_file: Counter = Counter()
    for e in links:
        s, t = e.get("source"), e.get("target")
        pair_taken.add((s, t)); pair_taken.add((t, s))
        if sf.get(s) and sf.get(s) == sf.get(t):
            deg_in_file[s] += 1; deg_in_file[t] += 1

    files: dict[str, list[str]] = defaultdict(list)
    for n in nodes:
        if sf[n["id"]]:
            files[sf[n["id"]]].append(n["id"])
    # A note's main node: its document node (id ..._doc / ..._document), else a node on line 1,
    # else the node most joined inside the file. Facts point up into it.
    def line1(i):
        return re.fullmatch(r"(?:L|line |lines )?1(?:\s*-\s*\d+)?", str(by_id[i].get("source_location") or "").strip()) is not None
    main = {}
    for f, ids in files.items():
        docs = [i for i in ids if re.search(r"_(?:doc|document)$", i)] or [i for i in ids if line1(i)] or ids
        main[f] = max(docs, key=lambda i: deg_in_file[i])

    new_nodes: list[dict] = []
    new_edges: list[dict] = []
    why = Counter()

    def add_edge(s, t, rel, conf, score, kind):
        if s == t or (s, t) in pair_taken:
            why[f"skip {kind}: pair already joined"] += 1
            return False
        assert rel in ALLOWED_RELATIONS
        pair_taken.add((s, t)); pair_taken.add((t, s))
        new_edges.append({"source": s, "target": t, "relation": rel, "confidence": conf,
                          "confidence_score": score, "weight": 1.0, "source_file": "",
                          "source_location": "", "added_by": TAG, "join": kind})
        why[kind] += 1
        return True

    # ---- entities ------------------------------------------------------------------------
    ents = []
    known: set[str] = set()
    for e in names_from_list(names_file):
        if e["key"] and e["key"] not in known:
            ents.append(e); known.add(e["key"])
    alias_owner: dict[str, int] = {}
    for i, e in enumerate(ents):
        for a in e["copy"]:
            alias_owner.setdefault(norm(a), i)

    # auto groups: one proper-name label carried by nodes in two or more files. A label that names
    # a listed entity ("Acme Corp client") is a fact about it instead.
    curated_rx = [re.compile(r) for e in ents for r in e["names"]]
    label_files: dict[str, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))
    for n in nodes:
        if n.get("file_type") != "code" and sf[n["id"]]:
            label_files[norm(n.get("label"))][sf[n["id"]]].append(n.get("label") or "")
    for k, fl in sorted(label_files.items()):
        if len(fl) < 2 or k in alias_owner or not k:
            continue
        lab = Counter(l for ls in fl.values() for l in ls).most_common(1)[0][0]
        if looks_like_a_name(lab) and not any(r.search(strip_diacritics(lab)) for r in curated_rx):
            alias_owner[k] = len(ents)
            ents.append(E(key=slug(lab), name=lab, kind="entity", copy=[lab], names=[], facts=False,
                          about="", auto=True))

    taken_ids = set(by_id)
    for e in ents:
        eid = "entity_" + (e["key"] or slug(e["name"]))
        while eid in taken_ids:
            eid += "_joined"
        e["id"] = eid
        taken_ids.add(eid)
        e["rx"] = [re.compile(r) for r in e["names"]]

    copies: dict[int, list[str]] = defaultdict(list)           # entity -> copy node ids
    for n in nodes:
        if n.get("file_type") == "code" or not sf[n["id"]]:
            continue
        i = alias_owner.get(norm(strip_diacritics(n.get("label") or "")))
        if i is None:
            i = alias_owner.get(norm(n.get("label")))
        if i is not None:
            copies[i].append(n["id"])

    namers: dict[int, dict[str, list[str]]] = defaultdict(lambda: defaultdict(list))  # entity -> file -> ids
    fact_ents = [(i, e) for i, e in enumerate(ents) if e.get("facts", True) and e["rx"]]
    copy_set = {c for cs in copies.values() for c in cs}
    for n in nodes:
        f = sf[n["id"]]
        if not f or n.get("file_type") == "code" or n["id"] in copy_set:
            continue
        lab = strip_diacritics(n.get("label") or "")
        for i, e in fact_ents:
            if any(r.search(lab) for r in e["rx"]):
                namers[i][f].append(n["id"])

    ent_stats = {}
    for i, e in enumerate(ents):
        cs = copies.get(i, [])
        nm = namers.get(i, {})
        copy_files = Counter(sf[c] for c in cs)
        note_files = set(copy_files) | set(nm)
        if not note_files or (e.get("auto") and len(copy_files) < 2):
            continue
        label = f"{e['name']} ({e['kind']})"
        node = {"id": e["id"], "label": label, "file_type": "concept", "source_file": "",
                "source_location": "", "norm_label": strip_diacritics(label).lower(),
                "rationale": (f"One node for {e['name']} across every note that names it. {e['about']}").strip(),
                "added_by": TAG, "entity_kind": e["kind"], "aliases": e["copy"]}
        new_nodes.append(node)
        inward_from: dict[str, str] = {}
        for c in sorted(cs, key=lambda c: (sf[c], c)):
            if add_edge(c, e["id"], "semantically_similar_to", "INFERRED", 0.95, "same_thing"):
                inward_from.setdefault(sf[c], c)
        for f in sorted(nm):
            if f in copy_files:
                continue
            ids = nm[f]
            best = min(ids, key=lambda x: (len(by_id[x].get("label") or ""), -deg_in_file[x], x))
            if add_edge(best, e["id"], "references", "INFERRED", 0.85, "names_entity"):
                inward_from[f] = best
        rank = sorted(note_files, key=lambda f: (-(len(nm.get(f, [])) + 2 * copy_files.get(f, 0)),
                                                 -int(date_in(f).replace("-", "") or 0), f))
        out = 0
        for f in rank:
            if out >= OUT_CAP:
                break
            m = main.get(f)
            if m and m != inward_from.get(f) and add_edge(e["id"], m, "conceptually_related_to",
                                                         "INFERRED", 0.75, "entity_note"):
                out += 1
        ent_stats[e["id"]] = {"label": label, "copies": len(cs), "copy_files": len(copy_files),
                              "notes": len(note_files), "out": out}

    # No borrowed group on a new entity node: the next clustering gives it one.
    for n in new_nodes:
        if n["id"] in kept_comm:
            n["community"], n["community_name"] = kept_comm[n["id"]]

    # ---- notes that name each other ------------------------------------------------------
    named = names_paths(set(files), root)
    popularity = Counter(t for ts in named.values() for t in set(ts))
    for f, targets in sorted(named.items()):
        out = 0
        for t in targets:
            if popularity[t] > POPULAR_CAP:
                why["skip names_file: target is common knowledge"] += 1
                continue
            if out >= OUT_CAP:
                why["skip names_file: over the per-file cap"] += 1
                continue
            if add_edge(main[f], main[t], "references", "EXTRACTED", 1.0, "names_file"):
                out += 1

    bad, checked_by = dedup_safe(nodes + new_nodes, {n["id"] for n in new_nodes})
    if bad:
        drop = {a for a, _, _ in bad}
        new_nodes = [n for n in new_nodes if n["id"] not in drop]
        new_edges = [ed for ed in new_edges if ed["source"] not in drop and ed["target"] not in drop]
        why["entities dropped: graphify dedup could fold them"] = len(drop)

    g["nodes"] = nodes + new_nodes
    g[lk] = links + new_edges
    return {"removed_old": [removed_n, removed_e], "added_nodes": len(new_nodes), "added_edges": len(new_edges),
            "by_kind": dict(why), "dedup_risk": bad, "dedup_checked_by": checked_by, "entities": ent_stats,
            "names_file": str(names_file) if names_file.exists() else None,
            "popular_paths": [p for p, c in popularity.most_common() if c > POPULAR_CAP]}


# --------------------------------------------------------------------------------------------
def stats(g: dict) -> dict:
    """Cross-file joining: direct edges between files, and files joined through an entity."""
    lk = links_key(g)
    sf = {n["id"]: (n.get("source_file") or "") for n in g["nodes"]}
    ent = {n["id"] for n in g["nodes"] if n.get("added_by") == TAG}
    files = {f for f in sf.values() if f}
    direct: dict[str, set] = defaultdict(set)
    via: dict[str, set] = defaultdict(set)   # entity -> files
    cross = 0
    for e in g[lk]:
        a, b = sf.get(e.get("source"), ""), sf.get(e.get("target"), "")
        if a and b and a != b:
            cross += 1; direct[a].add(b); direct[b].add(a)
        elif e.get("source") in ent and b:
            via[e["source"]].add(b)
        elif e.get("target") in ent and a:
            via[e["target"]].add(a)
    joined = {f for f in files if direct[f]}
    joined_any = set(joined)
    for fs in via.values():
        if len(fs) >= 2:
            joined_any |= fs
    return {"nodes": len(g["nodes"]), "edges": len(g[lk]), "cross_file_edges": cross,
            "joiner_edges": sum(1 for e in g[lk] if e.get("added_by") == TAG),
            "files": len(files), "files_alone_direct": len(files - joined),
            "files_alone_any": len(files - joined_any)}


# --------------------------------------------------------------------------------------------
def take_lock(lockdir: Path, wait: int) -> bool:
    deadline = time.time() + wait
    while True:
        try:
            lockdir.mkdir()
            return True
        except FileExistsError:
            if time.time() >= deadline:
                return False
            time.sleep(min(30, max(1, wait)))


def backup(src: Path, backups: Path) -> Path:
    backups.mkdir(parents=True, exist_ok=True)
    dst = backups / f"graph.{time.strftime('%Y%m%d-%H%M%S')}.before-link-notes.json.gz"
    with open(src, "rb") as fi, gzip.open(dst, "wb", compresslevel=6) as fo:
        shutil.copyfileobj(fi, fo, 1 << 20)
    for old in sorted(backups.glob("graph.*.before-link-notes.json.gz"))[:-KEEP_BACKUPS]:
        old.unlink()
    return dst


def write(g: dict, dst: Path, stamp: tuple | None) -> None:
    tmp = dst.with_name(f".{dst.name}.link-notes.tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(g, fh, indent=2)   # graphify's own graph.json format
    if stamp is not None:
        st = dst.stat()
        if (st.st_size, st.st_mtime_ns) != stamp:
            tmp.unlink()
            raise SystemExit(f"REFUSING: {dst} changed while the joiner ran; nothing written. Run it again.")
    os.replace(tmp, dst)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--graph", type=Path, default=Path("graphify-out") / "graph.json",
                    help="the brain (default: graphify-out/graph.json under the current folder)")
    ap.add_argument("--root", type=Path, help="the folder the notes live in (default: the graph's graphify-out/ parent)")
    ap.add_argument("--names", type=Path, help=f"the names list (default: <root>/{NAMES_FILE})")
    ap.add_argument("--out", type=Path, help="write here instead of over --graph (no lock, no backup)")
    ap.add_argument("--dry-run", action="store_true", help="join and report, write nothing")
    ap.add_argument("--lock-held", action="store_true", help="the caller already holds the brain's lock")
    ap.add_argument("--wait", type=int, default=0, help="seconds to wait for another run's lock")
    ap.add_argument("--stats", action="store_true", help="only measure the graph")
    ap.add_argument("--report", type=Path, help="also write the JSON report here")
    a = ap.parse_args()

    graph = a.graph.resolve()
    if not graph.exists():
        print(f"link-notes: no graph at {graph}. Run it from the folder that holds graphify-out/, or pass --graph.")
        return 2
    root = (a.root or graph.parent.parent).resolve()
    names_file = a.names or (root / NAMES_FILE)
    lockdir = graph.parent / "link-notes.lock"
    backups = graph.parent / "backups"

    t0 = time.time()
    in_place = not a.out and not a.dry_run and not a.stats
    own_lock = False
    if in_place and not a.lock_held:
        if not take_lock(lockdir, a.wait):
            print(f"link-notes: another run holds {lockdir}; not touching the brain. If nothing is running, "
                  f"remove that folder and run again.")
            return 75
        own_lock = True
    try:
        st = graph.stat()
        stamp = (st.st_size, st.st_mtime_ns)
        g = load(graph)
        before = stats(g)
        if a.stats:
            print(json.dumps(before, indent=1))
            return 0
        rep = join(g, root, names_file)
        after = stats(g)
        rep["before"], rep["after"] = before, after
        if a.dry_run:
            pass
        elif a.out:
            write(g, a.out, None)
        else:
            rep["backup"] = str(backup(graph, backups))
            write(g, graph, stamp)
        if a.report:
            a.report.write_text(json.dumps(rep, indent=1, ensure_ascii=False))
    finally:
        if own_lock:
            try:
                lockdir.rmdir()
            except OSError:
                pass
    b, f = rep["before"], rep["after"]
    print(f"link-notes: {'dry run, ' if a.dry_run else ''}removed {rep['removed_old'][0]} nodes / "
          f"{rep['removed_old'][1]} edges of its own last run; added {rep['added_nodes']} entity nodes, "
          f"{rep['added_edges']} edges {rep['by_kind']}")
    print(f"  cross-file edges {b['cross_file_edges']} -> {f['cross_file_edges']} (plus {f['joiner_edges']} joiner edges);"
          f" files with no link to another file {b['files_alone_any']} -> {f['files_alone_any']} of {f['files']}")
    print(f"  names list: {rep['names_file'] or 'none (' + str(names_file) + ')'}; dedup check: {rep['dedup_checked_by']}")
    if rep["dedup_risk"]:
        print(f"  WARNING: {len(rep['dedup_risk'])} entity label(s) graphify dedup could fold; left out: {rep['dedup_risk'][:5]}")
    print(f"  {time.time() - t0:.0f}s" + ("" if a.dry_run or a.out else f"; backup {rep.get('backup')}"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
