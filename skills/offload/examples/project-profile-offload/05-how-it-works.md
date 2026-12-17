# How it works

Status: live

## High-level mechanism
Pure prompt engineering, no executable code. `SKILL.md` is the orchestrator Claude follows. Three reference files are pulled in as needed: the question banks and branch logic, the output templates, and the routing logic. The "program" is the structured instructions; the "runtime" is Claude reading them mid-conversation.

## Inputs and outputs
Input: a live conversation with a person. Output: a folder of atomic markdown files (a `business-profile/` or `project-profile/` bundle) plus a ranked derived file.

## The hard / clever part
The offload doctrine: holding strict extraction discipline (no advice) while still applying enough force to turn vague answers concrete. The per-answer clarify/deepen/move-on loop is what makes it feel human rather than like a form.

## Failure modes
- Drifting into advice (breaks the wedge). Mitigated by the doctrine and the past-behavior tactic.
- Accepting thin answers (produces a broken brain). Mitigated by the quality-gate / probing budget.
- Wrong estate detection (files into the wrong place or misses the brain option). Mitigated by asking one short clarifier when ambiguous.
