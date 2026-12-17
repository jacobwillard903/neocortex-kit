# <Business / domain name>, Layer 1

*Copy this whole `_template-organ/` folder once per business or life area you
run. Rename it to your slug (`acme/`, `client-b/`, `my-product/`), fill in the
placeholders, then add a row for it to the root routing table and the manifest
`domainFolders` roster. This is the ICM organ skeleton: a CONTEXT.md contract,
a `voice/` 3-file split, a `references/` factory, a `knowledge/` for dated
findings, and an `output/` for per-run work.*

## Scope

<One or two sentences: what this business or domain is, who the partner or
client is, what stage it is at. A law firm, a dental clinic, a product, a
content studio, a bakery. Anything.>

## What to load

| Task | Load |
|------|------|
| Any writing task | `voice/constraints.md` first |
| <a recurring task type here> | `references/<the matching file>` |
| Prior findings and decisions | `knowledge/` dated notes |

## Rooms

Canonical room vocab: `ICM-CONVENTIONS.md` -> Organ rooms. Default home for a
new fact = `knowledge/`; produced artifact = `output/`.

| Room | Holds | Notes |
|------|-------|-------|
| `references/` | stable factory: facts, schemas, playbooks, account pointers | L3. Read as constraints, not edited per task. |
| `voice/` | the 3-file split (tone / format-patterns / constraints) | L3. Load `constraints.md` on every writing task. |
| `knowledge/` | dated notes `YYYY-MM-DD-topic.md`: decisions, findings, state changes | canonical home for any durable fact. |
| `output/` | per-run working artifacts: drafts, specs, run logs | L4. The review gate. |

## Brain wire

This folder is an organ of the one brain (the knowledge graph over the whole
estate). Add this folder to the manifest `domainFolders` roster so the brain
sweep is guaranteed.

- **SENSE (write):** durable facts learned here (<the kind of facts this domain
  produces, e.g. client decisions, contract terms, account details, build
  outcomes>) are filed IN PLACE into this organ's `knowledge/YYYY-MM-DD-topic.md`
  (or `references/` if stable). The indexer reads them where they sit. Raw noise
  (call transcripts, harvested email) lands in the estate `_harvest/` and only
  distilled durable facts get promoted into this `knowledge/`.
- **RECALL (read):** before acting in this folder, query the brain for <what to
  recall here, e.g. recipient context, prior decisions, account state>. No graph
  wired yet? Read this organ's `knowledge/` directly. After acting, deposit
  durable results back (SENSE).
- **Agent-membership rule:** an agent operating in this folder MUST recall
  before acting and deposit after. Recall before, deposit after, every time.
- **Overrides:** if any data here is private (secrets, PII), it NEVER enters the
  brain; reference it by pointer and add its path to `excludeFromBrain` in the
  manifest and to `.graphifyignore`.

## Naming rules

Dated notes `YYYY-MM-DD-topic.md`. Status files `topic_draft.md` /
`topic_final.md`. Self-describing folder names (`clients/` not `c/`).
No em or en dashes in public-facing copy (internal docs are exempt).
