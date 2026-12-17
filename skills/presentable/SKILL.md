---
name: presentable
description: "Make any outward text ready to send: no AI tells, in the right person's voice, and built to make the reader act. Use when the user types /presentable or /not-ai-voice, or says make this presentable, client-ready, humanize this, make it sound like me, kill the AI tells, punch this up, make this land, would you reply to this, or pastes an email, reply, proposal, post, bio, DM or page copy that a client, lead, customer, boss or the public will read. Not for internal docs, code, quotes or legal text."
---

# presentable

Three passes on any text a real reader will get. Each pass needs the one before it.

1. **Clean.** Apply the numbered rules in `~/.claude/skills/unslop/SKILL.md`. Cite rule
   numbers when you explain an edit.
2. **Voice.** Rewrite it so one specific person wrote it (sources below).
3. **Convince.** Make the reader do the one thing (the intent lock and the 33 rules below).

The estate copy rules in `~/neocortex/CLAUDE.md` (no long dashes, no vendor names, no eyebrows)
apply to every line on top.

## You never send it

Print the rewrite and stop. Never send, post, publish, email or DM it, and never ask a tool to.
The user sends it.

## Pass 2: whose voice

Pick the first that fits and read its three files (tone.md, format-patterns.md, constraints.md):

- The user as themselves (a text, a personal email): `~/neocortex/personal/voice/`.
- A venture speaking: that organ's `voice/` folder, for example `~/neocortex/acme/voice/`.
- The personal brand: `~/neocortex/personal/personal-brand/voice/`.
- None exists: `VOICE.md` next to this file (a terse operator voice). Say so in one line;
  `/voice-builder` makes a real one from sent mail.

Never invent facts to fill rhythm. Shorter is almost always more human.

## Pass 3: the intent lock (always first)

Pin three facts before you touch a word. Infer them; ask only if you cannot.

1. **Reader:** the ONE person reading, a named role with a situation.
2. **Outcome:** the one thing they should do or believe at the end.
3. **Temperature:** cold (never heard of you), warm (knows you, not committed), hot (sold,
   needs terms).

Cut any sentence that does not move that reader to that outcome.

Sort every finding into one class:

- **REWRITE:** a wording problem. Fix it.
- **OFFER_FLAG:** the hole is in the offer (no real deadline, no proof, no guarantee). Say what
  to create. Never fake urgency, scarcity, testimonials or numbers.
- **GATE:** a strategy problem above the text (wrong temperature, no real demand). Flag it and
  stop polishing.

## The 33 rules

Each one has its source, a detection cue and a before/after pair in `RULES.md` next to this
file. Read it the first time a rule fires in a session, or when the user asks why.

- **Strategy gates, check first:** 1 awareness mismatch (GATE), 2 the already-sold get terms
  not a pitch, 3 burned claims ("AI-powered", "grow your business"), 4 rule of one.
- **Hooks:** 5 label headline, 6 clever over clear, 7 no promise, 8 fat first sentence,
  9 no tension, 10 objection ignored at the hook.
- **Body:** 11 fluff, 12 adjectives where facts should be, 13 feature stops at the feature,
  14 written not spoken, 15 buried payoff, 16 we-heavy, 17 unhandled objection at the ask,
  18 no reason why, 19 closed loops, 20 the three-question line test, 21 looks like an ad.
- **Proof:** 22 marketer words not customer words, 23 generic social proof, 24 unclaimed
  process, 25 value-equation holes.
- **The ask:** 26 dead-verb ask, 27 naked ask, 28 promise and ask mismatch, 29 cold big ask,
  30 more than one ask.
- **Honesty, always OFFER_FLAG:** 31 fake urgency or scarcity, 32 toothless guarantee,
  33 invented proof.

Do not flag: checkout labels ("Complete purchase"), warm check-ins to long-time clients, a real
3-item list, brand play in a market where every claim is burned. `RULES.md` has the full list.

## Output

1. The intent lock in one line.
2. Any GATE or OFFER_FLAG, before the rewrite.
3. The rewrite.
4. What changed, by rule number (unslop numbers and these numbers).

Under about 100 words: the intent lock, the rewrite, and one line naming the two or three rules
that fired. Before you hand it back, ask once: "If I were the reader, what would stop me from
acting?" Fix what that finds.
