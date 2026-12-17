# Component playbook

The components that carry the system, each shipping its full state vocabulary. Mirror the Northwind structure (`src/components/ui.tsx`, `charts.tsx`, `icons.tsx`). React + Tailwind; shadcn/ui is fine as a base as long as you override its defaults to the tokens (the un-overridden shadcn look is itself a tell).

## The state vocabulary (the gate)

Every data surface ships, before "done":
- **default / hover / focus / active / disabled / selected**
- **loading** — a layout-matched `.skeleton` (a `PageSkeleton` that mirrors the real grid), never a centered spinner.
- **error** — says what broke, shows the code/message, offers a retry. Never a bare "Something went wrong."
- **empty** — a quiet one-liner that teaches or invites action ("No deals yet. Log your first one."), never a centered emoji illustration. Distinguish "no data yet" (new user) from "filter returned nothing."
- **last-updated** — shown wherever data is live.

## Core components

- **`PageHeader{title, subtitle, right}`** — modest title, muted subtitle, right-aligned action slot. Not a marketing headline.
- **`StatCard{label, value, money?, suffix?, hint?, accent?, onClick?}`** — the KPI tile: small uppercase label, tabular value with animated count-up, hairline border, optional accent color **on the number only**. Delta shown as a small emerald/rose `▲/▼ x% vs prior`.
- **`Section{title, children, right}`** — the standard hairline card with an uppercase title and optional right slot.
- **`BarList`** — ranked horizontal bars; **the category label sits ABOVE each bar** (client preference, not a left axis), value right-aligned, bar grows in via `.bar-grow`, filled with a muted SERIES color.
- **`RecruiterAvatar` / entity chip** — initials chip in the entity's assigned muted SERIES color (not a bright primary).
- **`Empty`** — the quiet one-line empty state.
- **Buttons** — `.btn-primary` (`bg-ink-900`), `.btn-accent` (`bg-brand-600`), `.btn-secondary` (a solid light grey fill, `bg-shade`, optional hairline border). Never a transparent/outline-only button: every button carries a solid fill, and hierarchy comes from fill weight. `active:scale-[.99]`, focus-visible ring. Label says what happens ("Save changes," not "Submit"), and the verb survives the whole flow (a "Publish" button yields a "Published" toast).

## Tables

Hairline header (`bg-slate-50` row, 11px uppercase labels). Left-align text, right-align + tabular numerals on numbers. Subtle global row hover wash. Sticky header at `z-30` for long tables. Cap long lists with "showing N of M." No zebra stripes by default; the hairline + hover carries it.

## Data visualization (`charts.tsx`)

All chart primitives follow the same rules:
- **Muted series + one accent.** Context series in the SERIES grays; the single key series in the accent hex. Never a rainbow.
- **Faint horizontal gridlines only** (`#eef1f5`); no vertical lines, no chart border/box.
- **Quiet axes:** no axis line, no tick line, 11px `#94a3b8` labels, abbreviated ticks (`$1.2M`).
- **Direct value labels** above bars (tabular, comma-formatted) rather than relying on the axis.
- **Custom tooltip:** white, hairline border, `shadow-pop`, tabular numbers. Never default Recharts chrome.
- Primitives: `ComboChart` (columns + cumulative line), `ColumnChart` (vertical, labels above), `Donut` (center total + side legend), `Gauge` (radial goal %), `BarList` (label-above horizontal bars), `USMap` (single-hue navy choropleth, hairline state borders).

## Iconography

One stroke set (`icons.tsx`): single weight (~1.8px), `currentColor`, ~18px in nav. Never emoji. Add new glyphs in the same style.

## Command palette (Cmd/Ctrl+K)

Fast nav + jump-to-entity. White panel, hairline border, `shadow-pop`, `.animate-pop` in, scrim `.animate-fade-in`, dismiss on Esc/outside-click. A strong signal of a considered product.

## Craft details that signal a human built it

Skeletons that match the layout · a crisp `:focus-visible` ring · plain domain-specific microcopy (no exclamation marks, no "✨ Insights") · last-updated timestamps · "showing N of M" caps · tabular numerals aligning every column.
