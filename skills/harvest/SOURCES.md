# SOURCES.md — what each source needs and returns

`harvest` auto-detects the source from the input. You can force one with `--type <youtube|skool|substack|reddit|podcast>`.

## YouTube
- **Input:** a channel URL, an `@handle`, a `youtube.com/...` or `youtu.be/...` video URL, or a bare handle.
- **Pulls:** for a channel, the most recent (or most popular, with `--sort popular`) videos up to `--limit`; for a single video, just that one. Each file has the title, date, URL, and the full transcript.
- **Needs:** nothing (public). Uses `yt-dlp` + `youtube-transcript-api`.
- **Limits:** a video with no captions/transcript is skipped with a note. Very large channels: raise `--limit` deliberately.

## Skool
- **Input:** a community URL (`skool.com/<community>`).
- **Pulls:** posts (title, author, date, body) up to `--limit`.
- **Needs:** for a **private** community, your logged-in **session cookie**. Pass `--cookie "<cookie>"` or set the `SKOOL_COOKIE` env var. To get it: log into Skool in your browser, open DevTools > Application > Cookies, copy the auth cookie. Public communities need nothing. If a private community is detected and no cookie is given, harvest tells you and stops (it won't crash).
- **Note:** only pull communities you're a member of. This is your own access, not a bypass.

## Substack
- **Input:** a publication URL or subdomain (`name.substack.com` or `name`).
- **Pulls:** recent posts via the public RSS feed (title, date, URL, body) up to `--limit`.
- **Needs:** nothing for public posts. Paywalled post bodies won't be in the feed.

## Reddit
- **Input:** `r/<subreddit>`, a subreddit URL, or a bare subreddit name.
- **Pulls:** top posts (with `--sort`) plus their top comments, up to `--limit`. Each file has the post, score, URL, and the comment thread.
- **Needs:** nothing (public `.json` API). Heavy use can get rate-limited; keep limits modest.

## Podcast
- **Input:** an RSS feed URL (often ends in `.rss`/`.xml`, or an anchor.fm / feed URL). Use `--type podcast` if detection misses it.
- **Pulls:** episodes (title, date, URL, show notes/description) up to `--limit`.
- **Needs:** nothing. This pulls episode **text** (titles + notes), not the audio.

## Common flags

```
--limit N        how many items (default ~20)
--out DIR        output folder (default ./harvest-out/<slug>/)
--sort newest|popular   ordering where the source supports it
--type SOURCE    force the source type instead of auto-detecting
--cookie STR     Skool session cookie (or set SKOOL_COOKIE)
```
