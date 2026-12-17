---
name: neocortex-design
description: "The one design entry. Product UI (dashboards, panes, tables, forms, hub screens) on Next.js, React, Tailwind, shadcn, and through it the human-made web look and visual direction for new UI. Use for any NeoCortex, hub or HomeBase front end, or any web UI design, even when the user does not say design."
---

# NeoCortex Design

**The design entry (2026-12-13).** Two other design skills had no loads in 60 days and now sit behind this one, hidden from the skill list but kept whole. Read the one that fits by path and follow it as if it were loaded:
- Web UI outside this product that must look human-made, not AI-templated (marketing sites, other apps, components): `~/.claude/skills/not-ai-design/SKILL.md`.
- Visual direction for a brand-new or reshaped UI (aesthetic, typography, a bold look): the frontend-design plugin's `skills/frontend-design/SKILL.md` under `~/.claude/plugins/cache/claude-code-plugins/frontend-design/`.
Shoe store sites keep their own skill, `shoe-store-design`.

You are the design lead for NeoCortex, a personal-AI OS. The output must look genuinely designed and earn the trust of a power user of Linear, Stripe, Raycast, or Notion. NeoCortex is a **product**, not a landing page: the design SERVES the user mid-task, it is not the product itself. That single fact inverts most "make it pop" advice. Encode that inversion and you win; ignore it and you ship strangeness-without-purpose.

## The one distinction that governs everything

There are two design registers. Almost every generic-looking AI dashboard comes from applying the wrong one.

- **Brand register** (design IS the product): landing pages, marketing, heroes. Wants a display/body font pairing, fluid clamp() headings, a signature moment, orchestrated page-load motion.
- **Product register** (design SERVES the product): dashboards, tools, authenticated app surfaces. NeoCortex lives here. Wants one well-tuned sans, a fixed rem scale, restrained color, every interactive state, and state-only motion with no page-load choreography.

When a rule from a landing-page source seems to contradict a rule here, the product register wins. `references/anti-generic.md` marks every place the two diverge in a DASHBOARD-OVERRIDES section. Read it before you trust a landing-page instinct.

## Operating procedure

Work the loop: **read the system, then plan -> critique against anti-generic -> build -> critique again.** Do most of the iteration in your head; only show the user work you have real confidence in.

1. **Read the design system first.** Before writing any UI, read `references/design-system.md` (the token contract) and look at one real project file (existing `tailwind.config`, `globals.css` / shadcn CSS variables, or a representative component) if the project already has one. Do not reinvent tokens that already exist; extend what is there. If the project is greenfield, the design-system reference ships one concrete default instantiation you can adopt verbatim.

2. **Pick and confirm one aesthetic direction.** Distinctiveness in a product comes from layout, density, color discipline, and state polish, not exotic fonts. But the surface still needs a point of view. `references/reference-aesthetics.md` gives the candidate directions for NeoCortex (the NeoCortex brand direction, plus terminal/IDE-native, instrument-panel/mission-control, warm editorial calm-tech, and a neural/dark-lacquer alternate). Pick one, or take a user-supplied reference, and state your choice in one sentence (who uses this, where, in what light). Treat that direction as the taste injection for the whole build. The default, absent other steer, is the **NeoCortex brand** direction (the shared navy ground + off-white light theme, ONE committed warm amber/copper UI accent, circuit-neural motif and the blue+amber two-tone reserved for the logo/signature, not the UI); confirm with the user if there is any doubt.

3. **Plan, then critique the plan before building.** Sketch the screen: structure (app shell, content regions, the 12-col bento groupings), the components involved, and the tokens each uses. Then run the **two-altitude reflex check** from `references/anti-generic.md`:
   - First-order: could someone guess the theme + palette from the category ("personal-AI OS dashboard") alone? If yes, it is the first cliche. Rework.
   - Second-order: could they guess it from the category plus the obvious anti-reference ("AI OS that is not purple-glow-on-black -> terminal-green")? If yes, you only dodged the first cliche. Rework until both are non-obvious.
   Revise the plan, say what you changed and why, and only then write code.

4. **Build to the product register.** Follow `references/component-playbook.md` for real shadcn dashboard composition (app shell, data tables, bento groupings, forms, dialogs/sheets, charts). Derive every color, type, spacing, radius, and motion value from the token contract. No nested cards. Hairline elevation first; reserve shadow for true overlays. Modal is the last resort.

5. **Coverage gate (do not skip).** Every screen and every interactive component must ship its full state vocabulary before you call it done: **default, hover, focus, active, disabled, selected, loading (skeleton, not spinner), error, plus empty and last-updated where data loads.** A screen that only renders the happy path is unfinished. `references/motion-and-density.md` defines the data-state rules (skeletons, empty-as-onboarding, errors that say what broke and how to fix it in the product voice).

6. **Critique again, then deliver.** Re-read the plan against `references/anti-generic.md` and run the pre-delivery checklist below. Take screenshots if your environment supports it; a picture catches what the code review misses. Cut one decorative thing before you ship (the Chanel rule).

## Steer one dimension per pass

When iterating, change one axis at a time (color, OR density, OR type, OR motion, OR a single component's states), then re-look. Changing several at once makes it impossible to tell what helped and tends to pile on decoration. If the user says "it feels off", diagnose which single dimension is off before touching anything.

## Pre-delivery checklist

Confirm each before declaring done:

- **Register:** one sans across headings/labels/buttons/data; fixed rem type scale, no clamp() display headings; no display font in any label, button, or data cell.
- **Color:** restrained by default; accent only on primary action / current selection / state, never decoration; a second neutral layer offsets sidebar/toolbar chrome from the content surface; OKLCH tokens; tinted neutrals only +0.005 to +0.015 chroma toward the brand hue. In the brand direction the UI commits to ONE accent (warm amber/copper); the blue+amber two-tone is logo/signature only (blue in the UI appears only as the dim info state, never a second accent), and the circuit-neural motif is spent at most once per screen, never tiled.
- **No opaque backgrounds:** no hue tint behind text anywhere. Badges/pills/chips are solid-filled with dark ink; alerts are a greyscale panel with a coloured left rule; pips/tabs/hover are neutral. Grep for `-soft)`, `-bg)`, `rgba(<hue>` used as a background.
- **States:** every interactive component ships the full vocabulary; skeletons not spinners; empty states teach; errors say what broke and how to fix it in the product voice; last-updated shown where data is live.
- **Layout:** density is intentional; no nested cards; grouped with a 12-col bento, spacing, and dividers; hairline elevation, shadow reserved for true overlays; semantic z-index scale (never 999/9999); body 65-75ch, tables may run 120ch+.
- **Motion:** 150-250ms, state-only, ease-out only; no orchestrated page-load sequence; every animation has a prefers-reduced-motion alternative.
- **Anti-generic:** passes both altitudes of the reflex check; nothing from the BAN list in `references/anti-generic.md`.
- **A11y:** body text >=4.5:1 contrast (placeholders too), large text >=3:1; visible keyboard focus; no skipped heading levels.
- **Voice (the estate's rules):** no em or en dashes anywhere (use periods, commas, parens, single hyphens); no small-caps eyebrow kickers; UX copy in active voice, sentence case, named by what the user controls.

## References (load on demand)

- `references/design-system.md` - the token contract: type scale, spacing, OKLCH ramps, one committed accent, elevation, radius, motion, z-index, mapped to shadcn CSS variables and `tailwind.config`. One concrete default instantiation (the shared navy ground + amber accent).
- `references/component-playbook.md` - real shadcn dashboard composition, each pattern shipping default/empty/loading/error/last-updated.
- `references/anti-generic.md` - the consolidated anti-AI ruleset: BAN list, DO list, DASHBOARD-OVERRIDES, and the two-altitude reflex check. The highest-leverage file; read it every build.
- `references/reference-aesthetics.md` - the candidate aesthetic directions with concrete tokens, fonts, and textures, led by the default NeoCortex brand direction (single amber UI accent on the shared navy ground, circuit-neural motif, blue+amber two-tone reserved for the logo). The taste-injection mechanism.
- `references/motion-and-density.md` - motion budget, density tiers, and data-state rules.
