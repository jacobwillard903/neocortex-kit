# Motion module

Animation is part of the system, not a layer bolted on top. Done right it is most of what makes a build feel clean and intentional; done wrong it is the loudest AI-demo tell. The rule: **fast, subtle, purposeful.** Enterprise motion is almost invisible: it confirms state and guides the eye, it never shows off. Everything is CSS-only (no animation libraries), GPU-friendly (opacity/transform only), and fully gated by `prefers-reduced-motion`. Drop-in implementation: `assets/index.css` (keyframes + utilities) and `assets/motion.ts` (count-up).

## Principles

- **Duration bands:** 120 to 200ms for state/hover; 280 to 420ms for entrance reveals; ~700ms for bars filling; ~850ms for number count-up. Nothing slower (1s+ reads as sluggish/flashy).
- **One signature easing everywhere:** `cubic-bezier(0.22, 0.61, 0.36, 1)` (a gentle decelerate). Consistency is the craft.
- **Animate only opacity + transform** (and `width` for bars). Never broadly animate layout-affecting props.
- **Respect reduced motion:** one media query flattens ALL animation/transition to ~0ms. Non-negotiable, for accessibility and for a serious-tool feel.
- **One thing at a time:** entrance reveals stagger gently; they do not all pop at once.

## Keyframes (in `index.css`)

`fade-in` (opacity) · `rise` (opacity + translateY 8px) · `pop` (scale .96 → 1.01 → 1, for menus/modals) · `slide-up` (translateY 16px, for bottom sheets) · `pulse` (skeletons) · `shimmer` (a rare highlight sweep, use almost never).

## Utilities (apply as classNames)

- `.animate-fade-in` (.35s) — overlays/scrims.
- `.animate-rise` (.4s) — the workhorse entrance.
- `.animate-pop` (.28s) — modals/drawers/menus.
- `.animate-slide-up` (.32s) — bottom sheets.
- `.animate-route` (.34s) — put on the page wrapper, **keyed by route path**, so every navigation gently re-enters.
- `.skeleton` — `pulse` 1.4s loop on a `bg-slate-200/70` block; build loading states from these.
- `.bar-grow` — `transition: width .7s`; bars animate from 0 to their inline width on mount.
- `.stagger` / `.stagger-item` — wrap a grid/list in `.stagger`, give each child `.stagger-item`; they rise in with an increasing delay (.02s → .38s, capped after the 9th). The signature move: a page assembles itself instead of snapping in. Use on KPI rails, card grids, bar lists.

## Micro-interactions

- **Global smoothing:** `a, button, [role=button], select` get a 160ms transition on color/bg/border/shadow/transform/opacity with the signature ease. Everything interactive is smooth by default, no per-element work.
- `.hover-lift` — `-translate-y-0.5 + shadow-lift` on hover, for cards/tiles.
- `.press` — `active:scale-[.99]`, for clickable rows/tiles (a tactile tap).
- **Table rows** get a global hover wash to `slate-50` over 140ms; no opt-in.

## Number count-up (`assets/motion.ts` → `useCountUp`)

Big stats animate from 0 to their value on mount/update; wire it into `StatCard` so every KPI tile counts up. Preserves thousands separators + currency/suffix; self-gates on reduced motion (instant). ~850ms, signature ease. Use for hero/headline numbers; skip tiny inline values where it would be noise.

## Charts

Bars grow from 0; gauges animate the stroke (`stroke-dashoffset .8s`). Entrance only — no spinning, no continuous loops, no extra chart motion.

## Overlays

Scrim `.animate-fade-in` (+ optional `backdrop-blur-[1px]`, subtle, not glass). Panel `.animate-pop` (menus/drawers) or `.animate-slide-up` (sheets). ~280 to 320ms; dismiss on Esc / outside-click.

## What NOT to do (flashy-AI motion tells)

No parallax. No animated gradients. No spring-bouncing cards. No infinite floating/pulsing decoration. No confetti. No reveals over 1s. No page-load splash. No motion that blocks interaction or fires on every scroll.
