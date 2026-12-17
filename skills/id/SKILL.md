---
name: id
description: "Print and copy this session's identity line (session name, socket, session id). Use when the user types /id or asks who are you, what is your session name, identify yourself."
---

# id — session self-ID

Goal: print the one identity block that makes this session addressable by peer terminals, and put the same block on the clipboard. Nothing else.

Local facts: if `~/neocortex/system/references/skill-local/id.md` exists, read it first; it holds this machine's session naming and socket folder notes. Without it, use the defaults below.

**Codex first.** If you are Codex (no ListAgents tool, no scratchpad path in your system prompt), there is no <session name> and no socket. Print exactly one line and stop:

```
Session: codex — <the task in five words> (T3 thread, no socket)
```

Everything below is Claude-only.

ListAgents can NOT do this — it lists only peer sessions and never marks which one is you. Start-time matching is ambiguous with many sessions. Use the PID method below.

## Steps

1. From Bash, confirm the parent process is the harness, then read your session file:

   ```bash
   ps -o command= -p $PPID          # should print: claude
   cat ~/.claude/sessions/$PPID.json
   ```

2. Take these fields from the JSON: `name` (the <session name>), `messagingSocketPath` (/tmp/cc-socks/<pid>.sock), `sessionId`.

3. Build the block and copy it to the clipboard in the SAME Bash call, so nothing has to be retyped. Fill the lane text in yourself:

   ```bash
   python3 - "$PPID" "<the lane/task this session owns, or 'no lane yet'>" <<'PY' | pbcopy
   import json, os, sys
   pid, lane = sys.argv[1], sys.argv[2]
   d = json.load(open(os.path.expanduser(f"~/.claude/sessions/{pid}.json")))
   base = os.environ.get("XDG_RUNTIME_DIR") or os.environ.get("CLAUDE_CODE_TMPDIR") or "/tmp"
   sock = d.get("messagingSocketPath") or f"{base}/cc-socks/{d['pid']}.sock"
   print(f"Session: {d['name']} — {lane}\nSocket: uds:{sock}\nId: {d['sessionId']}", end="")
   PY
   ```

4. Reply with exactly this block, filled in, and nothing more:

   ```
   Session: <name> — <the lane/task this session owns, or "no lane yet">
   Socket: uds:<messagingSocketPath>
   Id: <sessionId>
   ```

## Notes

- Peers reach you with `SendMessage` to `<name>`. The socket is the fallback address if names collide.
- `messagingSocketPath` is often ABSENT from the JSON. Derive it as
  `<XDG_RUNTIME_DIR || CLAUDE_CODE_TMPDIR || /tmp>/cc-socks/<pid>.sock`; the copy script
  above does this. **Do NOT hardcode `/tmp/cc-socks`** — that was this skill's fallback
  until 2026-08-30. On a Mac with a second user, `/tmp/cc-socks` can belong to that user
  (a `drwx------` directory yours cannot even `ls`). Claude Code refuses to bind there
  (`foreign_owner`) and silently turns cross-session messaging OFF, which is why the owner's
  settings set `CLAUDE_CODE_TMPDIR=~/.claude/run` (the `env` block of `~/.claude/settings.json`,
  written as a full path). Do the same on any Mac where `/tmp/cc-socks` belongs to someone
  else. A hardcoded `/tmp` fallback hands a coordinator a dead address while both sides
  believe addressing worked.
- **Printing a socket path is not proof one was bound.** `ls` the file. An empty
  `$CLAUDE_CODE_MESSAGING_SOCKET` means this session cannot be messaged at all, and no
  amount of announcing a name fixes that — the session has to be restarted.
- `pbcopy` is macOS only. If it is missing, print the block anyway and say the copy failed.
- Inside T3 Code the user knows a thread by its title in the sidebar, which is not this
  session name. A child task (started by `delegate_task`) has no sidebar row at all: it lives
  in its parent's lineage panel.
- If `~/.claude/sessions/$PPID.json` does not exist, say so and fall back to ListAgents start-time matching, flagging it as a guess.
