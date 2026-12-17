# not-ai-voice

A Claude Code skill that does two things to any text: strips the classic AI tells, then rewrites it in YOUR voice (defined in one file you control).

Most "humanizer" tools just soften the AI smell. This one also bends the output to a specific voice profile, so the result sounds like one real person, not a generic assistant.

## Install

Copy this folder into your skills directory:

```
# global (all projects)
cp -r not-ai-voice ~/.claude/skills/

# or per project
cp -r not-ai-voice .claude/skills/
```

Then in Claude Code: "humanize this and use my voice" or just paste AI text before you publish it.

## Make it yours

Edit `VOICE.md`. That one file is your voice: hard rules, rhythm, tone, forbidden words, sign-off. Swap in your own and every rewrite matches you.

## What it removes

Em dashes, "delve" / "leverage" / "unlock", filler openers, rule-of-three padding, robotic transitions, empty summary sentences, eyebrow labels.

## Credit

Inspired by the de-slop idea popularized by blader/not-ai-voicer. This version adds the swappable voice profile and a stricter punctuation pass.

It is free. Take it, fork the voice file, ship your own.
