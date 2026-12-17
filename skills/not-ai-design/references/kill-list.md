# Kill-list — the anti-AI ruleset

The single highest-leverage file. Run it on the *plan* before you build, and again on the result before you ship. Killing these tells removes ~80% of the "AI look" before any taste is applied.

## Why AI output looks like AI (the root cause)

LLMs return the median of every Tailwind tutorial scraped 2019 to 2024. That median is `indigo-500` buttons, `slate` neutrals, `8px` radius, Inter, a centered hero, three icon-topped feature cards, a purple-to-blue gradient, and a glass card. Tailwind's creator publicly apologized in 2025 for seeding the indigo default. So the fix is mechanical: override those defaults *in the tokens*, by construction, and the output stops looking generated. Taste is the second 20%; the kill-list is the first 80%.

## The banned tells (with why)

- **Gradients of any kind** — gradient hero, gradient text, `bg-gradient-*`, mesh/aurora backgrounds. The #1 visual tell. Flat fills only.
- **Glassmorphism / heavy `backdrop-blur`**, frosted glass cards, blurred color "orbs." A depth crutch that screams demo. Use a 1px border and a value step instead.
- **Purple / indigo / violet** as primary or accent, and **neon / fully-saturated** accents. The signature AI palette and the thing the user hates most. Also no "Tailwind rainbow" chart series (every series a different bright primary).
- **Drop-shadow-defined cards** (`shadow-lg`, `shadow-xl` on static cards). Cards are defined by a hairline border. Shadow is reserved for hover and true overlays, and even then it is barely-there.
- **Outline / ghost / transparent buttons** — a bordered button with no fill, or a transparent "secondary" next to a filled primary. Reads unfinished and ambiguous (is it a button or a disabled state?). **Every button is a solid fill.** Build hierarchy from fill weight: primary = ink, accent = brand, secondary = a light grey fill (`bg-shade`), destructive = a solid red. A border may sit *on top of* a fill for definition; it may never replace it. Text-only links are still fine as links, not as buttons.
- **Oversized radius** — 16px+ pills on cards/inputs/buttons. Stay ~6 to 10px. The unconsidered `rounded-2xl` is a tell; so is the un-changed `8px` default. Commit to one radius family.
- **Default Inter or Roboto** as the typeface. Inter-at-defaults is *the* typographic tell. Use a more editorial/financial face (the preset ships IBM Plex). If a project must use Inter, at least set a deliberate scale, weights, and tracking, never the raw default.
- **Emoji as icons**, ✨ sparkles, decorative icon-tiles above feature headings. One single-weight stroke icon set (Lucide/Heroicons-style, `currentColor`), nothing else.
- **The centered marketing layout on a tool** — big centered hero, subtext, button, then three equal feature cards in a row. A data tool is dense, left-aligned, asymmetric-with-a-grid.
- **Raw numbers** — no thousands separators, proportional figures that wobble in columns. Every number gets `toLocaleString` + `tabular-nums`. Compact (`$1.2M`) only in tight chart axes. Years never get a comma (2026, not 2,026).
- **Marketing voice inside a product** — exclamation marks, "✨ Insights," "Empower / Unlock / Transform / Seamless," superlatives. Plain, domain-specific microcopy.
- **`fade-in-up` on everything / parallax / infinite floating decoration / page-load splash.** Motion is entrance + state only. See `motion.md`.
- **Shipping only the happy path** — no empty, loading, or error states. Incompleteness reads as amateur; complete states read as credible. See `components.md`.

## The DO list (reach for these)

- **Grayscale first, color last.** Build the layout in neutrals so hierarchy comes from spacing, contrast, and weight. Add the one accent at the end.
- **One brand color, used sparingly**, on the single most important value/series and on primary action/selection/state. ~4 to 5 colors in view at once.
- **Hairline 1px borders** to separate surfaces; depth from value steps (page bg → white card → border), not elevation.
- **One typeface, real hierarchy**, weights doing the work (400/500/600/700), tabular numerals everywhere, small uppercase labels.
- **Dense, ordered, asymmetric** — KPI rail then detail; wide primary next to a narrow rail via grid spans; full-width tables.
- **Muted, cohesive data-viz** — desaturated series anchored on the brand neutral, faint horizontal gridlines only, direct value labels, custom hairline tooltip.
- **Real states + plain microcopy** — skeletons, teaching empty states, recoverable errors, keyboard focus rings.

## The two-altitude reflex check

Before building, ask both. If either is answerable, rework.

- **First-order:** could someone guess the palette/look from the *category alone*? ("enterprise dashboard" → navy-and-white; "AI app" → purple-glow.) If yes, it is the first cliche.
- **Second-order:** could they guess it from the category *plus the obvious anti-reference*? ("not purple, so… terminal-green"; "not startup, so… broadsheet serif with hairline rules.") If yes, you only dodged the first cliche. The Northwind answer (sampled navy from the client's own logo, muted derived series) passes both: it is specific to the client, not to the category.

The win condition: the look is derived from *this* client/content/brand, not retrievable from the category.
