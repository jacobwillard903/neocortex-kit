# Token contract

The structural design system. Preset-agnostic: it defines the *roles*; a preset (`presets/house.md`) fills in the hues. Copy `assets/tailwind.tokens.js` and `assets/index.css` to instantiate.

## Color roles (not colors)

A palette is four anchors plus neutrals plus sparse semantics. Define roles, then map a preset's hex to them.

- **`ink` (primary / dark surface)** — sidebar, headers, dark bands, primary buttons, the key data series. An 11-step ramp (50 to 950). The 900 step is "the brand dark."
- **`brand` (interactive accent)** — active nav, links, accent buttons, and the one important series. A ramp; the 600 step is the accent hex. Often a near-cousin of `ink`, not a contrasting hue.
- **`steel` (secondary)** — secondary text, muted accents, additional chart series. A 50 to 700 ramp.
- **Neutrals** — Tailwind `slate` (cool gray), used consistently: page bg `slate-50`, card border `slate-200`, secondary text `slate-500`, primary text `ink-900`.
- **Semantics, sparingly** — emerald = good/filled/positive delta, amber = pending/available, rose/red = late/fall-off/negative delta. Never more than these three, never decoratively.

Rule: the brand dark carries the UI; steel + slate do the quiet work; one accent marks the single most important value. Resample `ink`/`brand`/`steel` from a client's logo; keep the role structure.

### Chart series ramp

A muted, cohesive ramp anchored on the brand neutral, NOT bright primaries. Assign per-entity colors from it in order. See the concrete `SERIES` array in `presets/house.md`. Colorblind-considerate, desaturated, reads as one family.

## Typography

- **One family** for everything (the preset ships **IBM Plex Sans**: editorial/financial, the anti-Inter). A mono companion (**IBM Plex Mono**) for dense numeric tables only. A *pairing* (display + body) is allowed ONLY in the marketing register.
- **Tabular numerals are mandatory** on every number and column (`font-variant-numeric: tabular-nums`, the `.tnum` helper). This single thing is what makes tables look professional.
- **Type scale (px):** 11 micro/labels · 12 table cells/captions · 13 to 14 body/UI · 16 emphasis · 20 to 24 section/number · 30+ a single page-hero number only. Keep BI/product titles modest; do not put marketing-sized headings on a data page.
- **Weights:** 400 body, 500 default UI, 600 emphasis, 700 the rare big number. Use the range; do not live on 400/600 alone.
- **Labels:** small uppercase — `text-[11px] font-semibold uppercase tracking-[0.04em] text-slate-500`. This is a label, not a small-caps eyebrow kicker above a headline (those are banned).
- **Number formatting:** `toLocaleString('en-US')` via shared `fmtMoney`/`fmtNum`/`fmtPct`. Compact (`$1.2M`, `1.2k`) only in chart axes / tight spots. Years never get a comma.

## Surfaces, borders, depth — hairline first

- **Cards:** `rounded-lg border border-slate-200 bg-white`. No shadow on static cards.
- **Shadows (all barely-there):** `card 0 1px 2px /.04`, `lift` (hover) `0 2px 4px /.06`, `pop` (popovers/menus/overlays only) `0 4px 12px /.10`.
- **Radius family:** `lg 0.5rem`, `xl/2xl 0.625rem`, `3xl 0.75rem`. One family; nothing rounder.
- **Depth from value, not elevation:** page `slate-50` → white cards → 1px borders separate them; the dark `ink` sidebar/header bands give structural contrast.
- **Borders always 1px.** Never 2px+.

## Spacing & layout tokens

- **Spacing scale:** 4 / 8 / 12 / 16 / 20 / 24 / 32 / 48 / 64. Card padding 16 to 20px (`p-4`/`p-5`), not 32 to 48. No two adjacent values within ~25% of each other.
- **Max content width** `max-w-6xl`, centered in the main column.
- **Sidebar** `w-60`, navy, grouped nav with small uppercase section headings. A thin sticky top bar holds global filters + the search/command trigger.

## Z-index (semantic, never 9999)

base 0 · sticky bar 10 · dropdown 20 · sticky table header 30 · overlay/scrim 40 · modal/command palette 50. Pick from the scale; never `z-[999]`/`z-[9999]`.

## Focus & a11y floor

- Global `:focus-visible` 2px `ink-400` ring with 2px offset, 4px radius. Keyboard users get a real affordance (and a crisp focus ring is itself an AI-output rarity).
- Body text and placeholders >=4.5:1 contrast; large text >=3:1. 44px touch targets. Color never the only signal.
- Inputs render at 16px on mobile (so iOS Safari does not auto-zoom on focus), 14px at `sm+`.
