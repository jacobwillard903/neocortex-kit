# RANKING-2026.md — the fact base behind every lever

This is what the `findable` skill is grounded in. Built from a multi-source, adversarially fact-checked research pass (June 2026). Claims here that rest on Google's own docs are high-confidence; claims from third parties are marked. When in doubt at runtime, cite the primary source and check it live, because this space moves monthly.

## The big shift: AI search IS SEO, not a separate thing

Google's official AI optimization guide states verbatim that "optimizing for generative AI search is optimizing for the search experience, and thus still SEO," because AI features are "rooted in our core Search ranking and quality systems."

What changed is the target. Classic SEO competes for a spot among ten blue links. AI answers (Google AI Overviews, ChatGPT, Perplexity) cite only about **2 to 7 sources** per response. So the goal shifts from "rank in the top 10" to "be one of the few cited sources." This is sometimes called AEO (Answer Engine Optimization) or GEO (Generative Engine Optimization), but treat those as framings of SEO, not a separate discipline or a separate module to bolt on.

Primary source: https://developers.google.com/search/docs/fundamentals/ai-optimization-guide
Corroborating: https://searchengineland.com/mastering-generative-engine-optimization-in-2026-full-guide-469142

## What actually moves rankings in 2026 (weighted)

A weighted combination, led decisively by content quality. Do not flatten these to equal weight.

1. **Content quality and intent match — CRITICAL, the top-rated factor.** Content that answers real user questions clearly and completely, without fluff or repeated ideas. Rated above backlinks, page speed, mobile, and technical SEO. This is where most pages win or lose.
2. **Technical foundation — CRITICAL gate.** Crawlable, indexable, fast enough, mobile-friendly. "Without it, even good content may not rank." It is a pass/fail gate, not a place to score points beyond "working."
3. **Backlinks — HIGH.** Still a real, significant signal in 2026. (Note: the claim that backlinks dropped to ~13% of algorithm weight was investigated and refuted; do not repeat it. But also do not chase links by buying them.)
4. **E-E-A-T signals — HIGH, but not a score.** Experience, Expertise, Authoritativeness, Trust is a Quality Rater Guidelines concept Google *approximates* through signals. There is no literal "E-E-A-T score." Improve the signals: named authors with real credentials, cited sources, factual accuracy, genuine first-hand experience, accurate contact/about info.
5. **Core Web Vitals — TIEBREAKER.** A secondary consideration, not a primary driver. Google: "Google Search always seeks to show the most relevant content, even if the page experience is sub-par." Once LCP/CLS/INP hit "Good," further optimization does not raise rankings. Check to the threshold, then stop.

Primary: https://developers.google.com/search/docs/fundamentals/ai-optimization-guide and https://developers.google.com/search/docs/appearance/page-experience
Third-party (corroborated consensus): https://www.causalfunnel.com/blog/seo-ranking-factors-what-drives-google-rankings-in-2026/

## How to get cited by AI (the GEO layer)

These are the concrete, measurable levers. They are optimization levers, not hard requirements.

- **Eligibility comes first.** To appear in Google's AI features a page must be indexed and eligible to show with a snippet, meeting standard Search technical requirements, with publicly accessible crawlable content. Gate on this before anything else.
- **Schema is NOT required for AI features, and there is no special AI schema.** Google states this verbatim. Schema still helps rich results and eligibility, so keep generating it where relevant, but never frame it as an AI-citation prerequisite.
- **Semantic completeness is the strongest correlate of citation.** Fully answer the question. Partial answers do not get pulled.
- **Self-contained answer passages.** A passage of roughly **130 to 170 words** (research clusters around 134 to 167) that answers a question and makes sense lifted out of context is the unit AI engines cite. Put one right under each heading.
- **Question-based heading hierarchy.** Phrase headings as the questions users actually ask. This structures the page for both featured snippets and AI extraction.
- **Factual accuracy and clear attribution.** Cite sources and state facts plainly; accuracy is a citation driver.
- **Entity presence off-site.** Being present and consistent across Wikipedia, Reddit, YouTube, and LinkedIn builds the entity recognition that AI engines lean on. (Earn it honestly; do not spam.)
- **Page-one ranking is NOT a prerequisite for AI citation.** AI answers routinely pull from results ranking beyond the top 10 (a meaningful share from positions 11 to 20). The directional point is solid even though the exact percentage is contested. Translation: a page that is not yet top-3 can still get cited if its answer is the cleanest.

Primary: https://developers.google.com/search/docs/fundamentals/ai-optimization-guide

## Myths to debunk (do not sell these)

The research specifically found these are not supported. Call them out when a user believes them:

- **`llms.txt` does not have a demonstrated citation benefit.** No data supports the proposed mechanism. Do not tell people to add one expecting AI visibility.
- **"Content chunking" for LLMs is unnecessary.** Write for humans with clean structure; engines handle the rest.
- **AI-specific keyword rewrites do not help.** Models handle synonyms and meaning; rewriting copy to stuff "AI keywords" does not align with how they work.
- **There is no special "AI schema."** See above.

## Refuted stats — do NOT repeat these (they failed verification)

Circulating figures that did not survive fact-checking. If a user cites one, gently correct or avoid:

- "AI Overviews appear in ~55% of searches" / "~50% of US queries." (refuted)
- "58% of searches end without a click." (refuted)
- "AI referral visitors convert 4.4x better than organic." (refuted)
- "Backlinks dropped to ~13% of algorithm weight." (refuted)
- A March/April 2026 "Information Gain" core update that made it the dominant signal. (refuted)
- "Structured headings (H2 to H3 to bullets) increase AI citation by 40%." (refuted as a precise figure; structure still helps, just not by a verified 40%.)

The lesson: optimize the durable levers above. Do not anchor a strategy to a viral percentage. When you need a number, pull it live from a primary source.

## Vertical notes

The verticals below (ecommerce, local, video) were not fact-checked at the individual-claim level in the research pass; they reflect established, widely-documented best practice. At runtime, verify specifics against the primary docs named in `MODES.md` rather than trusting any hardcoded figure here.
