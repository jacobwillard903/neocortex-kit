# harvest

A Claude Code skill that pulls any creator's content into clean markdown your AI can read. Point it at a YouTube channel or video, a Skool community, a Substack, a subreddit, or a podcast feed, and it harvests the transcripts and posts as tidy markdown files, ready to summarize, search, or drop into a knowledge base.

One command, any source, clean text out.

## What it pulls

| Paste this | You get |
|------------|---------|
| a YouTube channel or video | transcripts + titles/dates |
| a Skool community | posts (your own communities, via your session cookie) |
| a Substack | posts via public RSS |
| `r/<subreddit>` | top posts + top comments |
| a podcast RSS feed | episode titles + show notes |

## Install

```bash
cp -r harvest ~/.claude/skills/harvest
pip install -r ~/.claude/skills/harvest/scripts/requirements.txt
```

Then just paste a link:

> /harvest  → then "pull this channel: https://youtube.com/@someone"

or simply paste a creator URL and say "grab this."

## Output

One markdown file per item (title, source, date, URL, then the transcript or body) plus a `_meta.json`, under `harvest-out/<source>/`. Clean enough to feed straight into another skill or a summary.

## Honest about it

It pulls **publicly accessible** content, plus your **own** Skool communities via your cookie. It is not a paywall bypass and not for redistributing copyrighted media. It harvests text, not video or audio files. YouTube transcripts depend on the video having captions.

## Make it yours

- `scripts/harvest.py` — the engine. Add a source with a detector + a scraper function.
- `SOURCES.md` — what each source needs and returns.

It is free. Take it.
