# neo

A Claude Code skill that keeps your whole repo in structure, and fixes it when it drifts.

Point it at a knowledge repo (a second brain, a business OS, a docs monorepo) and it audits the filing structure against a layered convention (ICM: routers, folder contracts, mid-level "rooms", dated knowledge notes, stage contracts), finds what's out of place, and fixes it. It runs two ways: on demand with `/neo`, and unattended every night.

Most "organize my notes" tools give you a one-time cleanup. `neo` is a guardian: it runs while you sleep, catches drift the day it happens, and keeps a dated history of your repo's structural health.

## What it does

- **Deterministic scan** — routers too long, folders with no `CONTEXT.md`, junk rooms (`research/`, `notes/`, `misc/`), broken stage contracts, missing `## Rooms` maps.
- **Semantic audit** — misfiled docs, orphan folders, duplicated facts, undated knowledge notes, a stale generated index. The judgment a linter can't make.
- **Fixes, safely** — adds missing scaffolding on its own; proposes file moves and renames for your OK; flags the risky calls for a human.
- **Writes a dated report** every run, so you can see your structure improving over time.

## Install

```bash
cp -r neo ~/.claude/skills/neo
```

Then, from your repo:

```
/neo                    # audit + fix (asks before moving files)
/neo --check            # audit only, change nothing
/neo --install-nightly  # run it automatically every night
```

## How it adapts to your repo

If your repo declares its own conventions (an `ICM-CONVENTIONS.md`, a `STRUCTURE.md`, or a `## Structure` section in `CLAUDE.md`), `neo` reads and enforces those. If it declares nothing, `neo` applies the ICM defaults shipped in `ICM.md`. It honors your `.gitignore` / `.graphifyignore` and never touches code (`app/`, `site/`, `demos/`), secrets, or `private/`.

## Safe by default

- Nightly runs make **additive** fixes (missing scaffolding) plus a **closed, enumerated janitor list** — deleting OS/tooling junk (`.DS_Store`, `__pycache__`, stale run logs) and adding a gitignore rule for artifacts that keep coming back. That list is `A1`–`A8` in `SKILL.md`; if a fix isn't on it, nightly reports it instead of doing it.
- Nightly **never** moves or renames a file, never drops a folder, never rewords a doc, and **never deletes anything you wrote**. That line doesn't move.
- It never edits a file changed in the last 10 minutes (assume someone's in it).
- It commits with an explicit pathspec (`git commit -m "…" -- <paths>`), so it can't sweep up another agent's staged work.

## Make it yours

- `ICM.md` is the structure methodology. Edit it to match how you like to file things.
- `scripts/structure-scan.sh` is the deterministic checker; add or relax checks there.
- `scripts/install-nightly.sh` sets up (or `--uninstall`s) the nightly job.

It is free. Take it.
