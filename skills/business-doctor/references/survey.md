# Surveying a business folder at altitude

The goal is to build an accurate picture of a business FAST without reading every file. You are trading completeness for breadth on purpose. A consultant who reads the right 5% and infers the rest, then zooms back out, produces a far better diagnosis than one who reads 60% and runs out of room before forming a view.

## The order to look

1. **File inventory and what's present vs absent.** Run `scripts/survey.sh <target>` on an unfamiliar folder. It prints the tree, file-type counts, which business artifacts exist vs are ABSENT, and what changed recently. Absence is often your most valuable finding -- a business with no pricing doc, no customer list, and no numbers is telling you exactly where it's blind. **Caveat: the ABSENT list matches by FILENAME, not content.** A founder who keeps everything in one `notes.md` will show pricing/marketing/plans as ABSENT when the thinking is actually in there. So the script's absent-list is a hint, not a verdict -- always open the orientation docs (next step) and confirm before reporting something missing. "No file named for pricing, and no pricing logic inside the notes either" is the real finding.

2. **Orientation docs.** Read whatever the owner wrote to explain the business to themselves or others: a README, CONTEXT, an overview, a one-pager, a pitch, an "about" doc. These tell you what the owner THINKS the business is. Note the gap between what they claim and what the rest of the folder actually shows.

3. **The core business artifacts.** These are the manifests of a business. Look for and read (sampling):
   - **Offer / product:** what is sold, to whom, the promise, the mechanism.
   - **Pricing:** price points, packages, discounts, how price is set.
   - **Customers:** a customer/client list, testimonials, case studies, who they actually serve.
   - **Financials / metrics:** revenue, costs, margin, churn, CAC, LTV, any spreadsheet of numbers.
   - **Marketing / leads:** where leads come from, channels, content, ad accounts, funnels.
   - **Plans / goals:** roadmap, OKRs, Rocks, quarterly plans, a to-do list, stated priorities.
   - **Operations:** how the work gets delivered, who does what, SOPs, the team.

4. **The conventionally-expected pieces that are ABSENT.** Now actively check for what a business like this should have and doesn't. No second lead channel. No follow-up on inbound. No retention motion. No pricing logic. No proof/testimonials. No tracked numbers. No owner on the plan. These absences are the heart of the diagnosis (see `frameworks.md`).

5. **Execution follow-through.** Compare stated plans against what actually happened. Old plans with no sign of execution, a "launch X in March" that never shipped, goals restated quarter after quarter. This is where your memory of prior reviews pays off.

## How to sample, not exhaust

- **Breadth-first, depth-on-demand.** Open one representative file per area to confirm what the inventory implied, rather than reading everything in it.
- **Follow the money and the funnel.** Spend your reads where revenue is made or lost: the offer, the pricing, the lead source, the conversion step, the churn number. Skim the rest.
- **Trust counts over contents for breadth.** "There is no file anywhere about pricing" is a finding on its own; you don't need to read a file to know it's missing.
- **Sample staleness.** File mtimes and any git history show what's alive vs abandoned. A plan last touched six months ago next to active marketing notes is an execution-follow-through finding.

## Sparse vs rich: pick the right mode

This is the biggest difference from auditing code. A business folder is far more likely to be thin, messy, or partial. Decide which regime you're in and SAY SO at the top of your note.

- **Sparse folder** (a few files, big gaps, no numbers): do NOT manufacture a ten-point diagnosis. The honest, valuable output is mostly *what's missing that you'd need in order to actually advise.* "You have a product description but no pricing, no customer list, and no revenue, so I can't tell you where you're losing money. Put those in the folder and I'll diagnose it properly." Still give the 1-2 real findings the folder DOES support, and still name a likely constraint if one is visible, but flag it as a hypothesis to confirm.
- **Rich folder** (real numbers, customers, plans, marketing): do the full constraint analysis, cite heavily, go deep on the one bottleneck, and use the benchmarks in `frameworks.md` to judge the numbers.

- **Lopsided folder** (rich on one side of the funnel, dark on the other): the most diagnostically important case. A folder can be packed with offer, pricing, lead lists, and built infrastructure yet have zero evidence of execution -- no sent log, no replies, no booked calls, no customers. That gap IS the diagnosis: capacity built, throughput zero, the machine was never switched on. When you see it, say which side is dark explicitly ("rich on inputs, blind on outputs") rather than calling the whole folder rich. The `execution/results` check in survey.sh exists to catch exactly this.

Most folders are somewhere between. Be explicit about which way this one leans and what's covered vs absent, so the diagnosis is honest about its own reach. A review that pretends to be complete on thin data is worse than one that says plainly "here's what I could see, here's what I couldn't."

## Multiple companies in one parent folder

If pointed at a parent containing several independent company folders, diagnose each briefly and time-box them -- a few minutes each beats an hour on the first and nothing on the rest. Then note cross-company patterns: a fix that worked in one and is conspicuously missing from another, the same constraint showing up everywhere, effort duplicated across them.
