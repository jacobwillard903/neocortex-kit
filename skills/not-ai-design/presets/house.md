# Preset: `house` (default)

The house taste, the default for any build absent other steer. Professional, restrained, editorial/financial. The look that earns the trust of a big, old, established company. Descends directly from the Northwind build, which is the proof it works. Maps onto the role structure in `references/tokens.md`. Drop-in: `assets/tailwind.tokens.js` + `assets/index.css` already carry these values.

## Mood in one line

Navy-and-white, IBM Plex, hairline everything, muted navy-anchored data-viz. Reads like Linear / Stripe / Tableau / IBM Carbon, never like a Tailwind tutorial. Light theme, high legibility, dense, calm.

## Color (concrete hex)

A navy ground does the heavy lifting; steel + slate do the quiet work; one navy-blue accent marks the single most important value. For a specific client, **resample `ink`/`brand`/`steel` from their logo** and keep everything else.

**`ink` (primary navy / dark surfaces / key series)**
`950 #131e33 · 900 #1d2e4e · 800 #26395e · 700 #324a73 · 600 #3f5a86 · 500 #5570a0 · 400 #8194b8 · 300 #aab8d2 · 200 #cdd6e6 · 100 #e6ebf3 · 50 #f2f5f9`
(`ink-900 #1d2e4e` is the brand navy; `ink-400` is the focus-ring color.)

**`brand` (interactive accent / active nav / links / the one important series)**
`50 #eef1f7 · 100 #d7deec · 200 #b3c0d9 · 300 #8499be · 400 #5a73a0 · 500 #3d5687 · 600 #2f456e · 700 #283a5c · 800 #22314c · 900 #1d2e4e`
(accent hex = `brand-600 #2f456e`.)

**`steel` (secondary text / muted accents / extra series)**
`50 #f2f3f6 · 100 #e2e4ea · 200 #c7cbd6 · 300 #a3a9bb · 400 #838ba0 · 500 #6d778c · 600 #586073 · 700 #474d5d`

**Neutrals:** Tailwind `slate` — page bg `slate-50`, card border `slate-200`, secondary text `slate-500`, primary text `ink-900`.

**Semantics (sparingly, only semantic):** emerald = good/filled/positive · amber = pending/available · rose = late/fall-off/negative.

### Chart series ramp (muted, cohesive, not a rainbow)

```
SERIES = ['#1d2e4e','#3d5687','#4e7a8a','#6d778c','#7d6c8f','#5b8a72','#8a7250','#9c6b6b','#4a5a73','#5f8a99','#a0894a']
```
Desaturated, anchored on navy/steel, colorblind-considerate. Assign per-entity colors from this ramp in order; the single key series uses the accent `#2f456e`.

## Type

- **IBM Plex Sans** for everything (the anti-Inter: editorial/financial). **IBM Plex Mono** for dense numeric tables. Loaded via Google Fonts (see `assets/index.css`).
- Tailwind: `font-sans` / `font-display` = Plex Sans, `font-mono` = Plex Mono.
- Tabular numerals on every number (`.tnum`). Scale, weights, and labels per `references/tokens.md`.

## Surfaces & motion

- Cards `rounded-lg border border-slate-200 bg-white`, no static shadow. Shadows `card`/`lift`/`pop` per the token contract. Radius family `lg .5rem` → `3xl .75rem`.
- Buttons: `.btn-primary` `bg-ink-900`, `.btn-accent` `bg-brand-600`, `.btn-ghost` white + slate border.
- Focus: 2px `ink-400` ring, 2px offset.
- Motion exactly per `references/motion.md` (this preset is where that module was authored): 120 to 420ms, signature ease `cubic-bezier(.22,.61,.36,1)`, stagger reveals, count-up on stats, reduced-motion flatten.

## Worked example

The Northwind dashboard is the reference implementation of this preset (navy sidebar, sticky filter bar, KPI rail with count-up, muted bar charts, hairline tables). The original source docs and component code live in the estate at your own reference-build folder. When in doubt about how the `house` preset should look on a real dashboard, that is the answer key.

## Note on the planned `youtube` preset

Not built yet. When built, it forks this file: keep the structure and the kill-list, shift the palette/fonts/voice to a distinct teaching look so audiences who copy your builds do not all ship identical navy-Plex screens. If asked for `youtube` before it exists, say it is not built and offer to fork it from here.
