---
name: fleet
description: "Split a long list of asks into groups that share no file and run each group as a child task of this thread (T3 delegate_task), each owning its fix end to end; this thread checks every result and writes the one last line. Use when the user types /fleet or /fleet plan, hands over a long list of changes, or says fleet up, split this list, how many threads do I need, sort this list."
---

# fleet

A long list of asks becomes N groups that share no file. Each group becomes one child
task of THIS thread (T3's `delegate_task` tool), on the least busy machine the local
facts allow. A child shows in this thread's lineage panel (the list of helpers in the
thread's side panel), not as a new thread in the sidebar, whichever machine runs it. Each child owns its fix from start to finish. This thread ends its turn, wakes
when each child ends, checks each result, and writes the one last line.

`/fleet plan` stops after step 3 and prints the group count and the plan path.
That replaces the old `/recon` skill.

Local facts: if `~/neocortex/system/references/skill-local/fleet.md` exists, read it
first. It holds this machine's model ids, project names, app roots, where each repo's
child works, how work reaches another machine, and the shared hard-rules block. Without
it, use the defaults below.

## Where the scripts live

Estate copy first, else the copy bundled here. Shell state does not carry between
tool calls, so put this line in the same command as anything that uses it:

```bash
F="$HOME/.claude/skills/fleet"; PART="$HOME/neocortex/_runtime/brain-scripts/fleet-partition.py"; [ -f "$PART" ] || PART="$F/scripts/fleet-partition.py"
```

## Why files are the axis

Measured 2026-09-19: 438 ship runs across 104 parallel jobs produced 94 landings,
4.7 tries per landing. The retries came from parallel work touching the same files
against one moving main: each landing broke the next one's test pins and typechecks.
So asks that share a file go in ONE child, and children share no file.

## Steps

1. **Get the list into a file.** One ask per line (or a ledger table with an id
   column) in `<domain>/output/<YYYY-MM-DD>-threads/ASKS.md`. Keep the user's own
   words. Infer the domain from the project routing; ask only if it is truly unclear.

2. **Group by file (about 5 seconds, no model):**

   ```
   python3 "$PART" auto --repo <app root> --asks <run>/ASKS.md \
     --out <run>/PLAN.md --json-out <run>/groups.json
   ```

   Asks that share a file land in one group. A file wanted by a third of the asks is
   shared infrastructure: it joins nothing, and a child that touches it keeps the
   edit additive.

3. **Fix what the script cannot know.** For UNMAPPED asks, one subagent greps and
   reports the files (it inherits the session model; never pass a cheaper one).
   Add them to the asks JSON and re-run `plan`. Never ask the user to group the list.

   `/fleet plan` stops here: print the group count and the absolute path of
   `PLAN.md`.

4. **Write one prompt per group** to `<run>/prompts/<slug>.md`. A child gets only this
   prompt, never this chat, so each prompt carries:
   - the asks in the user's words, plus the evidence you already hold
   - the files this child owns, and "no other child touches them"
   - where it works (its own worktree, or the repo's own lane tool from the local facts)
   - the finish line: build, test, ship or open the change, verify by effect
   - "You are a child task of the thread that runs this batch. You own this fix end to
     end. Never ask the user anything and never open a new thread. If you truly need
     the user (a spend, their login, client-facing copy, live customer data, or a taste
     call with two real answers), stop there and make the question, with both answers
     and your pick, the first line of your result. Your result's last line is the
     report."
   - "NO AGENT EVER MESSAGES A HUMAN ON ITS OWN JUDGEMENT."
   - the shared hard-rules block from the local facts file, if there is one

   Write `<run>/children.json`: `[{"slug", "title", "promptFile", "clientRequestId",
   "isolation"}]`, with `clientRequestId` = `fleet-<YYYY-MM-DD>-<slug>`.

5. **Start the children.** One `delegate_task` call per group (T3 MCP tool; the name
   may carry a prefix such as `mcp__t3-code__`):
   - `task`: the prompt file's full text; `title`: the group title
   - `target`: `{providerInstanceId, model}` from the local facts, or the ids that
     `orchestrator_capabilities` lists. Never a Haiku model.
   - Which machine: if the local facts name a machine picker, run it for this group first.
     When it picks another linked machine, add its `environmentId` and `projectId` to
     `target` and put its note at the top of the task. The child still shows in this
     thread's side panel and its result still comes back here. A `"worktree"` child
     always stays on this machine (on another machine T3 runs a child only in that
     project's own checkout). Without a picker, every child runs on this machine.
   - `isolation`: `"worktree"` when the child edits code in this thread's repo (a
     separate checkout from this thread's last commit; uncommitted edits are not
     copied). The local facts say which repos use their own lane tool instead.
   - `mode`: `"async"`
   - `clientRequestId`: the one in `children.json`, the same on a retry, so a retry
     never starts a second child.

   Write each returned `taskId` into `children.json`. Never use `t3_thread_launch` or
   `create_threads` here: those make top-level threads with no parent, and they are only
   for when the user asks for separate threads. Never send work into a conversation that
   already exists, idle or not: it may be the user's own paused work.

   No `delegate_task` here (not inside T3): start each group as a background subagent
   (the Agent tool with `run_in_background: true` and the same prompt). No subagents
   either: say so in one line and print the path of each prompt file.

6. **End the turn.** Do not poll and do not start a watcher: T3 wakes this thread when
   each child ends (`task_status` only when a result is needed mid-turn). On each wake:
   - Check the finish line by effect, never by the child's word alone. "Landed" is
     `git merge-base --is-ancestor <sha> origin/main`; "live" is the version production
     serves.
   - A child that returned a question: ask the user in this thread's question popup.
     Then start a NEW `delegate_task` for that group with the original prompt, what the
     child found and the answer, and a new `clientRequestId` (`...-r2`). Never send into
     the child's own thread.
   - A child that failed: start a new round the same way, or report the failure.
   - A child that opened a pull request: `link_pull_request` it to this thread, and
     `watch_pull_request` it if it still needs watching (a child cannot watch; its
     parent owns the PR).

   When every child is checked: one line per group (title, done or not, the proof), the
   run folder path, then the one last line.

## Rules every child prompt repeats

- Machine-serial heavy work: one full test suite or build on the machine at a time;
  while another ship is gating, run only focused tests and the typecheck.
- "Landed" means the commit is an ancestor of production main, checked with
  `git merge-base --is-ancestor`, never an exit code or a report.
- NO AGENT EVER MESSAGES A HUMAN ON ITS OWN JUDGEMENT. Hand the draft back in the result.
- Never ask the user, never open a new top-level thread, never settle a thread: the
  parent does those.
- Screenshots get judged by a subagent that reports in words.
