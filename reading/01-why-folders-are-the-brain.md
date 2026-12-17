# Why folders are the brain

## The premise: context structures cognition

An agent is exactly as good as the context in front of it.
Not the model. Not the prompt tricks. The context.

Jake Van Clief, whose Interpretable Context Methodology (ICM) this system operationalizes, puts it in one line:

> "Every token of irrelevant context is a token of diluted attention."

Flip that around and you get the whole design:
if cognition is structured by context, then the highest-leverage thing you can build is not a smarter agent or a fleet of agents.
It is the structure that puts the RIGHT context in front of ONE capable agent at the right moment.

That is why this system is a folder structure and not an agent framework.
For sequential work that a human reviews at each step, multi-agent stacks add engineering overhead the problem does not require.
One capable agent, a structured filesystem, and a human in the loop IS the workflow.
The filesystem is the orchestration layer.

## The move: structure the filesystem AS the memory

Most people bolt memory onto their agent from the outside.
A vector database (a searchable store of text embeddings), a memory SaaS, a notes app the agent scrapes.
All of these share one flaw: the memory lives somewhere other than where the work happens.

This system inverts that.
The folders ARE the brain.
Knowledge lives in the organ (top-level domain folder) it belongs to, as plain markdown, next to the work it describes.
When you add a knowledge graph (the optional brain), it indexes those files IN PLACE.
It reads the full text of every doc, extracts entities and relationships, and builds a graph of meaning over the whole estate.

The graph is an index, not a home.
Delete it and you lose nothing but query speed.
The knowledge is still sitting in the folders, readable by any agent or human.

## Why there is deliberately no central knowledge silo

An early version of this system had one.
A central `brain/raw/` folder that every durable fact was supposed to be copied into, fed by an inbox folder and a nightly promotion step.
And the design docs contradicted themselves because of it.
One doc said "the graph reads everything in place."
Another said "the graph is over the raw folder only."
Both were written in good faith. The silo made both feel true.

The contradiction dissolved with one realization:

**The brain is not a folder. The brain is the graph over the whole estate.**

So the silo was killed, and the machinery was kept.
Knowledge files stay in their owning organ. The graph indexes them where they sit.
Cross-domain questions are answered by a query across the whole graph, not by a special folder that collects everything.

## The two-homes problem

The silo was not killed for tidiness. It was killed because a central store creates two homes for every fact, and two homes guarantee drift.

**A fact filed twice drifts.**
You update one copy. The other copy is now wrong, and it still looks authoritative.
Nothing tells you which one is current. Both get read. Decisions get made on the stale one.

**A fact filed in a silo loses its owner.**
Pull a note about `acme/` pricing out of `acme/` and into a central dump, and two things break at once.
The note loses the neighboring context that made it interpretable (the contracts, the voice rules, the prior decisions sitting beside it).
And `acme/` itself goes quietly stale, because the person or agent working in `acme/` never sees the fact that was filed somewhere else on its behalf.

The rule that falls out: every fact lives in exactly ONE place, the folder that owns it.
Other files may point to it. They never restate it.

## No import step, on purpose

Because knowledge is indexed in place, there is nothing to import, promote, sync, or migrate.

- Nothing to forget to run. The filing IS the storing.
- No sync lag between "where I wrote it" and "where the agent reads it."
- Deleting a file really removes it. No orphaned copy lives on in a store.
- A new agent, a new tool, or a plain `grep` (text search) can read the memory directly. It is just files.

The one exception proves the rule: raw noise (meeting transcripts, terminal session logs, harvested dumps) is NOT knowledge yet.
It lands in an ignored zone, gets distilled into durable facts, and those facts are filed into the owning organ as dated notes.
The distiller moves signal into the structure. It never builds a second home.

## Credit

The methodology here is Jake Van Clief's Interpretable Context Methodology (ICM): the filesystem as agentic architecture, canonical sources, layered routing, one capable agent over many shallow ones.
This kit is an implementation of those ideas, extended with the estate, organ, and loop conventions described in the rest of these docs.
The design choices are his to credit. The mistakes in applying them are ours.
