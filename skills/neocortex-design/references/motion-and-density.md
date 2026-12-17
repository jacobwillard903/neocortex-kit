# Motion and density

The two dimensions a product gets wrong most often. In the product register both are governed by restraint: motion conveys state and nothing else, and density is a virtue when users need the data.

## Motion budget

State-only. Motion in NeoCortex exists to confirm a state change, give feedback, show loading, or reveal a panel. Nothing else. Users are mid-task and in flow; they do not want to watch the interface load.

- **Duration:** 120ms for hover/focus, 180ms for most state transitions, 240ms for a sheet/dialog open. Above ~250ms a product feels sluggish.
- **Easing:** ease-out only (`--ease-out`, an ease-out-quint curve). **No bounce, no elastic, no spring overshoot.** Real objects decelerate smoothly.
- **No orchestrated page-load sequence.** This is the sharpest inversion of landing-page advice: a dashboard must not choreograph its entrance. No staggered section fade-ins on load. The screen renders into the task immediately.
- **Animate transform and opacity, not layout properties** (width/height/padding/margin cause jank). For height reveals use `grid-template-rows`.
- **Reduced motion is not optional.** Every animation needs a `@media (prefers-reduced-motion: reduce)` alternative, typically an instant transition or a plain crossfade. Reveals must enhance an already-visible default; never gate content visibility on a class-triggered transition (it pauses on hidden tabs and headless renders and ships blank).
- **Legitimate motion:** a row expanding, a sheet sliding in, a toast entering, a value updating, a skeleton resolving to content, a focus ring appearing. Each fits what it reveals; there is no single uniform entrance applied to everything.

## Density tiers

Density is intentional, not an accident of cramming. Offer tiers where it matters (tables, lists) and pick a sensible default.

| Tier | Row height | Type | Use |
|---|---|---|---|
| Condensed | ~32px | `--text-xs` (12px) | power users scanning many rows; data-heavy tables |
| Regular | ~40px | `--text-base` (14px) | default for most tables and lists |
| Relaxed | ~52px | `--text-base`/`--text-md` | touch targets, sparse data, onboarding |

Pair density with rhythm: tight spacing (4-8px) inside a group, generous spacing (24-48px) between regions. Same spacing everywhere reads as machine output. Group with the 12-col bento, spacing, and dividers before reaching for a card; never nest cards.

## Data-state rules

Every region that loads data owns four states independently, so one slow query never blanks a whole screen.

- **Loading -> skeleton, not spinner.** Render a skeleton that matches the real layout (skeleton rows shaped like the table, a skeleton block sized to the chart). A centered spinner over empty content is a tell and tells the user nothing about what is coming.
- **Empty -> onboarding, not a shrug.** An empty state teaches the interface: one line of what is missing, why it matters, and the single action to fix it, with that action inline. Never "Nothing here" or an empty box. The first-run experience of every screen is its empty state, so design it as a real screen.
- **Error -> what broke and how to fix it, in the product voice.** Name what failed in plain terms (what the user recognizes, not the system internals), give the recovery action (retry, reconnect, adjust filter), and keep the voice of the interface. Errors do not apologize and are never vague.
- **Last-updated -> show it where data is live.** A quiet "Updated 2m ago" plus a manual refresh affordance. Live data without a freshness signal makes users distrust it.

## Steering one dimension per pass

When tuning, change one axis at a time: color, OR density, OR type, OR motion, OR one component's states. Re-look after each. Changing several at once hides what helped and tends to pile on decoration. If a screen "feels off", diagnose the single dimension that is off (usually density or color discipline) before touching anything else.
