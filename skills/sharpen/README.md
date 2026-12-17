# sharpen

A Claude Code skill. Dump a rough, rambling thought into the terminal, run `/sharpen`, and get back one clean, clear, well-structured prompt. Built for people who want to brain-dump and not fuss over wording.

It gives back two things: the sharpened prompt in a copy-ready block, and a one-line note on what changed.

## Install

```
# global (all projects)
cp -r sharpen ~/.claude/skills/

# or per project
cp -r sharpen .claude/skills/
```

Then in Claude Code: `/sharpen` followed by your brain-dump, or just paste a messy request and say "sharpen this" / "clean this up".

## What it does

- Takes whatever you dumped and cleans it up in one shot. No "which model?" interview, no stalling.
- Pulls the real ask to the top, adds the context, constraints, and output shape you implied, and cuts the rambling.
- Strips dictation noise (false starts, "um", repeated words, homophone slips) without changing your meaning.
- Lightly tunes per model only if you named one (Opus, Sonnet, Haiku, Fable, or a non-Claude model). Otherwise assumes a strong general model.

## The honest part

For strong models, clever prompt engineering matters far less than people think. The real win is turning a vague request into a clear, complete one. This skill leads with clarity and completeness and will not bloat a prompt a capable model would already handle. If the only fix your dump needed was to say plainly what you wanted, it does that and tells you, instead of dressing it up.

## Model ids it aligns to

Opus 4.8 = `claude-opus-4-8`, Sonnet 4.6 = `claude-sonnet-4-6`, Haiku 4.5 = `claude-haiku-4-5`, Fable 5 = `claude-fable-5`. Per-model tactics and ids live in `references/model-tactics.md`. If you also run the local `claude-api` skill, that is the canonical source for ids and API best practices and this skill defers to it.

## How it fits the NeoCortex skills

It is the guard on the Head's input. The other skills act on content once it is moving: presentable cleans the output, post-repurposer atomizes it, voice-builder defines the voice. sharpen sits one step earlier, turning a brain-dump into a clear instruction before it ever hits the model, so everything downstream starts from a clean request.

It is free. Take it.
