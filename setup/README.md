# setup: one script for every door

The NeoCortex Setup app, the GitHub quickstart and the agent in the first chat all run the same
script. Each step is done once; running the script again skips everything already done.

```bash
bash setup/setup.sh                    # the base: tools, AI sign-in, T3 Code, the folder, the first chat
bash setup/setup.sh --step tailscale   # one step, base or extra
bash setup/setup.sh --all              # every step in order
bash setup/setup.sh --list             # every step and whether it is done, as JSON
bash setup/setup.sh --ai chatgpt       # record which AI the person pays for (chatgpt, claude or both)
```

Add `--json` for one line per event, which is what the app and the agent read:

```json
{"step":"tailscale","state":"needs-you","message":"On your phone, scan this code...","image":"/path/to/code.png"}
```

`state` is `running`, `done`, `skipped`, `failed` or `needs-you`. A `needs-you` line says in plain
words what the person must do; it may carry `image` (a picture to show, like a QR code) and `url`
(a page to open). After the person does it, run the same step again.

## Steps

| File | Step | What it does |
|------|------|--------------|
| `00-tools.sh` | tools | git (Apple's command line tools), Node, Claude Code, Codex, gh. Everything except Apple's tools goes in the home folder and asks for no password. |
| `10-ai-signin.sh` | ai-signin | Signs in with the AI plan the person pays for: ChatGPT through Codex, Claude through Claude Code, or both. |
| `20-t3.sh` | t3 | T3 Code from its publisher's releases: checksum, Apple signature and notarization checked. |
| `22-folder.sh` | folder | `~/NeoCortex` with the template's root files, the T3 project icon (`t3.json`), and the skills for Claude Code and Codex. Never overwrites a file. |
| `28-first-chat.sh` | first-chat | Adds the folder to T3 Code and starts a chat whose first message is `first-message.md`; done when the agent is talking. |
| `30-tailscale.sh` | tailscale | Tailscale on the Mac and the phone, T3 Code on the private network (HTTPS when the account allows it), and the phone paired with T3 Code. |
| `32-memory.sh` | memory | On by default, no AI, nothing to click: the recall hook (a `[Recall]` block on every prompt), rule cards (the rule that fits the task, from `system/references/rule-cards.md`) and the brain tool (`graphify-brain` MCP server), wired into Claude Code and, when installed, Codex. Keeps the person's own hooks. Adds the rule cards file and the working-rules folder to `system/references/` when missing. |
| `34-guards.sh` | guards | On by default, no AI, nothing to click: the safety gates (no texting or emailing anyone, no opening files on the screen, no taking the mouse, keyboard or front window, no cheapest model), the reply rules (the reply check, the ask gate, the rules put back after a chat is shortened) and the session board hook behind `/clearable` (seeded once from the last 3 days of chats), wired into Claude Code and, when installed, Codex. Keeps the person's own hooks. Adds `system/references/reply-contract.md` when missing. |
| `36-defaults.sh` | defaults | On by default: the Plain words talk style (set as the output style unless one is set), auto memory off, the small background model on Sonnet, tool search on, the status line, the two phone pings (`inputNeededNotifEnabled`, `agentPushNotifEnabled`), and a short skill list (rarely used kit skills by name only, descriptions cut to 120 characters), in Claude Code; the same status line in Codex (`[tui] status_line`, three built-in items), only when it has none. A setting the person already has is never changed. |
| `40-neovault.sh` | neovault | The password vault (its own README). |
| `60-neo-router.sh` | neo-router | Neo Router, then each AI account signs in once. |
| `70-neospeak.sh` | neospeak | NeoSpeak, talk to type. |
| `72-voice.sh` | voice | A yes or no question, off unless the person says yes: talk to the agent out loud. The voicemode tool server (MIT, pinned), with speech to text (whisper.cpp, MIT) and a voice (Kokoro, Apache 2.0) running on the Mac as two services that start at login, added as a tool to Claude Code and Codex. About 3.5 GB of downloads; the question says so. Installs uv into `~/.neocortex/tools` when missing. The answer rides in `NEOCORTEX_VOICE=on` or `off`; with none the step asks (`needs-you`). Off takes the tool out and stops the services; the downloads stay. |
| `80-neotracker.sh` | neotracker | NeoTracker, then its tracker starts in the background (it needs Node, which the tools step installs). |
| `84-backup.sh` | backup | A yes or no question, off unless the person says yes: a daily copy of their folder to a private repository on their own GitHub (`<name>/neocortex-backup`), only on days something changed. Secrets, `_harvest`, `graphify-out` and `node_modules` are never copied, and a file whose new lines look like a password is held back. Needs GitHub signed in (gh); without it the step says so and skips. The answer rides in `NEOCORTEX_BACKUP=on` or `off`; with none the step asks (`needs-you`). |
| `85-distill.sh` | distill | A yes or no question, off unless the person says yes: each chat in their folder is saved as raw notes in `_harvest/` (a reply hook), and a night job (4:00, before the brain update) has their own agent file the lasting facts as `<area>/knowledge/YYYY-MM-DD-distilled.md`, passwords masked. The answer rides in `NEOCORTEX_DISTILL=on` or `off`; with none the step asks (`needs-you`). |
| `86-upkeep.sh` | upkeep | On by default, no AI, a Mac only: three cleaning jobs (`upkeep.sh`, below). A job the person switched off stays off. |
| `90-brain-nightly.sh` | brain-nightly | A yes or no question, off unless the person says yes: a night job that re-indexes the brain on nights the notes changed (it uses their AI usage then). The answer rides in `NEOCORTEX_BRAIN_NIGHTLY=on` or `off`; with no answer the step asks (`needs-you`). The same command with `off` is the off switch. |

## Night brain updates (`brain-update.sh`)

The job the brain-nightly step turns on. `--run` updates now, `--check` counts changed files (no
AI), `--nightly on|off|status` switches the night job (launchd on a Mac, cron elsewhere; label
`com.neocortex.brain-update`, 4:30 by default). Each run, in order: skip if there is no brain or a
chat is building it; take the brain's lock (`graphify-out/link-notes.lock`); the change gate
(`graphify.detect.detect_incremental`), and a night with nothing changed stops there with no AI; a
gzip backup of `graph.json` and `manifest.json`; the person's own agent, headless, runs the
graphify skill's `--update` (code-only changes use graphify's own code update, no AI); a check by
code (the graph loads, keeps at least half its nodes, the waiting files got in; a broken graph is
put back); then the joiner. Settings: `~/.neocortex/brain.json`. Logs:
`~/.neocortex/logs/brain-update.log` (one line per event) and `brain-update-agent.log` (the
agent's words, last run). It never sends anything to anyone.

## Guards (`guards.sh`)

The safety gates, the reply rules and the status line. The guards step links it as
`~/.neocortex/bin/neocortex-guards`, and the agent apps run it through that link.

```bash
guards.sh gates [--codex] | ask | lint | reinject | board | statusline    the hooks (a JSON payload on stdin); fail-open
guards.sh voice-mcp                                                the voice tool server (after a yes to the voice step)
guards.sh switch message|open|focus|model|ask on|off               one gate on or off (~/.neocortex/guards.json)
guards.sh lint-mode block|log|off                                  what the reply check does (default block: once)
guards.sh status                                                   what is wired and what is switched off
guards.sh wire on|off|status|check [gates,ask,lint,reinject,board,env,style,statusline,skills,notify,voice]
guards.sh test                                                     the guard and backup self-tests (no AI)
```

Codex gets the gates (one PreToolUse hook that also carries the ask gate for `request_user_input`), the
reply check and the session board (Stop), the rules after shortening (PostCompact) and the status line
(`[tui] status_line`: model, context used, the 5-hour limit, inside the person's own `[tui]` table when
they have one, never over a status line they set). It has no output styles, no phone ping switches and
no small background model, so the talk style and the other settings defaults are Claude Code only;
the folder's `AGENTS.md` and `system/references/reply-contract.md` carry the reply rules for Codex. The
focus gate guards a Mac's screen only. Escape words an agent may use only when the person asked for that
exact thing in the chat: `message-gate: ok` (a message they asked for), `open-gate: ok` (a file they
asked to open, with `open -g`). The focus gate has none; the person can switch it off.

## Upkeep (`upkeep.sh`)

```bash
upkeep.sh reap [--dry]                 stop leftover tool servers whose chat is gone        (every hour)
upkeep.sh t3-compact [--dry] [--now]   shrink T3 Code's database, only while it is closed   (checked every 30 min)
upkeep.sh caches [--dry]               clear build caches that rebuild themselves           (4:40 every night)
upkeep.sh jobs on|off|status|check [reap,t3,caches]
upkeep.sh test                         the self-tests (made-up servers, database and caches)
```

Each job checks it is safe first and does nothing when a check fails or cannot run. `reap` stops a tool
server only when its parent is gone, it is the person's, it looks like a tool server (the word mcp, or
a server named in the agent apps' settings), it is over 10 minutes old, no background job runs it, and
no live process holds the far end of its input or output pipe (lsof). `t3-compact` works only when T3
Code is not running, no process has the database open, a fifth of it (at least 256 MB) is empty room,
and the disk has room for the copy; the copy must pass SQLite's integrity check with every row before
the swap, and the old file is kept 3 days. `caches` removes only cache folders (`.next/cache`,
`.next/dev`, `node_modules/.cache` in the NeoCortex folder and T3 Code's worktrees, idle 3 days, with
no process in that project and no file open; Node's compile cache; leftover app update downloads and
Chrome copies; `uv cache prune`; Go's build cache under 20 GB free), each path checked to be a real
cache folder inside an allowed place. Jobs: launchd `com.neocortex.upkeep-reap`, `-t3`, `-caches`.
Settings `~/.neocortex/upkeep.json` (`off`, `roots`, `keep`), log `~/.neocortex/logs/upkeep.log`.

## Backup (`backup.sh`)

```bash
backup.sh --setup                         make <name>/neocortex-backup (private) and push the first copy
backup.sh --run                           push today's copy, only when something changed
backup.sh --daily on|off|status [--at 03:30]   the daily job (launchd com.neocortex.backup)
backup.sh --check                         is GitHub signed in, and where the copy goes
```

The snapshot is built in a separate index and kept on `refs/neocortex/backup`, so the folder's own
history, branches and staged files are never touched. The never-copied list is a managed block in the
folder's `.git/info/exclude`. Settings `~/.neocortex/backup.json`, log `~/.neocortex/logs/backup.log`.

## Memory (`memory.sh`)

The automatic half of the loop. The memory step links it as `~/.neocortex/bin/neocortex-memory`, and
the agent apps run it through that link, so a kit update reaches every hook with no rewiring.

```bash
memory.sh recall | cards | export      the hooks (a JSON payload on stdin); fail-open, they never block
memory.sh mcp                          the brain tool on stdio: graphify's own server when graphify has its
                                       mcp package, else a built-in one with the same basic tools
memory.sh distill --run | --drain | --check | --nightly on|off|status [--at 04:00]
memory.sh wire on|off|status|check [recall,cards,export,mcp]
memory.sh test                         the self-tests (no AI, a made-up home)
```

Where things live: hooks in `~/.claude/settings.json` and `~/.codex/hooks.json` (Codex asks once to
trust new hooks), the brain tool in `~/.claude.json` and `~/.codex/config.toml` (a marked block). Ours
are the entries that run `neocortex-memory`; anything else is the person's and is never touched. The
folder, brain and areas come from `brain/paths.py`: `NEOCORTEX_ESTATE`, `~/.neocortex/brain.json`
`folder`, the state file's `estate`, else `~/NeoCortex`; the brain is `graphify-out/graph.json` (or
the manifest's `brain.graphPath`); the areas are the manifest's `domainFolders` (else every top folder
with a `CONTEXT.md`). Recall can be tuned with a `recall` block in `manifest.json` (see the top of
`brain/recall-query.py`). Logs: `~/.neocortex/logs/hook-timing.jsonl` and `distill.log`. The whole
chain on a throwaway install: `bash setup/brain/tests/fake-install.sh` (a Mac with graphify).

Numbers below 30 are the base (the app runs them); 30 and up are run one at a time by the
`finish-setup` skill in the first chat.

## Writing a step

A step is `steps/NN-<name>.sh`. It sources `lib/common.sh` and answers `check` (exit 0 when already
done, no side effects) or `run`. `run` exits 0 when done (setup.sh then runs `check` to confirm by
effect), 3 when it needs the person (after an `emit needs-you`), 4 when the piece is not available
yet, anything else when it failed (say why with `fail "<plain words>"`). Helpers: `say`, `emit`,
`fail`, `step_get`/`step_set`/`step_set_str`, `state_get`, `jeval`, `pin` (the version
`release.json` asks for), `fetch`, `verify_sha`, `find_app`, `apps_dir`, `get_release_dmg`,
`install_app_from_dmg`, `qr_png`, `wait_until`, `t3_cli`, `t3_up`. Set `summary` to the line the
person sees when the step is done.

## Files and settings

- State: `~/.neocortex/setup-state.json` (`kit`, `estate`, `ai`, and `steps.<name>` with `state`,
  `at`, `summary`, what was chosen and which versions). Logs: `~/.neocortex/logs/setup-<step>.log`.
- Tools the setup installs: `~/.neocortex/tools`, linked into `~/.local/bin`, added to PATH in
  `~/.zprofile`. Private files (pairing codes, a short-lived T3 sign-in) live in
  `~/.neocortex/private` and are deleted when done. Nothing prints a password or a token.
- Downloads of the package's own apps: a copy in `~/.neocortex/downloads` is used first, else they
  come from the invite-only release repos through gh.
- `NEOCORTEX_ESTATE` (the folder, default `~/NeoCortex`), `NEOCORTEX_HOME` (default
  `~/.neocortex`), `NEOCORTEX_WAIT` (seconds a step waits for the person, default 240),
  `NEOCORTEX_TAILSCALE_HTTP=1` (skip HTTPS and use T3's Network access switch),
  `NEOCORTEX_MODEL` (the first chat's model), `NEOCORTEX_APPS_DIR` and `NEOCORTEX_NO_OPEN=1` (tests:
  one apps folder, never open an app).
