---
name: done
description: "Closeout before a wipe. Use when the user types /done or /memorize, or says 'remember this', 'save this before I /new', 'anything to do before I clear', 'commit that to memory', or is about to /new or /clear. Scans the whole chat, DOES every closeout item (commit, memory, knowledge, skills, rules, tasks, cleanup), then prints the green marker."
---

# done

The user is about to wipe this session. After this one response the wipe must be safe. You act, then report. One turn.

## If you are Codex

No scratchpad path exists in your prompt and there is no AskUserQuestion. Do every step below the same way; where a step says popup, write the question as the last line of your report instead. Temp files go under `/tmp/neocortex-codex/`.

## Sweep the whole chat, top to bottom

Read every user message and every result. Pull out, in this order:

1. Orders. What the user told you to do this session that is not finished. Finish it now if it fits in this turn; else put it, with the exact next step, in your final reply's last line; there is no task list to file it to (shut off 2026-12-13).
2. Corrections. What the user told you NOT to do, or did not like, or told you twice. Each becomes a `feedback` memory with the quote, the why, and how to apply.
3. Preferences and facts about the user. `user` memories.
4. Durable project facts and decisions (who, what, by when, why). `project` memories, and if the fact belongs to a venture, a dated note in that organ's `knowledge/` per `ICM-CONVENTIONS.md`.
5. Pointers: URLs, ports, paths, accounts, IDs found or created. `reference` memories, and any new vendor identifier into `<domain>/references/external-ids.md` (never the secret itself).
6. Skills. Two passes: (a) something you did more than once this session, or the user asked for by name, that no skill covers: write the skill (SKILL.md, description = trigger words only, under 30 words). (b) an existing skill that misfired, was missing a trigger word, or whose steps drifted from what actually worked: edit it. Skills live in `_runtime/skills-mirror/` (linked from `~/.claude/skills`), so commit the change.
7. Rules. A rule the user stated that belongs in `CLAUDE.md` or a router: add it, one line, and the why in `system/references/estate-rules.md`, same commit.
8. Uncommitted work: commit it, scoped (`git add <exact paths you touched>`, never `-A`, never another agent's files), then `git push origin main` and confirm `git rev-list --count origin/main..main` is 0. A commit that sits only on this Mac is not saved.
9. Cleanup: dev servers you started, worktrees you made and no longer need, background tasks, temp files outside the scratchpad. Kill or remove.
10. Outbound: any draft the user did not explicitly say to send goes to `/drafts`, never sent.
11. Continuation: if the work continues next session, write the handoff (`/handoff`) so the next session can pick up without this chat.

## Memory rules (folded in from /memorize)

**Rules live in ICM; harness memory is OFF (owner rule, 2026-09-20).** Never write to `_runtime/home/claude/memory`: it is brain-ignored, so nothing filed there is ever recalled. A correction about how to work with the owner goes to `system/references/working-rules/`. Measuring lessons go to `system/references/measuring-doctrine/`, shipping to `system/references/shipping-doctrine/`, the machine to `system/references/estate-lessons/`, a venture's own lessons to `<venture>/references/lessons/`. A venture or system fact goes to the owning organ's `knowledge/` or `references/`; an id or URL goes to `<domain>/references/external-ids.md`.

One rule per file, kebab-case filename that states the rule. Front matter `name`, `description`, `metadata.type` in {user, feedback, reference}. Bodies lead with the rule, then `**Why:**` and `**How to apply:**`. Read that folder's `README.md` and any file you touch first; update an existing file rather than duplicating; delete or rewrite one that turned out wrong. Add one line to the folder's `README.md` per new or changed file (`- **[the hook](slug.md)**`). Absolute dates, never secrets, never what the repo already records. Lean toward saving; a small specific rule beats a missed one.

## Ask only for the four

Stop and use the popup only for: a spend, a login only the user has, an irreversible act on live customer data, a product call with two real answers. Everything else you decide.

## Report: three lines max, then the marker

First word is the verdict: `Clear.` (nothing needed), `Done — <one phrase>.` (did things, one worth a glance), or `Wait — <the thing>.` (they must act before wiping). Then at most two more lines, one item each: what you saved, wrote, or fixed, by name. No recap.

The final line is the marker, on its own, blank line above, nothing after. Safe:

```
✅ LANE DONE — SAFE TO CLEAR. Type /new here.
```

Not safe (a `Wait —` verdict):

```
⛔ NOT DONE — DO NOT CLEAR YET. Answer above first.
```

Never reword either line. One of the two always prints.
