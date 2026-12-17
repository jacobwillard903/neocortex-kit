# findable

A Claude Code skill that makes any web page, product, blog post, local business listing, or YouTube video findable in both Google search AND AI answers (ChatGPT, Perplexity, Google AI Overviews).

Point it at a URL or paste the content. It detects what kind of thing it is, runs the 2026 best-practice checklist for that type, and hands back an honest scorecard plus the exact rewrites to paste in: title, meta description, headings, citable answer passages, schema, Google Business Profile fields, or video metadata.

In 2026, ranking in Google and getting cited by AI are the same job (Google says so), so this skill does both at once instead of treating "AI SEO" as a separate gimmick.

## Why this one is different

There are already good open-source SEO skills. This one differentiates on three things:

1. **Zero paid APIs.** No Ahrefs, Semrush, or DataForSEO key required. It works on the content in front of it.
2. **Adapts to YOUR business.** Five modes: web page, blog/article, ecommerce product, local-service business, and YouTube video. It detects which one and tailors the checklist, including the segments most tools ignore (local-service and creator/video).
3. **Honest scoring.** No made-up "87/100." Every line is a checkable PASS / NEEDS WORK / FAIL / CANT VERIFY, weighted by how much it actually matters, and it refuses to guess about a page it could not read. It also debunks the popular myths (no, you do not need an `llms.txt`; no, there is no special "AI schema") instead of selling them.

## Install

```
cp -r findable ~/.claude/skills/
```

Then point it at something:

- "do SEO on https://mysite.com/pricing"
- "optimize this product page for search" (paste it)
- "why isn't my blog post ranking?" (paste it)
- "fix the local SEO for my notary business"
- "optimize this YouTube video's title and description"

## Output

A prioritized scorecard, a top-3 fix list ordered by impact and effort, and the actual rewritten strings ready to paste back into your site, store, or channel.

## What it will not do

Guarantee a ranking, buy or trade links, spin spam content, or invent what is on a page it could not fetch. It optimizes honestly and tells you what it could not verify.

## Make it yours

- `MODES.md` holds the per-industry checklists. Add a mode (Shopify-specific, podcast, app-store) by copying a block.
- `RANKING-2026.md` is the grounded fact base behind every lever, with primary-source links. Update it as Google's guidance moves.

It is free. Take it.
