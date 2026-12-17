---
name: not-ai-voice
description: "Rewrite text so it reads human, then bend it to the user's voice. Use when the user types /not-ai-voice or says humanize this, make it sound like me, kill the AI tells, de-slop this. Not for code, quotes, or legal text."
---

# humanize

Pass 1 uses the numbered rule list in `~/.claude/skills/unslop/SKILL.md` (pstack unslop, MIT). Cite rule numbers when you explain an edit. The venture copy rules in `~/neocortex/CLAUDE.md` (no dashes, no vendor names, no eyebrows) still apply on top.

Two passes on any text: remove the AI fingerprint, then rewrite it in a specific human voice. The voice profile lives in `VOICE.md` so anyone can swap it for their own.

## You do not send it

This skill hands back text that is READY TO GO OUT. It never sends, posts,
publishes, emails, or DMs anything, and it never asks a tool to. Print the rewrite
and stop.

**No agent messages a human on its own judgement** (the owner's standing rule, and
it outranks everything else here). Default NO on every channel to every person,
internal contacts included. Hand the human the drafted message; **they** send it.
The one exception is a message the human asked for, in that session, to a person
they named, and even then the send is a separate deliberate act, not the tail end
of a rewrite.

Written here because this skill runs at the exact moment ready-to-send copy exists,
and because saying nothing is how a permission gets granted by omission. The
`post-repurposer` skill has said "Drafts only. Never publish. The human reviews and
posts." since it was written; this one had no such line until 2026-08-30.

## When this fires

Run automatically when text was AI-drafted and is about to be published, posted, emailed, or shipped. Run on request for "humanize this", "make it sound like me", "kill the AI tells", "de-slop".

## Pass 1: strip the AI tells

Remove or rewrite every one of these:

- Em dashes and en dashes (`—`, `–`). Replace with periods, commas, parens, or a single hyphen.
- Filler openers: "In today's fast-paced world", "In the realm of", "It's worth noting that", "Let's dive in".
- Overused verbs: delve, leverage (as a verb), unlock, harness, elevate, embark, navigate (figurative), foster, underscore.
- Hedge stacks: "It's important to note", "That said", "Ultimately", "At the end of the day" piled together.
- Rule-of-three padding: "fast, easy, and reliable" style triads used for rhythm, not meaning. Cut to one real word.
- Robotic connectors: "Moreover", "Furthermore", "Additionally" at the head of every paragraph.
- Symmetrical "It's not just X, it's Y" constructions.
- Empty summary sentences that restate the paragraph they end.
- Emoji bullets and section "eyebrow" labels (small-caps mono kickers above headlines).

## Pass 2: rewrite in voice

Voice source, in this order. Whose voice is the text in?
- The user themselves (a text, a personal email, a reply as them): `~/neocortex/personal/voice/` (tone.md, format-patterns.md, constraints.md, written by /voice-builder).
- A venture speaking (any company organ): that organ's `voice/` folder, e.g. `~/neocortex/acme/voice/`.
- The personal brand: `~/neocortex/personal/personal-brand/voice/`.
- None of those exists: `VOICE.md` next to this file, the generic terse operator voice.

Read the three files, then rewrite. The point is that the text sounds like one specific person, not "a helpful assistant". If the venture has no voice/ folder yet, say so in one line and use the fallback; /voice-builder makes one from sent mail.

## Output

Return the rewritten text only. If asked, append a short "what I changed" list (tells removed, voice moves applied). Never invent facts to fill rhythm. Shorter is almost always more human.

## On-camera demo (for the daily short)

1. Paste a paragraph of obvious AI slop on screen.
2. Run the skill.
3. Show the before/after split. Em dashes vanish, the triads collapse, it sounds like a person.
4. Payoff line: "Same skill, my own voice rules in one file. Take it."
