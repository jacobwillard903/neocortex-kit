# Start here

This folder is the WHY behind the kit.
The install prompt builds the structure. These docs explain the reasoning, so you (and your agent) understand the system instead of copying it blind.

Read them in order. Each is a few minutes.

## Reading order

1. `01-why-folders-are-the-brain.md`. The core idea: structure the filesystem AS the memory, and why there is deliberately no central knowledge silo.
2. `02-the-five-layers.md`. The L0-L4 layer system and the token-budget logic behind lean routers.
3. `03-the-loop.md`. SENSE, STORE, RECALL: how the estate remembers, and the one rule every agent must follow.
4. `04-rooms-and-staying-in-structure.md`. Why every organ uses the same room names, and why structure is enforced by scripts, not goodwill.
5. `05-harness-neutral.md`. Why everything is plain files that any agent CLI can read.

## The 30-second version

The estate (the root folder) is one system with two halves and a heartbeat.

The skeleton is the folders plus small router files.
One organ (top-level folder) per business or life area, and every organ has the same rooms inside.
An agent can walk any organ blind and know where things are.

The brain is an optional knowledge graph (an index of what your files say, not just their names) built over the estate, in place.
The folders hold the knowledge. The graph only indexes them.
There is no separate memory store to sync, and nothing to import.

The loop is the heartbeat:
SENSE (file durable facts as dated notes in the organ that owns them),
STORE (reindex),
RECALL (query what you know before acting).

The one rule, for every agent that touches the estate:
recall before acting, deposit after.
An agent that skips either is working outside the system, and the system silently forks.

The methodology underneath is Jake Van Clief's Interpretable Context Methodology (ICM).
This kit is one way to operationalize it.
