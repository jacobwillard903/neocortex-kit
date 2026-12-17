---
name: switch
description: Alias for the safe /router subscription switch. Use when the user types /switch or asks to swap to a personal Claude subscription account.
---

# switch

Needs Neo Router (the Mac app) and its `router` command; without them, say so in one line and stop.

Read `~/.claude/skills/router/SKILL.md` and follow its in-window switch workflow.
Run `router window off` to open a continuation on the normal subscription login.
If the user explicitly asks to return to the shared pool, use `router window on`.

The original window and its running work stay alive. The new conversation is a
separate copy waiting for the user's next message. A different subscription login
needs the user's hands in that window; do not claim an account changed just because
the window opened.

Never call the retired ccacct relay, kill a running agent, or rewrite shared
authentication settings to switch one window. The Router skill owns the current
mechanism and its verification limits.
