# Harness neutral

The estate must outlive whichever agent tool you happen to run this year.
So it is built from the one format every tool can read: plain files in folders.

A harness (the agent CLI you type into: Claude Code, Codex CLI, whatever ships next) is a reader of the estate, never its owner.
Folders, routers, contracts, references, voice files, dated notes: none of them contain a harness API.
Markdown and directories were readable twenty years ago and will be readable in twenty more.
That is the anti-lock-in position, structurally enforced: switching harnesses means pointing a different reader at the same files, not migrating a memory store.

## One source of truth, projected

Different harnesses look for instructions in different filenames.
The answer is never to maintain two copies (two homes, guaranteed drift, see doc 01).

- Routers are written ONCE, as `CLAUDE.md`.
- The root carries an `AGENTS.md` symlink (a filename alias) pointing at the same file, so tools that look for that name find the same router.
- Harnesses that support a fallback-filename setting are pointed at `CLAUDE.md` there too.
- Whatever per-harness config cannot be shared (tool settings, server registrations) is projected by a sync script from the one source. Nothing is duplicated by hand.

Edit one file, every harness sees it.

## Write rules tool-neutrally

Router rules are read by whichever harness is running, so they must hold for all of them.

- Name capabilities, not tools. "Search the web," not a specific tool name. A tool name is an instruction only one harness can follow, which makes it a rule the others silently lack.
- Prohibitions must cover every toolset. "Never do research through a local browser" has to ban each harness's route to a browser, or the rule has a hole exactly where you cannot see it.
- Never make a harness-specific feature the only way to do something required.

## Skills over slash-command config

Reusable procedures live as skills: a folder with a `SKILL.md` describing when and how to do the thing.

The reasoning: harness-native command files (custom slash-command definitions, per-tool config formats) are lock-in by a thousand cuts. Each one works in exactly one tool.
A skill is just markdown, and current harnesses resolve `/name` to a skill anyway.
Put the behavior in the skill, and it travels. Put it in a command file, and it stays behind at the switch.

## Rules a tool enforces

Some rules are too costly to leave to memory: an agent that texts the wrong person, or grabs your mouse
while you type, has already done the damage. Those rules are hooks, small programs the agent app runs
before a tool call or after a reply, and they run in both apps:

- **Before a tool call** (Claude Code and Codex): the safety gates. No message to a person by script, no
  file opened on your screen, no mouse, keyboard or front window taken, no cheapest model. In Claude Code
  the ask gate also checks each question popup.
- **After a reply** (both): the reply check. A last line that is long, a question or a list goes back once.
  The session board hook also notes each chat's last line, so `/clearable` can say which chats are done.
- **After a long chat is shortened** (Claude Code's compact start, Codex's PostCompact): the reply rules
  are put back.

Each guard is fail-open: if it breaks, it stands aside instead of blocking you. The talk style is a
Claude Code setting with no Codex counterpart; in Codex the same rules come from `AGENTS.md` and
`system/references/reply-contract.md`. The status line exists in both, in each app's own format (a
small script in Claude Code, three built-in items in Codex), and setup never replaces one you made.

## Why bother

Vendors will keep leapfrogging each other, and the best harness next year may not exist today.
Every piece of your system that is plain files moves with you for free.
Every piece encoded in one vendor's config format is a hostage.

The estate is the asset. The harness is an appliance. Build accordingly.
