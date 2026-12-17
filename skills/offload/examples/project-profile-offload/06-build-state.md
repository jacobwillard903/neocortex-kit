# Build state

Status: in-progress

## What exists and works today
- v1 SKILL.md with the offload doctrine, preset picker, per-answer move loop, coverage tracking, output picker.
- references/interview-guide.md with both preset question banks.
- references/output-templates.md with both preset bundles and derived files.
- references/output-routing.md with estate detection and brain/doc/both logic.
- This worked example bundle (the v1 self-test).

## What's planned but not built
- A live human run of each preset end to end.
- A possible third "topic / domain you know" preset.
- A thin JSON index alongside the markdown for graph ingestion (optional).

## What's stubbed or half-built
Estate detection is written but only lightly exercised; robustness on non-NeoCortex machines is unproven.

## Current version / state
v1, built 2026-06-21, validated against the in-flight research the same night.

## Next thing to build
A real interview run with a human to confirm the move-loop and the output picker feel right.

## Blocked / stuck on
Nothing hard-blocked. Naming (offload vs grill-me) deferred by decision, not blocked.
