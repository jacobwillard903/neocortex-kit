# MODES.md — per-target checklists

The universal layer in `SKILL.md` Step 3 runs for every target. On top of it, run the one block below that matches the detected mode. Each block lists detection signals, the extra levers, and the primary doc to verify against at runtime.

---

## Mode: `page` (landing / homepage / SaaS / service page)

**Detect:** a general marketing or product site URL; pricing/features/integrations pages; "sign up", "book a demo", "get started"; no blog-post or PDP markers.

**Extra levers:**
- **One page, one job.** Each page targets one primary intent and one primary keyword cluster. A homepage trying to rank for everything ranks for nothing.
- **Above-the-fold clarity.** The H1 and first sentence state what this is and who it is for, in plain words a stranger and a model both understand.
- **Conversion path is also a quality signal.** A clear next action keeps users on-page; pogo-sticking back to search hurts.
- **Organization / Product / SoftwareApplication schema** where it fits (helps rich results; not required for AI).
- **Unique value, not boilerplate.** SaaS pages drown in sameness; one concrete, specific differentiator beats ten generic benefit bullets.

**Primary doc:** https://developers.google.com/search/docs/fundamentals/creating-helpful-content

---

## Mode: `article` (blog post / guide / editorial)

**Detect:** long-form informational content, a publish date, an author byline, a /blog or /guide path, prose with headings.

**Extra levers:**
- **Match search intent exactly.** Informational query gets a thorough answer, not a sales pitch. Commercial query gets comparison/decision help.
- **Question-based H2/H3s + a citable answer passage under each** (the GEO core; ~130-170 words, self-contained). This is the single biggest lever for getting pulled into AI Overviews and featured snippets.
- **Lead with the answer (inverted pyramid).** Give the direct answer in the first paragraph, then expand. Both readers and AI reward it.
- **Author and sources.** Named author with relevant credentials; link primary sources. This is the E-E-A-T signal layer (not a score).
- **Freshness where it matters.** For time-sensitive topics, show a real updated date and actually update the substance.
- **Article schema** (helps rich results).
- **Topical depth / internal links.** Link to and from related posts so the cluster reinforces topical authority.

**Primary doc:** https://developers.google.com/search/docs/fundamentals/creating-helpful-content

---

## Mode: `product` (ecommerce PDP / collection page)

**Detect:** price, "add to cart", variants/options, SKU, product reviews, a /products or /collections path.

**Extra levers (PDP):**
- **Product title:** brand + model + key attribute, front-loaded, matching how people search ("Stainless steel insulated water bottle 32oz" beats "Hydrate Pro"). Specific over clever.
- **Unique description, never the manufacturer's default.** Duplicate manufacturer copy across many sites ranks poorly. Write original copy covering use, fit, materials, and the buyer's actual questions.
- **Product / Offer / AggregateRating / Review schema** with accurate `price`, `availability`, `currency`. This is high-leverage for ecommerce rich results (price, stock, stars in the SERP). Keep it truthful and in sync with the page or it gets ignored or penalized.
- **Real reviews on the page** (ratings + text). Trust and unique content in one.
- **Images with descriptive alt text and filenames.**
- **Unique answer block** for "is this right for me" type questions (sizing, compatibility, care) — also the citable passage for AI.

**Extra levers (collection / category):**
- Give the category page real intro copy and a clear H1; do not leave it a bare grid.
- Avoid thin, near-duplicate filtered URLs eating crawl budget; canonicalize variants.

**Primary docs:** https://developers.google.com/search/docs/appearance/structured-data/product and https://developers.google.com/search/docs/specialty/ecommerce

---

## Mode: `local` (local-service business: notary, rentals, dentist, plumber)

**Detect:** serves a city/region, has an address or service area, phone, hours, "near me" intent, a Google Business Profile.

**Optimize TWO surfaces — the website AND the Google Business Profile (GBP):**

**Google Business Profile:**
- **Complete, accurate profile.** Correct primary category (the single most important GBP lever), name, address, phone, hours, website, service area, attributes. Pick the most specific category that fits.
- **Reviews.** Volume, recency, and rating all matter, plus replying to them. Ask happy customers honestly; never fake reviews.
- **Photos** kept current.
- **Posts / updates** for freshness.
- **NAP consistency:** Name, Address, Phone identical across the site, GBP, and directories.

**The website:**
- **Location in the title, H1, and content** ("Mobile Notary in Springfield, IL").
- **A real page per service and, if multi-area, per location** — not one thin page stuffed with city names.
- **LocalBusiness schema** with address, geo, hours, phone.
- **Embedded map and consistent NAP** in the footer.
- **Local intent answer passages** ("How much does a mobile notary cost in Springfield?") — the citable-passage lever applied to local questions.

**Ranking in the local pack** comes down to relevance, distance, and prominence. You cannot move your address, so win on relevance (category, services, content) and prominence (reviews, citations, links).

**Primary docs:** https://support.google.com/business/ and https://developers.google.com/search/docs/appearance/structured-data/local-business

---

## Mode: `video` (YouTube video / metadata)

**Detect:** a YouTube URL, or a request to optimize a video's title/description/tags/thumbnail/chapters.

**The truth about YouTube ranking:** YouTube is a recommendation engine first, a search engine second. Metadata helps the system *understand and match* the video; **watch time, retention, and click-through rate decide how far it travels.** Optimize metadata for discovery, but the video itself (hook, retention, satisfaction) is the real lever. Be honest about this — no title trick saves a video people click away from.

**Extra levers:**
- **Title:** the primary searchable phrase, front-loaded, plus a curiosity/benefit hook. Written for the click AND for what the viewer actually gets (misleading titles tank retention and get suppressed). Keep the key words before any truncation.
- **Thumbnail:** the highest-leverage CTR element. High contrast, a clear focal point, minimal readable text, consistent channel style. Pair it with the title, do not repeat it.
- **Description:** a strong, keyword-natural first 2-3 lines (visible before "show more"), then a fuller summary, then links and timestamps. Write it for a human researching the topic.
- **Chapters (timestamped):** improve UX, can surface key moments in search, and give the system structure.
- **Tags:** minor signal now; include a few accurate ones, do not obsess or stuff.
- **Captions / transcript:** accurate captions make the whole spoken content indexable. Upload a real transcript; do not rely only on auto-captions for important videos.
- **Engagement signals:** a pinned comment, an early question, and a clear "what to watch next" all feed session time.

**Cross-surface bonus:** a video with a clean transcript and a clear answer is itself citable by AI and can rank in Google's video results. Treat the description and transcript like an article's answer passages.

**Primary docs:** https://support.google.com/youtube/ (Creator Academy / Help) — YouTube does not publish a ranking-factor list, so verify behavior, do not trust folklore.

---

## Adding a mode

Copy any block above, change the detection signals and the extra levers, and point to the right primary doc. Keep the universal layer doing the heavy lifting; a mode block is just the delta for that target type.
