# VULNERABILITIES.md — what code-doctor looks for, and the fix rule

The fact base behind `code-doctor`. Built from a fact-checked 2026 research pass. The single most important rule is at the top because it governs everything else.

## The one rule: AI finds well, AI fixes security badly

AI is reliable at *spotting* security problems and dangerous at *rewriting* security logic. The evidence (2025-2026 benchmarks): LLMs produce a fully-correct security patch only ~25% of the time; ~10% of AI patches pass all tests while remaining exploitable (they'd sail through CI and still be hacked); a standalone model introduced 11x more new vulnerabilities than human developers when patching, and the more autonomous the agent, the worse it got.

For a user who cannot read code, a confident-but-wrong "fix" is worse than the original bug, because they can't tell it's wrong. Therefore:

- **Auto-fix ONLY mechanical, logic-free, reversible changes.**
- **FLAG everything that touches security logic** (auth, injection, access control, crypto, validation) in plain language. Never silently rewrite it.
- **Secrets are never "cleaned" silently** — see below.

## The three tiers

### Tier A — SAFE TO AUTO-FIX (inert, reversible, no app-logic change)
- Add/repair `.gitignore` so `.env*`, `node_modules/`, build dirs (`dist/`, `build/`, `.next/`, `out/`) are not committed.
- Stop tracking already-committed `node_modules/` / build artifacts (`git rm -r --cached`, files stay on disk).
- Add a `.env.example` (keys only, no values) when an `.env` exists.
These change nothing about how the app runs. Safe to apply, even unattended.

### Tier B — PROPOSE, then apply on confirmation (mechanical but could matter)
- Remove leftover `console.log` / `debugger` / debug prints (can leak data, but might be load-bearing in a fragile app — show first).
- Dependency updates from an audit (`npm audit` / `pip-audit`): apply only non-breaking patch bumps, and only with the user's OK.
Show the exact change; let the user confirm. Never in unattended mode.

### Tier C — FLAG ONLY, never auto-edit (security logic + breakage-prone config)
Surface in plain language with a clear "what could happen" and "what to do." NEVER rewrite:
- **Committed secrets / API keys** → because removing a key from the latest commit does NOT erase it from git history. The only real fix is to **rotate the key** (regenerate it in the provider's dashboard so the leaked one stops working). Give step-by-step rotation guidance per provider. This is the highest-value finding and one a non-coder would never think to do.
- **Missing or broken authentication / authorization, IDOR / access control** (e.g. "any logged-in user can open any other user's data by changing a number in the URL").
- **Injection** (SQL/NoSQL/command), **XSS**, **insecure deserialization**, **SSRF**, **weak crypto**.
- **Missing security headers / CSRF protection / Content-Security-Policy**, **open or wildcard CORS** — adding these can *break* a working app (CSP blocks inline scripts; a wrong CORS allowlist blocks the real frontend), so for a non-coder we FLAG with guidance, not auto-apply.
- **Public cloud storage buckets / missing database access rules** (Supabase RLS, Firebase rules, open S3) — the dangerous setting usually lives in a dashboard, not the code. Flag it and tell the user which toggle to flip.
- **Missing rate limiting** — note: Anthropic's built-in `/security-review` excludes this by default; a non-coder is exactly who needs it surfaced.

## Severity in plain language (not CWE/CVSS)

Rank by real-world consequence, in words a non-coder feels:
- **Critical** — "Anyone on the internet can read or change your customers' data, or take over accounts." (exposed secrets, no auth, injection, public database)
- **High** — "A determined attacker could break in or steal data with some effort." (IDOR, XSS, weak crypto)
- **Medium** — "A real gap that makes attacks easier or leaks information." (missing headers/CSRF, verbose error stack traces, no rate limiting)
- **Low / hygiene** — "Sloppy, not dangerous yet." (leftover debug code, committed build artifacts, outdated non-vulnerable deps)

Never show a raw CWE id or CVSS number as the headline. Lead with the consequence; the technical id can go in parentheses for the developer who eventually reads it.

## Build ON the built-ins, don't reinvent detection

Anthropic ships a `/security-review` slash command (and a GitHub Action) that does semantic detection of injection, broken auth/IDOR, hardcoded secrets, XSS, crypto, input validation, config (headers, CORS), and supply chain. If it is available, USE it for the deep code-logic detection rather than re-implementing it. `code-doctor`'s value-add on top:
1. The **mechanical hygiene + Tier-A auto-fixes** the security reviewer does not perform.
2. **Plain-language translation** for a non-coder (the built-ins assume a developer reader).
3. **Re-surfacing the gap categories** the built-in excludes by default (rate limiting, missing headers, generic input validation, open redirects) — the exact things this audience is most exposed to.
4. **Secret rotation guidance** and **dashboard-config flags** (Supabase/Firebase/buckets) that code scanners can't see.

## Stack priority

JS/TS + Next.js and Python first (the vibe-coder stacks). Then anything with a `package.json`, `requirements.txt`/`pyproject.toml`. For hosted/no-code-adjacent backends (Supabase, Firebase), the worst risks are in dashboard config, so flag-and-guide rather than scan-and-fix.

## Honesty rules

- Re-read the live Anthropic security docs at runtime; the built-in's behavior and excluded categories change.
- The fix-failure stats above come from hard real-CVE repair studies (mostly Python/Java, small N); they justify "never auto-fix security logic" but do NOT condemn the inert Tier-A fixes. Don't overstate them.
- Never claim the app is "secure" after a run. Say what was checked, fixed, and still needs a human. This is one layer, not a guarantee.
