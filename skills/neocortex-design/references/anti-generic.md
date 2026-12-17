# Anti-generic ruleset

The highest-leverage file. Read it on every build. It consolidates the anti-AI rules into three parts plus the reflex check. The brand-vs-product distinction is explicit so the rules never contradict each other: the DASHBOARD-OVERRIDES section flags exactly where product-register advice inverts landing-page advice.

## The product slop test (the real bar)

Not "would someone say AI made this." Familiarity is often a feature in a product. The test is: **would a power user of Linear, Stripe, Raycast, or Notion sit down at NeoCortex and trust it, or pause at every subtly-off component?**

Product UI's failure mode is **strangeness without purpose**, not plainness: over-decorated buttons, mismatched form controls, gratuitous motion, display fonts where labels should be, invented affordances for standard tasks. The tool should disappear into the task. A plain, correct table beats a "designed" one with a custom scrollbar and a hover-glow.

## The two-altitude reflex check

Run before building and again before delivering. The second altitude catches what the first misses.

- **First-order:** could someone guess the theme + palette from the category alone ("personal-AI OS dashboard")? If yes, you reached for the first training-data reflex (almost always purple/violet glow on near-black). Rework the scene sentence and color strategy until the answer is not obvious from the domain.
- **Second-order:** could someone guess it from category + the obvious anti-reference ("AI OS that is NOT purple-glow -> terminal-green-on-black", "AI tool that is NOT terminal -> editorial cream")? If yes, you only dodged the first cliche and fell into the second. Rework until **both** answers are non-obvious. Distinctiveness should come from layout, density, color discipline, and state polish, so the palette alone should not give the game away.

## BAN list (match and rewrite)

If you are about to write any of these, stop and rewrite the element with different structure.

**Color / surface**
- Purple/violet gradients and cyan-on-dark. The single most recognizable AI tell.
- The "cyan-on-dark glowing AI tool" trap specifically (pure cyan, neon glow, sci-fi HUD), and the glowing-orange HUD. The brand UI commits to ONE accent, a copper-leaning warm amber/copper (not safety-orange, not a glowing neon); no colored box-shadow glow (hairline edges, flat inks); the amber is bound to action/selection/state, not sprinkled. The cool-blue + warm-amber two-tone is a LOGO / signature treatment only, NOT a UI accent pairing; if blue appears in the UI it is only the dim info state. See the single-accent note below. It is NOT a license to glow or to tile circuitry.
- Dark mode with colored box-shadow glow accents (the default "cool" look). Use subtle purposeful lighting or skip the glow.
- Cream / sand / beige / paper / parchment page background (the warm-neutral band, L 0.84-0.97, C < 0.06, hue 40-100). Token names like `--paper`, `--cream`, `--sand`, `--linen` are tells in themselves.
- Gradient text (`background-clip: text` over a gradient). Decorative, never meaningful. Solid color; emphasis via weight or size.
- Side-stripe accents: `border-left`/`border-right` > 1px as a colored accent on cards, list items, callouts, alerts.
- Repeating-linear-gradient stripe backgrounds in `body:before` or section backgrounds.
- Gray text on a colored background (washes out). Use a darker shade of the background's own hue, or a transparency of the text color.
- **Opaque / tinted backgrounds behind text.** A hue at 8-15% alpha under coloured text (`--attn-soft`, `--green-bg`, `rgba(hue,.10)`, `color-mix(... hue N%,transparent)`) is banned in every register. A colour is a SOLID fill with dark ink on it, plain coloured text, or a line. Badges/pills/chips are solid-filled. Alerts are a greyscale panel plus a 2px coloured left rule. Count pips, active tabs and hover rows are neutral white-alpha, never a hue tint. Only a focus ring and a modal scrim may be an alpha fill. The owner's standing rule, 2026-09-06.

**Layout / structure**
- Centered headline + paragraph + button hero block. (Landing reflex; a dashboard rarely has a hero at all.)
- Identical 3-column icon-top card grid: same-sized cards, rounded-square icon tile above a heading above text, repeated endlessly.
- Nested cards (cards inside cards). Always wrong. Flatten with spacing, type, and dividers.
- The icon-tile-stacked-above-heading feature card. The universal generator shape.
- Decorative numbered section markers (01 / 02 / 03) used as scaffolding. Numbers earn their place only when the content actually is an ordered sequence.
- Small-caps tracked eyebrow / kicker labels above sections. Estate rule bans these outright; they are also the saturated AI scaffold.
- Ghost-card pairing: a 1px border AND a wide diffuse shadow (blur >= 16px) on the same element. Pick one.
- Over-rounded cards/sections/inputs (radius >= 24px). Cards top out at 12-16px.

**Type**
- A single page set in Inter or Roboto, AND the newer AI-wave monoculture for brand surfaces: Geist, Space Grotesk, Plus Jakarta Sans, Fraunces. (Familiar system sans is fine in the product register; see overrides. The ban is on reaching for the monoculture face as the distinctive choice.)
- Oversized italic serif (Fraunces / Recoleta / Playfair / Newsreader-italic) as a hero headline.
- Flat type hierarchy: sizes too close to read as hierarchy.

**Motion / icon**
- Bounce or elastic easing. Real objects decelerate smoothly; use ease-out exponential.
- Image scale/rotate on hover (including Tailwind `group-hover:scale` on a child image).
- Emoji used as bullets or interface icons. Use a single consistent icon set (Lucide) at a consistent weight.

**Copy**
- Marketing buzzwords (streamline / empower / supercharge / world-class / enterprise-grade / next-generation / cutting-edge).
- Aphoristic-cadence copy as a pattern ("Not a feature. A platform." / "X. Just Y.").
- Em dashes and en dashes. Estate rule: use periods, commas, parens, single hyphens.

## DO list (what genuinely-designed looks like)

- **Distinctive type contrast through hierarchy, not exotic faces:** one tuned sans, deliberate weight/size/tracking steps, tabular numerals for data. Contrast comes from the scale, not a second display font.
- **One dominant color plus one sharp accent.** The dominant tone carries the surface; the accent appears only on primary action, current selection, and state. A second neutral layer (chrome) separates sidebar/toolbar from content. The NeoCortex brand UI (`reference-aesthetics.md` direction 0) commits to ONE accent, warm amber/copper, per the standard single-accent product rule. The cool-blue + warm-amber two-tone (the two hemispheres, the input->output loop) is reserved for the LOGO / brand mark and the rare circuit-neural signature moments, NOT the UI. Do not split UI roles into a cool/warm dual-accent system. If blue appears in the UI it is only the muted, dim info state, kept clearly distinct from the amber so it never reads as a second accent. (Note: the sibling product, which shares this navy ground, uses blue; NeoCortex uses amber deliberately for a distinct identity.)
- **Circuit-neural motif as a signature spent once per screen.** The brand's thin 1px traces + node-dots are the one allowed graphic flourish (logo/mark, a section divider, an empty-state illustration, a loading/processing indicator, or a very quiet background texture far behind content). BANNED as wallpaper, as a texture on every card, or tiled across a grid. Tiling it is the second-order "circuit-board AI" cliche; spend it in one place per screen (the Chanel rule).
- **Layered atmospheric backgrounds kept quiet.** Subtle depth (a faint gradient field, a low-contrast grain, a tinted panel offset) is fine when it stays in the background and never competes with content or text legibility.
- **Intentional density.** Group with a 12-col bento (span-4/6/8), spacing, and dividers. Tables can run dense. Density is a virtue when users need the data.
- **Real states.** Every interactive component ships its full vocabulary; skeletons not spinners; empty states teach; errors say what broke and how to fix it.
- **Hairline-first elevation.** A 1px border is the default separator. Shadow is reserved for things that truly float.

## DASHBOARD-OVERRIDES (where product inverts landing-page advice)

These are the places a landing-page source will steer you wrong. In NeoCortex (product register), the override wins.

| Landing-page advice | NeoCortex override (product register) |
|---|---|
| Pair a characterful display font with a body font. | **One well-tuned sans for everything** (headings, labels, buttons, body, data). Never a display font in a label, button, or data cell. A mono as a second role only. |
| Familiar system sans is a tell; pick something distinctive. | **Familiar/system sans is permitted and good** (Inter, SF Pro, system-ui). Distinctiveness comes from layout, density, color discipline, state polish, not the face. |
| Fluid clamp() headings that scale with the viewport. | **Fixed rem type scale** (ratio ~1.125-1.2). A heading that shrinks inside a sidebar looks worse. |
| The hero is a thesis; open with a signature moment. | **No hero.** A dashboard loads into a task. Open with the work, not a statement. |
| Orchestrated page-load motion sequence; staggered reveals. | **No page-load choreography.** Motion is state-only, 150-250ms, ease-out. Users are in flow and do not want to watch it load. |
| Spend boldness on one signature element. | **Spend discipline on consistency.** The same button shape, form-control vocabulary, and icon style screen to screen is the virtue. Delight is saved for moments, not pages. |
| Cards and generous whitespace to feel premium. | **Density is a virtue; cards are the lazy answer.** Group with bento, spacing, dividers. No nested cards. Modal is the last resort. |
| Committed or drenched color carries the brand. | **Restrained is the floor.** Accent under ~10%, on action/selection/state only. A single surface can earn Committed color; the default does not. |

## A11y floor (always)

- Body text >= 4.5:1 contrast against its surface, placeholders included; large text >= 3:1. The most common failure is muted gray body text on a tinted near-dark or near-white; bump toward the ink end if it is even close.
- Visible keyboard focus on every interactive element.
- No skipped heading levels. Semantic landmarks for nav/main/aside.
- Every animation has a `prefers-reduced-motion: reduce` alternative.
