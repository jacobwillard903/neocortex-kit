# Component playbook (shadcn dashboard composition)

Real composition patterns for NeoCortex on Next.js + React + Tailwind + shadcn/ui. Every pattern here ships its full state set: **default / empty / loading (skeleton) / error**, plus **last-updated** wherever data is live. A pattern that only renders the happy path is unfinished. Derive every value from `design-system.md`; never hand-roll off-scale radii, z-index, or a second bright color.

## App shell

The frame every screen lives in. Three planes, separated by the **second neutral layer** (`--chrome`), not by shadow.

```
+----------+--------------------------------------------------+
|          |  top bar: breadcrumb · search · cmd-K · user     |  <- --chrome
|  side    +--------------------------------------------------+
|  nav     |                                                  |
| --chrome |   content region  (--surface)                    |
|          |   12-col bento: span-4 / span-6 / span-8         |
|          |                                                  |
+----------+--------------------------------------------------+
```

- **Sidebar:** shadcn `Sidebar` on desktop; on mobile it becomes a `Sheet`, not a redrawn menu. Nav items carry the selected state (the one place `--primary` marks current location) plus hover and focus. Collapsible to an icon rail; collapse is structural responsive behavior, not fluid type.
- **Top bar:** breadcrumb (active voice, named by what the user controls), a search field, the command-palette trigger, account menu. Sticky with `--z-sticky`.
- **Command palette:** shadcn `Command` in a `Dialog` (`--z-modal`), opened by Cmd/Ctrl-K. This is the Raycast/Linear muscle memory a power user expects; treat it as a primary navigation surface, not a nicety. States: default list, empty ("No results for X"), loading (skeleton rows while async results resolve), recent/suggested when the query is empty.

## Data tables (the workhorse)

Use TanStack Table + shadcn table primitives. Tables are where density and state polish earn the most trust.

- **Density tiers:** condensed (row height ~32px, `--text-xs`), regular (~40px, `--text-base`), relaxed (~52px). Expose a control; default to regular. Use `tabular-nums` on numeric columns and right-align them.
- **Progressive disclosure:** expandable rows for detail rather than a modal; a side `Sheet` for a full record. Modal is the last resort.
- **Sorting / filtering / pagination** as standard affordances, not reinvented controls.
- **Required states:**
  - default: rows render.
  - **empty:** teaches the interface ("No agents yet. Connect one to start.") with the primary action inline, not a shrug.
  - **loading:** skeleton rows matching the column layout, never a centered spinner over content.
  - **error:** an inline row-region message saying what broke and how to fix it, in the product voice, with a retry.
  - **last-updated:** a quiet "Updated 2m ago" with a manual refresh affordance where data is live.
  - row-level: hover, focus, selected (checkbox), disabled.

## Bento groupings (not identical card grids)

Group the overview screen with a 12-col bento of **differently weighted** regions, not three identical icon-top cards. A primary metric region spans 8, a secondary list spans 4, a chart spans 6 + a feed spans 6. Vary size by importance. Separate with spacing and hairline dividers before reaching for a bordered card; never nest cards. Each region still owns its empty/loading/error state independently, so one slow query does not blank the whole screen.

## Forms

shadcn `Form` + React Hook Form + Zod. The form vocabulary must be identical everywhere (same control shapes, same label position, same error placement).

- Inline validation on blur, not only on submit. Errors sit under the field, in the product voice, naming what to fix.
- States per control: default, hover, focus, disabled, error, plus loading on the submit button (spinner inside the button is acceptable here because it is feedback on an action, not a content placeholder).
- Destructive actions get a confirmation (`AlertDialog`), and the button says exactly what happens ("Delete agent", not "Submit").

## Dialog / Sheet

- `Sheet` (side panel) for editing a record or showing detail while keeping context; preferred over a modal.
- `Dialog` only when the task truly demands focus and blocks the surface (confirmations, the command palette, a focused create flow). Backdrop at `--z-overlay`, dialog at `--z-modal`.
- Both: trap focus, restore focus on close, close on Escape, respect reduced motion on the open transition.

## Charts

Recharts (shadcn `Chart`) or visx. Restrained: use the surface ramp for the plot and `--primary` (the amber accent in the brand direction) for the focal series. In the brand direction there is no second brand accent, so additional series use the neutral text ramp or a deliberate muted sequential ramp, never blue-as-second-accent (blue stays the dim info state). In an alternate direction that defines `--accent-meaning`, a second series may carry that reserved meaning. No rainbow categorical palette by default; if many series are needed, use a deliberate sequential or muted qualitative ramp, not full-saturation defaults.

- States: default (data), empty ("No data for this range"), loading (skeleton block sized to the chart, not a spinner), error (inline with retry), last-updated.
- Axis labels, units, and a legend that reads in plain terms. Tooltip values use `tabular-nums`.

## Status, badges, toasts

- Badges/pills (`--radius-pill`) carry status with a low-saturation surface tint + a contrast-passing foreground; full saturation only on the active meaning.
- Toasts (`--z-toast`) for action feedback, in the product voice, naming the result ("Agent connected"). The toast verb matches the button verb that triggered it.
- Empty states across the product follow one pattern: a short line of what is missing, why it matters, and the single action to fix it. Empty-as-onboarding, never "nothing here".
