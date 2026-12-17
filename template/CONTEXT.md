# NeoCortex (L1, what's happening now)

*Last updated: <YYYY-MM-DD>*

L0 identity + universal rules live in `CLAUDE.md`. This file holds current state and detailed routing. Never restate a fact from `CLAUDE.md` here; link instead.

## Current state

<Two or three sentences on what is live right now: which organs are active,
what the current focus is, anything a fresh session should know before touching
files. Update the date above whenever this changes.>

## How the brain works here

- **The brain is the graph over this whole estate**, not a folder. The indexer reads everything in place except what `.graphifyignore` excludes.
- **File knowledge in place:** a durable fact for a business goes to that organ's `knowledge/YYYY-MM-DD-topic.md`, never a central silo. Orgless facts go to `general/knowledge/`.
- **Recall first:** query the brain before any task; act on what it returns, then deposit durable results back.
- **Raw noise stays out:** transcripts and bulk dumps land in `_harvest/` (ignored by the graph); only distilled durable facts get promoted into an organ's `knowledge/`.

## Where to act

Route by domain via the table in `CLAUDE.md`.
Each organ's `CONTEXT.md` names its specific recall queries in its `## Brain wire` block.
