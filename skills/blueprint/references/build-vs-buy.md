# Build-vs-buy decision tree (Claude-Code-first)

House style: DEFAULT to building it in Claude Code. The consultant is technical and ships client deliverables inside Claude Code, so "build" is the starting assumption for anything Claude Code can reasonably produce. An item only graduates to glue or to buy when a specific disqualifier fires. Walk every opportunity through the tiers in order; stop at the first that fits.

## Tier 1 (DEFAULT): build it in Claude Code

Start here for everything. Build in Claude Code when the need is any of:

- A custom script or CLI (file processing, scraping, batch jobs, report generation).
- A web app or internal tool (dashboards, admin panels, intake forms, client portals).
- A data pipeline or transform (CSV/JSON munging, ETL, enrichment).
- A custom agent or automation over the client's own logic and data.
- RAG over the client's docs / a knowledge base + Q&A.
- Anything bespoke where an off-the-shelf tool would need heavy configuration to fit anyway.

Why this is the default: a custom build is fast in Claude Code, keeps the IP and margin with the consultant, and avoids per-seat SaaS sprawl. This is the house style.

## Tier 2: lightweight glue and specialized services

Graduate here only when one is true:

- The integration is commodity many-app glue (Gmail to Sheets to Slack to CRM) where hand-building and hosting the connector plumbing is busywork, not value.
- The capability is hard infrastructure not worth rebuilding (real-time voice telephony, carrier-grade email sending, transcription).
- A non-coder on the client side must later tweak the workflow themselves.

Tier-2 picks, in preference order (bias still toward the most build-it-yourself option):

- **n8n (self-hosted):** the default Tier-2 glue. Code-friendly, data stays in the client's or consultant's infrastructure, roughly $5 to 15/month on a small server vs hundreds on Zapier for the same workflow. Use when the consultant will own the automation.
- **Zapier / Make:** no-code glue when a non-coder must own and edit it, or for a throwaway proof of concept. Make is much cheaper than Zapier at volume. Use when "non-coder can maintain it" outranks "consultant owns the code."
- **Vapi:** voice AI agents / AI phone calls. Do not rebuild telephony + speech-to-text + text-to-speech + LLM orchestration. Claude Code builds the agent's logic, prompts, and backend; Vapi carries the call.
- **A small set of best-in-class specialized services** where the moat is data or infra, not code (email-deliverability/sending, a transcription API, a vector DB host). Use the service, build everything around it in Claude Code.

## Tier 3: buy off-the-shelf SaaS (last resort)

Buy only when ALL hold: the category is mature, commoditized, and trust/compliance-heavy; replicating it means owning a large surface of undifferentiated, regulated, or constantly-maintained logic; and the client already lives in it or expects the brand-name tool.

Almost always "just buy it": a real CRM (HubSpot/GHL), accounting (QuickBooks/Xero), email-sending infra, payments (Stripe), e-sign. Build the glue and the bespoke layer around these in Claude Code; do not rebuild the SaaS itself.

## One-line graduation criteria (state these in the plan)

- Default: build in Claude Code.
- Graduate to n8n/Make: commodity API-to-API glue on a schedule where owning the connector code adds no value (prefer self-hosted n8n; Zapier/Make only when a non-coder maintains it).
- Graduate to Vapi / specialized service: the capability is hard infrastructure (voice telephony, carrier sending, transcription) reckless to rebuild.
- Graduate to buy SaaS: the category is mature, regulated/trust-heavy, and undifferentiated.
- Tie-breaker: when in doubt, build. Reaching for Tier 2 only because "there's probably a tool for this" is a signal to stay in Tier 1.

## Quick tool table

| Need | Default tier | Tool |
|---|---|---|
| Custom script / CLI / batch job | T1 build | Claude Code |
| Internal tool / dashboard / portal | T1 build | Claude Code |
| Data pipeline / transform / ETL | T1 build | Claude Code |
| RAG over client docs / Q&A | T1 build | Claude Code |
| Custom agent over client logic | T1 build | Claude Code / Agent SDK |
| Commodity many-app glue (consultant-owned) | T2 glue | n8n (self-hosted) |
| No-code glue a non-coder maintains | T2 glue | Zapier / Make |
| Voice AI agent / phone calls | T2 service | Vapi |
| CRM | T3 buy | HubSpot / GHL |
| Accounting / bookkeeping | T3 buy | QuickBooks / Xero |
| Email sending infra | T3 buy | a sending provider |
| Payments / e-sign | T3 buy | Stripe / an e-sign tool |

The "who maintains it" answer from the consultant's gap questions is the key swing: if a non-technical client owns it after handoff, lean Zapier/Make or a bought tool over a Claude Code build they cannot maintain.
