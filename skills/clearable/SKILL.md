---
name: clearable
description: "List every recent Claude and Codex session by state (done and safe to clear, needs you, working or unclear) with its last line, so the user can close windows without asking each one. Use when the user types /clearable or asks which windows can I close, what can I clear, are my sessions done, what is every agent doing."
---

# clearable: which windows can I close

Goal: one board, printed in this chat, that answers "are you done, can I clear" for every
session at once. Read-only. Never message another session to ask; the board already has
its answer.

Local facts: if `~/neocortex/system/references/skill-local/clearable.md` exists, read it first;
it holds this machine's board script, hook install record, group label and docs. Without it,
use the defaults below.

Needs python3 (standard library only) and a one-time Stop hook (see "One-time setup" below).

## Steps

1. Run the board (add `--all` when the user says "all", "everything" or "including settled").
   It uses the estate's own script when there is one, else the copy bundled with this skill:

   ```bash
   S="$HOME/neocortex/_runtime/brain-scripts/session-state.py"; [ -f "$S" ] || S="$HOME/.claude/skills/clearable/scripts/session-state.py"; [ -f "$S" ] || S="$HOME/.codex/skills/clearable/scripts/session-state.py"
   /usr/bin/python3 "$S" --board
   ```

2. Print its output in the chat exactly as it came, no fence, no edits, no re-sorting.
   It is plain text grouped as DONE, SAFE TO CLEAR / NEEDS YOU / WORKING OR UNCLEAR,
   newest first, one line per session: time, session name or short id, the T3 thread
   title in quotes, the folder, then that session's own last line. On a machine whose own
   board labels the ask group with the owner's name instead of YOU, print it as it came.

3. End with one line of 25 words or fewer and nothing after it:
   `<n> safe to clear, <m> need you, <k> working or unclear.` If NEEDS YOU (or the owner's
   named group) has rows, name the oldest one's title in that line.

## One-time setup (the board is empty until this is done)

The board reads `~/.claude/run/session-state.json`, and only the Stop hook writes it. On a
NeoCortex Kit install the guards setup step already wired it (on by default, in Claude Code and
Codex) and seeded the board; check with `bash ~/.neocortex/bin/neocortex-guards wire status board`,
and if it is not wired there, `bash ~/.neocortex/bin/neocortex-guards wire on board` adds it. Without
the kit: if the board says no sessions and the user has never set the hook up, show them this setup. This
skill never edits `~/.claude/settings.json` (or any Codex config) itself; it shows the snippet
and the user adds it.

Claude Code: add this entry to `hooks.Stop` in `~/.claude/settings.json`, next to any Stop
hooks already there (merge it into the existing `hooks` object rather than replacing it):

```json
{
  "hooks": {
    "Stop": [
      {
        "matcher": "",
        "hooks": [
          {
            "type": "command",
            "command": "/usr/bin/python3 \"$HOME/.claude/skills/clearable/scripts/session-state.py\"",
            "timeout": 5
          }
        ]
      }
    ]
  }
}
```

Codex needs its own hook config; nothing copies the Claude Code entry over for a stranger.
Add the same Stop entry to `~/.codex/hooks.json` (same JSON shape), with the full path to the
script written out (run `echo "$HOME"` and put it in place of `$HOME`, since Codex may not
expand it), using `~/.codex/skills/clearable/scripts/session-state.py` when the skill lives
there. The first interactive Codex run asks the user to trust the new hook (`/hooks`).

Then seed the board once from the last 72 hours of transcripts (it never overwrites a row
the hook wrote):

```bash
S="$HOME/neocortex/_runtime/brain-scripts/session-state.py"; [ -f "$S" ] || S="$HOME/.claude/skills/clearable/scripts/session-state.py"; [ -f "$S" ] || S="$HOME/.codex/skills/clearable/scripts/session-state.py"
/usr/bin/python3 "$S" --backfill 72
```

Optional settings, read from the environment (put them in the hook command, for example
`"SESSION_STATE_OWNER=sam /usr/bin/python3 ..."`, or in the settings `env` block):

- `SESSION_STATE_OWNER`: the user's first name. Agents that write about the user in the third
  person ("needs Sam", "waiting on Sam") are then read like "you". Empty by default.
- `SESSION_STATE=off`: the hook writes nothing.
- `NEOCORTEX_DONE_PING=off`, or the file `~/.claude/run/done-ping.off`: no done ping. The ping
  is one macOS notification when a session turns done or needs you (macOS only; logged to
  `~/.claude/run/done-ping.log`).
- `SESSION_STATE_FILE`: a different state file (tests use `/tmp/ss.json`).

## Notes

- Source: the Stop hook `session-state.py` writes one line per session to
  `~/.claude/run/session-state.json` after every reply (owner-only, mode 600).
- The state is a guess from the session's last line: the green check, "safe to clear" or
  "nothing needed" mean done; the red marker, a question, or a step the user must take means
  needs you; anything else is working or unclear. A "done" line with background tasks
  still live shows `[N running]` and counts as working, because clearing would kill them.
- Hidden by default: T3 threads the user already settled or archived after their last reply,
  and anything older than 72 hours. The footer says how many were hidden. Thread titles and
  the settled check need T3 Code; without it the board simply shows no titles.
- A session that started a new turn after its last stop shows as WORKING.
- Empty board: say so in one line. Sessions only appear after their first reply since the
  hook was installed (seed once with `--backfill 72`).
- Codex: same command, same output.
