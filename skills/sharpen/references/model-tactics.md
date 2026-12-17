# Model tactics and canonical ids

Read this when tuning a prompt to a specific target model. Apply only the tactics that fit the request. The guiding rule from SKILL.md still holds: clarity and completeness first, model fit last, and never bloat a prompt the model would already handle.

## Canonical Claude model ids

Use these exact ids if a prompt, config, or API call needs one. Do not invent or guess ids.

| Name | Model id | Tier |
|------|----------|------|
| Opus 4.8 | `claude-opus-4-8` | Frontier / most capable |
| Sonnet 4.6 | `claude-sonnet-4-6` | Balanced workhorse |
| Haiku 4.5 | `claude-haiku-4-5` | Fast and cheap |
| Fable 5 | `claude-fable-5` | Creative / writing-leaning |

If the task involves the actual Claude API (real ids, pricing, params, tool use, caching, streaming, model choice), do not answer from memory. Consult the local `claude-api` skill, which is the canonical source for ids and API best practices, and align this skill's output with it. This table is a convenience mirror of that source; if they ever disagree, `claude-api` wins.

## Tier guidance (most important axis)

The biggest tuning lever is model capability, not the brand. A frontier model needs less scaffolding; a small fast model needs more.

### Frontier tier (Opus 4.8, and strong non-Claude models like GPT-5 / Gemini Ultra)

- Heavy prompt engineering matters least here. The win is clarity and completeness, full stop.
- Trust the model to reason. State the goal, give the context, name the constraints, and get out of the way.
- Skip: role-play preambles, "you are a world-class expert", fake urgency, long example banks for tasks the model obviously knows.
- Add structure only when the task is genuinely multi-part or the output shape matters. A short clear prompt is often the optimized prompt.
- For hard reasoning or multi-step tasks, it is fine to ask for the work to be done step by step, but you rarely need elaborate chain-of-thought scaffolding; the model does this well on its own.

### Balanced tier (Sonnet 4.6)

- Very capable, but a touch more explicit structure pays off on complex or formatted tasks.
- Worth stating the output format clearly (sections, list, table, JSON) since Sonnet is often used in pipelines where format consistency matters.
- One short example helps when the desired format is specific or unusual. One is usually enough; do not pile on.
- Still does not need ego-stroking or role-play to perform.

### Fast / cheap tier (Haiku 4.5, and small non-Claude models)

- This is where explicit structure earns its keep, because the model has less headroom to infer your intent.
- Be concrete and literal. Spell out rules, edge cases (what to do when a field is missing), and the exact output schema.
- Lock the output format hard, especially for extraction, classification, and structured data. A pinned JSON shape with named fields prevents improvisation.
- One or two worked examples meaningfully raise reliability on formatted tasks. This is the tier where few-shot examples are most worth their token cost.
- Keep each instruction short and unambiguous. Break a big ask into ordered steps rather than one dense paragraph.

### Creative tier (Fable 5)

- Leans creative and writing-oriented. Tune for voice, tone, constraints, and inspiration rather than rigid schemas.
- Give it room: a vivid setup, the desired mood, audience, length, and any hard do/don't rules. Avoid over-constraining, which flattens creative output.
- Format scaffolding (strict JSON, rigid templates) is usually the wrong tool here; use it only if the creative output genuinely must slot into a structure.

## Non-Claude models (generic)

For GPT, Gemini, Llama, Mistral, and similar, you usually do not know the exact version. Tune by tier instead:

- Treat a flagship (GPT-5-class, Gemini Ultra-class) like the frontier tier: clarity over tricks.
- Treat a small or older model like the fast/cheap tier: explicit rules, locked format, a worked example.
- A neutral system-style instruction (role + task + constraints + output format) ports cleanly across providers, so prefer that portable shape over provider-specific quirks unless the user names a specific model and behavior.
- Do not hardcode a non-Claude model id you are unsure of. If the user needs the exact id, say so and let them confirm.

## Tactics quick reference

| Tactic | Use it when | Skip it when |
|--------|-------------|--------------|
| State goal up front | always | never |
| Add context (audience, domain, data) | the model can't infer it | it's already obvious from the prompt |
| Define output format explicitly | format matters or feeds a pipeline | freeform prose is fine |
| Lock a JSON/strict schema | extraction, classification, fast tier | creative or exploratory work |
| Few-shot example(s) | format is specific or model is small | frontier model on a familiar task |
| Step-by-step instruction | multi-part or fast-tier task | simple single-step ask |
| Role / persona line | it genuinely shapes voice or domain framing | it's just decoration |
