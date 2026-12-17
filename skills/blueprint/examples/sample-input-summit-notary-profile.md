# Sample input: condensed business-profile (FICTIONAL)

This is a condensed, fictional `offload` business-profile used to smoke-test the planner. "Summit Mobile Notary" is invented (notary domain, to mirror the kind of business the planner will see), NOT real PDQ data. In a real run the planner reads the full multi-file `business-profile/` folder; this single file stands in for the load-bearing parts.

## 00-summary (condensed)
Summit Mobile Notary is a one-person mobile notary and loan-signing service. Revenue is per-signing fees ($75 to $200) from two sources: title/escrow companies (repeat, ~70% of volume) and walk-in individuals booking online (~30%). Goal over the next 6 months: take on ~40% more signings per week without hiring, and stop losing evenings to admin.

## 05/06 ops and daily workflow (condensed)
A typical signing: (1) request comes in by email or phone, (2) owner checks the calendar and replies to schedule, (3) owner manually texts a confirmation the day before, (4) owner downloads the loan package PDF, prints it, sorts by signing type, (5) drives to the signer, (6) after signing, scans the executed docs, (7) uploads/emails them back to the title company, (8) drives originals to a FedEx dropbox, (9) logs the job in a spreadsheet, (10) at month end, creates and emails invoices from the spreadsheet.

Pain points the owner named: "I spend two hours every night confirming tomorrow's appointments and printing packages." Confirmations are missed when busy, causing no-shows. Invoicing at month end takes a full Saturday. New website leads sometimes wait a day for a reply and book elsewhere.

## 07 tools and stack (condensed)
- Google Calendar (manual entry).
- Gmail (all client comms).
- A Google Sheet (job log + invoice source).
- Phone/SMS (manual confirmations).
- A basic website with a contact form that emails the owner.
- A home printer and a scanner app.
No CRM, no booking tool, no automation. Everything is the owner's memory plus the sheet.

## automation-opportunities (the seed list offload already flagged)
1. Nightly appointment confirmations (manual texts, ~2 hrs/night, missed when busy -> no-shows).
2. Month-end invoicing (a full Saturday from the spreadsheet).
3. Website lead response lag (sometimes a day; loses bookings).
4. Loan-package prep (download, print, sort by type, manual every time).
5. Post-signing filing (scan, email title co, log the job, three separate manual steps).
