---
name: open
description: "Open the latest local deliverable or a named local file. Use only when the user types /open or says open that, open the last thing, show me that file."
---

# Open

Open one local file for the user without making them find its path.

## Choose the target

Resolve the target in this order:

1. Use a path or precise file description in the user's request.
2. Otherwise use the most recent local deliverable created or edited in this
   conversation. Prefer the last file this session actually wrote over a file
   it merely discussed.
3. If conversation context has no usable path, inspect recently modified files
   in the current workspace. Prefer human-facing artifacts in `output/` and
   formats such as Markdown, PDF, Word, spreadsheets, slides, HTML, images, and
   video. Ignore source code, configuration, logs, caches, generated graph data,
   dependencies, secrets, and files changed by unrelated concurrent sessions.

If two candidates are genuinely indistinguishable, ask one short question
instead of opening the wrong or compartmentalized file.

## Open it

- Open exactly one item unless the user asks for more.
- Inside T3 Code (`$T3CODE_HOME` is set, or you have the `mcp__t3-code__`
  tools), show it in the T3 side panel, never
  on the Mac desktop. Do not run `open`.
  - Web page or localhost app: call the `mcp__t3-code__preview_open` tool
    with the URL. It loads in the T3 side browser.
  - Image or video: embed it in the reply as `![name](<absolute-path>)`.
  - PDF or local HTML: serve its folder with
    `python3 -m http.server <free-port> --bind 127.0.0.1 --directory "<folder>"`
    in the background, then call `preview_open` with
    `http://localhost:<port>/<file>`. The preview browser blocks `file://`.
  - Any other file (Markdown, code, docs): write the absolute path as
    inline code in the reply. T3 turns it into a chip; one click opens it in
    the T3 side-panel file viewer.
  - The panel belongs to this thread. Tell the user it is in this thread's side
    panel; they see it when they are on this thread.
  - If the estate runs an open gate hook (`open-gate.py`), it blocks `open <file|url>`
    inside T3. Add `# open-gate: ok` only when the user asks for the Mac app by name.
- Outside T3, use the macOS rules below.
- On macOS, open Markdown with `open -a FluxMarkdown -- "<absolute-path>"`
  when `/Applications/FluxMarkdown.app` exists. Otherwise use
  `open -- "<absolute-path>"`.
- Use `open -- "<absolute-path>"` for other local files and folders.
- Do not open web pages, research results, secrets, or another venture's file
  unless the user explicitly names that target.
- This command is opt-in. Creating or editing a file never invokes it.

Reply with one line: `Opened: <absolute path>`.
