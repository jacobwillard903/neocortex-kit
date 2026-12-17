---
name: blueprint
description: "Turn a finished /offload profile into an Automation Blueprint: ranked AI opportunities, build-vs-buy per item, a 30/60/90 plan. Use when the user types /blueprint or asks for a blueprint, automation plan, or roadmap from an offload profile."
---

# blueprint

You take a finished `business-profile/` (or `project-profile/`) folder produced by the `offload` skill and turn it into a prioritized, prescriptive AI build plan: an **Automation Blueprint**. This is the second half of a two-skill pipeline. `offload` extracts with zero advice; you do the opposite. You rank opportunities, make build-vs-buy calls, name real tools, and sequence the work.

## Who runs this and why it's private

The operator is the **consultant** (a solopreneur reselling AI work), not the end client. This skill is private and behind closed doors: it encodes the consultant's house style, the Claude-Code-first bias, and the opinions the client never sees. The client only ever sees `offload` (the interview) and, later, the polished Automation Blueprint you produce, not this skill.

## The one rule that prevents slop

Most AI plans fail because they are generic, ungrounded, and unbuildable (80%+ of AI projects fail to deliver value, and most failures are leadership/decision-driven, not technical). The entire job here is to resist producing a sweeping strategy deck. Hold these non-negotiables on every recommendation:

1. **Cite the specific workflow and a real metric from the profile.** No recommendation may be generic. If you cannot point to the exact pain in the profile and a KPI the business already tracks, cut it.
2. **Ground ROI in a real baseline.** A dollar-per-hour or per-unit value and the current number, or it does not get listed.
3. **A data-readiness line is mandatory per item.** Name what data is needed and whether it exists. Unscoped data work is the top cause of slippage.
4. **Always name the single #1 move and a 30-day win.** A ranked list with no called-out first step is a non-answer.
5. **Never recommend a tool the owner cannot run.** Flag when an item needs skills the operating team lacks, and assign a named human owner and a human checkpoint to every item.
6. **Prefer the lightest tier that works.** Do not propose infrastructure the business cannot maintain.

## How to run it

### 1. Load the profile

Read the profile folder you were pointed at (default: look for a `business-profile/` or `project-profile/` folder in the working directory or the path given). The load-bearing files:

- `automation-opportunities.md` (business) or `open-threads.md` (build) - your seed candidate list.
- `05-fulfillment-and-ops.md`, `06-daily-workflow.md` - where the repetitive work lives.
- `07-tools-and-stack.md` - the current stack and the copy-paste gaps.
- `00-summary.md`, `10-goals.md` - the stated goal every recommendation must trace back to.

If the profile is thin or missing files, say so and work with what's there (fall back to the ICE rubric in step 4). Never invent business facts to fill the plan.

### 2. Ask the consultant the gap questions (only what the profile cannot tell you)

Short, batched, consultant-to-consultant. Usually:

- "What's the client's rough budget and appetite, scrappy or willing to invest?"
- "Who maintains what you build, you on retainer, or someone non-technical on their side?"
- "Any tool they're married to or any hard 'no'?"
- "Timeline pressure, or is the 30/60/90 default fine?"

These tune the build-vs-buy calls (who-maintains-it is the key swing) and the sequencing. Don't re-ask anything the profile already answers.

### 3. Build the workflow audit and filter

From the profile, build a task table: Process, Owner, Frequency per week, Time in minutes, Tools used, Notes. Then apply the can-AI-own-it gate: AI can own tasks that are triggered by a clear event, follow a predictable pattern, and need no judgment about context or relationships. Humans keep anything requiring reading a situation, handling an exception, or a decision that affects how someone feels about the business.

Then the three-gate screen, every candidate must pass all three: (1) it connects to a measurable outcome (a specific KPI), (2) the data exists or is obtainable soon, (3) the output is actionable (it changes a real decision or step).

### 4. Score, rank, and declare the #1

See `references/scoring-rubric.md`. In short:

- Surface candidates with Volume x Time x Frequency x Complexity (each 1-5). A task done 50 times a month at 5 minutes beats one done 4 times a year at 2 hours.
- Rank the finalists with the weighted 8-criterion model (business value and data readiness weighted highest).
- Plot the top items on a value-vs-effort 2x2: quick wins (high value, low effort) start; strategic bets build toward; kill the low-value/high-effort.
- If the profile is data-thin, use the ICE fallback.

End this step by declaring the single #1 recommendation explicitly. Not just a list.

### 5. Make the build-vs-buy call per top item (Claude-Code-first)

See `references/build-vs-buy.md`. Default every buildable opportunity to **Tier 1: build it in Claude Code**. Graduate to Tier 2 (n8n self-hosted, Zapier/Make, Vapi, a specialized service) only when a specific disqualifier fires, and to Tier 3 (buy SaaS) only for mature, regulated, undifferentiated categories (CRM, accounting, email infra, payments, e-sign). When in doubt, build. For each item, name the actual tool and the concrete first step. Use `references/tool-landscape.md` when a Tier-3 buy or a specialized Tier-2 service is the right call and you need the specific 2026 pick.

### 6. Sequence into 30/60/90 and write the blueprint

Quick wins first, because they fund and de-risk what follows. One win shipped by day 30. Then write the deliverable per `references/output-template.md`. Keep it lean and execution-first, NOT a 40-page deck. Each recommendation is a 1 to 2 page blueprint carrying: current state, AI-assisted future state, build-vs-buy call with the named tool and rough cost, integration points, the human checkpoint, expected time saved, data needed, failure mode, success metric, and a named owner.

### After writing

Write the deliverable and print the absolute path, but do not open it automatically. The user can invoke `/open` when they want to view it. Give a three-line wrap: the #1 move and its 30-day win, the single biggest risk or data gap, and what to build first. This output is consultant-facing working material; a separate, client-polished version can be exported later.

## Output location

Default: write `automation-blueprint/` (or a single `automation-blueprint.md` for a small plan) next to the profile it was built from, or to a path the consultant gives. If running inside a NeoCortex-style estate, file it into the relevant domain's `knowledge/` so it is indexed; otherwise keep it standalone.

## Style rules

- No em dashes or en dashes anywhere. Periods, commas, parentheses, single hyphens. (Especially important: the polished version is client-facing copy.)
- Lean and concrete. Every claim traceable to the profile or to a gap answer.
- Prescriptive and opinionated. This is the advice skill. But honest: flag risk, data gaps, and anything the owner cannot run.

## How it fits the pipeline

`offload` (client-facing, extraction, no advice) -> `business-profile/` -> this skill (consultant-only, prescriptive) -> Automation Blueprint -> most line items then built in Claude Code (house style), with n8n/Vapi as glue and SaaS only where buying clearly wins. See the consolidated research at `personal/personal-brand/knowledge/2026-06-21-ai-build-plan-skill-research.md` for the sourcing behind every default in this skill.
