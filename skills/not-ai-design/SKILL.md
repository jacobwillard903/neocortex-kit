---
name: not-ai-design
description: "House design system for web UI that looks human-made, not AI-templated: marketing sites, product apps, dashboards, components. Use for any non-NeoCortex web UI build, review, or polish, or when the user says make it look less AI-generated."
---

# not-ai-design

The job is in the name: build web UI that does **not** read as AI-generated. Output that looks AI-made is a failure, no matter how clean. Output that looks **fufu, new-age, or startup-cute is also a failure**. Every screen should carry the hallmark of a human who knew what they were doing and earn the trust of a serious, established buyer. The target is restrained, dense, ordered, and quietly confident, the way Linear, Stripe, Tableau, IBM Carbon, and Mercury read, not the way a Tailwind tutorial reads.

The one belief under everything: **restraint signals craft.** The professional feel comes from a tight neutral palette, one brand color used sparingly, hairline 1px borders instead of shadows, real typographic hierarchy with tabular numerals, dense-but-ordered layouts, and muted data-viz. The "AI look" (gradients, glassmorphism, emoji, purple, big shadows, oversized radius, low density, Inter-at-defaults) is the exact opposite, and we remove every one of those tells on purpose.

## Two dials govern every build

Set both before writing a line of code.

1. **Register** (what surface is this?). The rules change per surface, and most generic output comes from applying the wrong register's instincts. See `references/registers.md`.
   - **Marketing** (a site that has to persuade a visitor): the one register where a font *pairing*, a single bold accent moment, and light entrance motion are allowed. Still restrained. Never a gradient hero.
   - **Web-app** (authenticated screens people use to get work done): one family, fixed scale, restrained color, every interactive state, state-only motion.
   - **Dashboard** (data-dense reporting): the web-app rules, pushed further, plus inversions. Density follows information value. Tabular numerals mandatory. Color is semantic status only. This is where most of Northwind (the seed) lives.

2. **Preset** (whose taste / which brand?). The preset supplies the palette, fonts, and voice; the register supplies the layout and density. They are orthogonal. See `presets/`.
   - **`house`** (default, absent other steer): the user's personal taste, seeded from the Northwind build. Navy `ink` + steel + slate neutrals, IBM Plex, hairline surfaces, muted navy-anchored chart series. Professional, financial/editorial, trusted-by-incumbents. Full values in `presets/house.md`.
   - **`youtube`** (planned, not built yet): a distinct teaching variant so audiences who copy the user's work do not all ship the identical look. If asked for it before it exists, say so and offer to build it as a fork of `house`.
   - **Client brand**: when building for a specific company, keep the `house` *structure* (the token roles, the hairline discipline, the kill-list) and resample `ink`/`brand`/`steel` from that client's logo. State the swap in one sentence.

State your two choices in one line before building: e.g. "Dashboard register, `house` preset."

## Operating loop

Work it: **read the system, plan, critique against the kill-list, build, critique again, run the state gate.** Do most iteration in your head; only surface work you have real confidence in.

1. **Read the tokens first.** Read `references/tokens.md` and the active preset (`presets/house.md` by default). If the project already has a `tailwind.config` / CSS variables / a representative component, extend what exists; do not reinvent tokens. Greenfield: adopt the preset's concrete values verbatim, and copy the drop-in assets (`assets/index.css`, `assets/tailwind.tokens.js`, `assets/motion.ts`).
2. **Pick the register and preset, state them.** One sentence: who uses this, where, in what light.
3. **Plan, then run the kill-list audit on the plan** (`references/kill-list.md`) *before* writing code. The highest-leverage step. If any part of the plan reads like the category's default answer (the purple gradient, the centered hero + 3 equal cards, the glass card, the rainbow chart), rework it and say what you changed.
4. **Build to the register.** Derive every color, type, space, radius, shadow, and motion value from the tokens. Hairline elevation first; shadow only on hover/overlays. Dense, left-aligned text, right-aligned tabular numbers. Components per `references/components.md`. Motion per `references/motion.md` (fast, subtle, CSS-only, reduced-motion gated).
5. **State gate (do not skip).** Every data surface ships its full vocabulary before "done": default, hover, focus, active, disabled, selected, **loading as a layout-matched skeleton (never a spinner)**, error (says what broke + retry), empty (teaches / invites action), and last-updated where data is live. Happy-path-only is unfinished.
6. **Critique again, then deliver.** Re-run the kill-list, run the pre-delivery checklist, screenshot if the environment allows (a picture catches what code review misses), and cut one decorative thing before shipping (the Chanel rule).

## Steer one dimension per pass

When iterating, change one axis at a time (color, OR density, OR type, OR motion, OR one component's states), then re-look. Changing several at once hides what helped and piles on decoration. If the user says "it feels off," diagnose which single dimension is off before touching anything.

## The kill-list (inline, because it is the whole game)

Audit every build against this before shipping. Full reasoning in `references/kill-list.md`.

- NO gradients anywhere (no gradient hero, gradient text, `bg-gradient-*`).
- NO glassmorphism / heavy `backdrop-blur` glass cards, no blurred color "orbs."
- NO purple / indigo / violet, no saturated "Tailwind rainbow" chart series, no neon.
- NO drop-shadow-defined cards (`shadow-lg`/`xl`). Cards are defined by a 1px border.
- NO oversized radius. ~6 to 10px, never 16px+ pills on cards/inputs/buttons.
- NO opaque / tinted backgrounds behind text. A hue at 8-15% alpha under coloured text (`bg-green-500/10` + `text-green-400`, `--attn-soft`, `color-mix(... hue N%,transparent)`) is banned. A colour is a SOLID fill with dark ink on it, plain coloured text, or a line. Badges, pills and chips are solid-filled. Alerts are a neutral panel plus a 2px coloured left rule, never a filled coloured box. Pips, active tabs and hover rows are neutral white/black alpha, never a hue tint. Only a focus ring and a modal scrim may be an alpha fill.
- NO outline / ghost / transparent buttons. **Every button gets a solid fill.** Hierarchy comes from the weight of the fill (ink -> accent -> light grey), never from removing it.
- NO default Inter (or Roboto) as the typeface. Use a deliberate, more editorial face (the preset ships IBM Plex).
- NO emoji as icons, no sparkles. One single-weight stroke icon set.
- NO centered marketing hero + 3 equal feature cards on a tool. Dense, left-aligned, asymmetric-with-a-grid.
- NO raw numbers: thousands separators + tabular figures on every number; years never get a comma.
- NO marketing voice in a product (no exclamation marks, no "✨ Insights," no "Empower/Unlock/Transform/Seamless").
- NO shipping only the happy path.

## Pre-delivery checklist

- **Register + preset:** both stated; rules match the register; tokens come from the preset.
- **Color:** restrained; one accent on action/selection/state only, never decoration; ~4 to 5 colors in view at once; semantic colors (emerald/amber/rose) used sparingly and only semantically.
- **Type:** one family on a fixed scale (pairing only in the marketing register); tabular numerals on every number; small uppercase labels, not eyebrow kickers.
- **Surfaces:** 1px borders, never 2px+; depth from value (page → card → border), not elevation; shadow only on hover/overlay; one radius family.
- **Layout:** dense and ordered; KPI rail then detail; asymmetry via grid spans, not 3 identical columns; tables hairline-headed, left text / right tabular numbers, capped with "showing N of M."
- **States:** full vocabulary shipped; skeletons not spinners; empty teaches; errors say what broke and how to recover.
- **Motion:** 120 to 420ms on one signature ease; opacity/transform only; entrance + state only, no parallax / no infinite decoration / no page-load splash; every animation has a `prefers-reduced-motion` flatten.
- **A11y:** body text and placeholders >=4.5:1; visible `:focus-visible` ring; 44px touch targets; color never the only signal.
- **Voice (the user's estate rule):** any client/public-facing copy uses periods, commas, parens, single hyphens, **never em or en dashes**; active voice; named by what the user controls ("Save changes," not "Submit").

## References (load on demand)

- `references/kill-list.md` — the anti-AI ruleset: the banned tells (with why), the DO list, and the two-altitude reflex check. Read it every build.
- `references/tokens.md` — the token contract (color roles, type scale, spacing, radius, shadow, z-index) and how it maps to `tailwind.config` and CSS. Preset-agnostic; presets fill in the hues.
- `references/registers.md` — marketing vs web-app vs dashboard, with the per-surface inversion table.
- `references/motion.md` — the motion module: principles, keyframes, utilities, count-up, reduced-motion. Folds animation into the system instead of bolting it on.
- `references/components.md` — the component playbook (StatCard, Section, BarList, tables, charts, command palette, forms) each shipping its full state vocabulary.
- `presets/house.md` — the default preset: concrete ink/brand/steel/slate values, IBM Plex, the muted chart SERIES ramp, the worked Northwind example.
- `assets/` — drop-in `index.css` (component classes + keyframes + reduced-motion), `tailwind.tokens.js` (the token block), `motion.ts` (`useCountUp`). Copy these to start a build fast.
