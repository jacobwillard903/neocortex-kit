# code-doctor

A Claude Code skill that checks an app you built with AI for security holes and dangerous mistakes, fixes the safe ones, and explains the rest in plain English. Built for people who can't read code.

If you built an app with AI, the odds it shipped a real security problem are high: about 45% of AI-generated code contains a top-category vulnerability, AI commits leak API keys at roughly twice the human rate, and in one 2026 study every single vibe-coded app tested was missing basic protections. You'd never know, because you can't read the code. That's what this is for.

## What it does

Point it at your project:

```
/code-doctor
```

It finds the things AI leaves behind: exposed API keys and passwords, missing logins and access checks, injection and XSS holes, public databases and storage buckets, missing security headers, leftover debug code that leaks data, and out-of-date dependencies with known holes.

Then it sorts every finding by **what could actually happen to you**, in plain words, not jargon:

- **Critical** — "Anyone on the internet can read your customers' data."
- **High / Medium / Low** — down to "sloppy, not dangerous yet."

## The important part: it won't break your app

AI is good at *finding* security problems and genuinely bad at *fixing* them (studies show AI security "fixes" are wrong more often than right, and sometimes look fixed while still being hackable). Since you can't read the code to catch a bad fix, `code-doctor` is deliberately careful:

- **It auto-fixes only safe, reversible things** — like making sure your secret keys and junk files stop getting uploaded to GitHub.
- **It never rewrites your security code by itself.** For anything risky, it tells you in plain English what's wrong, what could happen, and exactly what to do — press one button, or hand this specific thing to a developer.
- **For leaked keys, it tells you to rotate them** (and how), because deleting a key from your code doesn't erase it from your project's history. Rotating is the only real fix.

## Install

```bash
cp -r code-doctor ~/.claude/skills/code-doctor
```

Then, in your project: `/code-doctor` (or `/code-doctor --check` to just look, change nothing).

## Honest about limits

This is one layer of safety, not a guarantee. It will tell you what it checked, what it fixed, and what still needs a human. If you're handling payments, health data, or anything sensitive, also get a real security review.

## Make it yours

- `VULNERABILITIES.md` — what it looks for and the safe-fix-vs-flag rule.
- `scripts/scan.sh` — the read-only checks. `scripts/fix-gitignore.sh` — the one safe auto-fix.

It is free. Take it.
