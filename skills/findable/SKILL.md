---
name: findable
description: "Make any web page, product, blog post, local business listing, or YouTube video findable in both Google search AND AI answers (ChatGPT, Perplexity, Google AI Overviews). Point it at a URL or paste the content; it detects the target type, runs the 2026 best-practice checklist for that type, and returns an honest prioritized scorecard plus concrete copy-paste rewrites: title, meta description, headings, citable answer passages, schema, Google Business Profile fields, or video metadata. Use when the user types /findable, or asks to do SEO, optimize a page/product/listing/video for search, improve rankings, get cited by AI, write meta tags or titles, fix on-page SEO, or diagnose why something is not ranking; triggers include 'why isn't this ranking', 'make this page rank', 'optimize this for Google', 'get me cited by ChatGPT'. Works with zero paid APIs. Do NOT use to buy or trade links, spin or mass-generate spam content, cloak, or guarantee a number-one ranking."
---

# findable

Make one thing rank in Google and get cited by AI. Point it at a URL, or paste the content, and it returns an honest scorecard plus the exact rewrites to paste back in.

In 2026 these are the same job. Google states that optimizing for AI Overviews and AI Mode is still SEO, grounded in the same ranking and quality systems. So this skill does not have a separate "AI mode." It optimizes one thing to be found by a human searching AND by a model deciding which 2 to 7 sources to cite. See `RANKING-2026.md` for the verified fact base behind every lever.

## What it is not

Not a guarantee of rankings (nobody can promise that, and this skill never will). Not a link-buyer or content-spinner. Not a replacement for being genuinely useful. It will tell you the honest truth, including "this page is fine, ship it" or "I could not verify X."

## Step 1: Identify the target and pick the mode

Detect which kind of thing you are optimizing. Detection signals and the full checklist for each live in `MODES.md`. The five modes:

| Mode | It is this when... |
|------|--------------------|
| `page` | A landing page, homepage, SaaS/feature/pricing page, service page. The default for a general site URL. |
| `article` | A blog post, guide, editorial, or any long-form informational content. |
| `product` | An ecommerce product page (PDP) or collection/category page. Cart, price, "add to cart", variants, reviews. |
| `local` | A local-service business that serves a geographic area (notary, rentals, dentist, plumber). Optimizing the site AND the Google Business Profile. |
| `video` | A YouTube video or its metadata (title, description, tags, thumbnail, chapters). |

If the target is genuinely ambiguous (e.g. a URL you cannot fetch and a one-line description), ask ONE clarifying question, then proceed. Do not stall.

## Step 2: Gather the content (do not guess)

- If given a URL and you have WebFetch or the browser tools, fetch the page and read the actual title, meta description, headings, body copy, and any visible schema.
- If you cannot fetch (no network, blocked, API surface), say so plainly and work from whatever the user pasted.
- Never invent what is on a page you could not read. A line marked "could not verify, paste the current title here" beats a confident guess. This honesty is the whole point of the skill.

## Step 3: Run the universal layer (every mode)

Score these for any target. Weights come from the verified research in `RANKING-2026.md` — respect them, do not flatten everything to equal importance.

1. **Content quality and intent match (CRITICAL, the single highest lever).** Does the content actually, completely answer the real question or need behind the search? Is it specific, first-hand where it can be, and free of filler and repeated ideas? Thin or fluffy content fails here no matter how clean the tags are.
2. **Crawlable, indexable, snippet-eligible (CRITICAL gate).** To appear anywhere, including AI answers, a page must be indexed and eligible to show with a snippet, with publicly accessible crawlable content. If it is noindexed, blocked in robots, or login-walled, nothing else matters yet. Check this first; flag it loud.
3. **Title tag.** One clear, specific, intent-matching title. Front-load the primary term, keep it human, no keyword stuffing. Rewrite it.
4. **Meta description.** A compelling, accurate summary that earns the click. Not a ranking factor by itself, but it drives CTR. Rewrite it.
5. **Heading structure.** One H1, logical H2/H3 hierarchy. Phrase headings as the questions a user would actually ask. This doubles as the strongest AI-citation lever (below).
6. **Citable answer passages (the AI / GEO layer).** Right after each question-style heading, give a self-contained, direct answer in roughly 130 to 170 words that makes sense lifted out of context. This is the format AI engines pull to cite. Factual accuracy and clarity matter more than keyword density. Rewrite the key passages.
7. **Readability.** Short paragraphs, plain language, scannable. Easy-to-read content is favored by both readers and AI systems.
8. **Internal links and crawl path.** Is this page linked from elsewhere on the site with descriptive anchors? Orphan pages struggle.
9. **Core Web Vitals (TIEBREAKER only).** Check that LCP/CLS/INP are in the "Good" range and then STOP. Once good, more performance tuning does not buy rankings. Do not over-weight this.

For each, output a status and a one-line why. See Step 5 for the scorecard format.

## Step 4: Run the mode-specific layer

Open `MODES.md` and run the checklist for the detected mode (product schema and variants, GBP fields and reviews, video title/thumbnail/retention, etc.). The universal layer plus the mode layer together are the full audit.

## Step 5: Output an honest scorecard, not a vanity score

Do NOT print a made-up number like "SEO score: 87/100." Output a checklist where every line is checkable:

```
FINDABLE REPORT — <target> — mode: <mode>

CRITICAL
  [FAIL] Indexable          — page has <meta name="robots" content="noindex">; it cannot rank or be cited until removed.
  [PASS] Content depth      — answers the query fully and specifically.

HIGH
  [NEEDS WORK] Title        — current: "Home | Acme". Rewrite below.
  [NEEDS WORK] Answer passages — no self-contained answer under any heading; AI has nothing clean to cite.

MEDIUM
  [PASS] Internal links
  [CANT VERIFY] Schema      — could not fetch page source; paste your current JSON-LD or confirm none.

TIEBREAKER
  [PASS] Core Web Vitals    — all "Good", leave it.

TOP 3 FIXES (do these first)
  1. Remove the noindex tag.  (Critical, 2 min)
  2. Add a 150-word direct answer under the main H2.  (High, 15 min)
  3. Replace the title.  (High, 2 min)

REWRITES (paste these in)
  Title:  <new title>
  Meta:   <new meta description>
  H2 + answer passage:  <new heading + ~150-word citable answer>
  Schema: <JSON-LD block, if applicable>
```

Statuses: `PASS`, `NEEDS WORK`, `FAIL`, `CANT VERIFY`. Order fixes by weight first, then by effort (quick critical wins go top). Always deliver the actual rewritten strings, ready to paste. That is the payoff.

## Honesty rules (these are the differentiator)

- Ground claims in `RANKING-2026.md`. When something is contested or fast-moving, say so and point to the primary source (Google Search Central, Google Business Profile Help, YouTube Help) rather than asserting a number.
- Debunk the myths when you see them: there is no special "AI schema" and schema is not required to appear in AI answers (it helps rich results, gate on crawlability first); `llms.txt` has no demonstrated citation benefit; "content chunking" for LLMs is unnecessary; rewriting copy with AI-specific keywords does not help (models handle synonyms). Do not sell these.
- E-E-A-T is not a literal score Google assigns; it is a set of signals quality raters describe. Improve the signals (author, sources, accuracy, real experience), do not claim to raise a score.
- Never promise a ranking or a timeline. Optimize the inputs; the ranking is Google's to decide.
- Do not hardcode volatile stats (AI-Overview prevalence, zero-click rates, "X% of traffic"). They change monthly and many circulating figures are wrong. Optimize the levers, not the headlines.

## Make it yours

`MODES.md` holds the per-industry checklists; add a mode (e.g. a Shopify-specific or a podcast mode) by copying an existing block. `RANKING-2026.md` is the fact base; update it as Google's guidance moves.
