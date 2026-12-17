---
name: whoami
description: "Say which pool account is serving THIS window, and how it connects. Use when the user types /whoami or asks which account am I on, who is serving this window, am I on the pool or my own login."
---

# whoami — which account is serving this window

Needs Neo Router (the Mac app) and its `router` command. If `command -v router` finds nothing,
say "Neo Router's router command is not installed on this Mac" and stop.

Run one command and print what it says. Nothing else, no preamble.

```bash
router whoami
```

It prints three or four lines:

- `connection:` the shared pool, or the normal subscription login
- `session:` this window's session id
- `pinned to:` only when this window was pinned, and whether the pin is actually holding
  ("held", or why not)
- `account:` the label, the email, how many calls this session has made, and when the last one was

## Rules

- Print the output as it comes. Do not reformat it into a table or a paragraph.
- `router whoami` finds the session through the calling process, so run it from THIS window's
  Bash, never from a subagent and never with a session id typed in by hand.
- Codex has no Claude session file. There, say `Session: codex` and that the pool answer is
  in `~/.codex/config.toml` (`router use codex`), then stop.
- "account: not bound yet" is a real answer: the window has not sent a request yet, and the
  next one picks. Do not send a request to force it.
- A pin is keyed on the session id, so `/clear` ends it and the window rejoins the pool. If
  the user expected a pin and there is no `pinned to:` line, that is why.
- To CHANGE the account, that is `/router <name>` (a pinned window) or `/router off` (the
  normal login). This skill only reports.
