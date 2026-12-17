# presentable

Make anything client-facing presentable: human-sounding AND built to convince.

Every outward-facing message is selling something. An email sells a meeting. A proposal sells a decision. A bio sells credibility. A two-line reply sells trust. presentable takes any text a client, lead, customer, boss, or the public will read and rewrites it against one question: does this move the reader to act?

It runs on a rule library distilled from the people with receipts (Eugene Schwartz, David Ogilvy, Claude Hopkins, Gary Halbert, Joe Sugarman, Joanna Wiebe, Alex Hormozi, Harry Dry) plus published test data (MECLABS, Nielsen Norman Group, Boomerang, CXL, Gong). 33 rules, each with a detection cue and a before/after pair.

What makes it different from a "copywriting prompt":

- **The intent lock comes first.** Before rewriting, it pins down the one reader, the one outcome, and how warm the reader is. Every sentence gets judged against that.
- **It scales down.** Most client-facing writing is a 40-word message, not a landing page. The rules apply at both sizes.
- **It refuses to lie.** Flaws that live in the offer (no real deadline, no proof, no guarantee) get flagged as offer gaps to fix in reality. It never fabricates urgency, scarcity, testimonials, or numbers.

## Install

Copy the `presentable/` folder into your skills directory (for Claude Code: `~/.claude/skills/presentable/`). The runtime artifact is `SKILL.md`, plain markdown, no dependencies, works in any harness that supports skill-style instructions.

## Use

Point it at anything outward-facing:

- "make this email presentable"
- "run presentable on this landing page hero"
- "does this proposal convince? fix it"

It returns the rewrite, a short list of which rules fired, and any offer gaps or strategy flags separately.

## Lineage

Inspired by [blader/humanizer](https://github.com/blader/humanizer), the skill that named this category. humanizer makes AI text sound human. presentable makes it client-ready and built to convince. Not affiliated; all rule text here is original.
