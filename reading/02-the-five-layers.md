# The five layers

Every file in the estate belongs to a layer.
The layers are a loading order: an agent reads downward and stops as soon as it has enough context to act.

| Layer | What | Where it lives | Rough token budget |
|-------|------|----------------|--------------------|
| L0 | The router: identity, floor plan, hard rules | `CLAUDE.md` at the root | ~800 tokens |
| L1 | Now-state: what is happening, task routing | `CONTEXT.md` beside it | ~300 tokens |
| L2 | Stage contract: Inputs / Process / Outputs | a stage folder's `CONTEXT.md` | 200-500 tokens |
| L3 | Reference material: rules, schemas, voice | `references/`, `voice/` | 500-2,000 tokens |
| L4 | Working artifacts: drafts, deliverables | `output/` | varies |

L0-L2 are routing. L3 is the recipe. L4 is the ingredients.
No task loads everything. A simple task might stop at L1. A writing task descends to L3. Only the current run touches L4.

The payoff is measured, not theoretical: Van Clief reports his own system dropping from ~15,000 tokens of monolithic context to 2,500-5,000 routed tokens per task, with output quality going UP.
Less context, better work, because all of it was relevant.

## Why routers stay under ~60 lines

The L0 router is loaded on EVERY prompt. That is the whole argument.

A fat router is not a one-time cost. It is a tax collected on every single task, forever.
Sixty wasted lines in a reference file cost you once, when that file is loaded for the one task that needs it.
Sixty wasted lines in the router cost you on every prompt, including the thousands that never needed them.
And the cost is not just tokens: every irrelevant line dilutes the agent's attention on the lines that matter.

So the router holds routing only: the folder map, the hard rules, where to go.
Explanations, examples, and "why this works" prose belong in L3 files that load only when asked for.
If the router grows past ~60 lines, something in it is content wearing a routing costume. Move it down.

## Why L0 and L1 are separate files

They change at different speeds.

L0 holds what rarely changes: who this estate belongs to, the folder map, the non-negotiable rules.
L1 holds what is happening now: active projects, current priorities, where a task should land this week.

Mixing them means every "what is current" update churns the identity file, and stale now-state fossilizes next to permanent rules until you cannot tell which is which.
Splitting them keeps L0 nearly frozen (edit a few times a year) and makes L1 cheap to rewrite (edit whenever reality changes).
A reader also learns the split itself: "if it is in L0 it is law, if it is in L1 it is weather."

## Never state a fact twice. Link instead.

This is a hard rule, and it is the same two-homes problem from doc 01 at file scale.

State a fact in both L0 and L1 and one copy WILL go stale, silently.
There is no mechanism that keeps prose in sync. Only discipline, and discipline loses.
So: every fact has one canonical home. Every other mention is a pointer to that home.

Corollary from ICM: keep references one-way.
A points to B; B does not point back to A.
Bidirectional links double the surfaces that can rot, and the maintenance cost grows with the square of the files.

## The factory and the product

L3 and L4 are separated for the same reason a factory is not stored inside the crates it ships.

`references/` and `voice/` are the factory: the stable rules, schemas, brand facts, and tone constraints that stay the same across runs.
`output/` is the product: what one run produced, reviewed, and shipped.

Two slogans fall out of the split, and they do real work:

**Edit the source, not the output.**
If you keep making the same manual fix to a deliverable, the deliverable is not the problem.
The reference file or stage contract that produced it is. Fix it there once, and every future run inherits the fix.
Editing output is patching a symptom. Editing references is curing the machine.

**Configure the factory, not the product.**
Set up L0-L3 once, carefully. Then every run is cheap: it reads the factory and emits a fresh L4.
If setting up a new run requires re-explaining the rules, the rules were never filed as L3.

The practical test when filing any new doc:
does it stay true across runs? It is factory, put it in `references/`.
Is it the result of this run? It is product, put it in `output/`.
