---
name: tutor
description: "Teach the user a topic live, one-on-one: probe what they know with graded multiple-choice questions, plan the path as a Mermaid dependency graph with fact-checked steps, then teach one step at a time with pictures and a check question per step. Use when the user types /tutor, says Use NeoSchool, teach me, help me learn or understand, explain this for class, study with me, or quiz me into a topic, for NeoSchool or any university class. Not for filing a lecture recording (that is /teach) and never for doing their graded work."
---

# /tutor

The whole method is in the teaching method file: the estate's own
`school/references/teaching-method.md` when it exists, else this skill's
`references/teaching-method.md` (with its two helper prompts, `fact-checker.md` and
`visual-maker.md`, beside it). Read it in full every time before the first question. This file
only says how to start.

Local facts: if `~/neocortex/system/references/skill-local/teach.md` exists, read it first; it
holds this machine's learner background, the self-run class's sandbox rule and what to anchor
examples in.

## Start

1. **Which room.**
   - "Use NeoSchool" (or no topic named, in a NeoSchool context): the room is
     `school/neoschool/`, the self-run daily class. Read its `CONTEXT.md`; the **Next lesson**
     line is the goal. Read that day in `references/lessons/` and the due rows of `review-deck.md`.
   - A class topic ("teach me eigenvectors for <class code>"): the room is `school/<class>/`. Read
     its `CONTEXT.md` (exam map, lecture index) and the lectures that cover the topic. Those are
     the authority sources. If the class has no `learner-map.md` or `review-deck.md`, copy the
     templates from `school/neoschool/` (or start them from the Files table in the method).
   - A field note ("Use NeoSchool on field note X"): the room is `school/neoschool/`. Find the
     note in `field-notes/INDEX.md`, read it and the work it came from; it is the goal. File the
     session as `unit-00/YYYY-MM-DD/`, without moving **Next lesson**.
   - Any other topic: the room is `school/neoschool/` and the session files as an extra
     lesson (`unit-00/YYYY-MM-DD/`), without moving **Next lesson**.
   - No `school/` organ yet: make `school/neoschool/` with a one-line `CONTEXT.md` and start.
2. **Make the session log** at the path the method gives, with a title line, the goal, and the
   date. Print its absolute path once. Do not open it.
3. Run the three phases: Probe, Plan, Teach. Append to the log as you go.

## Hard rules

- Models: Opus or Fable for every helper agent. Never Sonnet, never Haiku.
- One node per turn. Stop after each check question and wait for the user.
- No graph, no teaching. No fact-check, no teaching of that node.
- Never invent a fact. Never do their graded work.
- In the self-run class, the user's own product code is read-only and all practice goes in a
  sandbox folder (the local facts name it).
- Commit only the files you touched, scoped, at the end.
