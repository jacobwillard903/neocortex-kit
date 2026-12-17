# NeoCortex design system (the token contract)

This is a **contract of slots and rules**, not a catalog to pick from. Fill the slots from the chosen aesthetic direction (`reference-aesthetics.md`); the rules below hold no matter which direction you pick. Everything maps to shadcn CSS variables in `globals.css` and to `tailwind.config`. One concrete default instantiation (NeoCortex brand, dark + light) is given at the end so a greenfield build can adopt it verbatim.

## Contents

- Type system and fixed rem scale
- Spacing scale
- Color: surface and text ramps, primary + meaning accent
- Elevation (hairline-first)
- Radius scale
- Motion tokens
- Z-index scale
- Default instantiation (copy-paste)
- shadcn / Tailwind wiring

## Type system

One well-tuned sans carries headings, labels, buttons, body, and data. No display/body pairing in the product register. Distinctiveness comes from layout, density, and color discipline, not from an exotic face. A mono is allowed for a second role only (IDs, timestamps, code, metric values), and that is the one place a deliberate second family is welcome.

**Fixed rem scale, ratio ~1.125-1.2. No clamp() display headings.** Users view at consistent DPI; a fluid h1 that shrinks inside a sidebar looks worse, not better.

| Token | rem | px | Use |
|---|---|---|---|
| `--text-xs` | 0.75 | 12 | dense table cells, badges, meta |
| `--text-sm` | 0.8125 | 13 | secondary labels, captions |
| `--text-base` | 0.875 | 14 | default UI body, table body, inputs |
| `--text-md` | 1.0 | 16 | prose body, primary reading |
| `--text-lg` | 1.125 | 18 | section titles, card headers |
| `--text-xl` | 1.375 | 22 | page title |
| `--text-2xl` | 1.625 | 26 | top-level screen title (rare) |

Weights: 400 body, 500 labels/UI, 600 titles/emphasis. Line-height: 1.5-1.6 for prose, 1.35-1.45 for dense UI rows, 1.2 for single-line titles. Prose `max-width` 65-75ch; tables and data regions may run 120ch+. Use a tabular-nums feature on any column of numbers so digits align.

## Spacing scale

4 / 8 base. Steps: 2, 4, 6, 8, 12, 16, 20, 24, 32, 40, 48, 64 (px). Vary spacing for rhythm: tight groupings (4-8) for related items, generous separations (24-48) between regions. Do not use the same value everywhere; monotonous spacing reads as machine output.

## Color

OKLCH throughout. Restrained is the floor: a single surface can earn Committed color (one category color carrying a report) but the default is tinted neutrals plus one accent under ~10% of the surface.

**Surface ramp** (background to raised). Tinted neutrals add only **+0.005 to +0.015 chroma** toward the brand hue, never a default warm/cool tint by reflex.

- `--bg` page ground
- `--surface` content panels, the main reading plane
- `--surface-raised` cards, inputs, popovers (one hairline step up, not a glow)
- `--chrome` the **second neutral layer**: sidebar / toolbar / top-bar, offset slightly cooler or warmer than `--surface` so chrome reads as a different plane from content
- `--border` hairline dividers and component edges
- `--border-strong` emphasized edges, focus ring base

**Text ramp** (ink to faint), each verified for contrast against its intended surface:

- `--ink` headings, strong
- `--text` body
- `--text-muted` captions, meta (still >=4.5:1 on its surface)
- `--text-faint` subdued, non-essential
- `--text-disabled` disabled

**Accent (one committed UI accent):**

- `--primary` (the single UI accent in the brand direction: warm amber/copper). Primary action, current selection, focus, and active state. Nothing decorative. Everything not action/selection/state is neutral.

The brand direction (`reference-aesthetics.md` direction 0) commits the PRODUCT UI to ONE accent (warm amber/copper), per the standard single-accent product rule. The two-tone cool-blue + warm-amber pairing lives ONLY in the logo / brand mark and the rare circuit-neural signature moments, NOT in the UI. Do not reintroduce blue as a second UI accent. If blue appears in the UI at all it is only the muted, dim `--info` state, kept clearly distinct from the amber so it never reads as a second accent.

Note: a sibling product (the brand-family sibling that shares this navy ground) uses blue (`#398BD8`) as its product accent. NeoCortex deliberately uses amber instead so it has a distinct identity on the shared navy foundation.

**Semantic states** derive from a small set, each with a surface tint and a foreground that passes contrast: `--success`, `--warning`, `--danger`, `--info`. Keep them low-saturation on inactive states; full saturation only on the active meaning.

## Elevation (hairline-first)

Default elevation is a **1px border**, not a shadow. Reserve `box-shadow` for surfaces that genuinely float above the page (dropdowns, popovers, dialogs, toasts, command palette). Never pair a 1px border with a wide diffuse shadow on the same card; that ghost-card pairing is a generated-UI tell. Pick one: a defined edge, or a soft elevation.

- `--elev-0` flush, border only
- `--elev-1` raised panel, border + faint inset or 1px shadow
- `--elev-overlay` true overlays only: soft shadow, no decorative glow

## Radius scale

Small and consistent. Cards top out at 12-16px; full-pill only for tags/badges. Picking 24px+ on a card is a tell.

- `--radius-sm` 4px (inputs, small controls)
- `--radius-md` 8px (buttons, cards default)
- `--radius-lg` 12px (panels, dialogs)
- `--radius-pill` 999px (badges, avatars, tags only)

## Motion tokens

State-only, 150-250ms, ease-out only. See `motion-and-density.md` for the budget.

- `--dur-fast` 120ms (hover, focus)
- `--dur` 180ms (most state transitions)
- `--dur-slow` 240ms (panel/sheet open)
- `--ease-out` `cubic-bezier(0.22, 1, 0.36, 1)` (ease-out-quint; no bounce, no elastic)

## Z-index scale (semantic, never 999/9999)

- `--z-base` 0
- `--z-dropdown` 1000
- `--z-sticky` 1100
- `--z-overlay` 1200 (sheet/dialog backdrop)
- `--z-modal` 1300
- `--z-toast` 1400
- `--z-tooltip` 1500

## Default instantiation (NeoCortex brand, copy-paste)

The locked brand direction (`reference-aesthetics.md` direction 0). A deep, slightly-blue near-black navy ground (NOT pure black, NOT flat: the ramp steps carry subtle layered depth), ONE committed UI accent (warm amber/copper), and a true off-white light theme at near-zero chroma (anti-cream). Both themes are first-class. The amber accent is a copper-leaning amber, not safety-orange and not a glowing neon. No colored glow; hairline edges and flat inks only.

The dark ground ramp below is **sourced from the sibling product's design system for brand-family consistency** (the two products share the same navy foundation): the hex values are the source of truth, the OKLCH next to each is its equivalent so the token system stays consistent.

```css
/* DARK theme (default) */
:root {
  /* dark navy ground ramp -- sourced from the sibling product's design system */
  /* (brand-family consistency). Hex is the source of truth; oklch is the equivalent. */
  --bg-deep:        oklch(15.9% 0.011 268);  /* #0B0D12  page base, the deepest layer */
  --chrome:         oklch(19.1% 0.015 267);  /* #11141B  bg-elevated: topbar, sidebars, chrome */
  --bg:             oklch(15.9% 0.011 268);  /* #0B0D12  page ground == bg-deep */
  --surface-sunken: oklch(16.9% 0.013 271);  /* #0d0f15  inset areas inside cards/panels */
  --surface:        oklch(20.5% 0.017 269);  /* #14171F  content panels, main reading plane */
  --surface-raised: oklch(20.5% 0.017 269);  /* #14171F  cards, inputs, popovers */
  --overlay:        oklch(22% 0.018 269);     /* overlay/popover ground for true floats */
  --border:         oklch(24.0% 0.018 271);  /* #1C1F28  subtle dividers / hairlines */
  --border-strong:  oklch(31% 0.018 268);     /* emphasized edges, focus ring base */

  /* text ramp (5 tiers; near-zero chroma so they never tint the navy) */
  --ink:           oklch(96% 0.004 265);   /* headings, strong */
  --text:          oklch(90% 0.004 265);   /* body */
  --text-muted:    oklch(74% 0.006 265);   /* captions, meta (>=4.5:1 on surface) */
  --text-faint:    oklch(63% 0.006 265);   /* subdued, non-essential */
  --text-disabled: oklch(52% 0.006 265);   /* disabled */

  /* ONE committed UI accent: warm amber/copper. Action / selection / focus / active only. */
  --primary:        oklch(72% 0.135 60);   /* warm amber/copper (not safety-orange, not neon) */
  --primary-ink:    oklch(20% 0.04 60);    /* dark text on the amber accent */

  /* semantic states (tuned to coexist with a single amber primary without clashing; */
  /* low chroma until the meaning is active) */
  --success: oklch(70% 0.14 155);          /* green, hue-separated from amber */
  --warning: oklch(86% 0.15 102);          /* yellow (pushed off the amber primary so the two never confuse); pair with an icon, not hue alone */
  --danger:  oklch(62% 0.19 22);           /* red, clearly apart from amber */
  --info:    oklch(66% 0.07 240);          /* muted/dim blue ONLY: info state, never a second accent. Low chroma so it stays clearly distinct from amber */

  /* radius / motion */
  --radius-sm: 4px; --radius-md: 8px; --radius-lg: 12px; --radius-pill: 999px;
  --dur-fast: 120ms; --dur: 180ms; --dur-slow: 240ms;
  --ease-out: cubic-bezier(0.22, 1, 0.36, 1);
}

/* LIGHT theme (companion, first-class): true off-white at near-zero chroma, anti-cream */
:root[data-theme="light"], .light {
  --bg-deep:        oklch(96% 0.003 265);
  --bg:             oklch(98.5% 0.002 265); /* true off-white, anti-cream (chroma ~0.002, not warm) */
  --surface:        oklch(100% 0 0);
  --surface-raised: oklch(99% 0.002 265);
  --surface-sunken: oklch(97.5% 0.003 265);
  --chrome:         oklch(97% 0.004 265);   /* a hair cooler, so chrome reads apart from content */
  --overlay:        oklch(100% 0 0);
  --border:         oklch(90% 0.004 265);
  --border-strong:  oklch(82% 0.006 265);

  --ink:           oklch(22% 0.020 265);
  --text:          oklch(30% 0.018 265);
  --text-muted:    oklch(46% 0.014 265);    /* >=4.5:1 on off-white */
  --text-faint:    oklch(58% 0.012 265);
  --text-disabled: oklch(68% 0.010 265);

  --primary:        oklch(56% 0.13 58);     /* amber accent darkened for contrast on light */
  --primary-ink:    oklch(99% 0.01 60);     /* near-white text on the darkened amber */

  --success: oklch(55% 0.15 155);
  --warning: oklch(74% 0.15 100);           /* yellow, kept off the amber primary */
  --danger:  oklch(54% 0.20 22);
  --info:    oklch(54% 0.08 240);           /* muted blue info only, never a second accent */
}
```

Both themes are a real requirement, not an afterthought; the brand ships dark and light of equal standing. Pick the default per the one-sentence physical scene (who uses this, where, under what light), but build both. The off-white light ground is a true near-zero-chroma white, never a cream/sand/paper body (the banned warm-neutral band). The amber `--primary` is the ONLY UI accent: if blue appears in the UI it is only the dim `--info` state, never a second accent. `--warning` is pushed toward yellow and should be paired with an icon (not hue alone) so it is never confused with the amber primary. The circuit-neural motif (thin 1px traces + node dots) is the signature element, spent once per screen per `reference-aesthetics.md`; it is NOT a token here because it is graphic, not color, and must never become a tiled texture. The cool-blue + warm-amber two-tone is reserved for the logo/mark and those rare signature moments, never the UI.

## shadcn / Tailwind wiring

Map the slots onto shadcn's variable names so its components inherit the system instead of fighting it:

- `--background` <- `--bg`, `--card` / `--popover` <- `--surface-raised`, `--muted` <- `--chrome`
- `--foreground` <- `--text`, `--muted-foreground` <- `--text-muted`
- `--primary` <- `--primary`, `--primary-foreground` <- `--primary-ink`
- `--accent` <- a low-chroma hover tint of `--chrome`, NOT a second bright color (shadcn's `accent` is a hover surface, not a brand accent; keep your real meaning accent separate)
- `--border` / `--input` <- `--border`, `--ring` <- `--primary`
- `--destructive` <- `--danger`

In `tailwind.config`, extend `fontFamily` with the one sans (+ optional mono), `fontSize` with the fixed rem scale above, `borderRadius` with the radius tokens, `transitionTimingFunction.out` with `--ease-out`, and `zIndex` with the semantic scale. Do not let arbitrary `[9999]` z-index or off-scale radii into components; they bypass the contract.
