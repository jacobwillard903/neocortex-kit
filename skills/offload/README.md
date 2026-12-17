# offload

**What it is, in 20 seconds:** an adaptive interview skill for Claude that grills you one sharp question at a time and pulls what's in your head onto disk as a clean folder of markdown files. It is an OFFLOAD tool, not a brainstorming tool: it extracts what you already know and believe, it does not pitch ideas or give feedback. Point it at a business or at a thing you're building, and twenty minutes later you have a structured, AI-ready knowledge base.

**Why it exists:** most "AI interview" tools want to brainstorm with you or advise you. This one shuts up and extracts. You cannot always sit a consultant down with someone and pull their whole business or project out of their head; this is the cold-start intake organ that does it, and the output is built to be the seed "brain" for a personal-AI OS.

## The offload doctrine

The thing that makes this skill different: it extracts, it does not advise. No opinions, no "have you considered", no reframing your idea into its own. The only force it applies is pushing vague answers to concrete ones and naming your unstated assumptions so you can confirm them. Everything it writes is your words and your reasoning, never its judgment. That discipline is what makes the output trustworthy seed knowledge instead of a transcript polluted with an AI's takes.

## Quickstart

1. Install the skill (drop the `offload/` folder into your skills directory).
2. Say one of: "grill me", "uncover my business", "brain dump my idea", "interview me", "get this out of my head".
3. It asks one quick question first: are we mapping a **business** or a **thing you're building**? That picks the question map.
4. Answer one question at a time. Be concrete. If you wave your hand, it pushes back, that is the point.
5. When it's done it asks where the result should land: filed into your knowledge base, a standalone doc folder, or both.

## Two presets

- **Business** -> maps the business anatomy (model, offer, ICP, acquisition, ops, workflow, tools, team, bottlenecks, goals, money). Sub-branches owner vs idea-stage. Writes a `business-profile/` bundle plus a ranked **automation map**.
- **Build** (idea / tool / app / product / project) -> maps the build anatomy (what it is, the problem, who it's for, what it does, how it works, build state, differentiation, goal, stack). Sub-branches idea vs mid-build vs shipped. Writes a `project-profile/` bundle plus a ranked list of **open threads**.

## What you get

```
business-profile/                     project-profile/
  00-summary.md                         00-summary.md
  01-overview-and-model.md              01-what-it-is.md
  02-offer-and-pricing.md               02-problem-and-why.md
  03-ideal-customer.md                  03-who-its-for.md
  04-acquisition.md                     04-what-it-does.md
  05-fulfillment-and-ops.md             05-how-it-works.md
  06-daily-workflow.md                  06-build-state.md
  07-tools-and-stack.md                 07-differentiation.md
  08-team-and-roles.md                  08-goal-and-distribution.md
  09-money-flow.md                      09-stack-and-tools.md
  10-goals.md                           open-threads.md
  automation-opportunities.md           README.md
  README.md
```

## Where the output lands

At the end it asks for a target:

- **Standalone doc folder** (the portable default): a self-contained `*-profile/` folder you keep. This is what ships to anyone, no special setup.
- **File into a brain**: if it detects a NeoCortex-style estate (ICM conventions, domain `knowledge/` folders, a graphify index), it routes the bundle into the right domain so a graphify-style pipeline indexes it and your AI can recall it.
- **Both**: write the standalone folder and file a copy into the brain.

If no brain is detected (a stranger on their own machine), it just writes the standalone bundle. That dual behavior is why the same skill works internally and as a shippable tool.

## How the output feeds a brain / knowledge graph

The files are plain, atomic markdown (one domain per file) on purpose, so you can drop the folder into a personal-AI OS as seed domain knowledge and feed it to a knowledge-graph pipeline (a graphify-style tool) to make it queryable. offload is resumable: point it at an existing profile folder and it reads what's there, tells you where you left off, and only asks about what's still thin.

## Contents

- `SKILL.md` - the skill instructions Claude runs.
- `references/interview-guide.md` - full question bank, digging tactics, and branch logic for both presets.
- `references/output-templates.md` - exact shape of every output file, for both presets.
- `references/output-routing.md` - how to decide where the bundle lands (brain, doc, or both) and how to detect an estate.

Self-contained and secret-free. No external services, no API keys, nothing to configure.
