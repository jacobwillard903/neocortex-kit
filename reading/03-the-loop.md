# The loop

The skeleton is anatomy. The loop is metabolism.
SENSE, STORE, RECALL is how the estate eats experience and turns it into memory.

```
raw noise (transcripts, session logs, harvested dumps)   <- ignored by the graph
   |
   |  SENSE: distill the durable facts, file them in place
   v
<organ>/knowledge/YYYY-MM-DD-topic.md    (a dated note in the OWNING organ)
   |
   |  STORE: reindex the estate
   v
the brain (the graph over every organ)
   |
   |  RECALL: query before acting
   v
the next task, informed by everything before it
```

- **SENSE** is filing. When something durable is learned (a decision, a finding, a call outcome, a changed fact), it gets written as a dated note in the `knowledge/` room of the organ that owns it. Not in a global inbox. Not in a chat log. In place.
- **STORE** is reindexing. The graph sweeps the estate and folds the new notes in. This is automation, not judgment: a change-gated script that costs nothing when nothing changed.
- **RECALL** is querying before acting. Ask what is already known about the person, the project, the decision, BEFORE doing the work.

Raw noise is deliberately kept out of the graph.
A meeting transcript is 95% filler around 5% facts.
Index the transcript and you poison recall with filler.
So noise lands in an ignored zone, a distiller extracts only the durable facts, and those facts are filed as dated notes. Signal in, noise out.

## What runs by itself

The loop is a habit, and habits get skipped. So the parts that can run without judgment do,
in Claude Code and in Codex alike (the memory setup step wires them; nothing you had is replaced):

- **Recall** runs on every prompt. A hook ranks the brain against what you typed and hands the agent a
  short `[Recall]` block naming the notes that match, before it starts. No strong match, no block:
  silence beats noise. It uses no AI and gives up quietly if anything is wrong, so it never blocks a prompt.
- **The brain tool** (`graphify-brain`) is there for the deliberate lookups recall does not cover:
  `query_graph`, `get_node`, `get_neighbors`, `shortest_path`. Before the brain is built it says so
  instead of failing.
- **Rule cards** carry your corrections. When you correct your agent, it writes the rule once, one
  file in `system/references/working-rules/` whose name says the rule, plus a line in that folder's
  README. A row in `system/references/rule-cards.md` names the words that should bring it back
  ("calendar", "invoice", "send it"); when a prompt uses them, the rule arrives with the task.
  A rule the agent must remember to look up gets skipped. A rule that shows up with the task does not.
- **The distiller** is SENSE on autopilot, and it is a yes or no question because it uses your AI
  usage. With a yes, each chat in your folder is saved as raw notes in `_harvest/` (never indexed,
  never committed). Each night there are new ones, your own agent reads them, keeps only durable facts
  (decisions, people, projects, commitments, outcomes, changed facts), masks anything shaped like a
  password, and files them as `<organ>/knowledge/YYYY-MM-DD-distilled.md` in the area each fact is
  about. A night with nothing new costs nothing.
- **STORE** is the night brain update (also a yes or no question), which reads the new notes into the
  graph so tomorrow's recall finds them.

None of this replaces the rule below. Automatic recall catches the obvious; an agent still queries on
purpose before a decision, and still files what it learned before the chat ends.

## The dated knowledge note

A knowledge note is a small markdown file named `YYYY-MM-DD-topic.md`, holding durable facts: what was decided, what was learned, what changed.

The date prefix is not bookkeeping. It is the whole trick.

**Append-only facts never fight each other.**
The alternative is the wiki model: one evergreen page per topic that you edit in place.
Wiki pages die two deaths.
First, editing means deleting, and deciding what to delete is where facts quietly vanish.
Second, two agents editing the same page collide; two agents appending dated notes never touch each other's work.

With dated notes, a newer fact does not overwrite an older one. It supersedes it, visibly.
The history of what you believed, and when, is preserved for free.
And recency conflicts resolve themselves: the graph (or any reader) prefers the later date.
Nobody has to referee an edit war, because there are no edits. Only additions.

## The one rule: recall before acting, deposit after

This is the agent-membership rule.
An agent working in any organ of the estate MUST query the brain before acting, and MUST file what it learned after.
Recall before, deposit after, every time.
That is what it means for an agent to be part of this system rather than merely running inside its folders.

The rule is mechanical on purpose. Each organ's `CONTEXT.md` carries a Brain wire block naming the SPECIFIC recall queries for that organ ("on entry, recall: this client's history, prior pricing decisions, open commitments").
"Recall something relevant" is a polite suggestion. A named query list gets run.

## What breaks when an agent skips the loop

The failure is not an error message. It is a silent fork.

**Skip recall**, and the agent re-decides things that were already decided.
It quotes a price that was already changed, redoes work that was already done, contradicts a commitment made last week.
Everything it produces is internally fine and externally wrong.

**Skip deposit**, and the work becomes invisible.
The decision exists only in a chat scrollback that will be cleared.
The next agent (or the same agent tomorrow) re-derives it, differently.
Now two versions of reality exist, and nothing flags the divergence until it surfaces in front of a client.

One agent skipping the loop once costs a little.
Agents skipping it habitually means the estate and reality drift apart, and every downstream task inherits the gap.
The fork is silent. That is what makes it dangerous.

## The brain is optional. The loop is not.

Here is the part people miss: the graph is infrastructure, the loop is the system.

Even with NO graph installed, filing dated notes into the owning organ IS the memory.
The notes are plain markdown in predictable places. Any agent can search them, read them, and act on them.
RECALL without a graph is just "read the organ's knowledge folder before acting." Slower, but sound.

What the graph adds is reach: it connects facts ACROSS organs and across documents, so a query walks from a person to a company to a decision even when no single file contains the chain.
It upgrades recall. It does not replace filing.

So install the graph or do not. But run the loop either way.
A well-filed estate with no graph beats a graph over a badly filed estate, every time.
