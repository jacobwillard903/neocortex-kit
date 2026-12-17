---
name: code-doctor
description: "Scan an app you built with AI for security holes and dangerous mistakes, then fix the safe ones and explain the rest in plain English. Built for non-coders: finds exposed API keys and secrets, missing logins and access control, injection and XSS, public databases and buckets, missing security headers, leftover debug code, and vulnerable dependencies. It auto-fixes only mechanical, reversible things (gitignore, untracking build files); it NEVER rewrites security logic on its own and instead flags it with a clear 'what could happen' and 'what to do'. Use when the user types /code-doctor, asks to check or harden an app's security, find vulnerabilities, see if their code is safe to launch, check for leaked keys, or audit a vibe-coded project. Use it even when they do not name the skill but ask 'is my app safe to ship', 'did I leak my API key', or 'can someone hack this'. Do NOT use to write new features or as a guarantee the app is secure."
---

# code-doctor

Make an app you built with AI meaningfully safer without breaking it. Point it at a codebase; it finds the security holes and dumb mistakes AI codegen leaves behind, fixes the few that are safe to fix automatically, and explains the rest in plain language with exactly what to do.

This skill is for someone who **cannot read code**. So two rules govern everything (see `VULNERABILITIES.md` for the evidence):
1. **AI is good at FINDING security problems and bad at FIXING them.** A wrong "fix" you can't read is worse than the bug. So it auto-fixes only inert, mechanical things and FLAGS all security logic for a human.
2. **Speak consequences, not jargon.** "Anyone on the internet can read your customers' data," not "CWE-639 IDOR."

## Modes

```
/code-doctor             # scan, auto-fix the safe stuff, flag the rest in plain English (asks before Tier-B fixes)
/code-doctor --check     # scan and report only, change nothing
/code-doctor --fix       # also apply Tier-B fixes (debug-code removal, safe dep bumps) after confirming
/code-doctor --nightly   # unattended: scan + Tier-A fixes only, write a report, flag everything else
```

## Step 1 — Detect the app

Identify the stack from what's present: `package.json` (JS/TS/Next.js), `requirements.txt`/`pyproject.toml` (Python), a hosted backend (`supabase/`, Firebase config). Note the git state. Respect `.gitignore` and never scan `node_modules/`, build output, or `.git/` internals. Prioritize JS/TS/Next.js and Python.

## Step 2 — Detect problems (build on the built-ins, don't reinvent)

Run detection in layers, cheap-to-deep:

1. **Mechanical / hygiene scan (bundled, deterministic).** Run `scripts/scan.sh` for the things a non-coder ships and a code scanner often skips: tracked `.env` files, hardcoded-secret patterns, secrets that appear anywhere in git history, committed `node_modules/`/build artifacts, missing `.gitignore` entries, leftover `console.log`/`debugger`, dependency audit (`npm audit` / `pip-audit`), absent security headers, world-writable files.
2. **Deep semantic scan (prefer the built-in).** If Anthropic's `/security-review` is available (slash command or the security-review GitHub Action), USE it for code-logic vulnerabilities (injection, broken auth/IDOR, XSS, crypto, deserialization, SSRF). It does semantic analysis better than a regex. If it is not available, do a careful read-through for those classes yourself.
3. **Re-surface the gaps the built-in excludes.** The built-in `/security-review` filters out rate limiting, missing security headers, CSRF, generic input validation, and open redirects by default. A non-coder is exactly who needs these — explicitly check for and flag them.
4. **Dashboard-config risks.** For hosted backends, flag the dangerous settings that live outside the code: public Supabase tables / missing Row Level Security, open Firebase rules, public storage buckets.

## Step 3 — Classify every finding into a tier (see VULNERABILITIES.md)

- **Tier A — auto-fix (inert, reversible):** `.gitignore` for `.env`/artifacts; untrack committed `node_modules/`/build dirs; add `.env.example`.
- **Tier B — propose then apply on OK (mechanical):** remove leftover debug code; non-breaking dependency bumps.
- **Tier C — FLAG ONLY, never auto-edit:** committed secrets (→ rotation steps), auth/access control, injection, XSS, crypto, missing headers/CSRF/CSP, open CORS, public DB/buckets, missing rate limiting.

## Step 4 — Apply, per mode (safety first)

- `/code-doctor`: apply Tier A immediately; for each Tier B, show the exact change and ask; print all Tier C as plain-language flags.
- `/code-doctor --fix`: also apply Tier B after one confirmation. Tier C is never auto-applied.
- `/code-doctor --check`: change nothing.
- `/code-doctor --nightly`: Tier A only, no prompts; everything else goes in the report.

**Use plan-validate-execute for any auto-fix:** state the plan, run the change through the bundled low-freedom script (e.g. `scripts/fix-gitignore.sh`), then confirm it did what was intended. Never free-hand-edit a fragile file. Never run a fix on a file changed in the last 10 minutes (someone may be in it). Stay scoped in git.

## Step 5 — Report in plain language

Lead with a one-line health read, then findings grouped by severity (Critical → Low), each with: what it is in plain words, **what could happen**, and **what to do** (auto-fixed / one button to press / get a developer). For secrets, give the rotation steps. End with what was NOT checked.

```
code-doctor — <app> — <N> findings

CRITICAL — fix before anyone uses this app
  ! Your Stripe secret key is in your code and on GitHub.
    What could happen: someone can charge cards / read payments as you.
    What to do: rotate it now — (1) Stripe dashboard > Developers > API keys >
    Roll the key, (2) put the new key in .env (I already made sure .env is
    git-ignored), (3) never paste it into code again. The old key in your git
    history can't be erased, so rotating is the only real fix.

HIGH
  ! Any logged-in user can view any other user's orders by changing the id in the URL.
    What to do: this is access-control logic — get a developer to add an owner check. (technical: IDOR)

FIXED automatically (safe)
  + Added .env, node_modules/, .next/ to .gitignore
  + Stopped tracking node_modules/ (300 files) — your repo will be much smaller

NEEDS YOUR OK
  ~ Remove 14 leftover console.log lines (one prints a user's email). Apply? [show diff]

Checked: secrets, auth, injection, XSS, headers, dependencies, git history.
NOT a guarantee — this is one safety layer. For a payments/health app, also get a human security review.
```

## Hard rules

- **Never rewrite security logic** (auth, injection, crypto, access control). Find it, explain it, route it to a human. The data is unambiguous: AI "fixes" here are wrong more often than right and a non-coder can't catch it.
- **Never silently remove a secret** — removing it from the latest commit leaves it in git history. Always flag + give rotation steps.
- **Never add CSP/CORS/security-header config automatically** — it can break a working app the user can't debug. Flag with guidance.
- **Never say the app is "secure."** Say what you checked, fixed, and flagged. One layer, not a certification.
- **Don't print secret values** in the report or logs — reference the file and line, mask the value.
- Re-read the live Anthropic security docs at runtime; the built-in's behavior changes.
