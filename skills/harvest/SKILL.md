---
name: harvest
description: "Pull any creator's content into clean markdown your AI can read. Point it at a YouTube channel or video, a Skool community, a Substack, a subreddit, or a podcast feed, and it harvests the transcripts/posts as tidy markdown files, ready to summarize, search, or feed into a knowledge base. Use when the user types /harvest, pastes a creator URL and says get this / pull this / grab this / harvest this / rip the transcripts, or asks to ingest a channel, intake a community, or turn a video into text. Self-contained (bundled script, no running server). Do NOT use to download copyrighted media for redistribution, scrape private/paywalled content the user has no access to, or bypass a platform's auth; it pulls publicly accessible content (plus your own authed Skool via your cookie)."
---

# harvest

Give it a creator URL and it harvests the content into clean markdown your AI can actually read: titles, dates, transcripts, post bodies, one file per item.

It wraps a bundled, self-contained harvester (`scripts/harvest.py`) — no server to run, no frontend, no API keys for the public sources.

## Supported sources (auto-detected from the URL)

| Source | Give it | Pulls |
|--------|---------|-------|
| YouTube | a channel URL/`@handle`, or a single video URL | video transcripts + titles/dates |
| Skool | a community URL | posts (needs your session cookie for private communities) |
| Substack | a publication URL/subdomain | posts via the public RSS |
| Reddit | `r/<subreddit>` or a subreddit URL | top posts + top comments |
| Podcast | an RSS feed URL | episode titles + show notes/descriptions |

See `SOURCES.md` for per-source detail, auth, and limits.

## First run (one-time setup)

The harvester needs a few Python packages. If a run fails with a missing module, install them once:

```
pip install -r scripts/requirements.txt
```

(`requests`, `beautifulsoup4`, `lxml`, `yt-dlp`, `youtube-transcript-api`.)

## How to use it

The user usually just pastes a URL and says "pull this." Steps:

1. **Take the input** (a URL, an `@handle`, or `r/sub`). If it's ambiguous, ask one quick question (which source / how many items); otherwise proceed.
2. **Run the harvester:**
   ```
   python3 scripts/harvest.py "<url>" --limit <N> --out <dir>
   ```
   - Default limit is sensible (around 20); raise it if the user wants the whole channel.
   - Default output is `./harvest-out/<source-slug>/`. Use the user's folder if they name one.
   - For a private Skool community, pass `--cookie "<their session cookie>"` or set `SKOOL_COOKIE` (see `SOURCES.md`).
   - Progress prints to stderr; a JSON summary of what was written prints to stdout.
3. **Report** what landed: how many items, the folder path, and a one-line read of what's there. If the user wanted a summary or wanted it filed somewhere, do that next as a separate step (harvest just harvests).

## Output shape

One markdown file per item plus a `_meta.json`, under `harvest-out/<slug>/`. Each file leads with the title, source, date, and URL, then the transcript or body. Clean enough to feed straight into another skill, a summary, or a knowledge base.

## Honesty + limits

- Pulls **publicly accessible** content, plus your OWN Skool via your cookie. Not a paywall bypass, not for redistributing copyrighted media.
- YouTube transcripts depend on the video having captions; some won't have them (it will say so and skip).
- Platforms change their markup; if a source breaks, it's usually a layout change, not your fault. The fix lives in `scripts/harvest.py`.
- It harvests text, not video/audio files.

## Make it yours

- `scripts/harvest.py` — the engine. Add a source by adding a detector + a scraper function.
- `SOURCES.md` — what each source needs and returns.
