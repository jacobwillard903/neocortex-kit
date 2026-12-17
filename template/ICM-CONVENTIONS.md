# ICM Conventions (canonical filing rules)

The whole estate follows Jake Van Clief's Interpretable Context Methodology (ICM). This file is the single source of truth for HOW a new doc gets filed so the estate never drifts. Every interface (interactive terminals, sub-agents, scheduled jobs) inherits this via the root `CLAUDE.md`.

## The meld rule (why there is no central silo)

The brain is the knowledge graph over the WHOLE estate, read in place. Knowledge lives in its OWNING organ folder, never a central `brain/` or `raw/` silo. The indexer reads it where it sits.

## The 5 layers

| Layer | What | Where it lives | Token budget |
|-------|------|----------------|--------------|
| L0 | Identity / floor-plan (router) | `CLAUDE.md` at estate root | ~800 |
| L1 | Workspace task routing | `CONTEXT.md` at estate root | ~300 |
| L2 | Stage contract (Inputs/Process/Outputs) | `NN_stage/CONTEXT.md` | 200-500 |
| L3 | Reference material (the factory, stable) | `references/`, `voice/`, `brand/` | 500-2k |
| L4 | Working artifacts (the product, per-run) | `output/` | varies |

L0-L2 are structural routing. L3 is the recipe (internalize as constraints). L4 is the ingredients (process as input). No file loads everything: a stage reads down only as far as it needs.

## Decision tree: where does a new doc go?

1. Is it a stable rule, convention, voice guide, brand asset, schema, or domain knowledge that stays the same across runs? -> **L3** (`references/` or `voice/`). It is the factory.
2. Is it the per-run output of a workflow step (research dump, draft, spec, parsed sample)? -> **L4** (`output/` of the owning stage). It is the product, an edit surface reviewed before the next stage reads it.
3. Is it new domain knowledge, a dated note, a research finding? -> the OWNING organ's `knowledge/YYYY-MM-DD-topic.md` (e.g. `acme/knowledge/...`). Orgless or cross-org facts -> `general/knowledge/`. The brain indexes it in place. (No central silo, ever.)
4. Does it define a NEW step in a sequential, reviewable, repeatable workflow? -> create a numbered stage folder (see naming) with its own `CONTEXT.md` contract + `output/`.

## Organ rooms: the inside of each organ

The decision tree above answers the *vertical* question (which LAYER). This answers the *horizontal* one: once you are inside an organ (`acme/`, `client-b/`, ...), which **room** (mid-level folder) does a thing belong in, and when do you cut a new one? Every organ uses the same vocabulary so an agent or a human can walk any organ blind and know where to look.

### Core rooms (every organ has these; they ARE the ICM layers made concrete)

| Room | Layer | Holds | Canonical for |
|------|-------|-------|---------------|
| `CONTEXT.md` | L1 | the organ router (Scope, What to load, Rooms table, Brain wire) | "what is this organ and where is everything" |
| `references/` | L3 | stable factory: rules, playbooks, SOPs, schemas, rosters, brand DNA *docs*. Subtopics get their own subfolder + `CONTEXT.md` (e.g. `references/hiring/`). | anything that stays the same across runs and is *read as a constraint* |
| `voice/` | L3 | the 3-file split: `tone.md` + `format-patterns.md` + `constraints.md`. | how this organ writes. Load `constraints.md` on every writing task. |
| `knowledge/` | knowledge | dated SENSE deposits `YYYY-MM-DD-topic.md`: decisions, findings, research, call notes, state changes. **This is the brain's durable memory for the organ.** | every durable fact, decision, or finding. Default home when unsure. |
| `output/` | L4 | per-run working artifacts: drafts, generated assets, run logs. The review surface. | anything produced by a run that is reviewed before the next step reads it |

### Recognized optional rooms (use when the organ needs them; each has a fixed meaning)

| Room | Holds | Notes |
|------|-------|-------|
| `reviews/` | dated audit or report deposits `YYYY-MM-DD-topic.md` written *about* the organ by a recurring reviewer (a structure keeper, a business audit, a security review). | distinct from `knowledge/` (facts the organ SENSES about its domain): `reviews/` is an outside verdict ON the organ, additive, append-only. Has a one-line `CONTEXT.md`. |
| `brand/` | brand *assets*: logos, design tokens, component code, social images. | distinct from `references/` (which holds brand *docs*). Assets + code, not prose. |
| `app/`, `site/` | live product code (webapp, marketing site). | **ICM-exempt**: ships continuously, gets L0/L1 routing only, not numbered stages. |
| `demos/` | live demo or prototype apps (often their own git repo). | ICM-exempt code, same as `app/`. Not a content folder. |
| `NN_name/` (numbered stage) | one step of a *sequential, reviewable, repeatable pipeline*. | underscores (`01_discovery`). Each gets an L2 `CONTEXT.md` with Inputs/Process/Outputs + its own `output/`. Use ONLY for true pipelines, never for a grab-bag. |
| named **project room** (e.g. `leadgen/`, `sales/portal/`) | a bounded, ongoing workstream that will accumulate many files. | gets its own `CONTEXT.md`; may recurse the layout (its own `references/`, `output/`). |
| named **sub-venture** (e.g. `acme/labs/`) | a venture-within-a-venture. | a sub-organ: its own `CONTEXT.md` **with a `## Brain wire` block**, recurses the full room layout. |

### When to cut a NEW room vs. file into an existing one

1. **Default: file into a core room.** A finding or decision -> `knowledge/`. A produced artifact -> `output/`. A stable rule -> `references/`. Most things never need a new room.
2. **Cut a new top-level room ONLY when ALL three hold:** (a) it doesn't fit a core room, (b) it's an ongoing workstream that will accumulate *many* files over time, (c) you can name it in one noun a human recognizes. Then it gets a `CONTEXT.md` **before** any file lands in it, and a row in the organ's Rooms table.
3. **Never cut these:** `research/`, `notes/`, `misc/`, `temp/`, `drafts/`, `posts/`, `stuff/`. They collapse into `knowledge/` (findings) or `output/` (artifacts). One-offs are files, not folders.
4. **Numbered stage vs named project room:** numbered (`NN_`) only if it's a true sequential pipeline reviewed stage by stage; otherwise a named project room.
5. **Two homes for one thing = drift.** If a fact could live in two rooms, pick the canonical one and cross-link from the other; never duplicate. (Voice example: the operational rules live in `voice/`; a longer voice *playbook* may live in `references/` but must point at `voice/`, not restate it.)

### Hard rules for rooms

- **Every room a human could open and wonder "what goes here?" gets a `CONTEXT.md`** (or, for a thin room, a one-line row in the organ's `CONTEXT.md` Rooms table). No silent folders.
- **Every organ `CONTEXT.md` carries a `## Rooms` table** listing its actual mid-level folders, one line each. It is the map of that organ's insides.
- `knowledge/` is the one canonical home for dated findings. **Do not also keep a `research/`**: merge it in.

## Hard rules

- **Numbered stage folders use underscores: `01_research`, `02_script`.**
- **Every new folder gets a `CONTEXT.md`** before work happens in it.
- **Every stage `CONTEXT.md` has `## Inputs` / `## Process` / `## Outputs`.** Inputs label each file L3 (reference) or L4 (working).
- **Every stage has an `output/`** = the review gate.
- **Voice uses the 3-file split**: `voice/tone.md` + `voice/format-patterns.md` + `voice/constraints.md`. Load `constraints.md` on every writing task.
- **Keep `CLAUDE.md` routers lean** (under ~60 lines). Remove dead routing.
- **`CLAUDE.md` / `CONTEXT.md` boundary.** L0 holds what rarely changes (identity, folder map, hard constraints). L1 holds what is happening now. Never state the same fact in both; link instead.
- **Every organ declares a `## Brain wire` block** in its `CONTEXT.md` naming its SPECIFIC recall queries (recall before acting, deposit after).
- **Self-describing folder names.** `clients/` not `c/`.
- **Edit the source, not the output.** A recurring edit to stage output is a signal to fix the stage contract or reference file.
- **Configure the factory, not the product.** Set L0-L3 once; each run produces a new L4.
- **60-30-10**: 60% deterministic scripts, 30% rule-based routing, 10% AI.

## Where ICM does NOT apply

Do not force numbered stages onto work that is not sequential-reviewable-repeatable. Live app code (`acme/app/`, `acme/site/`) ships continuously, not a content pipeline; an async runtime or job queue is not a pipeline either. These get L0/L1 routing and L3 reference cleanup only.

## Enforcement

Run `scripts/icm-lint.sh` to scan for drift: routers over ~60 lines, organs missing a `CONTEXT.md` or a `## Brain wire` block or a `## Rooms` table, non-canonical rooms (`research/` / `notes/` / `misc/` / `drafts/` that should fold into `knowledge/` or `output/`), voice dirs missing the 3-file split, numbered stage folders missing `output/` or the Inputs/Process/Outputs contract, and duplicated lines across sibling CLAUDE.md/CONTEXT.md pairs. Exit 1 on any ERROR (warnings allowed). It is the deterministic backstop for "stay in structure": run it after any structural edit.

The linter reads the organ roster from `manifest.json` at the estate root (override with the `ICM_MANIFEST` env var). If no manifest exists it falls back to treating every top-level folder that holds a `CONTEXT.md` as an organ, and warns you to create one.
