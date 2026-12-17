# receipt-to-books

A Claude Code skill that turns a folder of receipt photos and PDFs into a clean, categorized bookkeeping CSV plus a note for your accountant. One prompt.

It reads each receipt, pulls vendor / date / total / tax / payment method, sorts it into IRS Schedule C buckets, and never invents a number it cannot read (those get flagged for review instead).

## Install

```
cp -r receipt-to-books ~/.claude/skills/
```

Then point it at a folder: "do my books for ~/Desktop/receipts-may".

## Output

- `books-YYYY-MM.csv` one row per receipt, categorized
- `accountant-note.md` totals, per-category subtotals, and a list of rows the human needs to check

## What it will not do

File your taxes or give tax advice. It prepares clean data for a bookkeeper or accountant. Anything unclear or possibly personal gets flagged, not guessed.

## Make it yours

Edit `CATEGORIES.md` to match how your accountant wants expenses bucketed.

It is free. Take it.
