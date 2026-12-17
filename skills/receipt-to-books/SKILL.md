---
name: receipt-to-books
description: "Turn a folder of receipt and invoice images or PDFs into clean bookkeeping. Reads each receipt, extracts vendor, date, total, tax, and payment method, categorizes it into IRS Schedule C expense buckets, and writes a single tidy CSV plus a short note for the accountant. Use when the user types /receipt-to-books, asks to do bookkeeping, categorize expenses, process receipts, or prep for taxes from a pile of receipt files, or says things like 'do my books for this folder', 'categorize these receipts', 'turn these receipts into a spreadsheet'. Use it even when they do not name the skill but point at a folder of receipts or invoices wanting them organized for taxes or an accountant. Do NOT use to file taxes or give legal/tax advice; this prepares data for a human bookkeeper or accountant."
---

# receipt-to-books

A whole month of receipts to a clean, categorized CSV in one run.

## Input

A folder of receipt or invoice files: photos (.jpg/.png/.heic), scans, or PDFs. The user points at the folder.

## Steps

1. List the files in the target folder. For each receipt file, use the Read tool to view the image or PDF.
2. Extract these fields per receipt:
   - `date` (YYYY-MM-DD)
   - `vendor`
   - `total` (number, no currency symbol)
   - `tax` (number, blank if not shown)
   - `payment_method` (card last 4, cash, etc. if visible)
   - `category` (from `CATEGORIES.md`, the Schedule C buckets)
   - `notes` (anything unclear, or "split: see note")
   - `source_file` (the filename)
3. If a receipt is ambiguous or unreadable, do not guess the total. Mark `category` as `REVIEW` and write what is unclear in `notes`.
4. Write one CSV: `books-<YYYY-MM>.csv` with a header row and one row per receipt.
5. Write `accountant-note.md`: total spend, per-category subtotals, count of `REVIEW` rows the human must check, and any receipts that looked like personal (not business) spend.

## Rules

- Never invent a number you cannot read. A blank flagged for review beats a wrong total in the books.
- Keep personal and business separate. Flag anything that looks personal rather than filing it as a deduction.
- This prepares data. It does not file anything or give tax advice. Say so in the note.

## On-camera demo (for the daily short)

1. Show a messy folder of 8-10 receipt photos.
2. One prompt: "do my books for this folder".
3. Speed up the read pass. Punch in when the CSV appears.
4. Payoff: open the CSV, categorized and totaled, plus the accountant note. "A month of bookkeeping in one prompt."
