# Automation Blueprint: Summit Mobile Notary

Built: 2026-06-21 from the Summit Mobile Notary business-profile (FICTIONAL sample, planner v1 smoke-test)
Goal this plan serves: take on ~40% more signings per week without hiring, and stop losing evenings to admin.

## Current state, in one paragraph
A one-person mobile notary running entirely on memory, a calendar, and one spreadsheet. The work itself (driving to signings, notarizing) is fine; the business is being throttled by admin around it. Two hours every night go to manual appointment confirmations and package printing, month-end invoicing eats a full Saturday, and website leads wait up to a day for a reply and book elsewhere. Every hour of admin recovered is an hour available for another $75 to $200 signing, so admin is the binding constraint on the 40% growth goal.

## The #1 move (start here)
Replace manual scheduling and nightly confirmations with an online booking tool that sends automatic reminders.
- 30-day win: no more nightly confirmation texts (recover ~10 hours/week) and website leads can self-book instantly instead of waiting a day. Metric: nightly admin time drops from ~2 hrs to near zero, and no-shows fall.
- Why it's first: it is the highest-scoring item, it pays back immediately, and it fixes two pains at once (confirmations and lead-response lag), funding confidence for the build work that follows.

## Prioritized shortlist
| # | Workflow | Value | Effort | Build-vs-buy | Surface score |
|---|----------|-------|--------|--------------|---------------|
| 1 | Booking + automatic reminders (and self-serve lead intake) | high | low | T3 buy (owner-maintained) | 500 |
| 2 | Post-signing filing pipeline (scan, email title co, log job) | high | low-med | T1 build in Claude Code | 225 |
| 3 | Month-end invoicing from the job log | med-high | low | T1 build in Claude Code | 75 (high per-event pain) |

Held for day 61-90: loan-package prep helper (auto-sort and checklist by signing type), surface score 225, deferred only because items 1 to 3 clear the evenings and the Saturday first.

## Blueprints

### 1. Booking + automatic reminders
- Current state: requests come by email/phone, owner manually checks the calendar, replies to schedule, and texts a day-before confirmation by hand (~2 hrs/night, missed when busy, causing no-shows). Website leads wait up to a day.
- AI-assisted future state: clients (and title companies) book an open slot themselves on a branded page; the tool sends automatic SMS/email confirmations and reminders; no-shows drop and the owner stops doing nightly texts.
- Build-vs-buy call: T3 BUY. Tool: Acuity Scheduling (~$16/mo) or Setmore (free tier). Rationale: calendaring with reminders is a mature, commodity category, and the owner is non-technical and must maintain it, so a bought tool they can run beats a Claude Code build they cannot. This is the tie-breaker going to buy on purpose.
- First concrete step: set up the booking page, connect Google Calendar, turn on day-before SMS reminders, and put the booking link on the website and in the email signature.
- Integration points: Google Calendar, the website contact form (replace with the booking link), SMS.
- Human checkpoint: owner reviews each booking the morning of; can still call to reschedule edge cases.
- Data needed: existing calendar and service types. All exists today.
- Expected time saved: ~10 hrs/week, plus recovered bookings from instant lead response.
- Failure mode: a title company that insists on emailing requests. Guardrail: keep email open, manually drop those into the booking tool; do not force every client to self-book.
- Success metric: nightly admin time and weekly no-show count.
- Owner: the notary (it is a one-person shop).

### 2. Post-signing filing pipeline
- Current state: after each signing the owner scans the executed docs, emails them to the right title company, and logs the job in a spreadsheet, three separate manual steps, every signing, every day.
- AI-assisted future state: the owner drops the scanned PDF into one folder; a small tool renames it by signer and date, identifies the title company, drafts the return email with the docs attached, and appends a job-log row flagged for invoicing.
- Build-vs-buy call: T1 BUILD in Claude Code, with optional n8n glue for the email send. Rationale: this is bespoke to Summit's filing logic and clients, not an off-the-shelf product. Owned, cheap, no per-job SaaS fee.
- First concrete step: build the rename-and-log script over a watched folder; add the email draft step once the rename is reliable.
- Integration points: the scanner app's output folder, Gmail (draft, owner sends), the job-log sheet.
- Human checkpoint: owner approves each return email before it sends (notarized docs are sensitive). Never auto-send.
- Data needed: a lookup of title company to email address. Mostly in the owner's head and old emails; a half-day to assemble. FLAG: this small data step gates the build.
- Expected time saved: ~15 to 20 min per signing across scanning and logging.
- Failure mode: wrong title company match. Guardrail: human approval on the draft, plus a confidence flag when the match is uncertain.
- Success metric: minutes of post-signing admin per job.
- Owner: the notary.

### 3. Month-end invoicing
- Current state: a full Saturday at month end creating and emailing invoices from the spreadsheet.
- AI-assisted future state: a tool reads the job-log sheet, generates each invoice, and prepares the emails for one-click approval. Saturday becomes ten minutes.
- Build-vs-buy call: T1 BUILD in Claude Code. Rationale: the invoice logic is specific to Summit's fee structure and clients; reading the existing sheet and generating invoices is exactly what Claude Code does well. (If the owner later wants full books, that is a T3 buy of Wave or QuickBooks, but the invoicing pain alone does not justify it yet.)
- First concrete step: point the tool at the job-log sheet, generate one sample invoice, confirm the format with the owner.
- Integration points: the Google Sheet job log, Gmail.
- Human checkpoint: owner reviews the batch before anything sends.
- Data needed: the job log (already kept) and a fee-per-client rule. Exists, needs the rule written down once.
- Expected time saved: ~6 hours/month.
- Failure mode: a mis-billed signing. Guardrail: batch review before send; reconcile against the calendar count.
- Success metric: time-to-invoice and billing error rate.
- Owner: the notary.

## 30/60/90 sequence
- Days 1 to 30 (ship one win): stand up the booking tool with automatic reminders and put the link everywhere. Confirmations and lead lag gone. This is the #1 move, live.
- Days 31 to 60 (build and learn): build the post-signing filing pipeline, then the invoicing tool, in Claude Code. These reclaim the evenings and the Saturday. Measure admin minutes per job and time-to-invoice.
- Days 61 to 90 (validate and decide): build the loan-package prep helper, confirm the time saved is funding more signings toward the 40% goal, and decide whether to add a light CRM for the title-company relationships.

## Risks and data gaps
- The filing pipeline is gated by one small data task: assembling the title-company-to-email lookup. Scope it in week one so it does not stall the build (unscoped data work is the usual cause of slippage).
- Everything notarial stays human-approved before sending. Do not automate the send of executed documents.
- The owner is non-technical, so item 1 is deliberately a bought, owner-runnable tool; the Claude Code builds (items 2 and 3) assume the consultant maintains them on a light retainer or hands over a dead-simple trigger.

## What to do next
Greenlight item 1 this week (it is a same-day setup). Scope the title-company lookup in parallel so item 2 can start at day 31. A follow-on engagement covers building items 2 and 3 in Claude Code and the day-61 CRM decision.
