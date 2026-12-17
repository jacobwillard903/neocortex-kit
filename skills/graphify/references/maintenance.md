# Graphify maintenance operations

Use this reference for an existing graph. Full semantic builds and deep rebuilds remain in `full-manual.md`.

## Interpreter and graph guard

Use the installed `graphify` command when available. Before an operation that needs an existing graph, verify `graphify-out/graph.json` exists. Never silently create a second graph in the wrong directory.

## Update (`--update`)

There are two different operations with confusingly similar names. Do not pick between them by judgment:

- `graphify update PATH` (CLI subcommand) re-parses **code only**. No LLM, no documents. Fast and cheap.
- `/graphify PATH --update` (this skill) is **semantic** incremental re-extraction. It re-reads changed documents, notes, papers, and media.

Running the CLI shortcut over a document corpus does not fail. It silently returns a graph that never learned anything new. Always run the gate first:

```bash
$(cat graphify-out/.graphify_python) -c "
import json
from pathlib import Path
from graphify.detect import detect_incremental

result = detect_incremental(Path('INPUT_PATH'))
Path('graphify-out/.graphify_incremental.json').write_text(json.dumps(result, ensure_ascii=False), encoding='utf-8')
total = result.get('new_total', 0)
if total == 0:
    print('GATE: no changes. Nothing to update.')
    raise SystemExit(0)
code_exts = {'.py','.ts','.tsx','.js','.jsx','.mjs','.go','.rs','.java','.cpp','.c','.rb','.swift','.kt','.cs','.scala','.php','.cc','.cxx','.hpp','.h','.kts','.lua','.sh'}
changed = [f for files in result.get('new_files', {}).values() for f in files]
code_only = all(Path(f).suffix.lower() in code_exts for f in changed)
print(f'GATE: {total} changed file(s). code_only: {code_only}')
"
```

Then follow the gate result exactly:

| Gate says | Do this |
|---|---|
| `code_only: True` | `graphify update INPUT_PATH` is sufficient. Stop here. |
| `code_only: False` | **Read `full-manual.md` completely** and follow its `## For --update (incremental re-extraction)` section. The CLI shortcut is not a substitute. |
| gate errored, or you could not run it | Treat it as `code_only: False`. Never downgrade to the CLI shortcut on an unknown corpus. |

Use `--force` only after a deliberate refactor that legitimately shrinks the graph.

**A Mac with its own sweep log.** If `~/neocortex/system/references/skill-local/graphify.md` exists, read it completely before the first extraction step. It holds that Mac's measured `--update` rules (its own sweep scripts, worker limits and gates); where it is more specific than this file, it wins.

**Verify coverage before you merge.** A subagent can return a healthy `WROTE N nodes` and still have silently skipped files in its chunk (one skipped 3 of 6 on 2026-09-03). After the semantic merge, check every changed file appears as a `source_file`; re-dispatch the missing ones. `save_semantic_cache` reporting fewer files than you sent is the tell.

**Do not run `graphify install`** even though `graphify export` warns the skill is 0.7.16 against package 0.8.41. It overwrites the router `SKILL.md`.

**Diff the CHANGED set too, before finalize writes graph.json.** A thin chunk REPLACES a rich prior extraction (`build_merge` keeps only what the new chunk emitted for that file). Count nodes per `source_file` old vs merged: unchanged files must not move at all; a changed file whose count fell is suspect unless the file itself shrank. Re-extract a file that dropped with a per-file minimum node count, specific labels and ids that start with the file's stem, then re-merge against the pre-update `graph.json` (still on disk until finalize).

**Self-verify.** After the sweep, re-run `detect_incremental`. It must return `new_total: 0`. Anything else means the manifest did not converge.

**NeoCortex estate note:** the estate is almost entirely markdown knowledge notes and routers, so the gate returns `code_only: False` on nearly every run. The full-manual path is the normal path here, not the exception. A nightly sweep that finishes without running semantic extraction has failed, even if it reports success.

**Join the notes last.** After `graph.json` is written and the self-verify passes, run the "Join the notes" step in `SKILL.md`. The "Join the notes" section below says what it adds and the rules an update keeps around it.

## Join the notes

Graphify extracts each file on its own. The same person, company or tool then sits in the graph once per file that names it, and two notes that point at each other by path share no edge. The joiner (`scripts/link-notes.py`, run by the "Join the notes" step in `SKILL.md`) adds the joins by code, with no AI tokens:

- One entity node per name: id `entity_<name>`, label `<Name> (<kind>)`, file_type `concept`, `source_file` "".
- Every node whose whole label is the name (a copy) `--semantically_similar_to-->` the entity.
- For a name on your names list: one fact per note that names it `--references-->` the entity.
- The entity `--conceptually_related_to-->` the 40 notes most about it.
- A note's main node `--references-->` the main node of each note whose path its text gives (at most 40 a note; a path that more than 60 notes name, like a router, gets none).

Where the names come from:

- Proper-name labels that graphify nodes carry in 2 or more files, found by code. These get copies only.
- Your names list, if you keep one: `system/references/brain-names.md` in the folder that holds `graphify-out/` (or pass `--names PATH`). One line per name: `- Name | kind | alias, alias`. Add `| copies only` to a name that sits in nearly every note, such as your own. For example:

```text
- Ada Lovelace | person | Ada
- Acme Corp | company | Acme, Acme Inc
- Pat Lee | person | Pat | copies only
```

What keeps it safe:

- It only adds. Nothing graphify made is changed or removed, so no id is ever gone and no file's node count moves.
- Everything it adds has `source_file` "" and `added_by: graphify-link-notes`. An `--update` re-extracts by `source_file`, so it keeps them. A second joiner run removes its own work first and builds it again, so two runs give the same file byte for byte.
- One edge per node pair, never a pair graphify already joined.
- Before it writes, it drops any entity label that graphify's own dedup could fold into another node.
- It writes under a lock (`graphify-out/link-notes.lock`), after a gzip backup in `graphify-out/backups/` (it keeps 2), through a temp file and a rename. It refuses to write if `graph.json` changed while it ran.

Rules for an `--update` around it:

- Do not count `added_by: graphify-link-notes` edges as the update's own cross-file edges. Do not re-add, widen or repair them; the next joiner run builds them again.
- Never give an extracted node an id that starts with `entity_`.
- If graphify's dedup ever folds an entity node, the next joiner run adds it back. Fix a fold between extracted labels as usual.
- The joiner does not re-cluster. A new entity node has no group until graphify clusters the graph again.

## Recluster

```bash
graphify cluster-only INPUT_PATH
graphify cluster-only INPUT_PATH --no-viz
```

Use `--no-viz` for CI or when the graph is too large for a useful HTML rendering.

## Add a URL

```bash
graphify add "URL" --dir INPUT_PATH/raw
```

Optional metadata:

```bash
graphify add "URL" --author "Name" --contributor "Name" --dir INPUT_PATH/raw
```

After ingestion, update the owning graph. If ingestion fails, report the error and do not claim the source was added.

## Watch

```bash
graphify watch INPUT_PATH
```

Code changes can update structurally. Semantic file changes require an explicit semantic update. Do not leave a foreground watcher running when the user requested a one-time operation.

## Hooks

```bash
graphify hook status
graphify hook install
graphify hook uninstall
```

Inspect an existing hook before installation. Graphify appends to compatible hooks rather than replacing unrelated behavior.

## Exports

Run exports from the project whose `graphify-out/` is intended:

```bash
graphify export html
graphify export wiki
graphify export svg
graphify export graphml
graphify export neo4j
```

Only generate formats the user requested. Warn before rendering an HTML graph with more than 5,000 nodes.

## MCP server

Serve the brain with the interpreter the graph was built with. The default transport is stdio:

```bash
$(cat graphify-out/.graphify_python) -m graphify.serve /absolute/path/to/graphify-out/graph.json
```

Register that command in your agent's MCP settings as `graphify-brain`. One server per chat is the simple setup; on a Mac where many chats run at once, one shared server with `--transport http` (it binds to `127.0.0.1`) uses far less memory. A local facts file (see the top of `SKILL.md`) says which one this Mac runs.

**Serve from `graphify-out/.graphify_python`, never a hardcoded interpreter (measured 2026-09-04 11:00 EDT).** The pyenv graphifyy 0.7.16 `serve.py` loads `graph.json` once at process start and has no reload; each Claude session spawns its own stdio server at session start, so every `query_graph` in a long-lived session answered from the graph as it stood when that session began (one server was two days old). The uv 0.8.41 `serve.py` reloads on mtime+size inside every tool call (proven: 18,335 -> 18,334 on a rewritten temp copy). It needs the `mcp` extra, and `mcp` 2.x breaks it (`AnyUrl` left `mcp.types`): install `graphifyy[mcp]==<pinned>` then `mcp<2`. The recall hook is unaffected; it reads `graph.json` from disk on every prompt. After a sweep, verify with `graph_stats` over the MCP, not only by reading `graph.json`; a session started before the repoint still serves its frozen graph until it restarts.

## Reporting

State what changed, the graph path, node and edge counts when available, and any semantic files that still need extraction. Never hide an empty graph, failed extraction, or skipped sensitive corpus.
