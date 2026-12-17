#!/usr/bin/env python3
"""
harvest/harvest.py — a self-contained content harvester CLI.

Downloads creator content from one of five sources and writes it to disk as
clean per-item markdown files (plus a _meta.json), one folder per source.

Usage:
    python3 harvest.py <url-or-handle> [--limit N] [--out DIR] [--sort newest|popular] [options]

Sources (auto-detected from the input, override with --type):
    youtube   youtube.com / youtu.be / @handle      (yt-dlp + youtube-transcript-api)
    reddit    reddit.com/r/... or "r/subreddit"      (public .json API)
    substack  *.substack.com or a substack URL       (RSS + article scrape)
    podcast   a feed/.xml/.rss/anchor.fm URL          (RSS, Podcast 2.0 transcripts)
    skool     skool.com/<community>                   (Next.js __NEXT_DATA__ / build id)

Skool private communities need a session cookie: pass --cookie "<cookie>" or set
the SKOOL_COOKIE environment variable. Without it, private communities exit non-zero
with a clear message.

Progress is printed to stderr. On success, a JSON summary of everything written
(a list of {title, source, file, url}) is printed to stdout.

Third-party deps (see requirements.txt): requests, beautifulsoup4, lxml,
yt-dlp, youtube-transcript-api. Heavy deps are imported lazily inside the
scrapers so --help works without them installed.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
NS_ITUNES = "http://www.itunes.com/dtds/podcast-1.0.dtd"
NS_CONTENT = "http://purl.org/rss/1.0/modules/content/"
NS_PODCAST = "https://podcastindex.org/namespace/1.0"


def log(msg: str) -> None:
    """Progress to stderr (replaces the FastAPI push() calls)."""
    print(msg, file=sys.stderr, flush=True)


class HarvestError(Exception):
    """Raised for clean, user-facing failures (no traceback dumped)."""


# ── Helpers ──────────────────────────────────────────────────────────────

def slugify(text: str) -> str:
    text = re.sub(r"[^\w\s-]", "", text.lower())
    return re.sub(r"[-\s]+", "-", text).strip("-")[:80]


def write_meta(out_dir: Path, source: str, name: str) -> None:
    (out_dir / "_meta.json").write_text(
        json.dumps({"source": source, "name": name, "pulled": datetime.now().strftime("%Y-%m-%d")}),
        encoding="utf-8",
    )


def strip_html(text: str) -> str:
    if not text or "<" not in text:
        return text or ""
    from bs4 import BeautifulSoup
    return BeautifulSoup(text, "html.parser").get_text(separator="\n").strip()


def extract_next_data(html: str) -> dict | None:
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.DOTALL)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except Exception:
        return None


def get_build_id(html: str) -> str | None:
    nd = extract_next_data(html)
    if nd:
        return nd.get("buildId")
    m = re.search(r'"buildId"\s*:\s*"([^"]+)"', html)
    return m.group(1) if m else None


def parse_rss_date(s: str) -> str:
    try:
        return parsedate_to_datetime(s).strftime("%Y-%m-%d")
    except Exception:
        return s[:10] if s else "Unknown"


# ── YouTube ──────────────────────────────────────────────────────────────

def build_channel_url(query: str, sort: str) -> str:
    query = query.strip()
    if "youtube.com" in query or "youtu.be" in query:
        base = query.rstrip("/")
        if "/videos" not in base:
            base += "/videos"
        if sort == "popular" and "sort=" not in base:
            sep = "&" if "?" in base else "?"
            base += f"{sep}view=0&sort=p"
        return base
    handle = query.lstrip("@").replace(" ", "")
    suffix = "?view=0&sort=p" if sort == "popular" else ""
    return f"https://www.youtube.com/@{handle}/videos{suffix}"


def scrape_youtube(query: str, limit: int, sort: str, out_root: Path) -> list[dict]:
    import yt_dlp
    from youtube_transcript_api import YouTubeTranscriptApi

    # Single video mode
    single_m = re.search(r"(?:watch\?v=|youtu\.be/)([A-Za-z0-9_-]{11})", query)
    if single_m:
        vid_id = single_m.group(1)
        log(f"Single video: {vid_id}")
        ydl_opts = {"quiet": True, "no_warnings": True}
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"https://www.youtube.com/watch?v={vid_id}", download=False) or {}
        title = info.get("title") or "Untitled"
        channel = info.get("channel") or info.get("uploader") or "unknown"
        channel_slug = slugify(channel)
        out_dir = out_root / channel_slug
        out_dir.mkdir(parents=True, exist_ok=True)
        write_meta(out_dir, "youtube", channel)

        log(f"Fetching transcript: {title}")
        api = YouTubeTranscriptApi()
        segs = api.fetch(vid_id)
        transcript = " ".join(s.text for s in segs)

        raw_date = info.get("upload_date") or ""
        pub_date = f"{raw_date[:4]}-{raw_date[4:6]}-{raw_date[6:]}" if len(raw_date) == 8 else raw_date or "Unknown"
        views = info.get("view_count")
        duration = info.get("duration_string") or str(info.get("duration", "N/A"))
        rank = len(list(out_dir.glob("*.md"))) + 1
        fname = f"{rank:03d}-{slugify(title)[:55]}.md"
        vid_url = f"https://www.youtube.com/watch?v={vid_id}"
        (out_dir / fname).write_text(
            f"# {title}\n\n"
            f"**Channel:** {channel}  \n"
            f"**URL:** {vid_url}  \n"
            f"**Published:** {pub_date}  \n"
            f"**Views:** {f'{views:,}' if views else 'N/A'}  \n"
            f"**Duration:** {duration}  \n"
            f"**Pulled:** {datetime.now().strftime('%Y-%m-%d')}  \n"
            f"\n---\n\n## Transcript\n\n{transcript}\n",
            encoding="utf-8",
        )
        log(f"Done. Saved: {fname}")
        return [{"title": title, "source": "youtube", "file": str(out_dir / fname), "url": vid_url}]

    # Channel mode
    url = build_channel_url(query, sort)
    log(f"Connecting: {url}")

    ydl_opts = {
        "quiet": True, "no_warnings": True,
        "extract_flat": True,
        "playlist_items": f"1:{limit}",
        "ignoreerrors": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)

    if not info or not info.get("entries"):
        raise HarvestError("Channel not found. Try pasting the full YouTube channel URL.")

    entries = [e for e in (info.get("entries") or []) if e][:limit]
    channel_name = info.get("channel") or info.get("uploader") or query
    channel_slug = slugify(channel_name)
    log(f"Channel: {channel_name} — {len(entries)} videos queued")

    out_dir = out_root / channel_slug
    out_dir.mkdir(parents=True, exist_ok=True)
    write_meta(out_dir, "youtube", channel_name)

    existing_slugs = {f.stem[4:] for f in out_dir.glob("???.md") if len(f.stem) > 4}

    api_yt = YouTubeTranscriptApi()
    saved: list[dict] = []
    skipped = 0

    for i, entry in enumerate(entries, 1):
        vid_id = entry.get("id") or ""
        title = entry.get("title") or "Untitled"
        vid_url = f"https://www.youtube.com/watch?v={vid_id}"
        title_slug = slugify(title)[:55]

        if title_slug in existing_slugs:
            skipped += 1
            log(f"[{i}/{len(entries)}] Skip (exists): {title[:60]}")
            continue

        log(f"[{i}/{len(entries)}] {title[:70]}")

        try:
            segs = api_yt.fetch(vid_id)
            transcript = " ".join(s.text for s in segs)

            raw_date = entry.get("upload_date") or ""
            pub_date = (
                f"{raw_date[:4]}-{raw_date[4:6]}-{raw_date[6:]}"
                if len(raw_date) == 8 else raw_date or "Unknown"
            )
            views = entry.get("view_count")
            duration = entry.get("duration_string") or entry.get("duration") or "N/A"

            fname = f"{i:03d}-{title_slug}.md"
            (out_dir / fname).write_text(
                f"# {title}\n\n"
                f"**Channel:** {channel_name}  \n"
                f"**URL:** {vid_url}  \n"
                f"**Published:** {pub_date}  \n"
                f"**Views:** {f'{views:,}' if views else 'N/A'}  \n"
                f"**Duration:** {duration}  \n"
                f"**Rank:** #{i} (by {sort})  \n"
                f"**Pulled:** {datetime.now().strftime('%Y-%m-%d')}  \n"
                f"\n---\n\n## Transcript\n\n{transcript}\n",
                encoding="utf-8",
            )
            existing_slugs.add(title_slug)
            saved.append({"title": title, "source": "youtube", "file": str(out_dir / fname), "url": vid_url})
            log(f"Saved: {fname}")
        except Exception:
            log(f"No transcript: {title[:55]}")

        time.sleep(0.4)

    msg = f"Done. {len(saved)} of {len(entries)} transcripts saved."
    if skipped:
        msg += f" ({skipped} already existed, skipped)"
    log(msg)
    return saved


# ── Skool ────────────────────────────────────────────────────────────────

def _skool_headers(cookies: str | None, accept: str = "text/html") -> dict:
    h = {
        "User-Agent": UA,
        "Accept": accept,
        "Accept-Language": "en-US,en;q=0.9",
        "Origin": "https://www.skool.com",
        "Referer": "https://www.skool.com/",
    }
    if cookies:
        h["Cookie"] = cookies
    return h


def skool_get(url: str, cookies: str | None = None):
    import requests
    return requests.get(url, headers=_skool_headers(cookies), timeout=25)


def skool_next(url: str, cookies: str | None = None):
    import requests
    return requests.get(url, headers=_skool_headers(cookies, "application/json"), timeout=25)


def parse_posts(page_props: dict) -> list[dict]:
    for key in ["posts", "items", "feed", "data", "collection"]:
        val = page_props.get(key)
        if isinstance(val, list) and val:
            return [p for p in val if isinstance(p, dict)]
        if isinstance(val, dict):
            for sub in ["items", "data", "posts"]:
                arr = val.get(sub)
                if isinstance(arr, list) and arr:
                    return [p for p in arr if isinstance(p, dict)]
    return []


def normalize_post(post: dict, community_slug: str) -> dict:
    meta = post.get("metadata") or {}
    user = post.get("user") or post.get("author") or {}
    title = meta.get("title") or post.get("title") or "Untitled"
    content = strip_html(
        meta.get("content") or post.get("content") or post.get("body") or meta.get("text") or ""
    )
    author = user.get("name") or user.get("displayName") or user.get("fullName") or "Unknown"
    created_at = post.get("createdAt") or post.get("created_at") or post.get("publishedAt") or ""
    slug = post.get("name") or post.get("slug") or post.get("id") or ""
    return {
        "title": title, "content": content, "author": author,
        "date": created_at[:10] if created_at and len(created_at) >= 10 else created_at,
        "likes": post.get("likeCount") or post.get("likes") or 0,
        "comments": post.get("totalComments") or post.get("commentCount") or 0,
        "slug": slug,
        "url": f"https://www.skool.com/{community_slug}/{slug}" if slug else f"https://www.skool.com/{community_slug}",
    }


def fetch_page_props(build_id: str | None, slug: str, path: str, params: dict, cookies: str | None) -> dict:
    if build_id:
        qs = "&".join(f"{k}={v}" for k, v in params.items())
        url = f"https://www.skool.com/_next/data/{build_id}/{path}.json?{qs}"
        r = skool_next(url, cookies)
        if r.status_code == 200:
            try:
                return r.json().get("pageProps", {})
            except Exception:
                pass
    qs = "&".join(f"{k}={v}" for k, v in params.items())
    r2 = skool_get(f"https://www.skool.com/{path}?{qs}", cookies)
    if r2.status_code == 200:
        nd = extract_next_data(r2.text)
        if nd:
            return nd.get("props", {}).get("pageProps", {})
    return {}


def scrape_skool(community_input: str, cookies: str | None, out_root: Path,
                 include_posts: bool = True, include_classroom: bool = True,
                 keyword: str = "") -> list[dict]:
    slug = re.sub(r"https?://(www\.)?skool\.com/", "", community_input.strip().strip("/"))
    slug = slug.split("?")[0].split("/")[0].strip()
    if not slug:
        raise HarvestError("Invalid community URL or slug.")

    out_dir = out_root / slug
    out_dir.mkdir(parents=True, exist_ok=True)

    log(f"Connecting to skool.com/{slug} ({'authenticated' if cookies else 'public'})")

    r = skool_get(f"https://www.skool.com/{slug}", cookies)
    if r.status_code == 403:
        raise HarvestError(
            "Access denied (403). This community needs a Skool session cookie.\n"
            "Pass --cookie \"<cookie>\" or set the SKOOL_COOKIE environment variable."
        )
    if r.status_code == 404:
        raise HarvestError(f"Community '{slug}' not found (404).")
    if r.status_code != 200:
        raise HarvestError(f"HTTP {r.status_code} fetching skool.com/{slug}")

    build_id = get_build_id(r.text)
    nd = extract_next_data(r.text)
    community_name = slug
    if nd:
        pp = nd.get("props", {}).get("pageProps", {})
        group = pp.get("group") or pp.get("community") or {}
        if isinstance(group, dict):
            community_name = group.get("name") or group.get("title") or slug

    write_meta(out_dir, "skool", community_name)
    log(f"Community: {community_name}")

    saved: list[dict] = []

    if include_posts:
        log("Pulling community posts...")
        posts_dir = out_dir / "posts"
        posts_dir.mkdir(exist_ok=True)

        total_saved = 0
        page = 1
        consecutive_empty = 0

        while True:
            page_props = fetch_page_props(
                build_id, slug, slug,
                {"group": slug, "p": str(page), "s": "newest"},
                cookies,
            )
            posts = parse_posts(page_props)

            if not posts:
                consecutive_empty += 1
                if consecutive_empty >= 2 or page > 1:
                    log(f"No more posts after page {page - 1}")
                    break
                page += 1
                time.sleep(0.7)
                continue

            consecutive_empty = 0
            log(f"Page {page}: {len(posts)} posts")

            for post in posts:
                p = normalize_post(post, slug)
                if keyword and keyword.lower() not in (p["title"] + " " + p["content"]).lower():
                    continue
                total_saved += 1
                fname = f"{total_saved:04d}-{slugify(p['title'])[:50]}.md"
                (posts_dir / fname).write_text(
                    f"# {p['title']}\n\n"
                    f"**Author:** {p['author']}  \n"
                    f"**Community:** {community_name}  \n"
                    f"**URL:** {p['url']}  \n"
                    f"**Posted:** {p['date']}  \n"
                    f"**Likes:** {p['likes']}  \n"
                    f"**Comments:** {p['comments']}  \n"
                    f"\n---\n\n{p['content']}\n",
                    encoding="utf-8",
                )
                saved.append({"title": p["title"], "source": "skool", "file": str(posts_dir / fname), "url": p["url"]})

            log(f"{total_saved} posts saved so far")
            page += 1
            time.sleep(0.7)
            if len(posts) < 10:
                break

        log(f"Posts complete: {total_saved} saved")

    if include_classroom:
        log("Pulling classroom...")
        classroom_dir = out_dir / "classroom"
        classroom_dir.mkdir(exist_ok=True)

        c_props = fetch_page_props(build_id, slug, f"{slug}/classroom", {"group": slug}, cookies)
        courses = []
        for key in ["classroom", "courses", "modules", "items"]:
            val = c_props.get(key)
            if isinstance(val, list) and val:
                courses = [c for c in val if isinstance(c, dict)]
                break
        group_obj = c_props.get("group") or {}
        if isinstance(group_obj, dict) and not courses:
            for key in ["courses", "classroom"]:
                val = group_obj.get(key)
                if isinstance(val, list) and val:
                    courses = [c for c in val if isinstance(c, dict)]
                    break

        if not courses:
            log("No courses found")
        else:
            log(f"Found {len(courses)} courses")

        lesson_count = 0
        for ci, course in enumerate(courses, 1):
            course_name = course.get("title") or course.get("name") or f"course-{ci}"
            course_slug_raw = course.get("slug") or course.get("name") or slugify(course_name)
            course_dir = classroom_dir / slugify(str(course_slug_raw))
            course_dir.mkdir(exist_ok=True)
            log(f"Course [{ci}/{len(courses)}]: {course_name}")

            l_props = fetch_page_props(
                build_id, slug, f"{slug}/classroom/{course_slug_raw}",
                {"group": slug, "course": str(course_slug_raw)},
                cookies,
            )
            lessons = []
            for key in ["modules", "lessons", "items"]:
                val = l_props.get(key)
                if isinstance(val, list) and val:
                    lessons = [l for l in val if isinstance(l, dict)]
                    break
            course_obj = l_props.get("course") or {}
            if isinstance(course_obj, dict) and not lessons:
                for key in ["modules", "lessons", "items"]:
                    val = course_obj.get(key)
                    if isinstance(val, list) and val:
                        lessons = [l for l in val if isinstance(l, dict)]
                        break

            for mi, lesson in enumerate(lessons, 1):
                title = lesson.get("title") or lesson.get("name") or f"lesson-{mi}"
                content = strip_html(lesson.get("content") or lesson.get("body") or lesson.get("description") or "")
                if keyword and keyword.lower() not in (title + " " + content).lower():
                    continue
                lesson_count += 1
                fname = f"{mi:03d}-{slugify(title)[:50]}.md"
                (course_dir / fname).write_text(
                    f"# {title}\n\n"
                    f"**Course:** {course_name}  \n"
                    f"**Community:** {community_name}  \n"
                    f"\n---\n\n{content}\n",
                    encoding="utf-8",
                )
                saved.append({
                    "title": title, "source": "skool",
                    "file": str(course_dir / fname),
                    "url": f"https://www.skool.com/{slug}/classroom/{course_slug_raw}",
                })

            time.sleep(0.5)

        log(f"Classroom complete: {lesson_count} lessons saved")

    log(f"Done. {len(saved)} items saved to {out_dir}/")
    return saved


# ── Substack ─────────────────────────────────────────────────────────────

def scrape_substack(input_url: str, limit: int, out_root: Path) -> list[dict]:
    import requests
    from bs4 import BeautifulSoup

    url = input_url.strip()
    if not url.startswith("http"):
        url = f"https://{url}.substack.com" if "." not in url else f"https://{url}"
    base_url = re.sub(r"/feed/?$", "", url.rstrip("/"))
    feed_url = f"{base_url}/feed"

    log(f"Fetching: {feed_url}")
    r = requests.get(feed_url, headers={"User-Agent": UA}, timeout=30, allow_redirects=True)
    if r.status_code != 200:
        raise HarvestError(f"HTTP {r.status_code}. Check the Substack URL.")

    root = ET.fromstring(r.content)
    channel = root.find("channel")
    if channel is None:
        raise HarvestError("Not a valid RSS feed")

    pub_name = channel.findtext("title") or input_url
    slug = slugify(pub_name)
    log(f"Publication: {pub_name}")

    items = channel.findall("item")[:limit]
    log(f"{len(items)} posts in feed")

    out_dir = out_root / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    write_meta(out_dir, "substack", pub_name)

    saved = []
    for i, item in enumerate(items, 1):
        title = item.findtext("title") or "Untitled"
        link = item.findtext("link") or ""
        pub_date = parse_rss_date(item.findtext("pubDate") or "")
        log(f"[{i}/{len(items)}] {title[:70]}")

        content = ""
        if link:
            try:
                ar = requests.get(link, headers={"User-Agent": UA}, timeout=20)
                if ar.status_code == 200:
                    nd = extract_next_data(ar.text)
                    if nd:
                        post = nd.get("props", {}).get("pageProps", {}).get("post") or {}
                        body_html = post.get("body_html") or post.get("bodyHtml") or ""
                        if body_html:
                            content = strip_html(body_html)
                    if not content:
                        soup = BeautifulSoup(ar.text, "lxml")
                        for sel in ["article", ".post-content", ".body-markup", "[class*='body']"]:
                            el = soup.select_one(sel)
                            if el and len(el.get_text()) > 200:
                                content = el.get_text(separator="\n").strip()
                                break
            except Exception:
                pass

        if not content:
            content = strip_html(item.findtext("description") or "")

        fname = f"{i:03d}-{slugify(title)[:55]}.md"
        (out_dir / fname).write_text(
            f"# {title}\n\n"
            f"**Publication:** {pub_name}  \n"
            f"**URL:** {link}  \n"
            f"**Published:** {pub_date}  \n"
            f"**Pulled:** {datetime.now().strftime('%Y-%m-%d')}  \n"
            f"\n---\n\n{content}\n",
            encoding="utf-8",
        )
        saved.append({"title": title, "source": "substack", "file": str(out_dir / fname), "url": link})
        log(f"Saved: {fname}")
        time.sleep(0.5)

    log(f"Done. {len(saved)} posts saved from {pub_name}.")
    return saved


# ── Reddit ───────────────────────────────────────────────────────────────

def scrape_reddit(subreddit_input: str, sort: str, limit: int, out_root: Path,
                  time_range: str = "all", include_comments: bool = True) -> list[dict]:
    import requests

    sub = re.sub(r"https?://(www\.)?reddit\.com/r/", "", subreddit_input.strip().rstrip("/"))
    sub = re.sub(r"^r/", "", sub).split("/")[0].split("?")[0].strip()
    if not sub:
        raise HarvestError("Invalid subreddit")

    log(f"Pulling r/{sub} — {sort}/{time_range}")
    headers = {"User-Agent": "harvest/1.0 content-harvester", "Accept": "application/json"}

    out_dir = out_root / f"r-{sub}"
    out_dir.mkdir(parents=True, exist_ok=True)
    write_meta(out_dir, "reddit", f"r/{sub}")

    saved = []
    after = None
    total = 0

    while total < limit:
        params: dict = {"limit": min(100, limit - total), "t": time_range}
        if after:
            params["after"] = after

        r = requests.get(
            f"https://www.reddit.com/r/{sub}/{sort}.json",
            headers=headers, params=params, timeout=25,
        )

        if r.status_code == 429:
            log("Rate limited — waiting 6s...")
            time.sleep(6)
            continue
        if r.status_code != 200:
            if total == 0:
                raise HarvestError(f"HTTP {r.status_code} from Reddit for r/{sub}")
            log(f"HTTP {r.status_code} from Reddit")
            break

        data = r.json()
        posts = data.get("data", {}).get("children", [])
        after = data.get("data", {}).get("after")

        if not posts:
            log("No more posts")
            break

        log(f"Batch of {len(posts)} posts")

        for pw in posts:
            post = pw.get("data", {})
            if post.get("stickied"):
                continue

            title = post.get("title") or "Untitled"
            selftext = (post.get("selftext") or "").strip()
            if not selftext or selftext in ("[deleted]", "[removed]"):
                continue

            score = post.get("score") or 0
            num_comments = post.get("num_comments") or 0
            permalink = f"https://www.reddit.com{post.get('permalink', '')}"
            author = post.get("author") or "unknown"
            created = post.get("created_utc")
            date_str = (
                datetime.fromtimestamp(created, tz=timezone.utc).strftime("%Y-%m-%d")
                if created else "Unknown"
            )
            post_id = post.get("id") or ""
            flair = post.get("link_flair_text") or ""

            comments_text = ""
            if include_comments and post_id:
                try:
                    cr = requests.get(
                        f"https://www.reddit.com/r/{sub}/comments/{post_id}.json",
                        headers=headers, params={"limit": 10, "sort": "best"}, timeout=20,
                    )
                    if cr.status_code == 200:
                        cdata = cr.json()
                        children = cdata[1].get("data", {}).get("children", []) if len(cdata) > 1 else []
                        top = []
                        for c in children[:8]:
                            cd = c.get("data", {})
                            body = cd.get("body", "")
                            if body and body not in ("[deleted]", "[removed]") and len(body) > 30:
                                top.append(f"**u/{cd.get('author', '?')}** ({cd.get('score', 0)} pts):\n{body}")
                        comments_text = "\n\n---\n\n".join(top[:5])
                    time.sleep(0.4)
                except Exception:
                    pass

            total += 1
            fname = f"{total:04d}-{slugify(title)[:50]}.md"
            md = (
                f"# {title}\n\n"
                f"**Subreddit:** r/{sub}  \n"
                f"**Author:** u/{author}  \n"
                f"**Posted:** {date_str}  \n"
                f"**Score:** {score:,}  \n"
                f"**Comments:** {num_comments:,}  \n"
                + (f"**Flair:** {flair}  \n" if flair else "") +
                f"**URL:** {permalink}  \n"
                f"\n---\n\n{selftext}\n"
            )
            if comments_text:
                md += f"\n## Top Comments\n\n{comments_text}\n"

            (out_dir / fname).write_text(md, encoding="utf-8")
            saved.append({"title": title, "source": "reddit", "file": str(out_dir / fname), "url": permalink})
            log(f"[{total}] {title[:55]}")
            time.sleep(0.35)

            if total >= limit:
                break

        if not after:
            break

    log(f"Done. {len(saved)} posts saved from r/{sub}.")
    return saved


# ── Podcast ──────────────────────────────────────────────────────────────

def scrape_podcast(feed_url: str, limit: int, out_root: Path) -> list[dict]:
    import requests

    log(f"Fetching feed: {feed_url}")
    r = requests.get(feed_url, headers={"User-Agent": UA}, timeout=30, allow_redirects=True)
    if r.status_code != 200:
        raise HarvestError(f"HTTP {r.status_code} fetching {feed_url}")

    root = ET.fromstring(r.content)
    channel = root.find("channel")
    if channel is None:
        raise HarvestError("Not a valid podcast RSS feed")

    show_name = channel.findtext("title") or "Unknown Podcast"
    author = (
        channel.findtext(f"{{{NS_ITUNES}}}author") or
        channel.findtext("managingEditor") or ""
    )
    slug = slugify(show_name)
    log(f"Podcast: {show_name}" + (f" by {author}" if author else ""))

    items = channel.findall("item")[:limit]
    log(f"{len(items)} episodes")

    out_dir = out_root / f"podcast-{slug}"
    out_dir.mkdir(parents=True, exist_ok=True)
    write_meta(out_dir, "podcast", show_name)

    show_desc = strip_html(
        channel.findtext(f"{{{NS_ITUNES}}}summary") or
        channel.findtext("description") or ""
    )
    overview = f"# {show_name}\n\n"
    if author:
        overview += f"**Author:** {author}  \n"
    overview += f"**Episodes pulled:** {len(items)}  \n"
    overview += f"**Pulled:** {datetime.now().strftime('%Y-%m-%d')}  \n"
    if show_desc:
        overview += f"\n---\n\n{show_desc}\n"
    (out_dir / "_show-overview.md").write_text(overview, encoding="utf-8")

    saved = []
    for i, item in enumerate(items, 1):
        title = item.findtext("title") or f"Episode {i}"
        pub_date = parse_rss_date(item.findtext("pubDate") or "")
        duration = item.findtext(f"{{{NS_ITUNES}}}duration") or ""
        ep_num = item.findtext(f"{{{NS_ITUNES}}}episode") or ""
        link = item.findtext("link") or item.findtext("guid") or ""

        content_encoded = item.findtext(f"{{{NS_CONTENT}}}encoded") or ""
        itunes_summary = item.findtext(f"{{{NS_ITUNES}}}summary") or ""
        description = item.findtext("description") or ""
        show_notes = strip_html(content_encoded or itunes_summary or description)

        # Podcast 2.0 transcript support
        transcript_url = ""
        for tel in item.findall(f"{{{NS_PODCAST}}}transcript"):
            t_type = tel.get("type") or ""
            if any(x in t_type for x in ("html", "plain", "srt", "vtt")):
                transcript_url = tel.get("url") or ""
                break

        log(f"[{i}/{len(items)}] {title[:70]}")

        transcript_text = ""
        if transcript_url:
            try:
                tr = requests.get(transcript_url, headers={"User-Agent": UA}, timeout=20)
                if tr.status_code == 200:
                    ct = tr.headers.get("content-type", "")
                    transcript_text = strip_html(tr.text) if "html" in ct else tr.text.strip()
                    log(f"Transcript fetched ({len(transcript_text)} chars)")
            except Exception:
                pass

        fname = f"{i:03d}-{slugify(title)[:55]}.md"
        md = f"# {title}\n\n"
        md += f"**Podcast:** {show_name}  \n"
        if ep_num:
            md += f"**Episode:** #{ep_num}  \n"
        md += f"**Published:** {pub_date}  \n"
        if duration:
            md += f"**Duration:** {duration}  \n"
        if link:
            md += f"**URL:** {link}  \n"
        md += f"\n---\n\n"
        if transcript_text:
            md += f"## Transcript\n\n{transcript_text}\n"
        elif show_notes:
            md += f"## Show Notes\n\n{show_notes}\n"

        (out_dir / fname).write_text(md, encoding="utf-8")
        saved.append({"title": title, "source": "podcast", "file": str(out_dir / fname), "url": link})
        log(f"Saved: {fname}")

    log(f"Done. {len(saved)} episodes from {show_name}.")
    return saved


# ── Source detection ─────────────────────────────────────────────────────

def detect_source(inp: str) -> str:
    s = inp.strip().lower()
    if "youtube.com" in s or "youtu.be" in s:
        return "youtube"
    if "reddit.com/r/" in s or re.match(r"^r/\w", s):
        return "reddit"
    if "skool.com" in s:
        return "skool"
    if "substack.com" in s:
        return "substack"
    if "anchor.fm" in s or s.endswith(".rss") or s.endswith(".xml") or "/feed" in s or "/rss" in s:
        return "podcast"
    if s.startswith("@") or re.match(r"^[\w.\- ]+$", inp.strip()):
        # bare handle/word with no scheme -> treat as a YouTube handle
        return "youtube"
    raise HarvestError(
        f"Could not auto-detect source for input: {inp!r}\n"
        "Pass --type youtube|reddit|substack|podcast|skool to override."
    )


# ── CLI ──────────────────────────────────────────────────────────────────

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="harvest.py",
        description="Harvest creator content (YouTube, Reddit, Substack, podcast, Skool) "
                    "into clean markdown files. Source auto-detected from the input.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python3 harvest.py https://www.youtube.com/@hubermanlab --limit 10\n"
            "  python3 harvest.py @hubermanlab --sort newest\n"
            "  python3 harvest.py r/entrepreneur --limit 50\n"
            "  python3 harvest.py https://stratechery.substack.com --limit 20\n"
            "  python3 harvest.py https://feeds.simplecast.com/xyz.rss --type podcast\n"
            "  python3 harvest.py https://www.skool.com/my-community --cookie \"$SKOOL_COOKIE\"\n"
        ),
    )
    parser.add_argument("input", help="URL or handle (youtube channel/video, r/sub, substack URL, feed URL, skool community)")
    parser.add_argument("--limit", type=int, default=20, help="Max items to pull (default 20)")
    parser.add_argument("--out", default="./harvest-out", help="Output directory root (default ./harvest-out)")
    parser.add_argument("--sort", choices=["newest", "popular"], default="popular",
                        help="Sort order for YouTube channel pulls (default popular)")
    parser.add_argument("--type", dest="src_type",
                        choices=["youtube", "reddit", "substack", "podcast", "skool"],
                        help="Override source auto-detection")
    parser.add_argument("--cookie", default=None, help="Skool session cookie (or set SKOOL_COOKIE env var)")
    parser.add_argument("--reddit-time", default="all",
                        choices=["hour", "day", "week", "month", "year", "all"],
                        help="Reddit time range for top/controversial sorts (default all)")
    parser.add_argument("--no-comments", action="store_true", help="Reddit: skip top comments")
    parser.add_argument("--no-posts", action="store_true", help="Skool: skip community posts")
    parser.add_argument("--no-classroom", action="store_true", help="Skool: skip classroom lessons")
    parser.add_argument("--keyword", default="", help="Skool: only keep items matching this keyword")
    args = parser.parse_args(argv)

    out_root = Path(args.out).expanduser()
    out_root.mkdir(parents=True, exist_ok=True)

    try:
        src = args.src_type or detect_source(args.input)
        log(f"Source: {src}")

        if src == "youtube":
            # yt channel default sort is "popular"; bare reddit "top" maps separately
            yt_sort = args.sort
            saved = scrape_youtube(args.input, args.limit, yt_sort, out_root)
        elif src == "reddit":
            reddit_sort = "new" if args.sort == "newest" else "top"
            saved = scrape_reddit(
                args.input, reddit_sort, args.limit, out_root,
                time_range=args.reddit_time, include_comments=not args.no_comments,
            )
        elif src == "substack":
            saved = scrape_substack(args.input, args.limit, out_root)
        elif src == "podcast":
            saved = scrape_podcast(args.input, args.limit, out_root)
        elif src == "skool":
            cookie = args.cookie or __import__("os").environ.get("SKOOL_COOKIE") or None
            saved = scrape_skool(
                args.input, cookie, out_root,
                include_posts=not args.no_posts,
                include_classroom=not args.no_classroom,
                keyword=args.keyword,
            )
        else:
            raise HarvestError(f"Unknown source type: {src}")

    except HarvestError as ex:
        log(f"Error: {ex}")
        return 1
    except ImportError as ex:
        log(f"Error: missing dependency ({ex}). Install: pip install -r requirements.txt")
        return 1
    except KeyboardInterrupt:
        log("Interrupted.")
        return 130
    except Exception as ex:
        # Never dump a raw traceback as the only output.
        log(f"Error: {type(ex).__name__}: {ex}")
        return 1

    if not saved:
        log("Nothing was written (no items found / no transcripts available).")
        # Still emit an empty JSON summary so callers can parse stdout.
        print(json.dumps([], indent=2))
        return 1

    print(json.dumps(saved, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
