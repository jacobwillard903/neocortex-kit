# offload - summary

Status: live (worked example, generated as a v1 self-test on 2026-06-21)
Captured: 2026-06-21 via offload (build preset)

## What it is
A Claude skill that grills a person one question at a time and offloads what's in their head (a business or a thing they're building) into a structured folder of markdown files.

## The problem it kills
You can't sit a consultant down with everyone, and most AI interview tools brainstorm instead of extract. There's no clean way to dump your whole business or project into an AI's memory as trustworthy seed knowledge.

## Who it's for
Two users: NeoCortex-internal (offload a venture into the brain) and outsiders (a founder or builder who wants their thing on disk). The build preset's first user is a solo builder mid-project.

## What it does
Picks a subject preset, runs an adaptive one-question-at-a-time interview with real digging, then writes an atomic markdown bundle plus a ranked derived artifact (automation map or open threads).

## How it works
All prompt engineering, no code: SKILL.md orchestrates, two reference files hold the question banks and templates, a routing reference decides where output lands. Input is a conversation, output is markdown files.

## Build state
v1 live: two presets (business + build), offload doctrine, output-target picker, estate detection. Tested via this self-generated example.

## What winning looks like
Used both internally to seed venture brains and shipped as part of the personal-brand build/wrap/demo/ship play.

## Top open thread
Decide whether to add a third "topic / domain you know" preset (the transcript hinted at it). Points to open-threads.md.

## What's still unknown
Whether the "extraction not brainstorming" wedge is actually differentiated (research in flight as of 2026-06-21). Whether estate detection is robust enough for the shippable case.
