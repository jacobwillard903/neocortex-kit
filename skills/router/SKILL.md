---
name: router
description: Operate Neo Router, the account router. Use for /router, /router on, /router off, /switch, /whoami, the Neo Router Mac app, which account is serving this window, switching a window between the shared pool and a subscription login, disabling the proxy or aggregate key, selecting a personal account, account quotas, and the recorder.
---

# router

Neo Router = a Go program (built on the CLIProxyAPI engine as a pinned library) running on your
Mac. It holds the user's Claude and Codex plan logins, hands every Claude Code window, T3 thread
and Codex run the right account, and records every request (metadata plus the new part of each
turn) in SQLite.

**Needs Neo Router.** The Mac app is the front door. The commands below need its `router`
command as well. If `command -v router` finds nothing, this Mac has the app only: do the same
thing in the app (Accounts, Status, the menu bar), and say plainly that the `router` command is
not installed here.

Local facts: if `~/neocortex/system/references/skill-local/router.md` exists, read it first; it
holds this machine's router address, account labels, which accounts are the user's own toggles,
the burn modes, launchd labels and the docs to read. Without it, use the defaults below.

## Facts
- Mac app: `Neo Router.app` in `~/Applications` or `/Applications`. It is how the user runs the router; the `/router` web page on the router's address is the fallback.
- **The router's address.** Neo Router's Settings shows it (host and port). Call it `<router>` below. The upstream console `<router>/management.html` is for deep config by agents only; sign-ins go through the app.
- **Account keys (2026-09-22).** Every account has its own client key: Keychain `ccenv.NEO_ROUTER_KEY_<EMAIL>`, also listed in `~/.neo-router/config.yaml` api-keys, with `sha256(key) -> auth file` in `~/.neo-router/keys.json`. A client that sends it spends that account (`neo/pin/keys.go`); full or benched falls back to the pool. A **strict** key (its hash in `~/.neo-router/strict-keys.json`, `neo/pin/strict.go`, 2026-10-23) never falls back: benched, full or expired answers 503 `neo_router_strict_key`. Never add, remove or edit a strict key on your own judgement. `router key <who>` makes one, `router keys` lists them, `router t3 <who>|pool` points T3 (the phone) at one. Never print a key.
- **/login to the router (Cloud gateway).** In any Claude Code window: `/login` -> Cloud gateway -> `<router>` -> approve on the router's /device page (console key; pick Pool or one account). That window then spends the router; `/login` back to the Claude account returns it; `/logout` drops the router sign-in. Code `neo/gateway` (a074d41), switch `gateway: enabled: on` in `~/.neo-router/router.yaml`. Lost while signed in: 1-hour cache, server web search, claude.ai-only features. Whether one /login moves other open windows: not yet measured.
- **Pinning** is a switch (`routing: pins: on` in `~/.neo-router/router.yaml`). The app's "Open Claude" button runs `router account <email>`: a Terminal window on the router pinned to that account, no /login.
- Keychain: `ccenv.NEO_ROUTER_API_KEY` (client key), `ccenv.NEO_ROUTER_MGMT_KEY` (console key). Never print either unless the user asks for their own.
- Runtime `~/.neo-router/` (config.yaml, router.yaml, auth/, logs/, records.db, pacer-state.json, bin/). Three launchd jobs: the proxy, the pacer (every 5 min) and the loopback relay.
- All the user's logins sit in ONE pool unless the local facts say otherwise.
- **An account the local facts mark as the user's own toggle** sits where the user left it, and NO agent turns it on or off on its own judgement. Neither ON nor OFF is a fault to fix: never "correct" it in either direction, and never pin a window to it.
- Only Claude Code, T3 and Codex clients use the pool. Never a customer product, a bot, a script or an SDK. The one exception (2026-10-23) is a client the local facts name, quoted there, and only on a strict key (served by its own account or refused, never the pool); the rule holds for everything else.

## /whoami and /switch

`/whoami`: run `router whoami` from THIS window's Bash (never a subagent, never a typed session
id) and print its lines as they come, no preamble. "account: not bound yet" is a real answer;
do not send a request to force it. A missing `pinned to:` line after `/clear` means the pin
ended. In Codex there is no Claude session: say `Session: codex` and that the pool answer is in
`~/.codex/config.toml`.

`/switch`: the same as `/router off` below (`router window off`); `/switch pool` is
`/router on`.

## Commands (the `router` command)

### The in-window switch

`/router off` means use the normal subscription login for this conversation.
`/router on` means use the shared account pool for this conversation.
Run `router window off` or `router window on` respectively. This finds the calling
Claude session through its parent process and opens a continuation in Terminal.
It keeps the conversation in a separate copy and waits for the user's next message.
The original agent and its in-flight work stay alive. Do not kill it, send it exit
keys, or resume into its original session ID without `--fork-session`.

The command changes no shared settings. Never implement these requests by removing
`apiKeyHelper`, clearing the shared `env` block, calling `router use all off`,
logging every window out, disabling pool accounts, or stopping the router service.
That shared settings edit once caused a real outage.

If the calling session cannot be discovered (for example, this is Codex), use a
session ID explicitly named by the user, or `router window off|on --new`. Never pick
some other agent's most recent session. Do not invent a Claude continuation for a
Codex conversation. `--dry-run` prints the selected source session for inspection.

After opening, say that the continuation is in the new Terminal window and the
old window is intact. Do not claim the current process switched accounts. Stop
work in the old conversation after reporting the move so both copies do not
perform the same task.

Direct mode initially uses the normal stored Claude login. If the user wants another
account, the login itself needs their hands in the direct window. This is the normal
shared macOS-user login, not an isolated profile per direct window. Do not copy or
refresh the router's account token files. The pooled agents keep using the pool.

`/router <account>` means open a window pinned to that named account (`/router <label>`).
Run `router account <who>`. It resolves the name the
same way `router off` does (label, email, or a unique substring; ambiguous matches nothing),
mints a session id, writes the pin to `~/.neo-router/pins.json`, and opens a Terminal window
running `router run --session-id <that id>`. This window is untouched, so say the pinned
window is the NEW Terminal window and stop work here.

A pin only holds while pinning is ON: `routing: pins: on` in `~/.neo-router/router.yaml`, the
one file the proxy, the pacer and the CLI all read. With it off `router account` REFUSES and
writes nothing, and the pacer, the order and the account benches behave exactly as they always
did. Turning it on means restarting the proxy FIRST and then the pacer, so it is done with
the user, never in passing.

`/router off <name>` still benches an account for everyone. `router account off` drops THIS
window's pin; the window keeps running and rejoins the pool order.

The pin is keyed on the session id, so `/clear` in a pinned window ends the pin. Say that when
you open one.

A pinned account that cannot serve the request (benched, 5h or plan week full, or a Fable
request on an account whose Fable week is spent) falls back to the pool order. The window
keeps working; it does not fail.

`/router` with no argument or `/router status` shows the overview. Explicit requests
to disable a named account use the account controls below. Bare in-window `on` and
`off` always refer to this window, never to an account or every agent.

```
router                       the whole picture: proxy, each account (on/off, 5h, Fable week, plan week, resets), order, who is on the pool, recorder
router off <who> [<who>...]  bench account(s); <who> = label, email or a unique substring. Ambiguous = nothing changes
router on <who> [<who>...]   put them back
router use all|t3|codex [on|off]   new Claude Code windows on this Mac / T3 / Codex through the pool (default on)
router run [claude args]     one Claude Code window through the pool
router direct [claude args]  one Claude Code window on the stored subscription login
router window on|off         open this conversation's continuation with pool on/off
router account <who>         open a Claude Code window pinned to one named account
router account off           drop this window's pin; it rejoins the pool order
router whoami                which account is serving THIS window, and how it connects
router signin <who>          reconnect or add a login in one step (see below)
router login [claude|codex]  points to router signin
router stats [today|week]    cost by venture, top sessions burning the Fable week, tool calls
router cache [today|week]    cache read vs write per account + chats that switched accounts (each switch rebuilds the cache)
router burn [hours] [--json] ON accounts whose plan week resets within hours (default 48) with quota unused; lost at the reset
router burn auto [--dry-run | --force [who] | off | on | status]   the burn launcher (see "Burn" below)
router burn mode [<mode>]    what burns work on (the modes are in the local facts)
router burn sections [--rebuild | next]   the section map burns work through, when a mode uses one
router privacy [off]         each Claude login's training switch ("Help improve Claude"); off turns it off where on
router search <words>        full-text search over every recorded chat
router export <session-id>   one conversation to Markdown
router pace                  run the pacer now
router log [n] | console | url
```
The shell command `router off` with no name refuses. The `/router off` skill maps
to `router window off`, not the account-benching command. Named account changes
run the pacer and print the new order. Global `router use all on|off` refuses to
change shared authentication while Claude windows are running.

## An isolated window on ONE named login (`claude-profile`)
`router direct` uses the ONE shared macOS-user Claude login, so signing in there re-logs every
direct window. For a window on a named account that touches nothing else, use
`claude-profile <name> [claude args]` (`~/.local/bin/claude-profile`, when installed).

It points `CLAUDE_CONFIG_DIR` at `~/.claude-profiles/<name>`. Claude Code 2.1.x derives its
Keychain service as `Claude Code-credentials-<sha256(configdir)[:8]>` whenever that variable is
set, so the profile gets its OWN Keychain credential; verified 2026-09-18 (`claude -p` in a fresh
profile answered `Not logged in`, it did not fall back to the shared login). `settings.json`,
`skills`, `output-styles`, `plugins` and the global `CLAUDE.md` are symlinked back to `~/.claude`,
so only the login, the history and the sessions are separate. The script then execs `router direct`,
which clears `apiKeyHelper` and puts `ANTHROPIC_BASE_URL` back to `https://api.anthropic.com`.

The user signs in themselves with `/login` in that window.

**The sign-in browser is pinned per profile (2026-09-19).** Write the Chrome profile directory
that already holds that Claude account into `~/.claude-profiles/<name>/.chrome-profile` (for
example `Profile 11`). `claude-profile` then exports
`CLAUDE_CHROME_PROFILE` and points `BROWSER` at `~/.local/bin/claude-open-url`, which opens the
URL straight in that Chrome profile. Claude Code hands `$BROWSER` the whole URL as one argument,
so the link is never printed, copied or wrapped.

Without that file the hop uses the default browser, which may be Safari, and the account is wrong.
**Never tell the user to drag-select the printed sign-in URL.** It is hard-wrapped at 79 columns
mid-token; the copy carries real newlines, the address bar turns each one into `+`, and claude.ai
answers "Invalid OAuth Request: Missing redirect_uri parameter". CMD-click or the `c` shortcut are
both safe. The live profiles on this Mac, if any, are in the local facts.

## How it picks
With pinning ON the ROUTER picks, not the engine: the pacer flattens its priorities to one
tier so every eligible account reaches `neo/pin`, which answers each request with the pin for
that session, else the account the session is already on (12h), else the pacer's leader. The
ranking, the tiers and the eligibility are still the pacer's, read from `pacer-state.json`.
With pinning OFF (the default) the engine picks, exactly as below.

fill-first serves the highest `priority`. The pacer reads each account's live usage through the engine's `/api-call`. Two weekly bars: the PLAN week and the model-scoped Fable week, which fills at 40 to 60 percent of the plan week. Tier 0 = room everywhere, serves anything. Tier 1 = Fable week spent, plan week and 5h have room, still serves Opus and Sonnet. Out = 5h full, plan week full, disabled, or a 401. Each tier sorts by soonest 7-day reset. Session affinity 12h; a thread stays on its account and moves once when refused. A disabled account drains: bound threads rebind on their next request with no error.

Health checks (2026-10-02, from public token-maxing practices): `router cache week` should show a read share above 90% and few account switches. `router burn` names the ON accounts that will lose unused plan week at their reset; the bare `router` overview prints a `burn:` line when one resets within 24h. A Claude reset refills the percent and keeps the date, so the leftover is gone. `router privacy` should read OFF on every login Run `router privacy off` after each new sign-in.

## Burn (auto-start, since 2026-10-02)
A launchd job runs `router burn auto` every 20 minutes. When an ON account is about to lose unused plan week it starts a T3 Code thread ("Burn: <account> <n>% left, resets <day time>") in the configured T3 project. What the thread works on is the burn mode, one switch, `router burn mode <mode>` (`~/.neo-router/burn-mode`); the modes and what each one builds are in the local facts. Every mode ends with a plain-words explainer in the estate's `system/knowledge/YYYY-MM-DD-burn-<slug>.md`. Off limits for any burn (they become "next ideas"): new features, anything that sends to a customer or store, billing, auth, migrations or live data, a client's live tools, customer-facing copy. The ramp: 10% unused with 3h left, 20%/6h, 30%/9h, 45%/13h, 60%/24h. Up to 3 burns at once, one new one per run; each thread is found in `records.db` by the marker in its first message and pinned to the account it burns, unpinned when done. OFF accounts are never burned and never flipped.
- `router burn auto --dry-run` shows the decision, the mode and what it would work on next with what it skipped; `router burn sections next` the same pick in full; `status` lists recent burns; `off` stops all launches (`~/.neo-router/burn.off`), `on` resumes; `--force [who]` starts one now.
- T3 is driven over its own WebSocket with a 15-minute token from T3's CLI; nothing writes T3's database or settings.
- State `~/.neo-router/burn-state.json`, log `~/.neo-router/logs/burn.log`.

## The recorder
Every request through the proxy becomes a row in `~/.neo-router/records.db`: session, machine, venture (from cwd), model, account, tokens (input, output, cache read, cache write), latency, tool calls, and only the NEW messages of each turn (hashed, stored once). Secrets are replaced by `[REDACTED:<hash8>]` before any write. It is a honeypot: this Mac only, mode 600, never in git, never on another machine.

## Sign in an account
`router signin <who>` (label, email, or a new email; `--label <name>` for a new one) does the whole reconnect in one step: it opens the sign-in page in the background (in the Chrome profile mapped to that email in `router.yaml`, when one is), waits for the callback, then puts the login back ON (an account the local facts mark as the user's own toggle keeps the state the user left it in), turns training off, fixes stale key names, runs the pacer and prints one line. `router login` points to it. The app's Sign In Again does the same after-steps. An agent may run it; a picture test (CAPTCHA), a passkey or a code only the user has is the user's hands. Never send the user to `<router>/management.html`. One account at a time.
Claude sign-ins end 27 to 30 days after they are made, however often they refresh (measured 2026-11-17). `router` and the Usage pane warn about 4 hours before a failing login dies and when a sign-in is 25 days old; re-sign it then.

## Debug
- A red "failed" count: `grep -E "429|400|\[error\]" ~/.neo-router/logs/main.log | tail`. A 429 with the Fable bucket at 100% is the account's week spent; the proxy moves the thread.
- Who served what: `grep session-affinity ~/.neo-router/logs/main.log | tail`.
- The app says "The router is not answering": its `GET /router/api/overview` passed the 15 s timeout. Check `uptime` and the `/v1/messages` codes in main.log before touching the proxy. High load slows the overview while chats still answer 200; nothing to restart.
- Rebuild after a code change (source installs only): the repo's `scripts/build.sh` (add `--ui` after a page change), then `launchctl kickstart -k gui/$(id -u)/<the proxy's launchd label>`.
- Rotate the client key: new value into the Keychain AND `~/.neo-router/config.yaml` (hot reload). Rotate the console key: new plaintext in config `secret-key`, kickstart (it re-hashes), then the user logs into the console and the page again.

## Do not
- Never bind `host: ""` (exposes the LAN). Never point a customer product or a non-Claude-Code app at it.
- Never write the client key into `~/.claude/settings.json` (often git-tracked). `router use all` uses apiKeyHelper for that reason.
- Never run a second engine against `~/.neo-router/auth` or a copy of it: OAuth refresh tokens rotate and the live one dies.
