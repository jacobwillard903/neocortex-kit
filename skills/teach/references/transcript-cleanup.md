# Cleaning a lecture transcript

Layer 3. Rules for turning raw speech-to-text into a faithful record.

## The one law

**Fix what you can prove. Mark what you cannot. Invent nothing.**

The student studies from these files. A confident wrong sentence is worse than a visible hole,
because a hole makes them check and a wrong sentence does not.

## What speech-to-text reliably breaks

Know these patterns and hunt for them on every pass.

| Breaks | Looks like | What to do |
|---|---|---|
| Proper nouns | "over in Chopstone", "Chakabon" for Olver and Shakiban | Fix when the real name is identifiable from context. Say so in the header note. |
| Numbers and percentages | "22% for 90 cents", "five exams, four midterms and a five" | **Never repair a number by guessing.** Mark it and flag it for the syllabus. |
| Notation read aloud | "capital three", "we'll go over 59", "P to the inverse" vs "PDP inverse" | Reconstruct only from the board photos. Otherwise mark it. |
| Sentence tails | "the goal of most scientists and math." | Leave the fragment. Mark `[cut off]`. Do not finish his sentence. |
| Homophones in math | "free" for "three", "normal" for "norm all", "personal" for "principal" | Fix when unambiguous in context. Principal Component Analysis, not personal. |
| Foreign or technical terms | "Rodi created a French mathematician... French for children's drawings" | Identify when possible (dessins d'enfants) and footnote the correction. |
| Speaker labels | one speaker's words split across A and B, or two people merged | Re-attribute from content. Mark any re-attribution in the header. |

## Confidence bar for a fix

Make the fix silently when **all three** hold:
1. The mangled version is not a real word or name in this context.
2. Exactly one correct version fits the surrounding sentence.
3. Getting it wrong would not change the math or a date.

Otherwise, keep the original and mark it. If it matters, put it in the question batch.

## What to cut

- Filler, false starts, repeated words, "does that make sense", "is everybody okay".
  Keep one instance where he is genuinely checking comprehension on a hard point, because that
  flags what he thinks is hard, which is exam-relevant.
- Roll call, tech fiddling, dead air.
- Student side conversations unrelated to the class. Note in the header that they were cut and
  roughly where, in one line. Never quote a private conversation into the file.
- Anything after the professor dismisses class.

## What to keep, always

- Every worked example, in full.
- Anything he says twice. Repetition is the professor telling you it is on the exam.
- Anything framed as "this will matter later" or "you should know this".
- Every date, deadline, policy, and book reference.
- His analogies and his reasons. They are the part a textbook will not give the student.

## Marking system

Use these exact markers so they are greppable later.

| Marker | Means |
|---|---|
| `[inaudible]` | audio lost, nothing recoverable |
| `[cut off]` | sentence ends mid-thought |
| `[board content, not captured]` | he wrote something; audio cannot see it and no photo covers it |
| `[corrected: "heard" -> "actual"]` | a fix worth showing |
| `[verify: ...]` | a number or claim that needs the syllabus or a photo to confirm |
| `[side conversation removed]` | unrelated student talk cut |

## Header block

Every `transcript.md` starts with this, filled in:

```markdown
# <COURSE> - <Weekday, Month DD, YYYY> - <topic in five words>

| | |
|---|---|
| Professor | |
| Source | Granola recording, <duration if known> |
| Audio quality | <one line: what survived, what did not> |
| Removed | <what was cut and roughly where> |
| Needs verifying | <numbers/claims marked [verify]> |
```

## Sectioning

Break the transcript with `##` headings that match `lesson.html` section by section, using the
same names. The two files are read side by side; misaligned headings make that painful.

## A note on the recording setup

If the transcript shows repeated dropped sentence-tails, that is microphone distance, and it is
worth one line in the report telling the student to move closer or reposition the phone. Do not put
recording advice inside `transcript.md` itself; that file is the record.
