---
name: neo
description: "Audit and fix the estate's ICM structure: routers, contracts, misfiled or orphaned files; nightly janitor mode. Use when the user types /neo or says check repo structure, this repo is a mess, files land in the wrong folder, tidy the knowledge base. Not for app code."
---

# neo

`neo` keeps a knowledge repo in a clean, agent-navigable structure and fixes it when it drifts. It is the deterministic-plus-semantic guardian for "stay in structure": part script (catch the mechanical drift), part judgment (is this file in the right place?), and it can run every night on its own.

The structure it enforces is ICM (see `ICM.md`). If the repo declares its own conventions, those win.

## Modes

```
/neo                  # audit, show the report, apply safe fixes, ASK before moving/renaming files
/neo --check          # audit only, change nothing (dry run)
/neo --fix            # apply all proposed fixes after showing them (still confirms destructive moves)
/neo --nightly        # unattended: auto-applies the closed A1–A8 janitor list, commits it scoped, reports the rest (for cron)
/neo --install-nightly # set up the nightly scheduled run (launchd on macOS, cron on Linux)
```

Default (`/neo`) is interactive. `--nightly` is the unattended scheduler mode: it fixes the mechanical stuff on its own so it never gets re-reported, and reports everything that needs a human.

## Step 1 — Learn the conventions (do not invent them)

Find the rules this repo actually follows, in priority order:
1. A declared conventions doc: `ICM-CONVENTIONS.md`, `STRUCTURE.md`, or a `## Structure` / `## Conventions` section in the root `CLAUDE.md`. If present, it is the source of truth — read it and enforce exactly what it says.
2. Otherwise, the ICM defaults in `ICM.md` (5 layers, mid-level rooms, the decision tree, the hard rules).

Also detect, if present (use them, do not require them):
- A repo manifest listing the domain/top-level folders (e.g. a `*.manifest.json` with a `domainFolders` array) — use it as the authoritative folder roster.
- The repo's own structure linter (e.g. `brain-scripts/icm-lint.sh` or any `*-lint.sh` that scans structure) — prefer it for the deterministic pass.
- A `.graphifyignore` / `.gitignore` — honor every exclusion. Never audit ignored paths.

## Step 2 — Deterministic scan (the 60%)

Run the mechanical checks first; they are cheap and exact.
- If the repo has its own structure linter, run it and capture its findings.
- Otherwise run the bundled `scripts/structure-scan.sh` (a generic ICM scanner): router leanness, folders missing `CONTEXT.md`, domain `CONTEXT.md` missing a `## Rooms` (and `## Brain wire` if the repo uses one), non-canonical rooms (`research/`, `notes/`, `misc/`, `drafts/`, `temp/`, `stuff/`), numbered stages missing `output/` or the Inputs/Process/Outputs contract, hyphenated new stage folders, and `voice/` missing the 3-file split.

## Step 3 — Semantic mid-level audit (the AI 10%)

Walk the tree (respecting ignores; skip `app/`, `site/`, `demos/`, `node_modules/`, `.git/`, `secrets/`, `private/`). For each folder and notable file, judge what a linter cannot:
- **Misfiled docs** — a dated finding sitting at a folder root instead of `knowledge/`; a draft in `references/` that belongs in `output/`; a stable rule buried in `knowledge/` that belongs in `references/`.
- **Orphan folders** — a folder with files but no `CONTEXT.md` and no row in the parent's Rooms table ("silent folder").
- **Room drift** — a folder that should fold into a core room; a one-off that should be a file, not a folder.
- **Naming** — non-self-describing names (`c/`, `tmp2/`), undated knowledge notes.
- **Duplication** — the same fact stated in two places (router + context, or two knowledge notes); pick the canonical home, cross-link the other.
- **Stale brain (if applicable)** — if a generated index exists (e.g. `graphify-out/`) and is older than the newest `knowledge/` note, flag that the brain needs a re-STORE (don't run it yourself unless asked).

## Step 4 — Classify every finding by blast radius

- **AUTO-APPLY (nightly janitor):** the closed, enumerated list in Step 5a. Zero judgment, reversible, never touches user-authored content. Nightly fixes these without asking.
- **SAFE-AUTOFIX (additive, idempotent):** create a missing `CONTEXT.md` stub, scaffold a missing `## Rooms` / `## Brain wire` heading, add a missing `output/` dir to a stage. These add, never move or delete, so they are safe even with other agents working. (Items A6–A8 of the Step 5a list are the nightly-eligible subset.)
- **PROPOSED-MOVE (destructive-ish):** relocate a misfiled doc, rename a folder, fold `research/` into `knowledge/`, dedupe a line. Always shown and confirmed before applying.
- **FLAG (human judgment):** something ambiguous or risky the skill should not decide (delete a folder, merge two domains, restructure a pipeline).

## Step 5 — Apply, per mode (safety first)

- `/neo` (interactive): apply SAFE-AUTOFIX immediately; list PROPOSED-MOVES and ask before each batch; print FLAGs. **Unchanged — the interactive path proposes then applies, and Step 5a does not alter it.**
- `/neo --fix`: same, but apply proposed moves after a single confirmation. Still never auto-applies FLAGs.
- `/neo --check`: apply nothing.
- `/neo --nightly`: apply the **AUTO-APPLY** list in Step 5a **plus** SAFE-AUTOFIX, then commit them (Step 5b) and report them in **past tense**. Everything else — every move, every rename, every deletion of anything not literally named in Step 5a — goes in the report untouched.

**Concurrency safety (always):** never modify a file changed in the last 10 minutes (assume another agent is live in it). Stay scoped in git — `git add` only the exact paths you changed, never `-A`, never another agent's files, and commit with an explicit pathspec (Step 5b). Read a file immediately before editing it.

## Step 5a — The AUTO-APPLY allowlist (nightly only)

The nightly's whole job is that mechanical drift stops recurring. A finding that needs zero judgment must not be re-reported for three weeks; it must be fixed the first night it appears. This list is how that stays safe.

**This list is CLOSED.** If a fix is not one of A1–A8 below, it is NOT auto-apply — no matter how safe it looks, how many nights it has been carried, or how obvious it seems. There is no "other safe fixes" catch-all and no judgment call about what qualifies. The list grows only by a human editing this file.

**Preconditions — every one must hold for every item, or it drops to report-only:**
- Not inside `secrets/`, `private/`, `.git/`, `node_modules/`, a `.venv`/virtualenv, or any vendored dependency tree.
- Being listed in `.gitignore` / `.graphifyignore` does **not** shield a path from A1–A4 — junk is normally already ignored, which is exactly why it accumulates. Those ignore files still govern what gets *audited* (Step 1); they do not protect junk from being swept. They do still fully protect A5–A8: never scaffold inside an ignored tree.
- Not modified in the last 10 minutes (another agent is live in it).
- **A1–A4 only:** the path is not named in any `CLAUDE.md`, `CONTEXT.md`, `AGENTS.md`, or `README.md` in the repo. If a contract points at it, it is not junk — report it instead.
- Total auto-applied changes in one night ≤ 25 paths. Past that, apply the first 25 and report the rest — a night that wants 200 changes is a signal, not a chore.

### Junk removal (A1–A4) — OS/tooling artifacts only

| # | Fires on | Extra guardrail |
|---|---|---|
| **A1** | `.DS_Store`, `Thumbs.db` | none needed |
| **A2** | `__pycache__/` directories (whole dir) | directory contains only `*.pyc`/`*.pyo` |
| **A3** | `*.pyc`, `*.pyo` | none needed |
| **A4** | `*.log`, `*.err`, `*.out` that are run artifacts | **all four:** mtime older than 7 days; no live writer (`lsof -t -- <file>` returns nothing); not under `knowledge/`, `references/`, `voice/`, or `reviews/`; not referenced by name in any contract |

A4 is the only junk rule with teeth on it, deliberately: a `.log` can be a live daemon's stderr, and unlinking it silently blinds whoever is debugging. Stale + no open handle is the test for "this is dead output, not a running system."

Delete with `rm` (or `git rm` if tracked), then commit per Step 5b. **Name every deleted path in the report with its size.**

### Additive fixes (A5–A8) — never remove, never reword

| # | Fires on | Extra guardrail |
|---|---|---|
| **A5** | A missing `.gitignore` rule for a generated artifact that keeps reappearing | the artifact is an A1–A4 class or has appeared in **≥2 prior nightly reports**; the new pattern must match **zero currently-tracked files** (`git ls-files -- <pattern>` empty) — if it would shadow a tracked file, report instead; append under a `# neo nightly` block, never edit an existing line |
| **A6** | A silent folder (has files, no `CONTEXT.md`, no parent Rooms row) | create the `CONTEXT.md` **only if absent**; mark it `<!-- /neo stub — overwrite freely -->` |
| **A7** | A folder that exists but has no row in its organ's `## Rooms` table | **append** a row only; never edit, reorder, or delete an existing row; never touch prose outside the table |
| **A8** | A numbered stage folder missing `output/` or a missing `## Rooms` / `## Brain wire` heading | scaffold the empty dir / empty heading only |

### Report-only — the line that does not move

These stay proposals forever, no matter how many nights they carry:
- **Any move or rename of a user file.** Including "obvious" ones like a dated note at a folder root.
- **Any deletion of user-authored content** — a note, doc, draft, transcript, spec, handoff, an orphaned copy of real data. A1–A4 junk is not user content; nothing else is exempt.
- **Dropping a folder**, even an empty one, even a declared-but-unused room.
- **Rewording or editing existing prose** in a router or contract (a stale path, a wrong Scope line, a router over its line budget). Additive only means additive.
- **Anything the report would call FLAGGED or "your call."**

**Escalation instead of repetition.** Since these can only be reported, do not let them fade into a wall of carried bullets. Track a night count per item; once a report-only item has carried **7 nights or more**, lift it into a `## STUCK — needs your decision` block at the top of the report with its age and the exact one-line command that would resolve it. Loud is the substitute for autonomous here.

## Step 5b — Committing nightly's own work (scoped, always)

Assume ~7 agents share this working tree and this git index at 05:30. A bare commit sweeps their staged work into your commit.

```bash
git add <exact path> [<exact path> ...]           # only paths neo itself touched
git commit -m "neo nightly YYYY-MM-DD: <what was fixed>" -- <the same exact paths>
```

The trailing `-- <paths>` pathspec is mandatory: it limits the commit to those paths even if another agent has unrelated files staged in the index.

**Never** `git add -A`, `git add .`, `git commit -am`, or a bare `git commit`. **Never** stage a path neo did not itself create, edit, or delete. If `git status` shows another agent's modified or staged files, leave them exactly as they are and note them under Housekeeping. No `reset`, `checkout .`, `stash`, `clean`, or branch switch, ever.

Deleted junk still needs an explicit path: `git add`/`git rm` the deleted path, then the same pathspec on the commit. Untracked junk that was never in git needs no commit at all — just report it.

## Step 6 — Write the report

Always write a dated report so drift is trackable over time:
- If the repo has an obvious home for structure reports (a `system/` domain, a `reviews/` room), write `…/structure-report-YYYY-MM-DD.md` there.
- Otherwise write `.neo/reports/YYYY-MM-DD.md` at the repo root (create `.neo/` with a one-line CONTEXT.md if you must).

The report lists: what was auto-fixed, what is proposed (with exact paths), what is flagged, and a one-line health verdict. Keep it skimmable. In nightly mode this is the primary output.

**Nightly reports in the past tense.** The nightly is a janitor that already did the work, not an inspector filing a wish list. Its report opens with what it *fixed* and the commit that carries it, then what it *could not* fix and why. Section order:

```
## STUCK — needs your decision      ← report-only items carried 7+ nights, with the fix command; skip if empty
## FIXED (auto-applied + committed)  ← past tense, one line per path, with the A-number that authorized it
   - deleted personal/personal-brand/neocortex-kit/.DS_Store (6 KB) [A1]
   - added `**/*.log` to .gitignore — 3rd night of recurrence [A5]
   Commit: <sha> (scoped pathspec, 4 paths)
## PROPOSED (need your OK)           ← moves/renames/rewords, each with its night count
## FLAGGED (your call)
## Clean bill / Housekeeping
```

If nothing was auto-applied, say so plainly ("nothing in the A1–A8 class was present") rather than leaving the section out — a zero-fix night is a result.

## Interactive output shape

Lead with the verdict, then the three buckets, then the report path:
```
neo — <repo> — <N> findings

FIXED (safe, applied)
  + created acme/leadgen/CONTEXT.md stub
RICHER ALREADY            ← skip if empty
PROPOSED (need your OK)
  ~ move acme/notes-2026-06-10.md → acme/knowledge/2026-06-10-*.md
  ~ fold client-b/research/ → client-b/knowledge/
FLAGGED (your call)
  ! client-c/ has two CONTEXT.md-less folders that look like duplicate pipelines
Report: system/reviews/structure-report-2026-06-21.md
```

## Nightly install

`/neo --install-nightly` runs `scripts/install-nightly.sh`, which sets up a scheduled job that runs `claude -p "/neo --nightly"` once a night (launchd on macOS, cron on Linux) from the repo root, logging to a temp file. It is idempotent — re-running updates the existing job. To remove it, the script supports `--uninstall`.

## Hard rules

- **Organize docs/knowledge, never code.** Skip `app/`, `site/`, `demos/`, `node_modules/`, build output, `.git/`. Never reformat or refactor source.
- **Never touch `secrets/` or `private/`** — do not read, move, or report their contents.
- **The repo's declared conventions outrank `ICM.md`.** Enforce what the repo says, not what you'd prefer.
- **Never delete user-authored content unattended.** Not a note, not a draft, not a stray copy, not an "obviously dead" doc. The nightly may delete only the OS/tooling junk literally enumerated in A1–A4. This line does not move.
- **Additive in the dark, plus a closed janitor list.** Unattended, apply A1–A8 and nothing else; everything that moves, renames, rewords, or drops a folder waits for a human.
- **Commit scoped or not at all** — `git add <exact paths>` then `git commit -m "…" -- <the same paths>`. See Step 5b.
- **Report every run**, even a clean one ("Structure OK"), so the nightly history is continuous.
