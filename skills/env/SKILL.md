---
name: env
description: "Store or use a secret from the macOS Keychain without pasting it in chat. Use when the user types /env, wants to add, store, list, or delete an API key, token, or password, or hits a missing-credential error."
---

# env

Secrets without breaking flow.

The user is (often) a non-coder. They do not want to open a `.env` file, paste a
key, save it, and come back. They want to stay in this terminal, type `/env`, and
be done. They also must never paste a raw secret into the chat, because anything
typed to you lands in the transcript.

This skill solves both. The secret is typed into a **native macOS dialog with
hidden input**, written **straight to the macOS Keychain**, and is **never** seen
by you, never echoed to the terminal, never put in a file. You only ever handle
the key's NAME (e.g. `OPENAI_API_KEY`), which is not secret.

## The one rule

**Never ask the user to type or paste a secret value into the chat. Never echo a
secret value in a Bash command's output.** The value lives only in the Keychain
and only ever flows through a `$(...)` substitution into the program that needs
it. If you ever find yourself about to print a key, stop.

## Storing a secret (the main flow)

1. Get the key's NAME and an optional short label from the user in conversation.
   The name is what programs expect, e.g. `OPENAI_API_KEY`, `STRIPE_SECRET_KEY`,
   `ANTHROPIC_API_KEY`. If the user doesn't know, suggest the standard name for
   their service. NAME and label are NOT secret — fine to discuss.
2. Run:
   ```bash
   ~/.claude/skills/env/scripts/env-store.sh OPENAI_API_KEY "my openai key"
   ```
3. A macOS dialog appears. Tell the user: *"Paste your key into the box that just
   popped up and click Store. It's hidden as you type and never comes back to me."*
4. The script prints only a confirmation like `Stored "OPENAI_API_KEY" (51 chars)`.
   You never see the value. Done — no `.env`, no flow break.

If no dialog appears, the user may be on a remote/headless session (no GUI). See
"When there's no GUI" below.

## Listing what's stored

```bash
~/.claude/skills/env/scripts/env-list.sh
```
Prints names only (safe). Use this to answer "what keys do I have" or to confirm
a key is present before using it.

## Using a stored secret at runtime

Retrieve and use it in a SINGLE Bash command so the value never appears as output:

```bash
KEY=$(~/.claude/skills/env/scripts/env-get.sh OPENAI_API_KEY) && \
  curl -s https://api.openai.com/v1/models -H "Authorization: Bearer $KEY"
```

Rules for using keys:
- Always wrap retrieval in `$(...)` inside the same command that consumes it.
- NEVER run `env-get.sh NAME` on its own line — that would print the secret into
  the transcript. It is a substitution helper only.
- Never `echo "$KEY"`, never put it in a file you don't control, never pass it to
  a logging command.

## Deleting a secret

```bash
~/.claude/skills/env/scripts/env-delete.sh OPENAI_API_KEY
```

## When there's no GUI (SSH / web / headless)

`osascript` needs a desktop session. If `env-store.sh` reports it was cancelled
or nothing pops up, the user is likely remote. In that case tell them to either:
- run the same `env-store.sh` command in a Terminal on the Mac itself, or
- (last resort, less ideal) store the key on the machine that has the GUI and
  sync the Keychain item.

Do NOT fall back to writing the key into a `.env` file or asking them to paste it
in chat. Losing the no-leak guarantee defeats the skill.

## Why this is secure (for when the user asks)

- macOS Keychain encrypts secrets at rest, gated by the login keychain.
- The value enters via a hidden GUI field, so it's not in terminal scrollback.
- The Bash tool has no interactive TTY and the script returns only a
  confirmation, so the value never enters Claude's context window.
- At runtime the value is expanded in-process and never printed.

This is strictly safer than a `.env` file (plaintext on disk) AND strictly safer
than pasting the key to the AI (transcript capture).
