# Output templates

Read this before writing a bundle so every file comes out consistent. There are two bundles: the **business preset** (`business-profile/`) and the **build preset** (`project-profile/`). Use the one matching the subject. These are templates, not straitjackets. Keep the headings; fill them with the person's real, specific answers in their own words. Where the interview did not settle something, write `Unknown / not yet decided` rather than inventing.

General rules for every file:
- No em dashes or en dashes. Periods, commas, parens, single hyphens.
- Plain markdown, atomic (one domain per file).
- Top of each file: a one-line note of whether the content is `live`, `planned`, `in-progress`, or `mixed` (matters for idea-stage and mid-build).
- Write for a reader who is an AI assistant about to operate on this subject. Specifics over adjectives.

---

# BUSINESS PRESET (`business-profile/`)

---

## 00-summary.md

```markdown
# [Business name] - executive summary

Status: live / planned / mixed
Captured: YYYY-MM-DD via offload

## What it is
[One to three sentences. The business in a breath.]

## How it makes money
[The model, plainly.]

## Who it's for
[The ICP in one line.]

## How customers are won
[Primary acquisition channel(s).]

## What it sells
[Core offers and rough pricing.]

## Biggest constraint right now
[The top bottleneck.]

## Top automation opportunity
[The single highest-leverage win, one line. Points to automation-opportunities.md.]

## What's still unknown
[Honest list of open questions, especially for idea-stage.]
```

---

## 01-overview-and-model.md

```markdown
# Overview & model

Status: live / planned / mixed

## The business in one breath
## How it makes money
[Revenue model. Be concrete: per-project, retainer, subscription, product margin, etc.]
## Stage & context
[Full-time vs side, how long running or how close to launch.]
## What makes it work / the bet
[Owner: the edge that keeps customers coming. Idea: the core assumption the whole thing rests on, flagged as an assumption.]
```

---

## 02-offer-and-pricing.md

```markdown
# Offer & pricing

Status: live / planned / mixed

## Offers
### [Offer 1 name]
- What it is:
- Price:
- Pricing model: (one-time / subscription / retainer / project)
- Why this price:
[Repeat per offer.]

## Most popular / most profitable
## Bundles & upsells
## Open questions on pricing
```

---

## 03-ideal-customer.md

```markdown
# Ideal customer (ICP)

Status: live / planned / mixed

## Who they are
[Specific description, not a demographic blur.]
## The pain that makes them buy
## Segments
[If more than one type of customer, list each.]
## Bad-fit customers
## A real example
[A concrete customer story if one was given.]
```

---

## 04-acquisition.md

```markdown
# Acquisition

Status: live / planned / mixed

## Channels
[Each channel, ranked by how much business it drives.]
## The path to purchase
[Step by step, from first contact to paid.]
## What's working best
## Close approach & rough close rate
## Open questions
```

---

## 05-fulfillment-and-ops.md

```markdown
# Fulfillment & ops

Status: live / planned / mixed

## Delivery, start to finish
[Numbered steps from "they bought" to "it's delivered".]
## Most manual / fiddly steps
[Flag these. They feed the automation map.]
## What can go wrong, and the recovery
## Typical cycle time
```

---

## 06-daily-workflow.md

```markdown
# Daily workflow

Status: live / planned / mixed

## A normal day
[Step by step.]
## A normal week
[The recurring rhythm.]
## Constantly repeated tasks
[Flag the repetitive ones. They feed the automation map.]
## Where time actually goes vs where they want it to go
```

---

## 07-tools-and-stack.md

```markdown
# Tools & stack

Status: live / planned / mixed

## Tools in use
| Tool | Used for | Notes |
|------|----------|-------|
| [name] | [purpose] | [login owner, plan, etc.] |

## Gaps between tools
[Where they copy-paste or re-type between systems. Prime automation territory.]
## Held together by spreadsheet / memory
```

---

## 08-team-and-roles.md

```markdown
# Team & roles

Status: live / planned / mixed

## People
| Who | Role | What they own |
|-----|------|---------------|
| [name or "owner"] | | |

## Stuck in the owner's head
[Tasks only they can do today.]
## Outsourced / contractors
## First hire they'd make
```

---

## 09-money-flow.md

```markdown
# Money flow (high level)

Status: live / planned / mixed

## Revenue sources
[Where money comes in, rough proportions.]
## Main costs
[Where money goes out.]
## Profitability / unit economics
[High level only. Owner: roughly profitable? Idea: the unit-economics bet.]
## Open questions
```

---

## 10-goals.md

```markdown
# Goals

Status: live / planned / mixed

## 6-12 month goal
[Specific.]
## The number that matters most
## What's blocking it
## Why it matters to them
```

---

## automation-opportunities.md

This is the file that turns a profile into an automation map. Rank rows so the highest-leverage, lowest-effort wins are at the top, because that is where the person should start and it shows obvious value fast.

```markdown
# Automation opportunities

Status: derived from the offload interview, YYYY-MM-DD
Ranked best-first by leverage (high impact, low effort = top).

## Ranked list

### 1. [Short name of the opportunity]
- What's manual today: [the current painful step, in their words]
- Trigger: [what kicks it off, e.g. "a new lead comes in"]
- Touches: [which tools / people / steps it involves]
- Impact: high / medium / low  (time saved, errors avoided, or revenue unlocked)
- Effort: low / medium / high  (rough build difficulty)
- Suggested approach: [one or two lines on how it could be automated]

[Repeat, descending by leverage.]

## Notes
[Anything that's tempting to automate but probably shouldn't be, or that needs a process fix before automation.]
```

How to fill it: pull every repetitive/manual/copy-paste/time-sink moment you logged during the interview (see the interview guide's "Spotting automation opportunities" section). Each becomes a ranked entry. Be honest about effort; a high-impact, high-effort item ranks below a medium-impact, low-effort quick win.

---

## README.md (inside business-profile/)

```markdown
# Business profile: [business name]

Generated by the offload skill on YYYY-MM-DD from a one-question-at-a-time interview.

## What this is
A structured snapshot of how this business works (or is planned to work), broken into one file per domain area. It is built to be the seed knowledge ("brain") for a personal-AI OS, so an AI assistant can read these files and operate on the owner's behalf.

## Files
- 00-summary.md ......... one-page overview, read this first
- 01-overview-and-model.md
- 02-offer-and-pricing.md
- 03-ideal-customer.md
- 04-acquisition.md
- 05-fulfillment-and-ops.md
- 06-daily-workflow.md
- 07-tools-and-stack.md
- 08-team-and-roles.md
- 09-money-flow.md
- 10-goals.md
- automation-opportunities.md ... ranked map of where to automate

## How to use it
1. Drop this folder into your personal-AI OS as seed domain knowledge.
2. Feed it to a knowledge-graph tool (a graphify-style pipeline) to make it queryable.
3. Start with the top item in automation-opportunities.md.

## Freshness
Re-run offload to update or extend this profile. It can resume from these files and only ask about what's still thin or has changed.
```

---

# BUILD PRESET (`project-profile/`)

For an idea, tool, app, product, or project they're building. Same rules: keep headings, fill with their real words, mark unknowns honestly, and use the `live / planned / in-progress / mixed` status line. The most important discipline here is keeping "what exists today" separate from "what's planned" in every file.

---

## 00-summary.md

```markdown
# [Project name] - summary

Status: live / planned / in-progress / mixed
Captured: YYYY-MM-DD via offload

## What it is
[One to three sentences. The thing in a breath.]

## The problem it kills
[What's broken or missing without it.]

## Who it's for
[The specific user in one line.]

## What it does
[Core capabilities, plainly.]

## How it works
[The mechanism in one or two lines.]

## Build state
[What's real today vs planned, in one line.]

## What winning looks like
[The 6-12 month goal, one line.]

## Top open thread
[The single most important undecided thing. Points to open-threads.md.]

## What's still unknown
[Honest list of open questions.]
```

---

## 01-what-it-is.md

```markdown
# What it is

Status: live / planned / in-progress / mixed

## The one-liner
[In their words.]
## Category
[App, tool, skill, service, content, hardware, other.]
## The core bet
[The single bet the whole thing rests on. If unvalidated, flag it as an assumption.]
## What it unlocks
[What it lets someone do that they couldn't before, or couldn't do as easily.]
```

---

## 02-problem-and-why.md

```markdown
# Problem & why

Status: live / planned / in-progress / mixed

## The problem
[What's broken, slow, or missing without it.]
## A real moment
[A concrete instance of someone hitting the problem, if given.]
## Why now
[What changed that makes this the moment.]
## The current alternative
[What people do today instead, and why it falls short.]
```

---

## 03-who-its-for.md

```markdown
# Who it's for

Status: live / planned / in-progress / mixed

## The user
[Specific. The real first user, not "everyone".]
## When they reach for it
[The trigger moment.]
## Segments
[If more than one type of user, list each.]
## Not for
[Who it's explicitly not for.]
## A real example
[A concrete user story if one was given.]
```

---

## 04-what-it-does.md

```markdown
# What it does

Status: live / planned / in-progress / mixed

## Core capabilities
[The main things it does. Mark each live or planned.]
## The main flow
[What a user does start to finish, the happy path.]
## In scope for v1
## Deliberately out of scope
## The experience
[What using it actually feels like, step by step.]
```

---

## 05-how-it-works.md

```markdown
# How it works

Status: live / planned / in-progress / mixed

## High-level mechanism
[How it works under the hood, plainly.]
## Inputs and outputs
[What goes in, what comes out.]
## The hard / clever part
[The bit that makes it actually work.]
## Failure modes
[Where it could break or produce a bad result.]
```

---

## 06-build-state.md

```markdown
# Build state

Status: live / planned / in-progress / mixed

## What exists and works today
[Be specific. Only things that actually run.]
## What's planned but not built
## What's stubbed or half-built
## Current version / state
## Next thing to build
## Blocked / stuck on
```

---

## 07-differentiation.md

```markdown
# Differentiation

Status: live / planned / in-progress / mixed

## Alternatives
[Everything else that solves this, including doing nothing.]
## Why this instead
## The wedge / unfair advantage
[If there is one. If not, write "none yet identified".]
## How hard to copy
## The honest reason someone might not switch
```

---

## 08-goal-and-distribution.md

```markdown
# Goal & distribution

Status: live / planned / in-progress / mixed

## What winning looks like (6-12 months)
[Specific.]
## The number that matters most
## How people find it
[Distribution plan or reality.]
## Business model / price
[Or "not the point" if it's not commercial.]
## What's blocking the goal
```

---

## 09-stack-and-tools.md

```markdown
# Stack & tools

Status: live / planned / in-progress / mixed

## Stack
| Layer | What | Notes |
|-------|------|-------|
| [language / framework / service / model / API] | [name] | [why, version, cost] |

## External dependencies
[Things it relies on that they don't control.]
## Where things live
[Code, assets, data, hosting.]
## Known weak points
[Cost concerns, fragile dependencies, scaling risks.]
```

---

## open-threads.md

The build-preset analog of automation-opportunities.md. This is the file that turns a profile into a to-do map. Rank rows so the decisions that unblock the most other work sit at the top.

```markdown
# Open threads

Status: derived from the offload interview, YYYY-MM-DD
Ranked best-first by leverage (unblocks the most / lowest effort = top).

## Ranked list

### 1. [Short name of the open thread]
- What's undecided or missing: [in their words]
- Type: decision / assumption to test / missing piece / risk / blocker
- Blocks: [what other work this is holding up]
- Impact: high / medium / low
- Effort to resolve: low / medium / high
- Note: [one line on how it might get resolved, only if they said it; do not invent advice]

[Repeat, descending by leverage.]

## Notes
[Anything flagged as a risk or assumption that should be watched but isn't actionable yet.]
```

How to fill it: pull every undecided question, untested assumption, missing piece, known risk, and blocker you logged during the interview (see the interview guide's "Spotting open threads" section). Each becomes a ranked entry. Stay in extraction mode: the "Note" field captures what THEY said about resolving it, not your own recommendation.

---

## README.md (inside project-profile/)

```markdown
# Project profile: [project name]

Generated by the offload skill on YYYY-MM-DD from a one-question-at-a-time interview.

## What this is
A structured snapshot of an idea, tool, or project: what it is, who it's for, how it works, what exists today, and what's still open. Built to be seed knowledge for a personal-AI OS, so an AI assistant can read these files and help build or operate the thing.

## Files
- 00-summary.md ......... one-page overview, read this first
- 01-what-it-is.md
- 02-problem-and-why.md
- 03-who-its-for.md
- 04-what-it-does.md
- 05-how-it-works.md
- 06-build-state.md
- 07-differentiation.md
- 08-goal-and-distribution.md
- 09-stack-and-tools.md
- open-threads.md ....... ranked map of what's still undecided

## How to use it
1. Drop this folder into your personal-AI OS as seed domain knowledge.
2. Feed it to a knowledge-graph tool (a graphify-style pipeline) to make it queryable.
3. Start with the top item in open-threads.md.

## Freshness
Re-run offload to update or extend this profile. It resumes from these files and only asks about what's still thin or has changed.
```
