---
name: live
description: "Answer 'is it live?' in one line with proof: which of the three steps a change is at (on a branch, on main as a sha not live yet, or live because production serves a sha that contains it, checked HH:MM), or whether a local service restarted after a commit and answers on its port. Use when the user types /live, or asks is it live, is it deployed, did it ship, is the fix on prod, is PR 123 live, is that on main yet, did the local app pick it up."
---

# live: is it live? one line, with the check

Local facts: if `~/neocortex/system/references/skill-local/live.md` exists, read it first; it holds this machine's product and production domain, its deploy delay, its local services by name and port, and the notes behind this skill. Without it, use the defaults below.

"Is it live?" was asked 18 times in one measured night audit: on a branch, merged and live all sounded the same. This answers with three steps (on a branch, on main, live) and the evidence, read-only.

## Steps

1. Pick the target from what the user asked or from what this session just did, most specific first:
   - a PR number (`123`), a sha, a branch (`feat/my-change`), or a few words of the commit subject;
   - a configured local service (its key, name, a word from `words`, or its port), optionally with a sha;
   - nothing: the newest commit of the current branch or worktree (the cwd, or `--repo <worktree path>`).

   ```bash
   S="$HOME/neocortex/_runtime/brain-scripts/is-live.py"; [ -f "$S" ] || S="$HOME/.claude/skills/live/scripts/is-live.py"; [ -f "$S" ] || S="$HOME/.codex/skills/live/scripts/is-live.py"
   python3 "$S" <target>
   ```

   The first path is the owner's own script; everyone else runs the copy bundled in this skill, which reads the config below.

2. Print its one line as it came. It is already the answer: the step, the sha, the subject, and the check (served sha and the time it was checked, or the build time, start time and HTTP code for a local service).

3. If the user needs to act (a branch with no PR, a service built before the change, no version URL configured), say so in the last line; otherwise end with "nothing".

## What each answer means

- `On a branch, not on main, not live` - the commit is not on origin/main, and no rebased twin of it is either. Pushed, PR open and gates green are all still this step.
- `<branch> has no commits of its own` - the worktree's branch still points at a main commit; nothing from it has been committed, so nothing can be live. Uncommitted files are counted.
- `On main as <sha>, not live yet` - on origin/main (a merge queue's "Shipped to main as <sha>" comment, or the same subject and author time on main), but the served sha does not contain it. A deploy on push may still be running; run it again (`deploy_delay` in the config says how long it usually takes).
- `On main as <sha>, live unproven: no version URL is configured` - steps 1 and 2 are proven from git alone; nothing says what production serves. Set `app.version_url`.
- `Live: <app> serves <sha>, which contains ...` - `git merge-base --is-ancestor <main sha> <served sha>` exited 0 at the time shown.
- `Live: <service> restarted after ...` - the build artifact (for example `.next/BUILD_ID` or a binary) is newer than the change, the process started after that build, and the port answered an HTTP request. Any one missing says which and is not live.
- `Unknown: ...` - a sha that does not resolve or a check that failed. Never read that as "not landed".

## Configure

The bundled script reads `$LIVE_CONFIG`, else `~/.config/neocortex/live.json` (or `--config <file>`). Every key is optional. With no config, the app repo is the git repo of the cwd (or `--repo`), steps 1 and 2 work from git alone, step 3 says plainly that no version URL is configured so live is unproven, and there are no services.

```json
{"timezone": "America/New_York",
 "app": {"name": "example.com", "repo": "~/code/app", "github": "owner/repo", "main_branch": "main",
         "version_url": "https://example.com/api/version", "sha_field": "sha",
         "deploy_delay": "1 to 2 minutes",
         "shipped_comment_regex": "Shipped to main as ([0-9a-f]{7,40})"},
 "services": {
   "web": {"name": "Web app", "words": ["web", "3000"], "launchd_label": "com.example.web", "port": 3000,
           "repo": "~/code/web", "paths": ["src/", "package.json"],
           "artifact": "~/code/web/.next/BUILD_ID", "artifact_word": "built",
           "urls": ["http://127.0.0.1:3000/"]}}}
```

- `app.version_url` must answer JSON with the deployed sha in `sha_field` (a dotted path such as `build.sha` works), or the bare sha as plain text. If the app has no such endpoint, add one that returns the commit sha the host builds from.
- `app.github` (`owner/repo`) is for PR numbers; without it, it is read off a GitHub `origin` remote. `app.repo` is used when a target is given; with no target the cwd's repo or worktree is used.
- `app.shipped_comment_regex` finds the landed sha in a merge queue's PR comment; the default matches "Shipped to main as <sha>".
- A service is checked by `launchd_label` (macOS) or `process` (a `pgrep -f` pattern), its `artifact` file time, and its `urls` (default `http://127.0.0.1:<port>/`). `paths` are the repo paths that change it (`ignore_suffixes` drops test files), `words` are what the user may type for it, `repo_word` names its repo in the line.

Needs: Python 3.9+ (standard library only) and git; curl for the version URL and service ports; gh, logged in, for PR numbers; launchctl or pgrep plus ps for service start times.

## Rules

- Read-only: `git fetch origin main` (skip with `--no-fetch`), git log / rev-parse / merge-base / reflog, `gh pr view` / `gh pr list`, `curl` the version endpoint and the local ports, `launchctl list`, `pgrep`, `ps`. It never pushes, merges, deploys or restarts anything.
- Never say "live" from memory, from green gates, or from "merged". Run it.
- `--json` prints the evidence (shas, served sha, check time, build and start epochs, HTTP code) with the line in `line`.
- Codex runs the same command.
