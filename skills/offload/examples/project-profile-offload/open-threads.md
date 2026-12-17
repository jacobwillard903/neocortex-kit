# Open threads

Status: derived from the offload v1 self-test, 2026-06-21
Ranked best-first by leverage (unblocks the most / lowest effort = top).

## Ranked list

### 1. Run each preset end to end with a real human
- What's undecided or missing: the move-loop and output picker have only been exercised via this self-generated example, not a live interview.
- Type: missing piece
- Blocks: confidence to ship; any further tuning
- Impact: high
- Effort to resolve: low
- Note: the user runs "grill me" on a real venture and watches where it feels like a form vs a human.

### 2. Decide on a third "topic / domain you know" preset
- What's undecided or missing: the meeting transcript mentioned offloading about "a topic" or "their company," which the two current presets only partly cover.
- Type: decision
- Blocks: scope of v2
- Impact: medium
- Effort to resolve: medium
- Note: defer until the two live presets are proven.

### 3. Harden estate detection for the shippable case
- What's undecided or missing: detection is written but barely tested on a non-NeoCortex machine.
- Type: risk
- Blocks: the standalone/shippable user experience
- Impact: medium
- Effort to resolve: low
- Note: test on a bare directory; confirm it cleanly falls back to standalone-only.

### 4. Decide whether to emit a thin JSON index alongside the markdown
- What's undecided or missing: research suggested an optional JSON index for graph ingestion.
- Type: decision
- Blocks: nothing critical
- Impact: low
- Effort to resolve: low
- Note: only if the graphify pipeline would actually use it.

### 5. Settle naming (offload vs grill-me) and the public pitch
- What's undecided or missing: kept offload for now; public-facing brand and the anti-advice tagline are unset.
- Type: decision
- Blocks: the public demo
- Impact: low (internal), medium (external)
- Effort to resolve: low
- Note: research says lead the pitch on "no feedback, just gets it out of your head," avoid "onboarding/second brain/brain dump" as brand.

## Notes
The whole project's core risk is doctrine drift: the model sliding into advice. Watch for it in every live run; it is the one thing that would kill the differentiation.
