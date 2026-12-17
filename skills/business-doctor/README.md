# Business Doctor

A sharp outside growth consultant in a skill. Point it at a folder for one company and it surveys the whole business from a bird's-eye view, finds the single biggest constraint throttling growth, and writes you a dated note: what's going wrong, where the gaps are, where you're wasting your time, and the one thing to fix first. It thinks like Acquisition.com / Alex Hormozi.

It doesn't just diagnose. Each note ends with a queue of concrete fixes it can make for you as files in the folder (draft the cold-outreach sequence, write the pricing doc, turn a vague plan into a dated one). You approve them and it writes them.

Built to run nightly. It reads its own prior notes, so it remembers what it told you and calls out what you didn't act on, instead of saying the same thing every morning.

## How to use it

Diagnose:
```
/business-doctor                          # diagnoses the current folder
/business-doctor /path/to/my-company      # diagnoses that folder
```
Or just ask: "diagnose my business," "where am I going wrong / where are the gaps," "audit this business for growth." It writes one markdown note, `YYYY-MM-DD-business-doctor.md`, into a `reviews/` folder inside the target.

Apply the fixes (after a diagnosis exists):
```
/business-doctor apply                    # walk the proposed changes, approve each
/business-doctor apply auto               # apply all (autopilot, no prompts)
```
Or just ask: "apply the fixes," "approve those changes." It reads the latest note's queue and, for each fix you approve, writes the file. It marks each change applied or skipped in the note so the next run knows what got done.

**The propose-at-night / approve-on-review split:** the nightly run only ever *proposes* (no one's awake to approve at 3am). You approve the next day. To skip the prompts on your own businesses, drop a file `reviews/business-doctor.config` containing `autopilot: true`.

### Safety boundary

It only ever writes files **inside the target folder.** It never touches live systems (CRM, email, ad accounts, sites), never sends or posts anything, and never deletes your files. When a fix is an outside-world action ("send the outreach"), it drafts the artifact into a file for a human to send. Safe to hand to a stranger to run on their own business.

## The one thing that makes it work

Feed the folder real artifacts. The richer the folder, the sharper the diagnosis. Put in:
- what you sell, to whom, and the promise (the offer)
- pricing
- your customer/client list, testimonials
- your numbers (revenue, costs, churn, CAC, leads) -- even a rough spreadsheet
- where leads come from (channels, marketing)
- your plans, goals, and what you tried and what happened

A folder with nothing in it gets an honest "there's nothing here to diagnose yet, add these things" -- which is still useful.

**One business = one folder.** If you run several, give each its own folder.

## Run it nightly

Schedule a headless run, e.g.:
```
run diagnose on /path/to/my-company and write the note to /path/to/my-company/reviews
```
It won't ask questions, won't prompt for approval, and finishes by printing the path of the note it wrote. If the folder barely changed since last time, it writes a short "no material change, N items still open" instead of repeating itself.

## What's inside

- `SKILL.md` -- the consultant's instructions and the note format.
- `references/frameworks.md` -- the diagnostic toolkit: Theory of Constraints, Hormozi's Four Constraints, the Value Equation, Core Four + Rule of 100, unit-economics benchmarks (LTV:CAC, CAC payback, client-financed acquisition, funnel benchmarks), EOS/Traction execution checks, and the owner's-time leverage ladder.
- `references/survey.md` -- how it surveys a business folder fast and handles sparse vs rich folders.
- `scripts/survey.sh` -- a read-only snapshot (file inventory, which business artifacts are present vs absent, what changed, prior notes) to bootstrap the survey.

Diagnosis is read-only (it only writes the one review note). The only time it changes other files is apply mode, on your approval, and always inside the target folder.
