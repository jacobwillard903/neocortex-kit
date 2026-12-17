---
name: voice-builder
description: "Learn one specific person's writing voice from their own sent emails and emit a reusable voice profile (tone.md, format-patterns.md, constraints.md) that any Claude or Claude Code setup can point at, so every text output sounds like that person. Use when the user types /voice-builder, or whenever the user wants to build my voice, learn my writing voice, profile my tone, make a voice file, capture how I write, train a voice from my sent mail, or set up a voice profile, even if they only describe the goal (every email should sound like me) without naming the skill. This is a one-time, re-runnable profiler that CREATES the profile from real sent mail; the presentable skill CONSUMES it to rewrite text. Not a per-message rewriter, and not for de-slopping to a generic human voice."
---

# voice-builder

Learns a real person's writing idiolect from their own sent messages and writes a durable voice profile bundle. The profile is three files (`tone.md`, `format-patterns.md`, `constraints.md`) that any Claude or Claude Code setup can reference so its output sounds like that person, not like a generic assistant.

This is a profiler, not a rewriter. Run it once (re-run anytime the voice drifts or you switch accounts). The output is meant to be pointed at, not regenerated per message.

## If you are Codex

There is no AskUserQuestion. Ask any question as the last line of your reply and stop; do not guess a value.

## How this differs from presentable

These two are complementary and meant to be used together:

- **voice-builder (this skill)** READS your sent mail and CREATES the voice profile. It does not de-slop to a generic "human" voice. It captures one specific person's actual phrasing, rhythm, quirks, and sign-offs.
- **presentable** READS that profile and APPLIES it, rewriting AI-sounding drafts into your voice.

Build once with voice-builder. Apply forever with presentable (or just by having your CLAUDE.md reference the profile).

## Bundled resources

- `scripts/sample_sent.sh` - pulls and cleans the sent-mail sample (Step 2). Do not reimplement this inline; call it.
- `references/analysis-guide.md` - the full spec for analyzing the idiolect (Step 3). Read it before you analyze.
- `templates/` - the three profile-file skeletons you fill in (Step 4).

## Inputs (ask if not given)

Use AskUserQuestion to confirm anything missing. Do not guess the account.

1. **account** (required) - which Google account to pull sent mail from. The Gmail CLI supports multiple accounts; the user picks one. There is no default account; always confirm.
2. **out_dir** (optional, default `./voice/`) - where to write the three profile files. In this estate write into the organ's own `voice/` folder (`~/neocortex/personal/voice/` for the user, `~/neocortex/<venture>/voice/` for a venture); that is where `presentable` and `presentable` look.
3. **sample_size** (optional, default 120) - how many sent messages to sample.
4. **person_label** (optional) - whose voice this is, e.g. "the user" or "me". Used only as a header in the files.

## Process

### Step 1: Pick the account

Confirm the account name with the user. The skill wraps the Google Accounts CLI at
`~/.config/gmail/venv/bin/python3 ~/.config/gmail/gmail.py`.
See the `gmail` skill for the full account list. The account is always a parameter; never hardcode one.

### Step 2: Pull a representative sample of sent mail

Run the sampler. It does not analyze; it just collects raw text the model will read.

```bash
~/.claude/skills/voice-builder/scripts/sample_sent.sh --account <account> --max <sample_size> --out "${TMPDIR:-/tmp}/voice-builder"
```

The sampler:
- pulls the most recent N sent messages (`in:sent`),
- plus a diverse slice across time and recipients so the profile is not skewed to one thread or one period,
- strips quoted reply chains, forwarded blocks, signatures, and disclaimers so only the person's own freshly typed prose is analyzed,
- drops near-empty or auto-generated messages,
- drops messages that are mostly pasted code or markup (assignment dumps, MATLAB/Python/Racket/BNF, HTML), since those are not the person's voice. Normal prose that merely mentions a line of code is kept. The manifest records how many were dropped as `dropped_code`,
- writes plain-text bodies to `$TMPDIR/voice-builder/messages/` and a manifest to `$TMPDIR/voice-builder/manifest.json`, and chmod 700s the directory before writing anything.

If the account has very low sent volume, the sampler takes everything it can and notes the small sample in the manifest. Proceed but say the profile is provisional.

Read every collected message body before analyzing. Do not analyze from the manifest alone.

### Step 3: Analyze the idiolect

Read the collected bodies and characterize the person across three dimensions: tone, format patterns, and constraints. Capture what is distinctive and repeated, not one-off quirks, and quote short anonymized fragments as evidence.

Read `references/analysis-guide.md` first. It holds the full spec for each dimension (what to look for, how to weigh recurring vs one-off, how register shifts by recipient) so this file can stay tight. The guide maps each dimension to its output file.

### Step 4: Write the three profile files

Write to `<out_dir>` (default `./voice/`), creating the dir if needed. Base each file on the templates in
`~/.claude/skills/voice-builder/templates/`. Fill every section from evidence in Step 3; do not leave template placeholders.

Output files:
- `<out_dir>/tone.md`
- `<out_dir>/format-patterns.md`
- `<out_dir>/constraints.md`

Each file must:
- be specific to this person, with real example fragments from their mail,
- be written so another Claude instance can follow it as instructions (imperative do/don't, not prose about the person),
- contain NO em dashes or en dashes anywhere (use periods, commas, parens, single hyphens),
- contain no small-caps mono kicker labels ("eyebrows") above headings,
- contain no private content (names, addresses, deal terms). Generalize examples.

### Step 5: Tell the user how to wire it in

Print the exact line to add to their `CLAUDE.md` (see "Wiring it in" below) and the absolute paths of the three files written. If the host environment has an `open` command, open the out_dir so the files pop up.

## Wiring it in

Tell the user to add this block to their project or global `CLAUDE.md` so every text output references the profile:

```
## My writing voice
All prose I write for the user (emails, messages, posts, docs) must match the voice profile in ./voice/.
Read ./voice/tone.md, ./voice/format-patterns.md, and ./voice/constraints.md and follow them. Constraints are hard rules.
```

If they used a non-default `out_dir`, swap `./voice/` for that path. To rewrite an existing AI draft into this voice, run `presentable`; it reads the same files.

## Re-running

Re-run when the voice drifts, after switching primary accounts, or to widen the sample. It overwrites the three files in place. Keep the sampler temp dir disposable; nothing private should be committed.

## Privacy and safety

- **The sampler writes 120 RAW SENT EMAIL BODIES to disk** - client correspondence
  included. It defaults to `$TMPDIR/voice-builder`, which macOS makes per-user and
  `drwx------`, and it `chmod 700`s the directory before the first body is written.
  Delete it after anyway.
- **It used to default to `/tmp/voice-builder`.** On this Mac `/tmp` is `drwxrwxrwt`
  and SHARED with the second macOS user, and `mkdir -p` there yields `drwxr-xr-x`, so
  the sample sat world-readable to that account until someone acted on the "delete it
  after" line. That line was the only protection, and a rule with no mechanism is not
  a protection. Fixed 2026-08-30; see `general/references/compartmentalization.md`.
- The three output files must be scrubbed of private content. They describe HOW the person writes, never WHAT they wrote about.
- No tokens or secrets in any output. Auth is handled entirely by the existing Gmail CLI.
