# /env — secrets without breaking flow

A Claude Code skill for non-coders. Store API keys and secrets from inside the
terminal, without a `.env` file and without ever pasting the raw key into the chat.

**The problem it kills:** today you either (a) stop, open a `.env` file, paste a
key, save, come back — breaking flow — or (b) paste the key straight to the AI,
which puts it in the transcript forever. Both are bad.

**What `/env` does instead:** type `/env`, a native macOS dialog pops up, you
paste the key there (hidden as you type), and it goes straight into the macOS
Keychain (encrypted). The value never touches a file, the terminal scrollback, or
Claude's context. Claude only ever handles the key's NAME.

## Install

Copy the `env/` folder into `~/.claude/skills/`. That's it. (Scripts must stay
executable: `chmod +x ~/.claude/skills/env/scripts/*.sh`.)

## Use

- **Store:** type `/env`, tell Claude the key name (e.g. `OPENAI_API_KEY`), paste
  into the popup.
- **List:** "what keys do I have" → names only, never values.
- **Use:** Claude pulls the key from Keychain at runtime and pipes it into the
  command that needs it, in one shot, so the value is never shown.
- **Delete:** "delete my OpenAI key".

## How it stays secure

1. macOS Keychain = encrypted at rest.
2. Hidden GUI input = not in terminal scrollback.
3. Bash tool has no TTY + script returns only "Stored" = not in Claude's context.
4. Runtime retrieval via `$( )` substitution = value never printed.

Strictly safer than a `.env` file (plaintext on disk) and than pasting to the AI.

## Limits

- **macOS only** (uses `security` + `osascript`). A cross-platform version needs a
  different vault per OS (Windows Credential Manager, Linux Secret Service).
- Needs a desktop session for the popup. On SSH/headless there's no GUI; run it on
  the Mac itself.

## Files

- `SKILL.md` — instructions Claude follows.
- `scripts/env-store.sh` — pops the hidden dialog, writes to Keychain.
- `scripts/env-get.sh` — retrieves a value (substitution helper only).
- `scripts/env-list.sh` — lists stored names.
- `scripts/env-delete.sh` — removes a secret.

Secrets live in the login Keychain under account `ccenv`, service `ccenv.<NAME>`.
A names-only index lives at `~/.config/claude-code-env/registry` (no values).
