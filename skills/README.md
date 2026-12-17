# NeoCortex kit: skills

62 agent skills. Each one is a folder with a `SKILL.md`. Copy a folder into `~/.claude/skills/` and Claude Code discovers it automatically; invoke it by typing a slash plus its name (for example `/neo`). Codex CLI reads the same folders.

> 17 tools, 3 routines, 27 utilities, 14 video skills, 1 bundled. Built and dogfooded on real businesses, then given away.

**Tools** do a real job on demand. **Routines** are built to run unattended on a schedule (and are also invocable). **Utilities** are small workflow helpers. **Video** skills turn a project into launch films and motion graphics; they are third-party, shipped under their own licenses. **Bundled** is the brain layer, also third-party under its own license. A skill that needs an app or a one-time setup says so in its line below and in its own SKILL.md.

## Install one skill

```bash
cp -r skills/<name> ~/.claude/skills/<name>
```

## Install all of them

```bash
cp -r skills/*/ ~/.claude/skills/
```

## Tools

| Skill | What it does |
|-------|--------------|
| `findable` | SEO + AI-citation for any page, product, listing, or video. |
| `harvest` | Pull any creator's content (YouTube, Skool, Substack, Reddit, podcasts) into clean markdown. |
| `post-repurposer` | One asset into platform-native posts for every channel. |
| `not-ai-voice` | Strip the AI tells and rewrite in your own voice. |
| `presentable` | Make anything client-facing human-sounding AND built to convince. |
| `unslop` | Cut the AI tells from any draft before it leaves the terminal. unslop by Lauren Tan (pstack), under its MIT license. |
| `voice-builder` | Learn your writing voice from sent mail into a reusable profile. |
| `blueprint` | Turn a business profile into a prioritized, build-first AI plan (pairs with offload). |
| `offload` | Grill yourself to offload a business or project into structured docs, no advice, just extraction. |
| `receipt-to-books` | A folder of receipts into categorized bookkeeping. |
| `neocortex-design` | The design system for NeoCortex-style product screens: dashboards, panes, tables, forms. |
| `not-ai-design` | Build web UI that looks human-made, not AI-generated. |
| `fleet` | Split a long list of asks into groups that share no file and run each group as a child task of this thread, each owning its fix end to end. |
| `teach` | Turn a recorded lecture and board photos into filed, studiable class notes and a lesson page. |
| `tutor` | A one-on-one tutor: probe what you know, plan the path as a graph, teach one checked step at a time. |
| `gmail` | Gmail, Calendar and Drive across several Google accounts from one local command. Needs a one-time Google sign-in setup (in the skill). |
| `router` | Run Neo Router from the chat: accounts, quotas, the pool, pinning a window to one login. Needs Neo Router. |

## Routines

| Skill | What it does |
|-------|--------------|
| `business-doctor` | An outside growth consultant that finds your #1 constraint. |
| `neo` | Audit and fix your repo's structure; runs nightly or on /neo. |
| `code-doctor` | Find security holes in an AI-built app; auto-fix the safe stuff, flag the rest in plain English. |

## Utilities

| Skill | What it does |
|-------|--------------|
| `grill-me` | Slash-only door into grilling: type /grill-me. Matt Pocock's skills, under their MIT license. |
| `grilling` | Get grilled on a plan or design: numbered rounds of questions, each with a recommended answer. Matt Pocock's skills, under their MIT license. |
| `live` | Is it live? One line with proof: on a branch, on main, or served in production. |
| `sharpen` | Clean a brain-dump into one sharp prompt, one shot. |
| `bro` | Cut the last reply to the outcome, what is needed from you, and what is left. |
| `clearable` | Which windows can I close? Every recent session by state, with its last line. One-time hook setup (in the skill). |
| `done` | Pre-/new closeout: commit, save memory, finish loose ends safely. |
| `handoff` | Write a handoff doc so a fresh session picks up where you left off. |
| `handon` | Resume work from a handoff document. |
| `id` | Print and copy this session's name and address so other agents can reach it. |
| `open` | Open the last thing the agent made, without hunting for its path. |
| `resy` | Alias for a quick handoff with the resume line on top. |
| `env` | Store and use API keys via the macOS Keychain, never in chat. |
| `finish-setup` | Set up the rest of the package by talking, once: memory, passwords, AI accounts, the agent browser, the phone, talk to type. |
| `update` | One command updates the whole package to the tested versions, and never restarts the chat app mid-chat. |
| `welcome` | A five-minute tour for someone new: chats, how to talk to them, /offload, where things get filed, what the package does. |
| `babysit-pr` | Watch a PR through review and CI until it is ready. Uses T3 Code's PR watch there, a bundled wait script elsewhere. tstack by Theo Browne, under its MIT license. |
| `council` | Say "council" for three reviewers from different model providers, scored in one table. Runs best in T3 Code; elsewhere it uses your own agent tool. tstack by Theo Browne, under its MIT license. |
| `file-pr` | File a short, clear pull request that matches the repo's conventions. tstack by Theo Browne, under its MIT license. |
| `full-send` | Say "full send" and the agent takes the work to a merged PR on its own. Its review step names tstack's sol-loop, which is not included; one reviewer agent works in its place. tstack by Theo Browne, under its MIT license. |
| `full-stop` | Say "full stop": the same end-to-end work as full send, stopping with the PR ready for you to merge. tstack by Theo Browne, under its MIT license. |
| `leaving-pr-comments` | Every GitHub comment an agent posts says which model wrote it on your behalf. tstack by Theo Browne, under its MIT license. |
| `modernize` | Bring an old PR up to date and decide to keep, rework or close it. tstack by Theo Browne, under its MIT license. |
| `takeover` | Take over a PR, branch or agent thread and finish it, keeping the original credit. tstack by Theo Browne, under its MIT license. |
| `switch` | Move this conversation to your own subscription login and leave the original running. Needs Neo Router. |
| `t3` | Pair a phone, restart, update and add projects to the T3 Code server on your Mac. Needs T3 Code. |
| `whoami` | Which account is serving this window, and how it connects. Needs Neo Router. |

## Video

Eleven skills from HyperFrames, the open-source HTML-to-video framework by HeyGen (Apache-2.0), plus `brag` (MIT), which writes a launch film for the project you just built. Each folder carries its LICENSE and a NOTICE. They need Node.js and the HyperFrames command line (`npx hyperframes`); `hyperframes` is the entry point and routes to the rest, so install the whole set together. Optional: skip these folders if you do not make video.

| Skill | What it does |
|-------|--------------|
| `brag` | Turn the project you just built into a short, shareable launch video. brag by Shunit Haviv Hakimi, under its MIT license; music by Sascha Ende (CC BY 4.0), sound effects by Kenney (CC0). |
| `general-video` | Custom compositions when no specialized workflow fits: reels, montages, title cards. HyperFrames by HeyGen, under its Apache-2.0 license. |
| `hyperframes` | The entry point for any video: picks and installs the right workflow, then routes the work. HyperFrames by HeyGen, under its Apache-2.0 license. |
| `hyperframes-animation` | Motion rules, scene blueprints, transitions and runtime adapters. HyperFrames by HeyGen, under its Apache-2.0 license. |
| `hyperframes-audio` | Mix audio already in a composition: fades, ducking, effects, buses. HyperFrames by HeyGen, under its Apache-2.0 license. |
| `hyperframes-cli` | The command line loop: preview, check, render, publish. HyperFrames by HeyGen, under its Apache-2.0 license. |
| `hyperframes-core` | The composition contract: one renderable HTML video project. HyperFrames by HeyGen, under its Apache-2.0 license. |
| `hyperframes-creative` | Creative direction: palettes, type, pacing, narration, beats. HyperFrames by HeyGen, under its Apache-2.0 license. |
| `hyperframes-keyframes` | Seek-safe camera moves, zooms, punch-ins and reframes. HyperFrames by HeyGen, under its Apache-2.0 license. |
| `hyperframes-registry` | Find and wire ready-made blocks and effects before hand-building one. HyperFrames by HeyGen, under its Apache-2.0 license. |
| `hyperframes-studio` | Work with a person in Studio: plan, storyboard, a timeline that reads well. HyperFrames by HeyGen, under its Apache-2.0 license. |
| `media-use` | Every media need in one place: music, sound effects, images, voice, captions, color grades. HyperFrames by HeyGen, under its Apache-2.0 license. |
| `reverse-any-video` | Rebuild any video file as an editable project, checked against the original frame by frame. HyperFrames by HeyGen, under its Apache-2.0 license. |
| `style-sampling` | Make a new episode in a proven video style on your own topic. HyperFrames by HeyGen, under its Apache-2.0 license. |

## The brain layer

NeoCortex keeps its memory as a knowledge graph over your whole file tree, and every other skill reads that graph before it acts. So this is not an add-on you can skip: install it with the rest. It is written by someone else and shipped with credit under its own license.

| Skill | What it does |
|-------|--------------|
| `graphify` | Turns the whole file tree into a queryable knowledge graph. This is the brain the rest of the system reads before it acts. graphify by Safi Shamsi, under its MIT license. |

---

Generated by `build.mjs` from the installed skills. Do not edit by hand: edit the skill, then re-run the build.
