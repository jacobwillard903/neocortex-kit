# Output routing

Where the finished bundle lands. Three targets: **file into a brain**, **standalone doc**, or **both**. This is what lets the same skill serve an internal NeoCortex user and a stranger running it on their own machine.

## Step 1: detect whether there's a brain to file into

Before you offer the "file into your knowledge base" option, check whether you're running inside a NeoCortex-style estate. Quick signals (any one or two is enough):

- An `ICM-CONVENTIONS.md` or a `CLAUDE.md` mentioning NeoCortex, ICM, or domain organs at or above the working directory.
- A set of domain folders that each contain a `knowledge/` subfolder (e.g. `acme/knowledge/`, `personal/personal-brand/knowledge/`).
- A `graphify-out/` folder, or a deployment manifest like `deployments/*/neocortex.manifest.json`.

You can check with a couple of cheap reads / globs. Do not spend long on this; if it's not obviously there, treat it as **no brain detected**.

- **Brain detected** -> all three targets are live.
- **No brain detected** (the shippable case, a stranger on their own machine) -> default to the **standalone doc** target. Don't force the brain option. You can still offer "both" only if they tell you where to file; otherwise just write the standalone bundle and stop.

## Step 2: ask where it lands

> "Where should this land: filed into your knowledge base (so your AI can recall it), a standalone doc folder you keep, or both?"

If no brain was detected, skip the question and just write the standalone bundle (mention they can move it into a knowledge base later).

## Step 3: write to the chosen target

### Standalone doc (the portable default)

Write the bundle (`business-profile/` or `project-profile/`) to the path the user gave, or `./` if they didn't. Fully self-contained, no estate assumptions, no NeoCortex paths. This is what ships to outsiders. Nothing else to do.

### File into a brain (NeoCortex / ICM)

A finished profile is durable domain knowledge, not per-run scratch output, so it belongs in a domain's knowledge area, not a stage `output/`. Follow `ICM-CONVENTIONS.md`. Steps:

1. **Pick the domain organ.** Infer it from the subject (a Acme interview -> `acme/`, a personal tool -> `personal/personal-brand/`, etc.). If it's ambiguous, ask one short question: "Which area does this belong under?" and list the domain folders you see. Don't guess into the wrong organ.
2. **Write the bundle into that organ's knowledge area**, as a dated subfolder so it stays atomic and graphify indexes it cleanly. For example:
   - `acme/knowledge/2026-06-21-business-profile/` (the full bundle), or
   - for a single-subject build profile, `personal/personal-brand/knowledge/2026-06-21-<project>-profile/`.
   Keep the same atomic file split as the standalone bundle. Do not flatten it into one mega-file; the atomic split is what makes the downstream graph clean.
3. **Respect the estate rules.** No em or en dashes are required only in public-facing copy, but these knowledge files are internal, so normal prose is fine. Still, keep the style rules from SKILL.md. Stay scoped: only write the files you're creating.
4. **Let graphify pick it up.** You don't run graphify here; filing the markdown into the domain folder is enough. The estate's STORE step will reindex it. If the user wants it graphed immediately, point them at their graphify/STORE flow rather than doing it inside this skill.

### Both

Write the standalone bundle to the user's path (or `./`) AND file a copy into the brain per the rules above. Tell them both locations.

## After writing, regardless of target

List every file you created with absolute paths. Do not open the bundle automatically; the user can invoke `/open` when they want to view it. Give the short extraction-mode wrap from SKILL.md: what you captured, the top derived item, and what stayed Unknown.
