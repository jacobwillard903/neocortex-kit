# ICM — the structure this skill enforces

`neo` keeps a knowledge repo in a clean, agent-navigable structure based on the Interpretable Context Methodology (ICM): a layered filing system so that any agent or human can walk the repo blind and know where everything is, and so no single file has to load everything.

If the repo declares its own conventions (an `ICM-CONVENTIONS.md`, a `STRUCTURE.md`, or a `## Structure` section in the root `CLAUDE.md`), THOSE win — read them and enforce them. This file is the default when the repo declares nothing.

## The 5 layers

| Layer | What | Where it lives |
|-------|------|----------------|
| L0 | Identity / floor-plan (router) | `CLAUDE.md` at a folder root |
| L1 | Task routing (what's happening now) | `CONTEXT.md` at a folder root |
| L2 | Stage contract (Inputs / Process / Outputs) | `NN_stage/CONTEXT.md` |
| L3 | Reference material (stable "factory": rules, voice, brand, schemas) | `references/`, `voice/`, `brand/` |
| L4 | Working artifacts (per-run "product") | `output/` |

L0–L2 are routing. L3 is the recipe (internalized as constraints). L4 is the ingredients. A task reads down only as far as it needs.

## Where a new doc goes (decision tree)

1. Stable rule, convention, voice guide, brand asset, schema → **L3** (`references/` or `voice/`).
2. Per-run output of a workflow step (draft, research dump, spec, parsed sample) → **L4** (`output/` of the owning step).
3. New domain knowledge / a dated note / a research finding → the owning domain's `knowledge/YYYY-MM-DD-topic.md`. Cross-domain or homeless facts → a general/shared `knowledge/`.
4. A genuinely new step in a sequential, reviewable, repeatable pipeline → a numbered stage folder `NN_name/` with its own `CONTEXT.md` (Inputs/Process/Outputs) + `output/`.

## Mid-level "rooms" (inside each domain folder)

Every domain folder uses the same vocabulary so its insides are predictable:

- `CONTEXT.md` (L1) — the folder router: scope, what to load, hard rules, and a `## Rooms` table mapping its mid-level folders.
- `references/` (L3) — stable factory: rules, playbooks, SOPs, schemas, rosters. Subtopics get a subfolder + its own `CONTEXT.md`.
- `voice/` (L3) — the 3-file split: `tone.md` + `format-patterns.md` + `constraints.md`.
- `knowledge/` — dated findings `YYYY-MM-DD-topic.md`: decisions, research, notes, state changes. The default home when unsure. The repo's durable memory.
- `output/` (L4) — per-run working artifacts; the review surface.

Recognized optional rooms: `brand/` (assets + code, not prose), `app/`/`site/`/`demos/` (live product code — ICM-exempt, routing only), numbered stages `NN_name/` (true pipelines only), and named project rooms (a bounded ongoing workstream that will accumulate many files; gets its own `CONTEXT.md`).

## When to cut a NEW room vs file into an existing one

1. Default: file into a core room (`knowledge/`, `output/`, `references/`). Most things never need a new room.
2. Cut a new top-level room ONLY when all three hold: it fits no core room, it's an ongoing workstream that will accumulate many files, and you can name it in one noun a human recognizes. It gets a `CONTEXT.md` BEFORE any file lands in it, and a row in the folder's Rooms table.
3. Never cut these (they are drift): `research/`, `notes/`, `misc/`, `temp/`, `drafts/`, `posts/`, `stuff/`. They fold into `knowledge/` (findings) or `output/` (artifacts). One-offs are files, not folders.
4. Two homes for one fact = drift. Pick the canonical one, cross-link from the other, never duplicate.

## Hard rules (what `neo` checks and fixes)

- **Every folder a human could open and wonder "what goes here?" has a `CONTEXT.md`** (or a one-line row in the parent's Rooms table). No silent folders.
- **Every domain `CONTEXT.md` carries a `## Rooms` table.**
- **Numbered stages use underscores** (`01_research`), each with `output/` and a `CONTEXT.md` containing `## Inputs` / `## Process` / `## Outputs`.
- **`voice/` uses the 3-file split.**
- **Keep `CLAUDE.md` routers lean** (target under ~60 lines). Push detail to L3.
- **State a fact once.** Don't duplicate lines across a sibling `CLAUDE.md` / `CONTEXT.md`; link instead.
- **Self-describing folder names** (`clients/` not `c/`).
- **Edit the source, not the output.** A recurring edit to generated output is a signal to fix the stage contract or reference.

## Where ICM does NOT apply

Live product code (`app/`, `site/`, `demos/`) ships continuously and is not a content pipeline — routing only, never numbered stages. Async runtimes/engines are not pipelines. Don't force structure onto these; `neo` skips them.
