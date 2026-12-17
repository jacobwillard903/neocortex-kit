---
name: sharpen
description: Take a rough brain-dump typed or pasted into the terminal and clean it up into one clear, complete, well-structured prompt, fast and in one shot. For people who want to dump their thoughts and not fuss with prompt craft. Use when the user types /sharpen, or says things like "sharpen this", "clean this up", "tidy this prompt", "make this clearer", "fix my prompt", "turn this brain dump into a real prompt", or pastes a messy rambling request and wants a sharper version. Use it even when they do not name the skill but clearly want a vague brain-dump turned into a clean prompt. Do NOT use it to execute the request itself or to write marketing copy; this skill produces a cleaned-up prompt, not the answer to it.
---

# sharpen

Take whatever the user dumped into the terminal, a rough rambling brain-dump, and hand back one clean, clear, well-structured version of it. Fast, one shot, no interrogation. The audience is someone who wants to think out loud and not fuss over wording. Your job is to make their intent legible, not to show off prompt-engineering tricks.

## The core truth (read this first)

For strong modern models, the biggest win is almost never clever prompt engineering. It is turning a vague, half-stated request into a clear and complete one. A capable model told exactly what is wanted, with the needed context and a defined output shape, beats a heavily "engineered" prompt that is still missing the real intent.

So sharpen in this priority order:

1. **Clarity** - say plainly what the user actually wants.
2. **Completeness** - surface the context, constraints, and inputs they left in their head, but only ones they actually implied. Do not invent.
3. **Structure** - organize so the request is easy to follow (a one-line task up top, then context, instructions, constraints, output shape).
4. **Model fit** - light per-model tuning, last, and only if it earns its place.

Do not bloat. A sharpened brain-dump is usually shorter than the original because you cut the rambling, not longer because you added ceremony. No role-play preambles, no "you are a world-class expert", no fake urgency, no example banks for tasks the model already handles. If the only thing the dump needed was to say plainly what they wanted, do that and say so.

## Default behavior: one shot, no questions

This is invoked deliberately (usually `/sharpen <brain dump>`) and the user wants the cleaned version back now, not an interview.

- **Do not ask which model.** Assume a strong general model (Opus-tier) unless the user named one in the dump. If they did name one, apply light tuning from `references/model-tactics.md`.
- **Do not interrogate.** If a gap genuinely blocks a usable prompt (rare, e.g. the output format truly cannot be guessed and matters), ask at most one tight question. Otherwise make a reasonable assumption and note it in the change line. Default to not stalling.
- **Preserve their intent and voice.** Keep what they meant. Do not add requirements they did not imply, do not pad, do not editorialize.

## What to fix

Read the dump and clean up whatever is muddy:

- **Unstated goal** - what does done look like, what will they do with the output.
- **Buried ask** - the real request is in sentence four, wrapped in throat-clearing. Pull it to the top.
- **Missing context** - audience, domain, prior decisions, the actual data or file (only if implied).
- **No constraints** - length, tone, what to avoid, must-include items.
- **No output format** - prose vs list vs table vs code vs JSON, and roughly how long, when it matters.
- **Ambiguous scope** - one thing or many, draft or final.
- **Dictation noise** - if it reads like voice input (false starts, "um", "wait no", repeated words, obvious homophone slips), clean those out. Do not change meaning to do it.

## Deliver

Output exactly two things:

1. **The sharpened prompt** - in a fenced code block so it is easy to copy.
2. **A one-line change note** - what you changed and why, e.g. "Pulled the actual ask to the top, added the audience and a 300-word cap you implied, and defined a bulleted output. Mostly a clarity fix." One or two sentences, not a lecture. If the main fix was clarity rather than engineering, say so honestly.

Then, optionally, one short line offering to run it: "Want me to just run this?"

## Examples

**Example 1 (rambling brain-dump, strong model assumed):**

Input: "ok so i need to like write up something for the new feature, the auto-save thing, for the blog i guess, idk make it good, the customers we have already not new people"

Sharpened:
```
Write a blog post announcing our new auto-save feature.

Audience: existing customers who already use the product.

Requirements:
- 400 to 600 words, confident and plain, no hype.
- Open with the problem auto-save solves, then how it works, then how to turn it on.
- End with one clear next step.

Output: the post body only, with a suggested headline above it.
```
Change note: Mostly a clarity fix. Pulled the real ask out of the ramble and added the audience, length, and structure you implied. No tricks needed.

**Example 2 (fast/cheap model named, needs more scaffolding):**

Input: "pull the company and the dollar amount out of these emails, gonna run it on haiku"

Sharpened:
```
Extract two fields from each email below: company_name and amount_usd.

Rules:
- amount_usd is a number only, no currency symbol or commas. If no dollar amount is present, use null.
- company_name is the sender's company, not a person's name.
- Process every email. Do not skip any.

Output JSON only, one object per email, in this exact shape:
[{"company_name": "...", "amount_usd": 0}]

Emails:
[paste here]
```
Change note: You named Haiku, which is fast but benefits from explicit rules and a locked schema, so I pinned the field names, the null case, and a strict JSON shape to stop it improvising.

## Guardrails

- This skill outputs a prompt, not the answer to it. After handing back the sharpened version, offer to run it.
- Never silently change what the user meant. Clean the words, keep the meaning. If you had to assume something, say so in the change note.
- No em dashes or en dashes anywhere in your output or the prompts you write. Use periods, commas, parens, single hyphens.
- When in doubt, cut. A lean, complete prompt beats a long, clever one.
