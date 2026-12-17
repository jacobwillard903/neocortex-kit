---
name: post-repurposer
description: "Turn one piece of source content (a video transcript, podcast, blog post, or long note) into platform-native posts for X, LinkedIn, Instagram, TikTok, YouTube, and a newsletter blurb. Each output follows that platform's real format and length rules, not one caption pasted everywhere. Use when the user types /post-repurposer, asks to repurpose, atomize, or turn one thing into many posts, to draft social copy from a transcript or article, or says things like 'turn this video into posts', 'make social posts from this transcript', 'repurpose this article'. Use it even when they do not name the skill but paste long-form content and want it turned into platform posts. Generates drafts only; it does not publish. Do NOT use to write original posts from scratch (no source content) or to schedule/publish anything."
---

# post-repurposer

One input, ten platform-native outputs. The opposite of pasting the same caption everywhere.

## Input

Any long-form source: a transcript, article, podcast, or note. The user pastes it or points at a file.

## Steps

1. Read the source. Pull the single core idea, the 3-5 strongest supporting points, and any quotable lines or numbers.
2. Generate the output set below, each following the format rules in `PLATFORMS.md`.
3. Lead every piece with a hook. The first line earns the second.
4. Match each platform's voice and length. A LinkedIn post is not a tweet with hashtags.

## Output set

- X: one standalone post AND one 5-7 post thread
- LinkedIn: one post (hook, short lines, one takeaway, soft question to close)
- Instagram: caption + 5-slide carousel outline
- TikTok / Reels / Shorts: a 30-60s script (hook, 3 beats, payoff) + on-screen text
- YouTube: title options + description + chapter list (if the source has structure)
- Newsletter: a 120-180 word blurb with one link slot

## Rules

- No platform gets the same text. Repurpose, do not copy-paste.
- Follow the voice rules in `PLATFORMS.md` (no em dashes, plain words, hook-first).
- Drafts only. Never publish. The human reviews and posts.
- If the source is thin, say so and produce fewer, stronger pieces instead of padding.

## On-camera demo (for the daily short)

1. Feed in today's own video transcript.
2. Run the skill.
3. Show the wall of outputs scrolling: thread, LinkedIn, carousel, captions.
4. Payoff: "One video just became ten posts. This caption was written by the skill."
