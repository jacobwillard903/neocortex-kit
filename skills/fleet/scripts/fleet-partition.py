#!/usr/bin/env python3
"""
fleet-partition.py: split a messy list of asks into groups that share no file,
one T3 thread per group.

Why files are the axis (measured 2026-09-19 on a real estate):
438 ship-script invocations across 104 lanes produced 94 landings, 4.7 attempts
per landing. The retries came from parallel work touching the same files against
one moving main: every landing broke the next one's test pins and typechecks.
Asks that share a file therefore go in ONE thread; groups that share nothing can
all run at once.

Since 2026-10-04 there is no coordinator window: each group becomes its own
thread that owns its fix end to end.

Two modes:

  map        asks (one per line, or a ledger table) -> candidate files per ask.
             Deterministic: keyword extraction + ripgrep/grep over the repo.
             Free, no model. Good enough to group; a thread still discovers
             the truth.

  plan       asks-with-files JSON -> groups. Two asks are linked when they share
             a file; each connected set of asks is one thread. A file wanted by a
             third of the asks is shared infrastructure and links nothing.

Usage:
  fleet-partition.py map  --repo <dir> --asks <file> [--out asks.json] [--top N]
  fleet-partition.py plan --asks-json asks.json [--out PLAN.md] [--json-out groups.json]
  fleet-partition.py auto --repo <dir> --asks <file> [--out PLAN.md] [--json-out groups.json]

Standard library only (python3). Bundled with the fleet skill.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict

# Words that match everything and partition nothing.
STOP = set("""
a an the and or but if then than that this these those with without from into onto for to of on in at by
is are was were be been being do does did done doing have has had get got make made
i we you it they them he she his her our your their my me us
not no never always all any some every each other another same
want wants need needs should would could can cannot will just like
change changes changed fix fixes fixed update updates add adds added remove removes removed
make making build built page pages screen screens thing things stuff look looks looking
good bad better best new old more less very really kind sort maybe also too so
when where what which who why how there here now then still yet already
one two three first second last next left right top bottom up down out off over under
""".split())

# Extensions worth partitioning on.
CODE_EXT = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".sql", ".css", ".py", ".sh")

# A file both lanes only READ is not a conflict; a file either lane WRITES is.
# We cannot know writes ahead of time, so we treat a shared file as a conflict
# and let the plan be conservative. Shared *test* files are the specific thing
# that bit us (pins, row counts, question counts), so they weigh double.
TEST_HINT = re.compile(r"(__tests__|\.test\.|\.spec\.|/e2e/)")


_INDEX: dict[str, str] | None = None


def build_index(repo: str) -> dict[str, str]:
    """Read every code file under repo ONCE. 240 greps was 2+ minutes; this is one pass."""
    global _INDEX
    if _INDEX is not None:
        return _INDEX
    skip = {"node_modules", ".next", "coverage", "dist", ".git", "build", ".turbo", "playwright-report"}
    idx: dict[str, str] = {}
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in skip and not d.startswith(".")]
        for fn in files:
            if not fn.endswith(CODE_EXT) or ".generated." in fn:
                continue
            full = os.path.join(root, fn)
            try:
                if os.path.getsize(full) > 400_000:
                    continue
                body = open(full, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            rel = os.path.relpath(full, repo)
            idx[rel] = (rel + "\n" + body).lower()
    _INDEX = idx
    print(f"  indexed {len(idx):,} files", file=sys.stderr)
    return idx


def search(repo: str, term: str, limit: int) -> list[tuple[str, int]]:
    """Files matching `term`, scored. Returns (path, score) best first.

    A term in the PATH is the real signal: "invoices" lives in
    `app/(dashboard)/[team]/invoices/`, "merge" in `contacts/merge/`.
    A term merely mentioned in a body is weak - "duplicates" appears in a dozen
    unrelated files, which is how an early version routed "merge duplicates" to
    `lib/features/seo.ts`. Path hits score 10x, a directory-name hit 20x.
    """
    idx = build_index(repo)
    t = term.lower()
    scored: list[tuple[str, int]] = []
    for rel, body in idx.items():
        path = rel.lower()
        score = 0
        if t in path:
            segs = path.replace("\\", "/").split("/")
            stem = segs[-1].rsplit(".", 1)[0]
            # A whole directory or filename named for the term owns the term.
            if any(t == seg.strip("[]()") for seg in segs[:-1]) or t == stem:
                score += 20
            elif any(t in seg for seg in segs[:-1]) or t in stem:
                score += 10
            else:
                score += 5
        hits = body.count(t)
        if hits:
            score += min(hits, 3)
        if score:
            scored.append((rel, score))
    # A term matching most of the repo by CONTENT alone names nothing. Keep it
    # only if something matched by path.
    strong = [x for x in scored if x[1] >= 5]
    if not strong and len(scored) > max(40, len(idx) // 15):
        return []
    pool = strong or scored
    pool.sort(key=lambda x: (-x[1], bool(TEST_HINT.search(x[0])), len(x[0])))
    return pool[:limit]


def terms_from(text: str) -> list[str]:
    """The words in an ask that could name a screen, feature or column."""
    words = re.findall(r"[A-Za-z][A-Za-z0-9_-]{2,}", text)
    out, seen = [], set()
    for w in words:
        lw = w.lower()
        if lw in STOP or len(lw) < 4 or lw in seen:
            continue
        seen.add(lw)
        out.append(lw)
    # Longest words first: "subscriptions" partitions, "send" does not.
    out.sort(key=len, reverse=True)
    return out[:6]


def parse_asks(path: str) -> list[dict]:
    """Accept a plain list (one ask per line) or a markdown ledger table.

    A ledger's prose paragraphs are NOT asks. A table row only counts when its
    first cell is an id (a number, or a short tag like `G3` / `t12`), which is
    what a ledger table of asks usually uses.
    """
    asks, seen = [], set()
    id_cell = re.compile(r"^[A-Za-z]{0,3}\d{1,3}$")
    in_table = False
    for raw in open(path, encoding="utf-8", errors="ignore"):
        line = raw.rstrip("\n")
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("|"):
            cells = [c.strip().strip("*`") for c in stripped.strip("|").split("|")]
            if set("".join(cells)) <= set("-: "):
                in_table = True
                continue
            if not id_cell.match(cells[0] or ""):
                continue
            # Drop the trailing owner/state columns; keep the description cells.
            body = cells[1:-2] if len(cells) >= 5 else cells[1:]
            text, ident = " ".join(c for c in body if c).strip(), cells[0]
        elif in_table:
            # Prose after the table is commentary, not work.
            continue
        else:
            text = re.sub(r"^\s*(?:[-*]|\d+[.)])\s*", "", stripped).strip()
            ident = str(len(asks) + 1)
        if len(text) < 12 or ident in seen:
            continue
        seen.add(ident)
        asks.append({"id": ident, "text": text})
    return asks


def cmd_map(args) -> list[dict]:
    repo = os.path.abspath(args.repo)
    asks = parse_asks(args.asks)
    if not asks:
        sys.exit(f"no asks parsed out of {args.asks}")
    for a in asks:
        files: Counter[str] = Counter()
        for t in terms_from(a["text"]):
            for f, sc in search(repo, t, args.top * 2):
                files[f] += sc
        ranked = sorted(files.items(), key=lambda kv: (-kv[1], kv[0]))
        # Keep only files close to the best match; a long tail of weak content
        # mentions is noise that would fake conflicts between unrelated lanes.
        cut = ranked[0][1] // 3 if ranked else 0
        a["files"] = [f for f, sc in ranked if sc >= max(cut, 5)][: args.top]
        print(f"  [{a['id']:>3}] {len(a['files']):>2} files  {a['text'][:58]}", file=sys.stderr)
    if args.out:
        with open(args.out, "w") as fh:
            json.dump({"repo": repo, "asks": asks}, fh, indent=2)
        print(f"wrote {args.out}", file=sys.stderr)
    return asks


def conflict_graph(asks: list[dict]) -> tuple[dict[str, set[str]], list[str]]:
    """Two asks conflict when they want the same file.

    A file wanted by a THIRD of the asks is infrastructure (globals.css, a
    barrel index, a shared ui module), not something a lane owns. Left in, one
    stylesheet would serialise the whole batch. It is dropped from the graph and
    reported instead, so whoever edits it knows to keep the edit additive.
    """
    by_file: dict[str, list[str]] = defaultdict(list)
    for a in asks:
        for f in a.get("files", []):
            by_file[f].append(a["id"])
    floor = max(3, len(asks) // 3)
    shared = sorted(f for f, ids in by_file.items() if len(ids) >= floor)
    g: dict[str, set[str]] = {a["id"]: set() for a in asks}
    for f, ids in by_file.items():
        if f in shared:
            continue
        for i in ids:
            g[i].update(x for x in ids if x != i)
    return g, shared


def cmd_plan(args) -> None:
    data = json.load(open(args.asks_json))
    asks = data["asks"]
    index = {a["id"]: a for a in asks}
    g, shared_infra = conflict_graph(asks)

    # Asks that share a file belong to ONE thread: connected components of the
    # conflict graph. Every group is then file-disjoint from every other group, so
    # all the threads can run at once and no landing breaks another thread's gates.
    seen: set[str] = set()
    groups: list[list[str]] = []
    for a in asks:
        root = a["id"]
        if root in seen:
            continue
        comp, stack = [], [root]
        seen.add(root)
        while stack:
            i = stack.pop()
            comp.append(i)
            for j in g[i]:
                if j not in seen:
                    seen.add(j)
                    stack.append(j)
        order = {x["id"]: n for n, x in enumerate(asks)}
        groups.append(sorted(comp, key=lambda i: order[i]))

    solo = [a["id"] for a in asks if not a.get("files")]
    out_groups = []
    lines = []
    lines.append("# Thread plan: one T3 thread per group, groups split by FILE\n")
    lines.append(f"{len(asks)} asks -> **{len(groups)} threads**. Asks that share a file sit in one "
                 "thread; no two threads touch the same file, so they all run at once.\n")
    for n, grp in enumerate(groups, 1):
        files = sorted({f for i in grp for f in index[i].get("files", []) if f not in shared_infra})
        out_groups.append({"thread": n, "asks": [{"id": i, "text": index[i]["text"]} for i in grp], "files": files})
        lines.append(f"\n## Thread {n}: ask(s) {', '.join(str(i) for i in grp)}\n")
        for i in grp:
            lines.append(f"- **do ({i}):** {index[i]['text']}")
        if files:
            lines.append(f"- **owns these files ({len(files)}); no other thread touches them:**")
            for f in files:
                lines.append(f"  - `{f}`")
        else:
            lines.append("- **files: UNMAPPED.** The thread greps first and names its files before it edits.")
    if solo:
        lines.append(f"\n## Unmapped ({len(solo)})\n")
        lines.append("No file matched. Map these with one subagent before opening threads: "
                     + ", ".join(str(s) for s in solo))

    if shared_infra:
        lines.append("\n## Shared infrastructure: owned by no thread\n")
        lines.append("Wanted by a third or more of the asks, so it does not join groups. "
                     "A thread touching one of these keeps the edit additive (append a rule, "
                     "add an export) and says so in its last line:\n")
        for f in shared_infra:
            lines.append(f"- `{f}`")

    text = "\n".join(lines) + "\n"
    if args.out:
        open(args.out, "w").write(text)
        print(f"wrote {args.out}", file=sys.stderr)
    else:
        print(text)
    if getattr(args, "json_out", None):
        json.dump({"groups": out_groups, "shared": shared_infra, "unmapped": solo}, open(args.json_out, "w"), indent=2)
        print(f"wrote {args.json_out}", file=sys.stderr)
    print(f"\n{len(asks)} asks -> {len(groups)} threads", file=sys.stderr)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    m = sub.add_parser("map", help="asks -> candidate files (deterministic, no model)")
    m.add_argument("--repo", required=True)
    m.add_argument("--asks", required=True)
    m.add_argument("--out")
    m.add_argument("--top", type=int, default=8)

    pl = sub.add_parser("plan", help="asks-with-files -> file-disjoint thread groups")
    pl.add_argument("--asks-json", required=True)
    pl.add_argument("--out")
    pl.add_argument("--json-out")

    au = sub.add_parser("auto", help="map then plan in one go")
    au.add_argument("--repo", required=True)
    au.add_argument("--asks", required=True)
    au.add_argument("--top", type=int, default=8)
    au.add_argument("--out")
    au.add_argument("--json-out")

    a = p.parse_args()
    if a.cmd == "map":
        cmd_map(a)
    elif a.cmd == "plan":
        cmd_plan(a)
    else:
        # Scratch JSON lives outside the repo: a file that appears and vanishes inside the
        # estate mid-scan makes T3 Code's per-turn `git add -A` checkpoint die with
        # "unable to stat" (seen 2026-10-03 on PLAN.md.asks.json).
        import tempfile
        fd, tmp = tempfile.mkstemp(suffix=".asks.json", prefix="fleet-")
        os.close(fd)
        a.out_saved, a.out = a.out, tmp
        try:
            asks = cmd_map(a)
            json.dump({"repo": os.path.abspath(a.repo), "asks": asks}, open(tmp, "w"), indent=2)
            a.asks_json, a.out = tmp, a.out_saved
            cmd_plan(a)
        finally:
            os.unlink(tmp)


if __name__ == "__main__":
    main()
