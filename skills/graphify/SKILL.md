---
name: graphify
description: "Operate on the graphify brain itself: build, rebuild, update, ingest, export, cluster, query, path, explain, watch. Use when the user types /graphify or asks for one of those graph operations. Not for ordinary recall."
---

# /graphify

Graphify turns code, documents, papers, images, and media into a navigable knowledge graph. This skill operates on the graph. It is not the automatic-recall layer.

Local facts: if `~/neocortex/system/references/skill-local/graphify.md` exists, read it completely first whenever you read `references/maintenance.md` or `references/full-manual.md` (it is long; read it in parts). It holds this machine's own sweep log (its measured `--update` rules, sweep scripts and gates), how its brain server runs, which joiner it runs and where its versioned copy of this skill lives. Without it, use the defaults below.

## Keep recall lightweight

NeoCortex already queries `graphify-brain` before work. For an ordinary question about the estate:

- Use `query_graph`, `get_node`, `shortest_path`, or the recall hook directly.
- Do not run this skill's build pipeline.
- Do not rebuild or write to the graph unless the user asked for a Graphify operation.

## Route the explicit command

Read only the reference needed for the requested operation:

| Request | Read completely |
|---|---|
| `query`, `path`, `explain`, or explicit graph exploration | `references/query.md` |
| `cluster-only`, `add`, `watch`, hooks, MCP, or exports | `references/maintenance.md` |
| `--update` | `references/maintenance.md` first (run its gate), then `references/full-manual.md` unless the gate prints `code_only: True` |
| New graph, deep rebuild, GitHub URL corpus, transcription, semantic extraction, or unfamiliar build flag | `references/full-manual.md` |

Do not read `references/full-manual.md` for a normal query. It is intentionally the rare, full-build path.

`--update` is the one operation where skipping `full-manual.md` fails silently: the cheap CLI shortcut returns a healthy-looking graph that never re-read any document. On a document corpus, always take the full-manual path.

A full build and `--update` both end with "Join the notes" below.

## Join the notes (last step of a full build and of `--update`)

Graphify extracts each file on its own, so one person or company becomes one node per file and notes that name each other stay apart. The joiner adds the missing joins by code, with no AI tokens. `references/maintenance.md`, "Join the notes", says what it adds, how it stays safe, and the names list you can keep.

After `graph.json` is written (for `--update`, after its self-verify), run it from the folder that holds `graphify-out/`:

```bash
J="$HOME/neocortex/_runtime/brain-scripts/graphify-link-notes.py"; [ -f "$J" ] || J="$HOME/.claude/skills/graphify/scripts/link-notes.py"; [ -f "$J" ] || J="$HOME/.codex/skills/graphify/scripts/link-notes.py"
"$(cat graphify-out/.graphify_python)" "$J"
```

- It prints what it added and the cross-file edge count before and after. Report those lines.
- Exit 75 means another run holds the brain's lock. Say so in one line and stop. Do not retry, and do not pass `--lock-held` (only a wrapper that already holds the lock passes it).
- Any other failure leaves `graph.json` exactly as it was. Report it; the build or update itself still stands.
- Skip it for `query`, `path`, `explain`, exports, `--mcp` and `--watch`.

## Usage

```text
/graphify                                             # full pipeline on current directory
/graphify <path>                                      # full pipeline on a path
/graphify https://github.com/<owner>/<repo>           # clone and build a repository graph
/graphify <path> --mode deep                          # richer inferred relationships
/graphify <path> --update                             # incremental semantic update
/graphify <path> --directed                           # preserve edge direction
/graphify <path> --cluster-only                       # rerun clustering
/graphify <path> --no-viz                             # skip visualization
/graphify <path> --svg                                # export SVG too
/graphify <path> --graphml                            # export GraphML too
/graphify <path> --neo4j                              # export Neo4j Cypher
/graphify <path> --mcp                                # start the MCP server
/graphify <path> --watch                              # watch code changes
/graphify <path> --wiki                               # generate an agent-crawlable wiki
/graphify add <url>                                   # ingest a URL
/graphify query "<question>"                          # broad BFS traversal
/graphify query "<question>" --dfs                    # trace a specific chain
/graphify path "Node A" "Node B"                      # shortest path
/graphify explain "Node"                              # explain one node and its neighbors
```

For `/graphify --help` or `/graphify -h` with no other arguments, print the Usage block verbatim and stop.

## Shared rules

- **Never run `graphify install` without saying so first.** It overwrites this file with the vendor's single-file skill, discarding this router and the `references/` split. If it happens, restore this folder from the kit's `skills/graphify/` (the local facts file may name a closer copy).
- If no path was supplied for an explicit build, use the current directory.
- Treat `.graphifyignore` as authoritative and never expose skipped sensitive filenames.
- Mark relationships `EXTRACTED`, `INFERRED`, or `AMBIGUOUS`; never invent an edge.
- Keep edge direction intact for calls, imports, and implementations.
- Report failures and empty graphs plainly.
- Do not drive a local browser for research or visualization.
- Avoid graph writes during read-only questions. Saving query answers back into the graph requires user intent to change it.
