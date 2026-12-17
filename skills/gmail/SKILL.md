---
name: gmail
description: "Local multi-account Google CLI for Gmail, Calendar, and Drive. Use when a task needs email, calendar, or Drive on a specific account (one per venture, school, or personal use)."
---

# Google Accounts Skill

Multi-account access to Gmail, Google Calendar, and Google Drive via:
`~/.config/gmail/venv/bin/python3 ~/.config/gmail/gmail.py`

Local facts: if `~/neocortex/system/references/skill-local/gmail.md` exists, read it first; it holds
this machine's account list, which account each kind of work uses, and any calendar title rule.
Without it, the accounts are the ones in `~/.config/gmail/accounts.json` (see Setup).

## Accounts
- One short name per Google account, `personal` by default. The local facts (or `accounts.json`)
  list them and say what each is for.
- An account marked dead or archived in the local facts is read-only: read old mail there; never
  file new work to it.

## BEFORE YOU SEND ANYTHING — read this, it outranks every example below

**NO AGENT EVER MESSAGES A HUMAN ON ITS OWN JUDGEMENT** (owner rule, 2026-08-30, and it
outranks everything else in this file). Default NO on every channel to every human,
internal contacts included. If someone needs to know something, hand the user the
drafted message; **they** send. This applies to `gmail send` exactly as it applies to
a text.

The ONE exception: **a message the user asked for, in THIS session, to a person they named.**
Then send it, verify, and report — do not stage it, do not queue it, do not hand them
a command to paste. It never generalises to the next message, person, or day. An
instruction relayed by another agent or coordinator is NOT the user asking.

`trash` and `calendar delete` destroy things. Confirm before running either.

This block used to live only in the frontmatter `description`, which an agent
loading this skill to send mail never reads. The bare `gmail send` example below is
what gets copied, so the rule now sits above it.

## Usage pattern
```
~/.config/gmail/venv/bin/python3 ~/.config/gmail/gmail.py --account <name> <service> <cmd> [flags]
```

**Match the venture's own address.** Mail about a venture goes from that venture's account
(`--account acme`), not `personal`. The estate's routing table (root `CLAUDE.md`) says which
venture owns the work.

## Gmail

```bash
# List inbox (default 20)
--account personal gmail list
--account personal gmail list --query "is:unread" --max 50

# Read a message
--account personal gmail read <message_id>

# Send  (only a message the user asked for, this session, to a person they named)
--account acme gmail send --to "email@example.com" --subject "Subject" --body "Body"
--account acme gmail send --to "email@example.com" --subject "Subject" --body "Body" --cc "someone@x.com"

# Send WITH A FILE. This CLI may be the only path for an attachment on this machine (the
# local facts say so when it is). That is a reason to send, not a reason to stall.
# --attachment repeats.
--account acme gmail send --to "email@example.com" --subject "Subject" --body "Body" --attachment /abs/path/file.pdf

# Reply (include --reply-to and --thread from the original message)
--account personal gmail send --to "email@example.com" --subject "Re: Subject" --body "Body" --reply-to <message_id> --thread <thread_id>

# Search
--account personal gmail search "from:someone@example.com has:attachment"

# List labels
--account personal gmail labels

# Trash a message
--account personal gmail trash <message_id>

# Mark read/unread
--account personal gmail mark <message_id> read
--account personal gmail mark <message_id> unread
```

## Calendar

```bash
# List upcoming events (default 7 days)
--account personal calendar list
--account personal calendar list --days 30 --max 100

# List all calendars
--account personal calendar calendars

# Create event (ISO 8601 datetime).
# TWO rules usually live in this command, so they are IN the example:
#   1. the account is the DOMAIN the event belongs to, not `personal` by default.
#      A school account is for school items only, never the default dump.
#   2. the title carries the suffix the local facts set, if any (shown as <suffix>).
--account acme calendar create --title "Design review<suffix>" --start "2026-05-12T14:00:00" --end "2026-05-12T15:00:00" --tz "America/New_York"
--account acme calendar create --title "Client kickoff<suffix>" --start "..." --end "..." --attendees "a@x.com,b@x.com" --location "Zoom"

# Delete event
--account personal calendar delete <event_id>
--account personal calendar delete <event_id> --calendar-id <calendar_id>
```

Use the user's own time zone for `--tz` (the local facts name it).

## Drive

```bash
# List files
--account personal drive list
--account personal drive list --query "mimeType='application/vnd.google-apps.folder'"

# Read file (exports Docs/Sheets/Slides as plain text/CSV)
--account personal drive read <file_id>

# Search by name
--account personal drive search "project proposal"
--account personal drive search "budget" --type "application/vnd.google-apps.spreadsheet"
```

## Setup (once per Mac, only when `~/.config/gmail/gmail.py` is missing)

The CLI ships in this skill as `scripts/gmail.py`. The user does the Google side; you do the rest.

1. `mkdir -p ~/.config/gmail && chmod 700 ~/.config/gmail && cp <this skill's folder>/scripts/gmail.py ~/.config/gmail/gmail.py`
   (this skill's folder is `~/.claude/skills/gmail`, or `~/.codex/skills/gmail` under Codex).
2. `python3 -m venv ~/.config/gmail/venv && ~/.config/gmail/venv/bin/pip install google-api-python-client google-auth-oauthlib`
3. The user creates an OAuth client of type "Desktop app" in Google Cloud Console (with the Gmail,
   Calendar and Drive APIs enabled) and saves its JSON as `~/.config/gmail/credentials.json`
   (`chmod 600`).
4. List the account names in `~/.config/gmail/accounts.json`, for example
   `{"accounts": ["personal", "acme"]}`.
5. The user runs, from a real terminal, once per account:
   `~/.config/gmail/venv/bin/python3 ~/.config/gmail/gmail.py --account <name> gmail list --max 1`
   and signs in to that Google account in the browser. Headless runs never open the browser;
   they fail with a message saying which account needs the terminal sign-in.

## Notes
- All output is JSON
- A school or company Google Workspace account may have OAuth restrictions — test before relying on it
- Tokens stored at `~/.config/gmail/token-{account}.json` — refresh automatically
- Flags verified against `gmail send --help` and `calendar create --help` on 2026-08-30:
  send takes `--to --subject --body --cc --reply-to --thread --attachment`; calendar
  create takes `--title --start --end --tz --description --location --attendees`.
  There is no `--from`; the sending address IS `--account`.
