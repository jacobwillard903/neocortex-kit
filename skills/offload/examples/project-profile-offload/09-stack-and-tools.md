# Stack & tools

Status: live

## Stack
| Layer | What | Notes |
|-------|------|-------|
| Runtime | Claude (Claude Code skill) | No app code; the model executes the instructions |
| Format | Markdown + YAML frontmatter | SKILL.md plus references/ |
| Downstream | graphify-style pipeline | Consumes the output bundle into a queryable graph |
| Host estate | NeoCortex (optional) | Provides the brain-filing target when present |

## External dependencies
- Claude as the runtime (no other model assumed).
- For the brain target: a NeoCortex-style estate with ICM conventions and a graphify STORE step.

## Where things live
`~/.claude/skills/offload/` (SKILL.md, README.md, references/, examples/). Self-contained and secret-free.

## Known weak points
- Estate detection is heuristic and lightly tested off-estate.
- No code means no automated tests; correctness rests on the prompt holding the doctrine under pressure.
