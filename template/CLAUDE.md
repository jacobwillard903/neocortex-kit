# NeoCortex (L0 router)

This estate is your NeoCortex: one system, the skeleton and the brain as one object. The folders ARE the brain. If you run graphify (an optional knowledge-graph tool), it indexes the whole estate in place, minus `.graphifyignore`. There is no central knowledge silo and no import step.

## The body
- **Skeleton** = this folder structure (CLAUDE.md routers, CONTEXT.md contracts, `references/`, `voice/`, the ICM conventions). The deterministic map.
- **Brain** = the knowledge graph over the whole estate (optional but recommended). Every organ SENSES into it (files knowledge into its own folder) and RECALLS from it (queries it before acting). There is no second memory store.
- **The loop** = SENSE (file durable facts as dated notes in the owning organ) -> STORE (reindex the graph) -> RECALL (query the brain before acting).
- No graph wired yet? The loop still works as plain files: file dated notes in place, read the owning organ's `knowledge/` before acting.

## What runs by itself (the memory setup step turns these on)
- **Recall:** every prompt gets a short `[Recall]` block naming the notes in the brain that match it. Read the ones that matter before acting. No block = nothing strong matched; query the brain yourself when the task needs history.
- **The brain tool:** `graphify-brain` (`query_graph`, `get_node`, `get_neighbors`, `shortest_path`, `graph_stats`) for deliberate lookups across areas.
- **Rule cards:** when a prompt's words fit a rule in `system/references/rule-cards.md`, that rule arrives with the prompt as "Rules for this task". Follow it.
- **Notes from chats (only if the owner said yes):** each chat here is saved as raw notes in `_harvest/` (never indexed, never committed), and a night job files only the lasting facts as `<organ>/knowledge/YYYY-MM-DD-distilled.md`. It does not replace filing: still deposit what you learn.

## Guards (the guards setup step turns these on)
- **Safety gates** refuse, before the tool runs: texting, iMessaging or emailing anyone by script; opening a file or page on the owner's screen; taking their mouse, keyboard or front window; the cheapest model (Haiku). A deny says what to do instead. Work in the background.
- **Reply rules** live in `system/references/reply-contract.md`. Every reply ends with one short plain line; a reply that forgets goes back once. Ask the owner only for a spend, a sign-in only they can do, something that cannot be undone, or a real choice between two answers.

## Folder map
```
<estate root>/
  CLAUDE.md (L0 router+rules) / CONTEXT.md (L1 now-state) / ICM-CONVENTIONS.md (filing law)
  .graphifyignore       the one exclusion list for the brain
  manifest.json         the roster of which folders feed the brain
  scripts/              icm-lint.sh (the structure checker)
  _harvest/             raw chat notes the distiller reads (not indexed, not committed)
  system/references/    rule-cards.md + working-rules/ (one rule per file) + reply-contract.md
  _template-organ/      the organ skeleton; clone it once per new organ
  ----- organs (each: CONTEXT.md w/ Brain wire, references/, knowledge/, voice/, output/) -----
  acme/  general/  personal/  system/     (one per business or life area; see routing table)
```

## Routing table
| Task | Workspace | Read |
|------|-----------|------|
| Acme (your business): product, clients, outbound | `acme/` | `acme/CONTEXT.md` |
| Cross-org / orgless general knowledge | `general/` | `general/CONTEXT.md` |
| Identity, accounts, personal admin | `personal/` | `personal/CONTEXT.md` |
| The system itself (capabilities, architecture) | `system/` | `system/CONTEXT.md` |
| <add one row per organ you create> | `<organ>/` | `<organ>/CONTEXT.md` |
| Any cross-org fact-finding | (none) | query the brain |

## Universal rules
- **Brevity is the #1 rule.** Match response length to question size. Short lines, one idea per line. The last line carries the point (`system/references/reply-contract.md`).
- **Never message a person on your own.** No text, email, DM or post to anyone unless the owner asked for that exact message in this chat. Write the draft; the owner sends it.
- **Stay in ICM.** File per `ICM-CONVENTIONS.md`: stable rules and voice -> `references/` / `voice/` (L3); per-run output -> `output/` (L4); durable facts -> the owning organ's `knowledge/YYYY-MM-DD-topic.md`.
- **Recall before acting, deposit after.** Query the brain (or the owning organ's `knowledge/`) before any task; file durable results back when done. Every time.
- **A correction becomes a rule.** When the owner corrects how you work, write it once as one file in `system/references/working-rules/` (the filename says the rule), add its line to that folder's `README.md`, and if it should fire on a task's words, a row in `system/references/rule-cards.md`. Never in the agent app's own memory.
- **Every new folder gets a CONTEXT.md** before work lands in it.
- **Commit scoped paths only.** Assume multiple agent terminals edit this estate at once. `git add <the exact paths you touched>`, never `git add -A` or `commit -am`, and never another agent's files.
- **Keep routers lean.** Never restate a fact in two routers; state it once and link instead.

## Your hard rules (fill in)
<Add your own hard rules here: approval gates (e.g. nothing outbound without a
human yes), client confidentiality walls (who may never learn what), tone bans
(phrases you never want written). These are the rules an agent must never
break, so write them as absolutes.>
