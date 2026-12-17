# Graphify query, path, and explain

Use this reference only when the user explicitly asks to explore an existing Graphify graph. Automatic NeoCortex recall uses the MCP or recall hook without loading this skill.

## Before querying

1. Locate the intended `graph.json`. Default to `graphify-out/graph.json` in the current project.
2. If it does not exist, stop and say that the graph must be built first.
3. Keep the first query small. Increase depth or token budget only when the first traversal is relevant but incomplete.

## Query

Choose the traversal by intent:

| Intent | Mode |
|---|---|
| Broad context around a concept | BFS |
| Trace how one concept reaches another | DFS |

Prefer the `graphify-brain` MCP when it points at the intended graph:

- `query_graph`: natural-language BFS or DFS traversal
- `get_node`: exact node inspection
- `get_neighbors`: one-hop relationships
- `shortest_path`: connection between two named concepts
- `get_community`: surrounding cluster

Start with depth `2` and a token budget around `1,200`. A large traversal is not a substitute for a relevant one.

CLI fallback:

```bash
graphify query "QUESTION" --budget 1200 --graph graphify-out/graph.json
graphify query "QUESTION" --dfs --budget 1800 --graph graphify-out/graph.json
```

Answer from the returned graph only. Cite `source_file` and `source_location` when stating a specific fact. If the graph returns generic or unrelated nodes, say there was no strong match instead of treating them as context.

Do not automatically save the answer into graph memory. Use `graphify save-result` only when the user asked to preserve the result or the current task explicitly includes updating the graph.

## Path

Use the MCP `shortest_path` tool or:

```bash
graphify path "NODE_A" "NODE_B" --graph graphify-out/graph.json
```

Explain each hop, its relation, confidence, and why the path matters. If either endpoint is ambiguous, inspect candidates before choosing.

## Explain

Use `get_node` plus `get_neighbors`, or:

```bash
graphify explain "NODE_NAME" --graph graphify-out/graph.json
```

Give a short explanation of what the node is, what it connects to, and where the evidence lives. Do not fill graph gaps with model memory.

## Relevance guard

Graphify labels can contain generic symbols such as `page.tsx`, `data`, `Path`, or `Skill`. Treat a result as useful only when at least one starting node or source clearly matches the user's named entity, domain, file, or concept. Otherwise return no recall and refine the query with specific terms.
