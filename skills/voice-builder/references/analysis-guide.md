# voice-builder analysis guide

Read this before you analyze the sampled mail. It is the full spec for what to look
for in each of the three dimensions and how to turn observations into the three
profile files. The point is to capture what is distinctive and repeated for this one
person, not generic "good writing" advice and not one-off quirks from a single thread.

Ground rules while analyzing:

- Read every collected body in `/tmp/voice-builder/messages/` (or the `--out` dir you
  passed). Do not analyze from the manifest alone. The manifest is just an index.
- Quote real fragments as evidence, but keep them short and scrub anything private
  (names, addresses, deal terms, account numbers). You are recording HOW they write,
  never WHAT they wrote about.
- Prefer patterns you see at least a few times. One funny sign-off in 80 messages is a
  fluke, not their voice. A sign-off in 30 of 80 is their voice.
- Watch for register shifts by recipient. Many people write very differently to a
  client vs a teammate vs family. Capture the range and what triggers each mode.
- The sampler already drops pasted code and assignment dumps, so you should be reading
  prose. If a body still looks mostly like code or markup, skip it; it is not voice.

## Dimension 1: Tone (writes to `tone.md`)

Characterize how the person sounds:

- **Register**: formal / casual / blunt / warm, and how it shifts by recipient type.
- **Default warmth, directness, and humor level**. Are they dry, jokey, all business?
- **How they open**: greetings, cold opens with no greeting, "Hey X," vs "Hi all".
  Note the single most common opener.
- **How they close and sign off**: the exact recurring sign-offs, verbatim, most
  frequent first. This is one of the highest-signal things in the whole profile.
- **Sentence rhythm**: short and clipped vs long and flowing. Fragment use.
- **Verbal fingerprints**: recurring phrases, pet words, and tics that are clearly
  theirs (starts sentences with "So", trails off with "...", leans on "honestly").
- **Mode shifts**: what they sound like when asking for something, when grateful, and
  when annoyed or pushing back. These three modes read very differently per person.

## Dimension 2: Format patterns (writes to `format-patterns.md`)

Characterize how the person structures and formats text:

- **Typical message length** and paragraph size. One-liners vs a paragraph or two.
- **Bullets vs prose**: do they list, number steps, or write in flowing prose?
- **Capitalization and punctuation habits**: lowercase sentence starts, ALL CAPS for
  emphasis, ellipses, exclamation-point frequency.
- **Emoji use**: which ones, how often, or never.
- **Mechanics**: how they phrase links and attachments, how they reference times and
  dates, their subject-line style.
- **Structural moves**: lead with the ask, TL;DR first, context then ask, etc.

## Dimension 3: Constraints (writes to `constraints.md`)

These become HARD RULES that override style preferences. Infer them from the writing:

- **Always do**: a standard sign-off, a standing disclaimer, leading with the ask.
- **Never do**: words they never use, and AI tells they would obviously never produce
  ("delve", "in today's fast-paced world", rule-of-three padding).
- **Vocabulary banlist and preferred substitutions**: "<banned phrase>" -> "<their word>".
- **Formatting bans**: structures they never use (nested bullets, headers in short notes).

## Turning observations into files

Write the three files to the chosen out dir using the templates in `../templates/`.
Fill every section from the evidence above. Never leave a template placeholder like
`<formal / casual>` in the output. If the sample genuinely does not show something
(for example, you never saw them annoyed), say so plainly rather than inventing it.

Each output file must:

- be specific to this person, with real (scrubbed) example fragments from their mail,
- read as instructions another Claude instance can follow (imperative do/don't, not an
  essay about the person),
- contain NO em dashes or en dashes anywhere (periods, commas, parens, single hyphens),
- contain no small-caps mono kicker labels ("eyebrows") above headings,
- contain no private content. Generalize examples.
