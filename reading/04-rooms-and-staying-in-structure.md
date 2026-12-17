# Rooms, and staying in structure

The layers (doc 02) answer the vertical question: which LAYER does a file belong to.
Rooms answer the horizontal one: once you are inside an organ, which folder does a thing go in, and when do you cut a new one.

## One vocabulary, every organ

Every organ uses the same room names with the same meanings:

| Room | Holds |
|------|-------|
| `CONTEXT.md` | the organ's router: scope, rules, Brain wire, a table of its rooms |
| `references/` | the factory: stable rules, playbooks, schemas, rosters (L3) |
| `voice/` | how this organ writes: tone, format patterns, hard constraints (L3) |
| `knowledge/` | dated notes, `YYYY-MM-DD-topic.md`: the organ's durable memory |
| `output/` | per-run artifacts: drafts, deliverables, the review surface (L4) |

A few optional rooms have fixed meanings too: `reviews/` for dated outside audits OF the organ, `brand/` for design assets (files, not prose), `app/` or `site/` for live product code (exempt from content structure, it ships continuously), numbered stage folders like `01_research/` for true sequential pipelines, and named project rooms for bounded workstreams.

The payoff of one vocabulary: an agent or a human can walk ANY organ blind.
Open `acme/` for the first time and you already know where its memory is (`knowledge/`), where its rules are (`references/`), where its work lands (`output/`).
No tour needed. No tribal knowledge. The structure IS the documentation.
Ten organs with ten private layouts means ten things to learn and ten ways to misfile.
Ten organs with one layout means the skill of navigating transfers instantly, for people and for agents.

## The new-room test

The default is always: file into an existing room.
A finding goes to `knowledge/`. An artifact goes to `output/`. A stable rule goes to `references/`.
Most things never need a new room.

Cut a new top-level room ONLY when all three conditions hold:

1. It genuinely does not fit a core room.
2. It is an ongoing workstream that will accumulate MANY files over time.
3. You can name it in one noun a human recognizes on sight.

Fail any one, and it is a file inside an existing room, not a folder.
One-offs are files, not folders.

## The banned rooms

`misc/`, `notes/`, `research/`, `drafts/`, `temp/`, `stuff/` are banned outright.

They are where structure goes to die, and the mechanism is precise: each one is defined by what it is NOT.
"Miscellaneous" means "I decided not to decide."
Because everything fits in them, everything ends up in them.
Because nothing routes TO them, nothing is ever found in them again.
They are write-only memory. A fact filed in `misc/` is a fact deleted politely.

Every banned room collapses cleanly into a real one: findings and research go to `knowledge/` (dated), works-in-progress go to `output/`.
If a thing seems to need `misc/`, that is the filing decision showing up to be made. Make it.

## Every folder gets a contract before work lands

Any new folder gets a `CONTEXT.md` BEFORE the first file lands in it, stating what belongs there and what does not.

The order matters. A folder without a contract invites drift from the very first file: someone files something plausible-but-wrong, the next person patterns off that file, and by file ten the folder has a de facto meaning nobody chose.
The first file sets the precedent, so the contract has to get there first.
A folder a person could open and wonder "what goes here?" is a bug.

## Enforcement: scripts, not goodwill

Structure is not maintained by asking agents nicely. It is maintained the way code quality is: with a linter.

A deterministic script walks the estate and flags drift mechanically: routers grown past ~60 lines, organs missing a `CONTEXT.md` or a Brain wire block, banned rooms that appeared, stage folders missing their contract or their `output/`, the same fact stated in two sibling routers.
On top of it, a nightly keeper agent does the semantic pass the script cannot: is this file in the room its meaning says it belongs in.

The split follows the 60-30-10 rule:
60% of the system is deterministic scripts (same input, same output, no model in the loop),
30% is rule-based routing (the conventions in these docs),
and only 10% is AI judgment, reserved for the calls that genuinely need it.

The reasoning is about failure modes.
Agent goodwill fails silently and degrades under pressure: an agent in a hurry files somewhere plausible, and no error is raised.
A script's judgment never decays, never gets tired, and fails loudly.
So spend the AI budget where judgment is irreplaceable, and let scripts hold the floor.
You lint structure the way you lint code, because it rots the same way code style does: one unreviewed exception at a time.
