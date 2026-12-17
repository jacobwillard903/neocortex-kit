---
name: handoff
description: "Write a handoff doc so a fresh session resumes exactly here, with the claude --resume line for this session at the top. Use when the user types /handoff or /resy, or says make a handoff, resume card, how do I pick this session back up, save context before I start over, hand this off so I can clear."
---

# handoff

Produce a single Markdown file that captures everything a brand-new Claude session would need to resume the current work without asking the user a single clarifying question.

The fresh session will only see: (1) this handoff file, (2) project CLAUDE.md, (3) auto-memory. It will NOT see this conversation. Write for that reader.

## Usage

```
/handoff                         # write HANDOFF.md in the current directory
/handoff <path>                  # write to a specific file path
/handoff --dated                 # write HANDOFF-YYYY-MM-DD.md in cwd
/handoff --quick                 # short version, just "what next" (skip deep context dump)
```

## If you are Codex

There is no scratchpad path in your prompt, so the resume line is `codex resume <thread id>` if you know it, else omit that line. Everything else applies.

## What you must do when invoked

1. **Pick the output path.**
   - No argument → `./HANDOFF.md` in the current working directory.
   - `--dated` → `./HANDOFF-<today>.md` (use the date from the `currentDate` system context, not `date` shell command).
   - Explicit path → use exactly that path.
   - If a file already exists at the target path, ask once: overwrite, append a section, or pick a new name. Default to overwrite if the existing file is also a handoff written by this skill (has the same H1 banner).

2. **Gather state in parallel before writing.** Run these in a single message:
   - `git status` and `git diff --stat` and `git log --oneline -10` (skip if not a git repo)
   - `pwd`
   - `pm2 list 2>/dev/null | head -40` if pm2 might be relevant (any background services were touched this session)
   - Re-read any file the user is actively editing or that contains an open TODO from this session
   - Check the TaskList if tasks were tracked this session
   Do NOT run expensive scans (no full repo greps, no `find /`, no test suites). The goal is a snapshot, not an audit.

3. **Write the handoff file** using the template below. Fill every section honestly — if a section doesn't apply, write "n/a" rather than deleting it (the structure is the contract). Be specific: file paths with line numbers, exact commands, exact error messages. Vague handoffs ("we were working on the auth thing") are worse than no handoff.

4. **Put the resume line at the top.** Under the H1, add one line: `Reopen this exact session: claude --resume <session id>`. The session id is the UUID in this session's scratchpad path from the system prompt (never guess it from a transcript folder; `/private/tmp/claude-501/` holds stale ids). This replaces the old /resy card.

5. **Copy the path to clipboard.** After writing, run `echo -n "<absolute path>" | pbcopy` so the user can paste it directly into `/handon` in the next session.

6. **Confirm in chat.** Output exactly one line in this format:

   ```
   <path> (<word count>)
   ```

   Examples:
   - `~/myproject/acme/HANDOFF-2026-05-19.md (1k words)`
   - `./HANDOFF.md (340 words)`

   Rules for the word count:
   - Compute with `wc -w <path>` on the file you just wrote.
   - Under 1000 → print exact (`340 words`).
   - 1000+ → round to nearest 100 and use `k` suffix (`1.2k words`, `1k words`, `2.5k words`).
   - Use `~/` for paths under the user's home directory; otherwise print the absolute path.

   That single line is the entire response. No preamble, no recap of the doc — the user opens the file if they want details. (The path is already in their clipboard for `/handon`.)

## Handoff template

```markdown
# Handoff — <one-line task title> — <YYYY-MM-DD>

> Written by /handoff. Next session: read this top-to-bottom before doing anything else.

## TL;DR for the next session
<3-5 bullets. What we were doing, where we stopped, and the single next action. If the next session reads only this section, it should still know what to do next.>

## The goal
<What the user is ultimately trying to accomplish. Not the immediate task — the destination. Include the "why" if it's not obvious from the code.>

## What's been done this session
<Chronological-ish list. Files created/changed (with paths), commands run, decisions made, dead ends ruled out. Be honest about what's actually merged/saved vs. only in working tree.>

## Current state
- **cwd:** <absolute path>
- **Branch / git state:** <branch name, ahead/behind, dirty files — paste relevant `git status` lines>
- **Uncommitted changes:** <list files; note which are intentional WIP vs. accidentally dirty>
- **Running processes / servers:** <pm2 names, dev servers, tunnels started this session and whether they're still running>
- **Open editors / focus files:** <files the user is actively in>

## Next action — start here
<The single concrete next step. A command to run, a file to open at a line number, a decision to make. If there's a blocker, name it and what would unblock it.>

## Open questions / decisions pending
<Things the user has not decided yet. Don't decide for them — list the options and the tradeoffs you'd already surfaced.>

## Gotchas and non-obvious context
<Anything the next session would get wrong without being told. Constraints from auto-memory that bit us this session, error messages whose cause was non-obvious, "we tried X and it didn't work because Y", config quirks, secrets that need to be sourced, etc. Reference memory entries by [[name]] where applicable so the next session can read them.>

## Files to read first (in order)
1. `<path>` — <why>
2. `<path>` — <why>
<Cap at 5. If the next session needs to read more than 5 files to start, the handoff isn't specific enough — rewrite the "Next action" section to be narrower.>

## Don't do these
<Things the user explicitly ruled out, paths that were tempting but wrong, branches not to touch. Optional — only include if there's real risk of the next session re-walking a dead end.>
```

## Quality bar

A good handoff passes this test: imagine the next Claude session opens, reads ONLY the handoff + auto-memory + CLAUDE.md, and is asked "what should you do right now?" — it should be able to answer in one sentence and start working without messaging the user.

If you can't write that next-action sentence yourself, the handoff isn't done — ask the user one clarifying question before writing the file, not after.

## --quick mode

Skip "What's been done this session," "Gotchas," "Open questions," and "Don't do these." Keep TL;DR, Current state, Next action, Files to read first. Use when the session was short or the work was linear.

## What NOT to put in the handoff

- Don't dump the full conversation transcript. Summarize.
- Don't restate auto-memory or CLAUDE.md contents — link to them by name (`[[memory-slug]]`) and let the next session read them directly.
- Don't include credentials, API keys, or .env contents. If the next session needs a secret, say "source <path>" not the value.
- Don't write aspirational status ("we're 80% done") — write concrete state ("X is implemented and tested, Y is started but throws on edge case Z, W is not started").
