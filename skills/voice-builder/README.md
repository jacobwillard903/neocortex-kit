# voice-builder

A Claude Code skill that learns YOUR specific writing voice from your own sent emails and writes a reusable voice profile. Point your CLAUDE.md at the profile and every text output sounds like you, not like a generic assistant.

## What and why (20 seconds)

Most "humanize" tools strip AI tells and flatten text to a generic human voice. voice-builder does the opposite. It reads a representative sample of YOUR sent mail, learns your actual phrasing, rhythm, quirks, and sign-offs, and writes three durable files your whole setup can reference. Build once, reuse everywhere.

It pairs with `presentable`: voice-builder CREATES the profile, presentable APPLIES it.

## Install

```bash
mkdir -p ~/.claude/skills
git clone <this-repo> ~/.claude/skills/voice-builder
chmod +x ~/.claude/skills/voice-builder/scripts/sample_sent.sh
```

## Quickstart

In Claude Code:

```
build my voice from my <account-name> sent mail
```

or trigger it directly:

```
/voice-builder
```

It will:
1. Confirm which Google account to read (multi-account safe, nothing hardcoded).
2. Sample your sent mail and strip quotes/signatures.
3. Analyze your tone, format, and constraints.
4. Write three files to `./voice/` (override with your own path).

## Output

`./voice/tone.md`, `./voice/format-patterns.md`, `./voice/constraints.md`.

## Wire it into CLAUDE.md

Add this so all output references the profile:

```
## My writing voice
All prose I write for the user (emails, messages, posts, docs) must match the voice profile in ./voice/.
Read ./voice/tone.md, ./voice/format-patterns.md, and ./voice/constraints.md and follow them. Constraints are hard rules.
```

## Requirements

A Gmail CLI that can read sent mail. This skill wraps the Google Accounts CLI at `~/.config/gmail/gmail.py` (see the `gmail` skill). Override the binary with the `GMAIL_BIN` env var if yours lives elsewhere. No tokens or secrets are stored by this skill; auth is handled by the underlying CLI.

## Privacy

Raw bodies are written only to a disposable temp dir and should be deleted after a run. The three output files describe HOW you write, never WHAT you wrote about.
