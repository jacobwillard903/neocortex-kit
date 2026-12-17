# blueprint (the planner)

**What it is, in 20 seconds:** the private, consultant-facing second half of a two-skill pipeline. `offload` interviews a business and writes a `business-profile/`. This skill reads that profile and produces an **Automation Blueprint**: a prioritized, prescriptive plan for where the business should use AI, with a Claude-Code-first build-vs-buy call and a named tool on every item, sequenced into a 30/60/90 plan with one win shipped by day 30.

**Why it's separate from offload:** `offload` is pure extraction and gives zero advice (that is its whole differentiator, and it is the free giveaway the client runs). This skill is the opposite: it advises, names vendors, and has opinions. Different job, different audience (the consultant, not the client), and it stays behind closed doors. Mixing the two would corrupt the extractor and expose the consultant's playbook.

## How it works

1. Point it at an `offload` profile folder.
2. It reads the profile (especially `automation-opportunities.md`), then asks the consultant a couple of gap questions (budget, who-maintains-it, timeline, hard nos).
3. It runs a workflow audit, scores and ranks the opportunities, and declares the single #1 move.
4. It makes a build-vs-buy call per item, defaulting to "build it in Claude Code."
5. It writes a lean Automation Blueprint and opens it.

## The Claude-Code-first default

Build-vs-buy is reweighted to the house style of a Claude-Code-native consultant:

- **Tier 1 (default): build it in Claude Code** (scripts, internal tools, web apps, pipelines, RAG, agents). Keeps the IP and margin.
- **Tier 2: glue and specialized services** only when a disqualifier fires: n8n (self-hosted, preferred), Zapier/Make (when a non-coder maintains it), Vapi (voice/phone), or a specialized service.
- **Tier 3: buy SaaS** only for mature, regulated, undifferentiated categories (CRM, accounting, email infra, payments, e-sign).
- Tie-breaker: when in doubt, build.

## The anti-slop rules

80%+ of AI projects fail, mostly for non-technical reasons. The skill is built to resist generic strategy decks. Every recommendation must cite a specific workflow and a real metric from the profile, carry a data-readiness line, name a human owner and checkpoint, ground its ROI in a baseline, and roll up to a single #1 move with a 30-day win. Lean and execution-first, never a 40-page deck.

## Contents

- `SKILL.md` - the orchestrator Claude runs.
- `references/scoring-rubric.md` - how to surface, rank, and pick the #1 opportunity.
- `references/build-vs-buy.md` - the Claude-Code-first decision tree and tool tiers.
- `references/output-template.md` - the exact shape of the Automation Blueprint deliverable.
- `references/tool-landscape.md` - 2026 tool picks by job, for when a Tier-2 service or Tier-3 buy is the right call.

Sourcing for every default lives in `personal/personal-brand/knowledge/2026-06-21-ai-build-plan-skill-research.md` in the estate.

## Pipeline

```
client runs offload  ->  business-profile/  ->  consultant runs blueprint  ->  Automation Blueprint  ->  build it (mostly in Claude Code)
```
