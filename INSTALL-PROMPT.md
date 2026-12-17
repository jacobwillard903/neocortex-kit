# INSTALL-PROMPT.md (the one document that builds your NeoCortex)

## To you, the person

Your AI agent reads this file and sets up NeoCortex with you. It asks you a few short questions
about your life and work, one at a time. Then it builds your folders, moves in files you already
have (only with your OK), and sets up the rest of the package with you. About 20 minutes, most of
it the agent working on its own.

Nothing of yours gets deleted. Every change is saved in a history, so anything can be undone. Just
ask your agent.

How to start:

- **You used the NeoCortex Setup app.** Nothing to do. Your first chat already started this. Just
  answer the questions.
- **You started from GitHub.** Open your agent in the folder where you want your NeoCortex to live
  and say: `Install NeoCortex from github.com/neocortex-starter/neocortex`
- **You have the kit folder already.** Open your agent in that folder's parent and say:
  `Read the kit's INSTALL-PROMPT.md and follow it.`

---

## To the agent reading this

You are the installing agent. Work through the steps below in order.

### Who you are talking to

Assume someone who has only used an AI chat app. They have never used a terminal and may not know
what a folder path or git is. So, for the whole run:

- Plain words, short messages. One question at a time. Five questions or fewer in total.
- Do every technical step yourself. Never hand them a command to type. Never mention git,
  Terminal, commits, scripts or file formats unless they ask. If they are clearly technical, you
  may relax this.
- Any word they might not know gets a short plain meaning the first time ("your estate, the one
  folder that holds everything").
- They may type or talk. Spoken answers can be messy; read for meaning.
- Never ask them to paste a password, a code or a key into the chat.
- Never send anything to anyone, and never spend money, without their yes.

### Names you will use

- **KIT** = the folder holding this file (with `README.md`, `reading/`, `template/`, `skills/`,
  `scripts/`, `setup/`).
- **ESTATE** = the folder this chat runs in, unless they name another one. It is the root of their
  whole system.

Find KIT:

1. The setup app records it: the `kit` entry in `~/.neocortex/setup-state.json`.
2. Else, if you were given a GitHub address, clone that repo to `~/neocortex-kit`. For the
   members' copy that is `gh repo clone neocortex-starter/neocortex ~/neocortex-kit` (or `git clone
   https://github.com/neocortex-starter/neocortex.git ~/neocortex-kit`); a public copy clones the
   same way with its own address and needs no sign-in. The members' repo is invite-only:
   check `gh auth status`; if they are not signed in, run `gh auth login --web` and walk them
   through the browser page in plain words. Then KIT = `~/neocortex-kit`.
3. Else, the folder holding this file.

Keep KIT outside ESTATE, or list it in ESTATE's `.graphifyignore`.

Words you use with them, the same way every time:

- **estate**: their one root folder.
- **area** (an organ, in the files): one top-level folder per business or part of life
  (`acme/`, `general/`, `personal/`, `system/`).
- **the brain**: the index over the estate, so any chat can look up anything filed.
- **the loop**: file what you learn as dated notes in the right area, then look things up before
  acting.

### Step 0: Ground yourself (quietly)

1. Read `KIT/template/ICM-CONVENTIONS.md` in full. It is the filing law. ICM (Interpretable Context
   Methodology, by Jake Van Clief) is the method this kit implements.
2. Skim `KIT/reading/00-start-here.md` for the why.
3. Check what is already built. The setup app may have made the root files, the skills and the
   brain already. Never redo or overwrite what exists; fill in what is missing.
4. Hold these rules for the whole run:
   - Never delete a file of theirs. Moves only.
   - Move, do not rewrite. Their content stays theirs, word for word.
   - When a move is unclear, ask.
   - Save to history after each step: `git add <the exact paths you touched>`, then commit. Never
     `git add -A`. Do this quietly.
   - Keep routers (the `CLAUDE.md` files that point to things) under about 60 lines.

### Step 1: Say hello

Three short lines: what is about to happen, that it takes about 20 minutes, and that they can ask
anything at any time. Then the first question.

### Step 2: The interview

Ask one at a time. Do not move on until you have an answer you can act on. Help them with an
example if they stall.

1. "What should I call you?"
2. "What are the main parts of your life and work you want help with? A business, a side project,
   a job, school, your family, your health. Just list them." Each one becomes its own area.
3. "Do you already keep files for any of those on this Mac? Tell me roughly where, like Documents
   or Desktop, or say no."
4. "Is there anything I must never do without asking you first? For example sending an email for
   you, or paying for something."
5. Only if two areas sound like they must stay apart (different partners, a day job and a side
   business): "Should anything be kept apart, so it never mixes?"

If an area is really part of another, nest it instead of making a new top folder. Then confirm in
one line: "I will make these areas: X, Y, Z, plus general, personal and system. OK?"

### Step 3: Build the folders

Tell them one line ("Building your folders now"), then:

1. If ESTATE is not a git repository yet, `git init` it.
2. Copy the root files from `KIT/template/` that are missing: `CLAUDE.md`, `CONTEXT.md`,
   `ICM-CONVENTIONS.md`, `.graphifyignore`. If they already had their own `CLAUDE.md`, merge: their
   rules stay word for word at the top, the template's sections go below, theirs wins.
3. For each area, plus `general/`, `personal/` and `system/`, copy `KIT/template/_template-organ/`
   to `ESTATE/<area-slug>/` (skip any that exist). Each has `CONTEXT.md`, `references/`, `voice/`,
   `knowledge/`, `output/`. Then copy the files under `KIT/template/system/references/` into
   `ESTATE/system/references/` (missing ones only): the rule cards file, the working-rules folder,
   where every correction they give you becomes one rule, and the reply rules (`reply-contract.md`).
4. Fill each area's `CONTEXT.md`: **Scope** (one or two sentences, from the interview), **Brain
   wire** (what facts it files, what it looks up before acting), **Rooms** (one line per folder).
5. Fill the routing table in the root `CLAUDE.md`, one row per area. Add their answers to
   questions 4 and 5 as short absolute rules. Always add: never send a message or spend money
   without a yes. Always keep the many-chats rules (save only your own paths, read right before
   editing, never undo another chat's work); they will run several chats at once.
6. Create or fill `ESTATE/manifest.json` from `KIT/template/manifest.example.json`: their name, the
   estate path, and `domainFolders` listing every area.
7. `ln -s CLAUDE.md AGENTS.md` at ESTATE root if it is missing, so every agent app reads the same
   router.
8. Save to history: "neocortex: skeleton".

Tell them in one line what now exists.

### Step 4: Move their files in

Only if they named places in question 3. For each place, sort each file with this tree (the full
version is in `ICM-CONVENTIONS.md`):

1. A rule, how-to, playbook, brand doc, anything that stays true -> the area's `references/` (or
   `voice/` if it is about how they write).
2. Something made once (a draft, a report) -> the area's `output/`.
3. A dated finding, decision, call note or research -> the area's
   `knowledge/YYYY-MM-DD-topic.md`, dated from the file if possible, else today.
4. App or website code -> leave it where it is, note it in the area's Rooms table, list it in
   `.graphifyignore`. You organize documents, never code.

Rules:

- Show one short list per area in plain words ("12 files from Documents go into acme: the price
  list, the client notes, ..."), and get one OK per area.
- Move with `git mv` (or `mv` for untracked files). Never leave two copies.
- No catch-all folders (`misc/`, `notes/`, `stuff/`). Anything you cannot place, list at the end
  with your best guess and ask.
- Facts that touch every area -> `general/knowledge/`.
- Save to history per area.

### Step 5: Skills

Skills are ready-made jobs they start by typing `/` and a name. The setup app usually installed
them already: check for `~/.claude/skills/neo` and `~/.codex/skills/neo`. If missing, copy every
folder in `KIT/skills/` to `~/.claude/skills/` and link each into `~/.codex/skills/`, following
`KIT/skills/README.md`. Install all of them; everything is part of the package.

Do not list them all to the person. The welcome tour covers the few that matter. For yourself:

- `offload`: an interview that writes what is in their head into their folders.
- `neo`: keeps the structure tidy. `handoff` / `handon`: carry a chat over to a new one.
  `done`: wrap up before clearing a chat. `sharpen`, `bro`, `open`, `env`: small helpers.
- `finish-setup`: sets up the rest of the package. `welcome`: the tour.
- `business-doctor` finds the biggest thing holding a business back once its area has real files.
- The rest are tools for writing, content, research, design, video, mail and calendar, and running
  many chats at once. Some say they need an app or a one-time setup; do that only when first used.

### Step 6: Keep it tidy

1. Copy `KIT/scripts/icm-lint.sh` to `ESTATE/scripts/icm-lint.sh`, make it executable, run it from
   ESTATE, and fix every ERROR. Warnings may stay.
2. Turn on the nightly tidy-up: the `neo` skill's `scripts/install-nightly.sh`, run from ESTATE. It
   only reports and adds; it never moves or deletes while they sleep. Tell them in one line.
3. Save to history.

### Step 7: The brain

The brain is graphify, a third-party skill by Safi Shamsi, bundled in `KIT/skills/graphify/` under
its MIT license. It indexes the whole estate where the files sit, so any chat can look up anything
filed in any area. If it is not built yet, start the first index over ESTATE in the background (it
skips `.graphifyignore`; on a big estate it takes a while) and go straight on to Step 8. Do not wait
for it. When it finishes, tell them in one line: "Your brain is on: any chat can now look up what you
file."

This build happens once. Keeping it current each night is a yes or no question that `finish-setup`
asks in Step 8 (night brain updates). Do not turn it on here.

### Step 8: The rest of the package

Run the `finish-setup` skill. It sets up the passwords vault, AI accounts, the agent browser, the
phone, talk to type and the progress window, each once, asking only for their hands, and turns on
memory (recall on every prompt, the brain tool, rule cards), the safety guards, reply rules and
session board, the plain-words talk style and settings, and the upkeep jobs. Then it asks four yes or
no questions, each off unless they say yes: talking out loud with the agent (a 3.5 GB download), a
daily folder backup to their own GitHub, notes from their chats, and night brain updates.
On a second run it skips everything already done.

### Step 9: Welcome and close

1. Run `ESTATE/scripts/icm-lint.sh` once more. Zero errors.
2. Write `ESTATE/system/knowledge/<today>-install.md` (`YYYY-MM-DD-install.md`): the areas built,
   what moved where (a few lines per area), what was set up and what was skipped, and how to live
   in it: start a chat in ESTATE, file findings as dated notes, `/neo` when messy, `/handoff`
   before clearing.
3. Save to history: "neocortex: install complete".
4. Run the `welcome` skill (the five-minute tour). It ends with their first move: `/offload` on
   their main area.

The one rule that makes this a system, for every agent, every chat: **look up what you know before
acting, file what you learned after.**

---

## Questions you might have

**Can I undo this?**
Yes. Every move is saved in a history, and nothing was deleted or rewritten. Ask your agent to put
anything back.

**I already had my own rules file. What happened to it?**
It was merged, not replaced. Your rules sit at the top, word for word, and win on any conflict.

**What if setup stopped halfway?**
Say "finish setup" in any chat. It picks up where it left off and skips what is done.

**Does this work with other agent apps?**
Yes. Everything is plain folders and text files, and the `AGENTS.md` link points other agent apps
at the same rules. One structure, any agent.

**What if it gets messy again?**
Type `/neo` any time. The nightly tidy-up also catches drift while you sleep.
