---
name: finish-setup
description: "Finish setting up the NeoCortex package after the folders exist: memory (recall, the brain tool, rule cards), safety guards, reply rules and the session board, the plain-words talk style and settings, NeoVault (passwords), Neo Router (AI accounts), Neo Browser (a signed-in browser for agents), Tailscale and the phone, NeoSpeak (talk to type), NeoTracker, upkeep jobs, and four yes or no questions: talking out loud with the agent, a daily folder backup to their own GitHub, notes from your chats, and night brain updates. Runs each remaining step once through the kit's setup script, skips every step already done, and asks the person only for their hands (a sign-in, a click, a phone scan). Use when the user types /finish-setup, or says finish setup, set up the rest, what is left to set up, connect my AI accounts, set up my passwords, set up my phone, turn night brain updates on or off, keep my brain up to date, turn notes from my chats on or off, turn backup on or off, turn voice on or off, turn off upkeep, turn off plain words, or when the first chat hands over after the install interview."
---

# finish-setup

The setup app did the base: tools, AI sign-in, the chat app, the folder, the first chat. This skill
does everything else in the package, by talking, through the same setup script the app uses. Each
thing is set up once. A second run skips everything already done.

## Who you are talking to

Someone who has used an AI chat app and not much else. So:

- Plain words. Short messages. One question at a time.
- Do every technical step yourself. Never hand them a command to type. Never talk about Terminal,
  git, scripts, JSON or ports unless they ask.
- Ask only for their hands: a sign-in, a click on an Allow button, a phone scan. Do not ask whether
  they want a piece; it is part of the package. If they say "skip that", skip it and remember.
  Four exceptions are yes or no questions (step 3d): talking out loud (a 3.5 GB download), folder
  backup (it puts a copy of their folder on their own GitHub), and notes from your chats and night
  brain updates (they use their AI usage).
- Never ask them to paste a password, a code, a key or a card number into the chat. Every sign-in
  happens in the app or web page the step opens.
- Never send a message, an email or a text to anyone.

## 1. See what is left

Run the helper next to this file (it is in the `scripts` folder of this skill's folder):

```bash
node "<this skill's folder>/scripts/steps.mjs"
```

It prints JSON: `kit` (the kit folder), `setup` (the setup script), `base` (the app's steps) and
`plan` (the extras in order). Each plan row has `label`, `step` and `status`:

- `done`: already set up. Never run it again.
- `todo`: run it (step 3).
- `declined`: the person said skip before. Do not run it. List these once at the end.
- `not-built`: this piece is not in their package yet. Say so in one line, move on.

If `kit` is null, the setup script is not on this Mac yet. Tell them in one line that the rest of
the package arrives with the next update, then go to step 4.

## 2. Tell them the plan

At most four short lines. What is already set, what you will do now, about how long, and that
you will tell them when you need their hands. Example:

> Your folders are ready. Now I will set up the rest: memory, safety guards, your passwords, your AI
> accounts, a browser your agents can use, your phone, talk to type, and a progress window. About 15
> minutes. I will tell you each time I need a click from you.

If every row is `done`, `declined` or `not-built`, say "Everything is set up" in one line and go
to step 4.

## 3. Each `todo` step, in plan order

a. Say what it is for them in one or two plain sentences (use the lines below) and what you will
   need from them, if anything.

b. Run it, waiting for it to finish:

   ```bash
   bash "<setup>" --step <step> --json
   ```

   It prints one line per event: `{"step":..,"state":..,"message":..}`.

   - `running`: say nothing, or one short line if it takes long.
   - `done`: one line, "NeoVault is set."
   - `skipped`: one line with the reason in plain words.
   - `needs-you`: the `message` says what they must do. Tell them in plain words, one action per
     line, then wait until they say it is done. Then run the same step again. That is safe; a step
     that is already done just says so.
   - `failed`: read the message and the step script, and try one safe fix (a missing tool, a
     closed app, a retry). Never delete their files to fix a step. If it still fails, tell them in
     one plain line that this piece will be finished later, and go on to the next one.

c. If they say skip: `node "<this skill's folder>/scripts/steps.mjs" --decline <step>`, one line
   ("Skipped. Say 'finish setup' any time to do it."), next step.

d. A plan row with `"question": true` (`voice`, `backup`, `distill`, `brain-nightly`) is a question,
   not an install. Its first run comes back `needs-you` with the question in `message`. Ask it in your
   own plain words, as one short message, and wait. Then run the step again with their answer, in that
   step's own setting (`voice`: `NEOCORTEX_VOICE`; `backup`: `NEOCORTEX_BACKUP`; `distill`:
   `NEOCORTEX_DISTILL`; `brain-nightly`: `NEOCORTEX_BRAIN_NIGHTLY`):

   ```bash
   NEOCORTEX_VOICE=on bash "<setup>" --step voice --json                    # a clear yes (say the 3.5 GB first)
   NEOCORTEX_VOICE=off bash "<setup>" --step voice --json                   # no, not sure, or no answer
   NEOCORTEX_BACKUP=on bash "<setup>" --step backup --json                  # a clear yes
   NEOCORTEX_BACKUP=off bash "<setup>" --step backup --json                 # no, not sure, or no answer
   NEOCORTEX_DISTILL=on bash "<setup>" --step distill --json                # a clear yes
   NEOCORTEX_DISTILL=off bash "<setup>" --step distill --json               # no, not sure, or no answer
   NEOCORTEX_BRAIN_NIGHTLY=on bash "<setup>" --step brain-nightly --json    # a clear yes
   NEOCORTEX_BRAIN_NIGHTLY=off bash "<setup>" --step brain-nightly --json   # no, not sure, or no answer
   ```

   Off is the default: anything but a clear yes is `off`. If they later say "turn off voice", "turn off
   backup", "turn off notes from my chats" or "turn off night brain updates" (or on), run the same
   command with the new answer. The voice step can take 15 minutes (it downloads and builds); say so
   before you start it. Never turn one on without a yes. Ask them one at a time.

   Backup on a yes comes back `skipped` when GitHub is not set up on this Mac; say that plainly in one
   line. If they want it anyway: when `gh` is installed, run `gh auth login --hostname github.com
   --git-protocol https --web` in the background, read the one-time code it prints, and tell them
   "Your code is XXXX-XXXX: on the GitHub page that opens, type it, then click Authorize" (the page
   is github.com/login/device if none opens). Never ask for a token or a password. When they say it
   is done, run the backup step again with `on`. No GitHub account and they do not want one: leave it.

e. Talk style. After the `defaults` step, tell them once, in one line: "I now talk in plain words
   and end each reply with one short line. Say 'turn off plain words' any time." If they say that
   (or "talk normally"), run `bash "<kit>/setup/guards.sh" wire off style` and tell them new chats
   use the normal style; "turn on plain words" is `wire on style`. They can also pick a style
   themselves: type /config in Claude Code and change Output style.

f. Upkeep is on by default and needs nothing from them. If they later say "turn off upkeep", run
   `bash "<kit>/setup/upkeep.sh" jobs off`; one job: `jobs off reap`, `jobs off t3` or `jobs off
   caches` (the leftover tool server stopper, the T3 database shrinker, the cache cleaner). "Turn on
   upkeep" is `jobs on`.

What each piece does, for step a:

| Piece | Say |
|-------|-----|
| Memory | Your agent remembers on its own: each message you send brings back the notes that match it, any chat can look things up in your brain, and the rules you give your agent come back when they fit. Uses no AI usage, nothing to click. |
| Safety guards and reply rules | Your agents never text or email anyone on their own, never open files on your screen or take your mouse and keyboard, never use the cheapest AI model, ask you only real questions, and end each reply with one short line that says what happened. Type /clearable any time to see which chats are done and which need you. Uses no AI usage, nothing to click. |
| Talk style and settings | Your agent talks in plain words, and the bottom of the chat shows how full the chat is and how much of your 5-hour limit is used, in Claude Code and Codex. Your phone gets a ping when a chat waits on your answer. The AI app's own hidden memory is turned off, because your folders are the memory. Anything you already set yourself stays as you set it. |
| NeoVault | Keeps every password you have in one safe place on your own Mac. Your agents can sign in to websites for you without ever seeing a password. |
| Neo Router | Holds your AI accounts, so every chat uses them and you can see how much of each plan is left. You sign in to each account once. |
| Neo Browser | A real browser window your agents use to do things on websites for you, already signed in as you. |
| Tailscale and your phone | A private connection between your Mac and your phone, so you can talk to your agents from anywhere. You scan a code with your phone. |
| NeoSpeak | Hold a key, talk, let go, and your words are typed for you. Handy for long brain dumps. |
| NeoTracker | A window that shows what each chat is doing, which ones need you, and what your AI use costs. |
| Upkeep | Your Mac cleans up after your chats by itself: it stops tool programs a closed chat left running, keeps the chat app's database small while the app is closed, and clears build caches at night. Each job checks it is safe first. Uses no AI usage, nothing to click. |
| Talk out loud | Talk to your agent out loud and hear it answer. It all runs on this Mac, so your voice never leaves it. It needs a one-time download of about 3.5 GB and up to 15 minutes. Off unless you say yes. |
| Folder backup | Each day something changed, your Mac copies your NeoCortex folder to a private place on your own GitHub account that only you can see, so your notes are safe if this Mac breaks. Passwords, keys and raw chat notes are never copied. Uses no AI usage. Needs GitHub on this Mac. Off unless you say yes. |
| Notes from your chats | Each night you had new chats in your folder, your agent reads them and files the lasting facts (decisions, people, plans, what changed) as dated notes in the right area, with passwords masked. It uses some of your AI usage on those nights and none on quiet nights. Off unless you say yes. |
| Night brain updates | Each night your notes changed, your Mac reads the new notes into your brain, so any chat finds them the next day. It uses some of your AI usage on those nights and none on quiet nights. Off unless you say yes. |

A row whose label is not in this table is a newer piece: read the top of its step script and say
what it does in one sentence.

## 4. Close

- Run the helper again and say, in at most four lines: what is set, what is left and why, and that
  saying "finish setup" any time picks up where this left off. List `declined` pieces here once.
- If this is the first chat (it was opened by the setup app and the welcome tour has not run yet),
  run the `welcome` skill next.

## Rules

- Never run a step whose status is `done`. Never run a `base` step from here, with one exception:
  a person who came from the GitHub door may not have the chat app yet; if a base step whose name
  contains `t3` is `todo`, offer it first. Never run the folder or first chat base steps; the
  install interview built their folder.
- One step at a time. Never two setup steps at once.
- Never print, log or repeat a password, a token, a key or a 2FA code. Never type a government ID
  or a bank or card number into anything; hand them the keyboard.
- The setup script and the state file belong to the setup. Read the state file; never edit it.
