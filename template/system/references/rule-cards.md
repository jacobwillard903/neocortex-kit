# Rule cards

The rules your agent gets handed with the task, at the moment they fit. A prompt hook (the memory
setup step turns it on) reads this file on every prompt. When one of a row's trigger words starts a
word in the prompt, or in the last few turns of the chat, the rule after the bar rides along with the
prompt as "Rules for this task: ...". At most 4 rules a prompt; rows higher up win.

One rule per line: `- kw: word, two words | the rule, short. (system/references/working-rules/<file>.md)`

- A trigger word matches at the start of a word: "calendar" also hits "calendars"; "ui" does not hit "build".
- Keep each card to one or two sentences and point at its full rule file.
- A correction you give your agent twice belongs here: the rule file holds the why, the card makes sure it is read.
- Lines that do not start with `- kw:` (like these) are ignored.

- kw: remember, remember this, rule, rules, lesson, lessons, correction, told you, write it down, file it, file this, note this, next time | Filing: a correction about how to work goes to `system/references/working-rules/` as one file whose name says the rule, plus one line in that folder's `README.md`; if it should fire on a task's words, add a card here too. A fact goes to the owning area's `knowledge/YYYY-MM-DD-topic.md`. Never into the agent app's own memory. (system/references/working-rules/README.md)
- kw: send it, send the, send a, send this, email him, email her, email them, text him, text her, text them, message him, message her, reply to, dm | Outbound: never send a message, email, text or post to any person without a yes in this chat for that exact message; show the draft and wait. (system/references/working-rules/README.md)
