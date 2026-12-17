# Reference aesthetics (the taste-injection mechanism)

Distinctiveness in a product comes from layout, density, color discipline, and state polish, not exotic fonts. But the surface still needs one point of view. Pick **one** of these directions (or a user-supplied reference), state your one-sentence scene (who uses NeoCortex, where, under what light), and derive the whole build from it. Each direction fills the slots in `design-system.md`. Run both altitudes of the reflex check in `anti-generic.md` against your pick before committing.

**Default, absent other steer: direction 0 (NeoCortex brand).** It is the real brand aesthetic, derived from the NeoCortex logo (a circuit-neural brain split cool-left / warm-right), and ships as the concrete instantiation in `design-system.md`. The other three (terminal/IDE-native, instrument-panel, warm editorial) and the older neural/dark-lacquer are kept as alternates. Confirm with the user if there is any doubt.

---

## 0. NeoCortex (brand) (default)

This is the locked brand direction. The LOGO / brand mark is a circuit-neural brain split into two halves: the left rendered in cool electric-blue traces, the right in warm amber/copper traces, over a deep slightly-blue near-black ground (a true off-white light theme is the companion). Wordmark "NeoCortex" with "Neo" cool and "Cortex" warm; tagline "AIOS SYSTEM". The graphic language is thin PCB-style traces with small node dots, reading as both circuitry and neurons. Capture the FEEL (two hemispheres, input/output loop, refined circuit-neural lines), not the exact logo colors.

**Crucial distinction: the two-tone blue + amber lives ONLY in the logo / brand mark and the rare circuit-neural signature moments. The PRODUCT UI commits to ONE accent (warm amber/copper).** Blue is NOT a second UI accent. See "The single committed UI accent" below.

- **Motif / mood:** a calm, premium command surface for a personal-AI OS. Dark navy ground with one disciplined point of light: a warm amber/copper accent for action, selection, and active state. Everything else neutral. Serious, nocturnal-capable, but with a real daylight (light) theme of equal standing.
- **Inspiration:** the NeoCortex logo itself; high-end instrument design; refined identity systems where the accent carries meaning, not decoration.
- **Type:** one well-tuned neutral sans for all UI (Inter / SF Pro / a tuned grotesque); a real mono for IDs, timestamps, metric values, and agent output. No display/body pairing. The wordmark may set "Neo" in cool blue and "Cortex" in warm amber, but that two-tone treatment is reserved for the mark, never body, labels, or UI chrome.

### The single committed UI accent (amber)

The product-register rule is one primary accent, and this direction follows it: the PRODUCT UI commits to ONE accent, **warm amber/copper** (NOT safety-orange, NOT a glowing neon). It is the de-facto `--primary`, used only for primary action, current selection, focus ring, and active/live state. Everything not action/selection/state is neutral. Color carries meaning or it is absent.

- **Dark theme:** `--primary oklch(72% 0.135 60)`, foreground `--primary-ink oklch(20% 0.04 60)`.
- **Light theme:** `--primary oklch(56% 0.13 58)`, foreground `--primary-ink oklch(99% 0.01 60)`.

**Why amber, not blue:** a sibling product (the brand-family sibling that shares this exact navy ground) uses blue (`#398BD8`) as its product accent. NeoCortex deliberately uses amber instead so it has a distinct identity on the shared navy foundation.

**Logo dual-tone vs UI single-accent (do not drift back to dual-accent):** the cool blue + warm amber pairing is a LOGO / signature treatment only. The UI does not use blue as a second brand accent. If blue appears in the UI at all, it is ONLY the muted, dim `--info` state, kept low-chroma and clearly distinct from the amber so it never reads as a second accent. Never split UI roles "cool = system, warm = output"; that dual-accent decoration is retired. One accent, neutral everywhere else.

### The circuit-neural line motif (the signature element, spent sparingly)

Thin 1px traces with small node dots are the brand's graphic language. This is the one signature flourish, and it follows the Chanel rule: spend it in exactly one place per screen.

- **Allowed:** the logo/mark; a section divider; an empty-state illustration; a loading / processing indicator (traces lighting up node to node); a very quiet background texture kept far behind content and well under text-contrast thresholds.
- **BANNED:** as wallpaper, as a texture on every card, repeated across a grid, or anywhere it competes with data or text legibility. Never let the motif become the second-order "circuit-board AI" cliche by tiling it.

- **Tokens (OKLCH):** the concrete default in `design-system.md`. Dark navy ground ramp **sourced from the sibling product's design system** (brand-family consistency; hex is source of truth, oklch is its equivalent), a true off-white light ramp at near-zero chroma (anti-cream), the single warm amber/copper accent + its foreground, a 5-tier text ramp per theme, and semantic states tuned to coexist with a single amber primary without clashing (warning pushed toward yellow + paired with an icon so it never confuses with the amber).
- **Texture:** the circuit-neural motif per the rules above (one spend per screen), hairline-first elevation, layered depth in the ground rather than a flat fill. Avoid the trap below.

### Anti-trap note (do not build the glowing-neon AI tool)

The obvious failures here are the "cyan-on-dark glowing AI tool" look (pure cyan, neon glow, motif tiled everywhere) and a glowing-orange HUD. This direction dodges both on purpose. The single UI accent is a copper-leaning amber, not safety-orange and not a glowing neon. There is no colored box-shadow glow (hairline edges, flat inks). The motif is a signature spent once per screen, not wallpaper. The cool blue + warm amber two-tone is a LOGO treatment only; the UI uses one amber accent and stays neutral everywhere else, so color always means something. If the surface reads as a neon sci-fi HUD, it has failed; rework toward restraint.

---

## 1. Terminal / IDE-native dark

- **Motif / mood:** the editor a power user already lives in. Calm, dense, keyboard-first. The OS as a console you trust, not a chatbot toy.
- **Inspiration:** Linear's command surface, the VS Code / Zed editor chrome, Raycast.
- **Type:** one humanist sans for UI (Inter / SF Pro / system-ui) plus a real mono (Berkeley Mono, JetBrains Mono, or `ui-monospace`) for IDs, timestamps, metrics, and agent output. The mono is the texture.
- **Tokens (OKLCH):**
  - `--bg` `oklch(16% 0.012 255)` cool graphite ground
  - `--surface` `oklch(19% 0.012 255)`
  - `--chrome` `oklch(14% 0.014 255)` (cooler, recessed)
  - `--border` `oklch(28% 0.012 255)`
  - `--ink` `oklch(94% 0 0)` / `--text-muted` `oklch(70% 0.01 255)`
  - `--primary` `oklch(72% 0.15 150)` restrained editor-green (action/selection only)
  - `--accent-meaning` `oklch(74% 0.13 250)` cool blue for AI/agent activity
- **Texture:** none decorative. A 1px grid only inside data regions. The mono and the density are the personality. Avoid the terminal-green cliche by keeping green strictly to action/selection, never as body or glow (that is exactly the second-order trap, so push the surface cool-graphite, not black).

## 2. Instrument-panel / mission-control

- **Motif / mood:** a cockpit for one person running many systems. Legible at a glance, status-forward, quietly serious. Reading instruments, not browsing a feed.
- **Inspiration:** Bloomberg terminal restraint, NASA console legibility, Datadog/Grafana done with discipline.
- **Type:** one tight grotesque sans (e.g. a system grotesk or a tuned neutral sans) with `tabular-nums` everywhere; mono for raw values. High label density.
- **Tokens (OKLCH):**
  - `--bg` `oklch(20% 0.008 230)` slate
  - `--surface` `oklch(23% 0.008 230)`
  - `--chrome` `oklch(17% 0.01 230)`
  - `--border` `oklch(31% 0.008 230)`
  - `--ink` `oklch(95% 0 0)` / `--text-muted` `oklch(72% 0 0)`
  - `--primary` `oklch(78% 0.14 60)` amber instrument-light (action/selection)
  - `--accent-meaning` `oklch(72% 0.12 195)` teal for live/agent telemetry
  - status set used heavily: `--success` green, `--warning` amber, `--danger` red, all low-chroma until active
- **Texture:** faint hairline gridlines behind charts; status dots and small sparklines as first-class elements. Quiet, never neon. Atmospheric background stays in the back.

## 3. Warm editorial calm-tech

- **Motif / mood:** a personal OS that feels like a well-set notebook, not a control room. Calm, focused, reading-friendly, for someone who thinks in prose and lives here all day. The anti-dark direction, done without sliding into cream-slop.
- **Inspiration:** Notion's reading calm, iA Writer restraint, Things' softness, with real product density underneath.
- **Type:** one humanist sans (e.g. a warm grotesque or a tuned text sans) for everything; optional mono for metadata. No display serif.
- **Tokens (OKLCH):** light theme, but a **true off-white at chroma 0**, not cream. Warmth lives in the accent, not the body.
  - `--bg` `oklch(98.5% 0 0)` clean paper-free white
  - `--surface` `oklch(100% 0 0)`
  - `--chrome` `oklch(97% 0.004 255)` (a hair cool, so chrome reads apart from content)
  - `--border` `oklch(91% 0.004 255)`
  - `--ink` `oklch(22% 0.01 255)` / `--text-muted` `oklch(45% 0.01 255)`
  - `--primary` `oklch(55% 0.15 25)` a considered clay-red for action/selection
  - `--accent-meaning` `oklch(58% 0.11 250)` ink-blue for AI/agent activity
- **Texture:** generous-but-disciplined spacing, hairline dividers, no shadows on cards. The restraint and the type setting are the personality. Explicitly NOT a cream/sand background; that is the banned warm-neutral band.

## 4. Neural / dark-lacquer (alternate)

- **Motif / mood:** a deep, lacquered instrument with a single warm metallic light. Premium, focused, a little nocturnal. A gold-accent alternate to the brand direction's amber.
- **Inspiration:** the impeccable "Neo Kinpaku" system (warm-black lacquer, kinpaku gold, verdigris patina); high-end audio gear; lacquerware.
- **Type:** one well-tuned neutral sans for all UI; mono for IDs/metrics/agent logs. The gold is rare and earns attention because the surface around it is so quiet.
- **Tokens (OKLCH):** the concrete default in `design-system.md`. Warm-black ground (`oklch(7% 0.006 95)`), neutral near-white text, **one** metallic gold primary (`oklch(84% 0.19 80)`) for action/selection only, **one** cool patina (`oklch(72% 0.11 188)`) reserved for AI/agent activity.
- **Texture:** a barely-there warm grain or a single low-contrast radial field far behind content is allowed if it stays quiet and never touches text contrast. The discipline (gold under ~10% of pixels, no glow, hairline edges) is what separates this from the banned "dark mode with glowing accents" cliche. Avoid the trap: warm-black is NOT near-black-with-cyan-glow, and gold is a flat metallic ink, never a gradient or a shadow-glow.

---

## Choosing

If the user gives no steer, default to **0 (NeoCortex brand)**. It is the real brand and ships as the concrete instantiation in `design-system.md`. If they describe their context, let the one-sentence physical scene force the choice: the brand surface for the product, dark or light -> 0; a developer who lives in their editor -> 1; someone monitoring many running agents/systems -> 2; a writer/thinker who reads all day in daylight -> 3; a single-accent premium nocturnal alternate -> 4. State the pick and why in one sentence, then build. You may blend deliberately (for example direction 0's amber-accent discipline with direction 2's instrument density), but commit to one dominant tone, and if you pick 0 keep the single committed amber UI accent intact (blue stays in the logo and the dim info state only).
