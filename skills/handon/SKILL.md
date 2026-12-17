---
name: handon
description: "Resume from a handoff doc. Use when the user types /handon PATH or says pick up from this handoff, resume from HANDOFF.md, continue where the last session left off."
---

# handon

Counterpart to `/handoff`. Loads a handoff doc and resumes work exactly where the previous session stopped.

## Usage

```
/handon <path>           # load handoff and resume work
/handon                  # no path: look for ./HANDOFF.md, else ask
/handon <path> --plan    # print the plan from the handoff but don't start executing yet
```

## What to do when invoked

1. **Resolve the path.**
   - Explicit path → use it. Expand `~`. Accept absolute or relative.
   - No path → run `pbpaste` and check if output looks like a file path (starts with `/` or `~/`). If so, use it as the path. Otherwise, fall back to checking for `./HANDOFF.md`, then `./HANDOFF-*.md` (most recent by filename date). If multiple match, list them and ask which.
   - If the file doesn't exist, say so in one line and stop. Don't guess.

2. **Read the handoff fully.** Use Read on the entire file — don't skim. This is the contract; the previous session wrote it specifically for this moment.

3. **Read everything the handoff points to, in parallel.**
   - Every file under "Files to read first" — read each one fully (or the line ranges the handoff specifies).
   - Every `[[memory-slug]]` reference — read `~/.claude/projects/-Users-you-myproject/memory/<slug>.md`.
   - If the handoff mentions a git branch, run `git status` and `git log --oneline -5` to confirm current state matches what the handoff described.
   Batch all of these into a single message with multiple tool calls.

4. **Reconcile state.** Compare the handoff's "Current state" section against what you just observed:
   - Branch matches? Dirty files still dirty? Processes named in handoff still running (`pm2 list` if relevant)?
   - If anything diverged (commits added since, files cleaned, processes died), call it out in your response before acting.

5. **Decide what to do next.**
   - Default: execute the "Next action — start here" step from the handoff immediately. Don't re-ask the user what to do — the previous session already decided.
   - `--plan` flag: print a 3-5 line summary of where things are and what the next action is, then stop and wait for the user to say go.
   - If the "Next action" requires a decision the user has to make (an entry from "Open questions"), surface that decision in one line and wait — don't pick for them.

6. **Acknowledge in one line, then start working.** Format:

   ```
   Resumed from <path>. Next: <one-sentence next action>.
   ```

   Then execute. No recap of the doc — the user wrote it (or watched it get written) and doesn't need it read back.

## Rules

- **Trust the handoff.** It was written by a Claude instance with full context. Don't second-guess its "Next action" unless your reconciliation in step 4 surfaced a real conflict.
- **Honor the "Don't do these" section** if present. Treat those as hard constraints for this session.
- **Stale handoffs:** if the handoff's date is more than 7 days old, mention this once at the top of your acknowledgement (`Note: handoff is N days old, state may have drifted`) but still proceed unless reconciliation found problems.
- **If the handoff is incomplete or contradicts itself,** ask one targeted question and stop — don't guess your way through a broken handoff.
