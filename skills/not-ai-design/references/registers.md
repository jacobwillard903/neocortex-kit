# Registers — marketing vs web-app vs dashboard

Same design system, three surfaces. The instincts that are right for one are wrong for another. Pick the register first; when a rule from another register's instinct fights the table below, the table wins.

## The inversion table

| Dimension | Marketing / landing | Product web-app | Data dashboard |
|---|---|---|---|
| Goal | Persuade a visitor to act | Let a user finish a task | Let a user read state fast |
| Whitespace | Generous, expansive | Moderate | Tight where value is high |
| Type | Pairing OK (one editorial display + a body) | One family, weights do the work | One family + **tabular figures** |
| Headings | Can be large (still not marketing-huge) | Modest | Modest; the only big number is one hero stat |
| Layout | Asymmetry, off-center, content can bleed | Grid app-shell (sidebar + content) | Inverted pyramid: status/KPIs top → trends middle → detail/tables bottom |
| Color | One bold accent *moment* allowed | Restrained, accent on action only | Restrained; color = semantic status only |
| Motion | Light entrance reveals OK | State-driven only | Minimal; no constant/real-time motion |
| Density | Show the few signals that prove fit | Task focus | Density follows information value |
| Components | Hero, proof, value props, CTA | Forms, tables, panels, dialogs | KPI rail, charts, dense tables, filters |

Key inversions to remember:
- **Marketing is the only register where a font pairing and an accent moment are allowed.** Both are banned in the others.
- **A landing page must NOT mirror full product density.** Show a few evaluative signals, not the whole app.
- **The dashboard inverts the "lots of whitespace" advice.** Pack high-value zones; quiet the low-value ones (~3:1 density ratio).

## Marketing register (use sparingly, still restrained)

Even here, the kill-list holds: no gradient hero, no glass, no purple, no 3-equal-icon-cards as the whole page. Distinctiveness comes from a confident type pairing, real photography or a single restrained signature element, generous structure, and honest specific copy (named customer logos beat testimonial quotes for an established buyer). One accent moment, spent once. Light `animate-rise` entrance on sections, nothing more.

## Web-app register

The default for authenticated screens. Sidebar + sticky top bar + content. One family, fixed scale, restrained color, hairline cards. Every interactive control ships its full state vocabulary. Motion is state-only (hover wash, press, focus ring, skeletons). Modal is the last resort; prefer inline panels and sheets.

## Dashboard register (the seed's home turf)

The densest. Build it as: navy sidebar (`w-60`, grouped nav) → sticky filter bar (year/quarter + command trigger) → KPI rail (`grid-cols-2 sm:3 lg:4-6`, `gap-3/4`, StatCards) → primary chart beside a narrow rail → full-width tables. Left-align text, right-align tabular numbers, cap long lists with "showing N of M." Muted chart series + one accent. Faint horizontal gridlines only. Every number formatted. Skeletons that match the real layout while loading. This is where Northwind lives and where the `house` preset is most fully worked out; mirror it.
