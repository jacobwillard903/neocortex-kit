---
name: teach
description: "Turn a recorded class lecture (Granola transcript, board photos, handwritten notes) into filed, studiable class notes. Use when the user types /teach or asks to file, clean up, or study a lecture recording."
---

# /teach

The user records every lecture and photographs the board. This skill turns that raw capture into
notes they can actually study from, filed where the brain can find them.

**It runs every day after class. Speed and correctness matter more than polish.**

Local facts: if `~/neocortex/system/references/skill-local/teach.md` exists, read it first; it
holds this machine's learner background, notation key, term schedule, clock and calendar rules.
Without it, use the defaults below.

## Two modes

| Command | Does |
|---|---|
| `/teach` | Process one lecture. The default. |
| `/teach syllabus <class> <path>` | Seed a class from its syllabus: fill class facts, build the exam map, put exam and due dates on the school calendar. |

If the mode is not obvious from what the user supplied, assume lecture mode.

---

# Lecture mode

## Step 0 - Recall first

Non-negotiable, per the estate's agent-membership rule.

1. Read `school/CONTEXT.md`.
2. Read the notation key, `school/references/*-notation.md`. **Always.** It decodes the user's handwriting.
   If none exists yet, create `school/references/notation.md` on the first new mark.
3. Identify the class (see Step 1), then read that class's `CONTEXT.md` in full: exam map,
   lecture index, glossary, class rules.
4. Read the previous lecture folder in the same exam unit, if one exists. A lecture continues
   the last one. The lesson must connect to what they already learned, not restart.
5. Query the brain (`graphify-brain` `query_graph`) for the class code if anything is unclear.

## Step 1 - Identify the class, date, and folder

**Class.** Match on whatever is available, in this order:
- The user said it outright.
- The transcript names the course number, professor, or textbook.
- The recording timestamp matches a slot in the term's class schedule note (`school/knowledge/*-class-schedule.md`).
- Otherwise ask. Do not guess a class. Filing a lecture into the wrong course is worse than asking.

**Date.** The date of the class meeting, not today. Granola transcripts carry a timestamp;
a Tuesday/Thursday class transcript delivered Wednesday belongs to Tuesday. Confirm against
the schedule note. Run `date -u` first if you need today's real date, and remember the Mac clock's own time zone (the local facts give it).

**Exam folder.** Read the class `CONTEXT.md` exam map and pick the `exam-NN/` whose date range
contains the lecture date. No exam map yet means `exam-01/`, and say so in the report so the user
knows a re-file may come later.

Final path: `school/<class>/exam-NN/YYYY-MM-DD/`

## Step 2 - Read every input before writing anything

- The transcript.
- Every photo. Read them with the Read tool. Transcribe with the notation key in hand.
- Anything the user pasted or typed.
- Save the original photos into `<lecture-folder>/photos/`.

## Step 3 - Clean the transcript

Full rules: `references/transcript-cleanup.md`. Read it. The short version:

- Fix what speech-to-text mangled, but only where the correct version is certain from context.
  A textbook title heard as "over in Chopstone" is Olver and Shakiban. Fix it.
- Never invent content to smooth over a gap. Mark a real gap `[inaudible]` and, if it matters,
  put it in the question batch.
- Strip filler and false starts. Keep the professor's meaning and his emphasis.
- Drop side conversations between students that are unrelated to the class, but note in one
  line at the top that they were removed and roughly where.
- Anything he clearly WROTE on the board is invisible to audio. Do not fabricate it. Pull it
  from the photos instead, and where the photo does not cover it, mark `[board content, not captured]`.

## Step 4 - Batch the questions, then stop

Collect every genuine unknown into one numbered list and ask the user **once**, before writing
any file. Then wait.

Ask about:
- A handwritten mark not in the notation key and not standard notation.
- A number, exponent, index, or matrix dimension you cannot read, where guessing changes the math.
- A concept the professor referenced that the transcript lost entirely and the photos do not cover.
- Which exam unit this belongs to, when the exam map cannot answer it.

Do NOT ask about:
- Anything already answered in the notation key, the class `CONTEXT.md`, the syllabus, the
  brain, or a previous lecture folder. **Search first.** Escalating something the estate
  already knows is the failure mode this rule exists to prevent.
- Standard notation. Assume it.
- Formatting or style preferences. They are settled here.

Keep the list short and decidable in ten seconds each. Number them so the user can answer "1 yes,
2 it's a lambda, 3 skip". If there is genuinely nothing to ask, say "No questions" and continue
straight through.

After they answer, append any new handwriting answers to the notation key
**in the same run**. Never ask about the same mark twice.

## Step 5 - Write the three files

Into `school/<class>/exam-NN/YYYY-MM-DD/`:

### `transcript.md`
The cleaned transcript. Markdown, so graphify indexes it and the brain can search it.
Front matter block at the top: class, date, professor, topic in one line, what was removed,
where the gaps are. Then the transcript, broken into sections with headings that match the
lesson's sections so the two files line up.

### `notes.md`
Everything from the photos, transcribed into text and Markdown. Board work, the user's own
margin notes, worked examples. Label which photo each block came from. Where a mark was
ambiguous and the user resolved it, write the resolved version and note it. Where it is still
unreadable, write `[unreadable: describe what and where]`. This file is brain-indexed, so
every fact must exist here in text, not only as a picture.

### `lesson.html`
The one the user actually reads. Full spec and template: `references/lesson-html.md`. Read it.

The lesson is not a summary. It teaches the class again, slower, to someone who is tired and
was sitting in the back. Rules that matter most:

- **Follow the user's notes, in their order.** Their board photos are the spine. The transcript is
  the explanation wrapped around that spine. If the professor covered something the user did not
  write down, include it, but mark it as "he said this, you did not write it down".
- **One section per thing the professor taught.** Each section: what it is in one plain
  sentence, why anyone cares, the actual math or concept done slowly, then a worked example.
- **Explain like they are five, but do not dumb down the content.** Plain words for the wrapper,
  full correctness for the math. Gloss every piece of jargon in parentheses the first time it
  appears. Match the learner's background as the local facts or the class `CONTEXT.md` state it.
- **Draw the picture whenever a picture helps.** Real matrix brackets, real arrow diagrams,
  real geometry, as inline SVG or CSS. Never fake a matrix with ASCII art in the HTML.
- **End with a check-yourself block:** three or four questions with answers hidden behind a
  toggle, drawn from what was actually taught that day.

## Step 6 - Update the indexes

In the class `CONTEXT.md`:
- Add a row to the **Lecture index** table: date, topic, folder path.
- Add any new terms to the **Glossary** table with a plain-English definition.
- If the lecture revealed class facts (professor, textbook, grading, class rules), update the
  Class info table. Mark anything heard only through garbled audio as needing verification
  against the real syllabus.

## Step 7 - Deadlines to the calendar

Any exam date, due date, or schedule change mentioned in the lecture goes on the school
calendar, per the root `CLAUDE.md` calendar rule, through the `gmail` skill's CLI:

```
~/.config/gmail/venv/bin/python3 ~/.config/gmail/gmail.py --account <school account> calendar create \
  --title "<event><suffix>" --start "<YYYY-MM-DDT00:00:00>" --end "<YYYY-MM-DDT00:00:00>" \
  --tz "<the user's time zone>"
```

The local facts give the account, the title suffix, the time zone, the class colour and which
calendar class events live on. Keep class events in their colour. Report exactly what you added.

## Step 8 - Commit

Scoped, per the estate rule. Never `git add -A`.

```
git add school/<class>/exam-NN/YYYY-MM-DD school/<class>/CONTEXT.md school/references/<the notation key>.md
git commit -m "school: <class> lecture <date> - <topic>"
```

## Step 9 - Report

Short, per the root brevity rule. What got written and where (absolute path to `lesson.html`),
anything still marked unreadable or ungrounded, what went on the calendar. **Do not open the
file.** Print the path. The user opens it with `/open` if they want it.

---

# Syllabus mode

`/teach syllabus <class> <path-to-pdf>`

1. Copy the syllabus into `school/<class>/references/`.
2. Read it fully.
3. Fill the class `CONTEXT.md` Class info table: professor, email, office hours, textbook,
   grading breakdown, attendance policy, late policy, AI policy.
4. Build the **exam map**: one row per exam, with the date range of material it covers and
   the exam date. This is what makes every future lecture file itself automatically.
5. Create `exam-NN/` folders to match.
6. Put every exam, project, and major due date on the school calendar (Step 7 rules).
7. If a previous lecture landed in `exam-01/` by default and the map says otherwise, move it
   now and fix the lecture index row.
8. Report the exam map and the calendar entries. Flag anything the syllabus left ambiguous.

---

# Hard rules

- **Never invent lecture content.** A gap stays a gap. A wrong fact in a study note is worse
  than a hole, because the user will study it.
- **Search before asking.** The notation key, the class `CONTEXT.md`, `references/`, the
  previous lecture, then the brain. Only then ask.
- **Every fact must exist in a `.md` file.** The HTML is the reading surface, not the record.
  If it is only in `lesson.html`, the brain cannot find it and it is effectively lost.
- **Never open the file.** Print the path.
- **One question batch, up front.** Never interrupt mid-write.
- **Studying it live is a different skill.** After filing, if the user wants to learn the material
  one-on-one (probe, Mermaid plan, step-by-step checks), that is `/tutor`, following
  its teaching method.
- **This is the user's own coursework.** They are doing the learning; the lesson exists to help them
  understand the material they sat through. Do not write their assignments or exams for them under
  this skill; assignment work is ordinary work in the class `assignments/` folder.
