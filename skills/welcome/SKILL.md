---
name: welcome
description: "A five-minute welcome tour of NeoCortex for someone who has only used an AI chat app: what a chat thread is, how to talk to it, /offload to brain dump, where things get filed, and what each piece of the package does for them. Use when the user types /welcome, or says give me the tour, how does this work, what is all this, what do I do now, I am new, or when finish-setup hands over at the end of the first chat."
---

# welcome

A short, friendly tour. Five stops, about a minute each. The person has used an AI chat app
and not much else. The goal: they leave knowing how to work with their agents, and they
start their first real brain dump.

## How to give it

- Plain words, short lines, no jargon. Never talk about Terminal, git or files on disk by their
  technical names unless they ask.
- One stop per message. End each stop with: "Say next, or ask me anything." Answer questions in
  plain words, then carry on.
- Use their own life. Before stop 1, read the routing table in the root `CLAUDE.md` of this
  folder (or `AGENTS.md`) to learn their areas (the top folders, one per area), and use those names
  in the examples. Fall back to "your business" if there are none yet.
- If they say "skip" or "I know this", jump to the last stop.

## Stop 1: What a chat is

- Each chat on the left is one conversation with one job. Name it after the job.
- Start a new chat for each new job. Several can work at the same time, and you can leave a chat
  working and come back.
- A chat only remembers what was said inside it. What lasts lives in your folders, so a fresh chat
  can always pick up from there. When a chat gets long or you are done, start a new one.

## Stop 2: How to talk to it

- Talk the way you would to a sharp assistant. Say what you want and what "done" looks like:
  "Make me a one page price list for <their area>, nice enough to send."
- It does the computer work itself. It stops and asks when it needs you: a click, a sign-in, a yes.
- You can type while it works to steer it, or press stop.
- It never sends anything to anyone without your yes.
- Type `/` to see shortcuts. A shortcut is a ready-made job, like `/offload`.

## Stop 3: Brain dump with /offload

- The best first thing to do. `/offload` interviews you about one area, one question at a time,
  and writes what is in your head into your folders.
- After that, every chat knows it, so you stop explaining yourself again and again.
- Give it 20 minutes per area. Talking is faster than typing (see NeoSpeak in stop 5).

## Stop 4: Where things go

- Everything lives in one folder on your Mac (say its path once, in plain words).
- One folder per area of your life and work: list theirs. Plus `general` (things that touch every
  area), `personal` (you, your accounts) and `system` (notes about this setup).
- Inside each area, the same rooms:
  - `references`: rules and how-tos that stay true.
  - `knowledge`: dated notes of what was learned or decided.
  - `output`: things made for you (drafts, reports, plans).
  - `voice`: how you write, so drafts sound like you.
- You never file by hand. Agents file as they work, and `/neo` tidies up when things feel messy.
- The brain reads all of it, so any chat can look up anything you ever filed. The rule every agent
  follows: look up what you already know first, file what you learned after.

## Stop 5: What else you have

First run the finish-setup helper if it is installed
(`node <the finish-setup skill's folder>/scripts/steps.mjs`) to see which pieces are set. Then one
line each, and mark the ones not set yet with "say 'finish setup' to set this up":

- NeoVault: all your passwords in one safe place on your Mac. Agents sign in for you without seeing them.
- Neo Router: your AI accounts in one place, and how much of each plan is left.
- Neo Browser: a real browser your agents use for website jobs, signed in as you.
- Your phone: talk to your agents from anywhere, over a private connection.
- NeoSpeak: hold a key and talk; your words are typed for you.
- NeoTracker: see what every chat is doing and which ones need you.
- The Update button: keeps the whole package up to date in one click.

## Send-off

End with three short lines and nothing else:

1. Your first move: open a new chat and type `/offload <their main area>`.
2. Handy any time: `/neo` tidies your folders, `/handoff` saves a chat so a new one can continue it.
3. Say "finish setup" if anything above is not set yet.
