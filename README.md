<p align="center"><img src="assets/icon.png" width="128" alt="NeoCortex"></p>

# NeoCortex, in a box

A file-based operating system for you and your AI agents.

One folder structure holds everything you know. Your agent files knowledge into it, recalls from it before acting, and a linter keeps the structure from rotting. No app, no database, no vendor lock-in. Plain files that any agent CLI can read.

This kit installs the whole thing into your own folders, migrates what you already have, and explains why every design decision was made.

## The idea in one minute

- **Folders are the brain.** One root folder, one folder per business or part of your life, the same rooms inside each. Your agent can walk any of them blind.
- **One loop.** Before it acts, your agent looks up what you already know. After it acts, it files what it learned as a dated note in the folder that owns it. Skip either step and the memory forks.
- **Structure is enforced, not hoped for.** A checker with no AI in it runs every night and flags anything filed in the wrong place.
- **Plain files.** Markdown, a few shell scripts, git. Any agent CLI that reads a `CLAUDE.md` or `AGENTS.md` can run it, and you can read every line.

## What is in the kit

| Piece | What it is |
|-------|------------|
| `INSTALL-PROMPT.md` | The one document your agent follows. It asks you a few plain questions, builds your folders, moves in what you already have, and sets up the rest of the package with you. |
| `setup/` | The setup steps the NeoCortex Setup app runs, and the first message of your first chat. Your agent runs the same steps to finish the package, so you set each thing up once. |
| `reading/` | Six short docs on why the system is built this way. Start at `reading/00-start-here.md`. |
| `template/` | The clean skeleton: root router, filing conventions, ignore list, and a clone-per-area organ template. |
| `skills/` | Ready-made jobs you start by typing `/` and a name: the operating loop (structure keeper, brain dump, chat handoffs, closeouts), a welcome tour and the setup finisher, a toolbox of analysts and producers (business diagnosis, security scan, copy review, content tools, a tutor), helpers for many chats at once, mail and calendar, a video set, and the bundled brain. See `skills/README.md`. |
| `library/` | Shared skills: skills built for one person's real work, cleaned of their names, data and keys, then shared with everyone. They arrive with each update as read-only links next to your own skills and never change or remove yours. See `library/README.md`. |
| `scripts/icm-lint.sh` | The structure checker. No AI. Run it any time; the nightly tidy-up runs it while you sleep. |

## Quickstart

Two copies of this kit exist. Members install from the invite-only `neocortex-starter/neocortex`,
which also carries the Setup app and the updates. A public copy of the same files lets anyone read
the docs and skills and build the folders by hand: clone it, open your agent in the folder where your
NeoCortex should live, and say `Read the kit's INSTALL-PROMPT.md and follow it.` The three apps
(Neo Router, NeoSpeak, NeoTracker) download from invite-only repos, so they need an invite.

The easy way is the NeoCortex Setup app. Download `NeoCortex-Setup-X.Y.Z.dmg` from this repo's
[latest release](https://github.com/neocortex-starter/neocortex/releases/latest) (the Releases link on the
right of the repo page), open it and drag NeoCortex Setup into Applications. The first time you open it,
your Mac stops it because it is new: open System Settings, click Privacy & Security, scroll down, click
Open Anyway and enter your Mac password. Then click Start: it does everything below for you.

From GitHub (the repo is invite-only, so be signed in with the invited account):

1. Get the kit. On the repo page click Code, then Download ZIP. Open the zip, rename the folder to `neocortex-kit` and move it into your home folder. (Or, if you use git: `git clone https://github.com/neocortex-starter/neocortex.git ~/neocortex-kit`.)
2. Open Terminal and run `bash ~/neocortex-kit/setup/setup.sh`. It installs the tools, signs you in to the AI you pay for (ChatGPT, Claude or both), installs T3 Code (the chat app), makes your `~/NeoCortex` folder and opens your first chat. If your Mac asks to install developer tools, click Install. Run it again any time: it skips what is done.
3. Talk to your first chat. It asks a few questions, builds your folders, then sets up the rest of the package with you.

Already have an agent open? Say "Install NeoCortex from github.com/neocortex-starter/neocortex". It runs the same setup script.

Nothing gets deleted. Everything is committed to git as it goes, so every step can be undone.

If you want to understand the system before installing it, read `reading/00-start-here.md` first. Ten minutes covers all six docs.

## What you get

- One root folder (the estate) with one folder per business or part of your life (an organ).
- A lean router your agent loads on every message, so it always knows where things go.
- A filing convention (ICM) that gives every document exactly one home.
- Dated knowledge notes as lasting memory your agent writes to and reads from.
- A checker plus a nightly tidy-up, so the structure stays clean without willpower.
- The brain: a knowledge graph over the whole estate, so any chat can look up anything you filed.
- Memory that runs by itself, on by default: each prompt brings back the notes that match it (recall),
  any chat can ask the brain directly (the brain tool), and the rules you gave your agent arrive with
  the tasks they fit (rule cards). Works in Claude Code and Codex, uses no AI, and keeps any hooks you
  already had.
- Safety guards, on by default: no agent texts, iMessages or emails anyone on its own, opens a file on
  your screen unless you asked, takes your mouse, keyboard or front window, or puts the cheapest AI
  model to work. A broken guard never blocks you; it just stands aside.
- Reply rules, on by default: every reply ends with one short plain line that says what happened and
  what you must do (a reply that forgets goes back once), your agent asks you only real questions (a
  spend, a sign-in only you can do, something that cannot be undone, a real choice), and the rules
  come back after a long chat is shortened. The rules are one file you can edit,
  `system/references/reply-contract.md`.
- A plain-words talk style and sensible settings, on by default and never over a setting you made
  yourself: small words and short sentences, the AI app's own hidden memory off (your folders are the
  memory), small background jobs on a better model than the cheapest one, and a status line that shows
  how full the chat is and how much of your 5-hour limit is used (in Codex too). Your phone gets a ping
  when a chat waits on your answer. Say "turn off plain words" to drop the style.
- A session board, on by default: type `/clearable` and see every chat at once, grouped as done and
  safe to close, needs you, or still working, each with its last line. Your Mac also shows a small
  notice when a chat turns done or needs you.
- Upkeep, on by default, for a Mac that runs many chats: tool servers left behind by a closed chat are
  stopped, T3 Code's chat database is kept small (only while T3 Code is closed), and build caches that
  rebuild themselves are cleared at night. Each job checks it is safe first; none uses AI.
- A daily backup of your folder, if you want it: each day something changed, a copy goes to a private
  repository on your own GitHub. Passwords, keys and raw chat notes are never copied. Setup asks you
  once; it needs GitHub signed in on your Mac, and it stays off unless you say yes.
- Notes from your chats, if you want them. Each night you had new chats, your agent files the lasting
  facts from them as dated notes in the right area, passwords masked first. It uses some of your AI
  usage, so setup asks you once and it stays off unless you say yes.
- Talk out loud with your agent, if you want it: speech to text and a voice that both run on your Mac,
  so your voice never leaves it. It downloads about 3.5 GB once, so setup asks you first.
- Night brain updates, if you want them. The brain is built once at install. With this on, each
  night your notes changed, your Mac reads the new notes into the brain, so any chat finds them the
  next day. It uses some of your AI usage on those nights and none on nights nothing changed. Setup
  asks you once and it stays off unless you say yes. Say "turn off night brain updates" in any chat
  to stop it. It never sends anything to anyone, and it backs up your brain before each update.
- A five-minute welcome tour in your first chat, and `/offload` to get what is in your head onto disk.
- The whole package, set up once by your agent in that first chat (see below).

## Requirements

- Claude Code, or any agent CLI that reads a `CLAUDE.md` or `AGENTS.md` file.
- git.
- macOS or Linux (the nightly keeper and key storage are macOS-first; everything else is portable).

## Credits

- The filing methodology is ICM (Interpretable Context Methodology) by Jake Van Clief. This kit is one operationalization of it.
- The knowledge-graph layer that holds the brain is graphify by Safi Shamsi, bundled under its MIT license. The system is built on it, so install it with the rest. See `skills/README.md`.
- The video skills are HyperFrames by HeyGen (Apache-2.0) and brag by Shunit Haviv Hakimi (MIT, with music by Sascha Ende under CC BY 4.0 and sound effects by Kenney under CC0). `unslop` is by Lauren Tan (MIT). Each of those folders carries its own LICENSE.

## The whole package

Everything below comes with NeoCortex. After your folders are built, your agent sets up each piece
with you by talking, and asks only for your hands: a sign-in, a click, a phone scan. Each piece is
set up once. If setup stops halfway, say "finish setup" in any chat and it picks up where it left
off.

- **NeoVault** keeps every password you have in one safe place on your own Mac. Your agents can
  sign in to websites for you without ever seeing a password.
- **Neo Router** holds your AI accounts, so every chat uses them and you see how much of each plan
  is left. The `router`, `switch` and `whoami` skills drive it.
- **Neo Browser** is a real browser window your agents use for website jobs, signed in as you.
- **Tailscale and your phone**: a private connection between your Mac and your phone, so you can
  talk to your agents from anywhere.
- **NeoSpeak** is a menu bar dictation app: hold a key, talk, let go, and your words land wherever
  you are typing. It also records and transcribes your calls.
- **NeoTracker** shows what each chat is doing, which ones need you, and what your AI use costs.
- **One Update button** keeps all of it on a tested set of versions.
