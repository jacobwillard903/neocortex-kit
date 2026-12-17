# Output template: the Automation Blueprint

The deliverable. Lean and execution-first, NOT a 40-page strategy deck (the defining failure mode). The center of gravity is ONE quick win shipped in the first 30 days. Per-workflow blueprints are 1 to 2 pages each.

Rules:
- No em dashes or en dashes. Periods, commas, parens, single hyphens.
- Every recommendation traces to a specific workflow and a real metric from the profile.
- Each carries a data-readiness line, a named owner, and a human checkpoint. No exceptions.

Write to `automation-blueprint/blueprint.md` (or a single `automation-blueprint.md` for a small plan). If there are several deep workflows, give each its own 1-page operator manual file alongside.

## Structure

```markdown
# Automation Blueprint: [Business name]

Built: YYYY-MM-DD from the [business/project]-profile
Goal this plan serves: [the stated goal from the profile, in one line]

## Current state, in one paragraph
[Where the business is now, tied to the goal. Honest, specific, from the profile.]

## The #1 move (start here)
[The single highest-leverage recommendation, called out explicitly.]
- 30-day win: [what ships in the first 30 days and the metric it moves]
- Why it's first: [funds and de-risks what follows]

## Prioritized shortlist (2 to 3 use cases)
| # | Workflow | Value | Effort | Build-vs-buy | Score |
|---|----------|-------|--------|--------------|-------|
| 1 | [from the profile] | high | low | T1 build in Claude Code | [score] |
| 2 | ... | ... | ... | ... | ... |
[Keep it to 2 to 3. A long list is slop. Show the rubric scores.]

## Blueprints (1 to 2 pages each)

### 1. [Workflow name]
- Current state: [the exact manual pain, from the profile, with the number]
- AI-assisted future state: [what it looks like once built]
- Build-vs-buy call: [T1 build in Claude Code / T2 n8n|Vapi / T3 buy], tool: [named], rough cost: [build time or $/mo]
- First concrete step: [the literal next action]
- Integration points: [what it touches]
- Human checkpoint: [where a person reviews/approves]
- Data needed: [what data, and whether it exists today] <- mandatory
- Expected time saved: [hours/week or $/month, against the baseline]
- Failure mode: [what goes wrong and the guardrail]
- Success metric: [the one number that proves it worked]
- Owner: [a named human from the operating function, not "IT"]

[Repeat per shortlisted workflow.]

## 30/60/90 sequence
- Days 1 to 30 (Diagnose and ship one win): [the #1 move, live]
- Days 31 to 60 (Build and learn): [next item, measured against its metric]
- Days 61 to 90 (Validate and decide): [scale what worked, kill what did not]

## Risks and data gaps
[Per use case, the honest data-readiness and risk note. Flag unscoped data work and anything the owner cannot run.]

## What to do next
[The gateway: the first build to greenlight, and what a follow-on engagement covers.]
```

## Phasing note

Default to 30/60/90 for SMBs. Offer Crawl / Walk / Run instead only when the business has compliance or data-security exposure (Crawl = policies and guardrails, Walk = scoped pilots, Run = scale what works).

## What separates actionable from generic

- Named owners from the operating function, not IT.
- Sequence for learning: the first win lands within 30 days and builds capability for the next.
- Review gates ("should this continue?") not just milestones ("was it done?").
- A living document: a handful of concurrent initiatives at most, revisited, not an annual deck.
