"""model gate: no agent puts the cheapest model (Haiku) to work.

The cheapest model makes the most mistakes, and a mistake in an unattended job costs more than the
model saves. Opus, Sonnet and Fable are all fine. The settings step also points the agent app's own
small background model at Sonnet, so nothing picks Haiku by default.

Checked: new text in code and config files (Edit, Write, MultiEdit, NotebookEdit, the added lines
of a Codex patch), a shell command that passes --model or sets the model by environment, a subagent's
model, a workflow script, and the model of the T3 Code tools that start or set up a chat.
Not checked: Markdown and other prose (notes may name the model), node_modules.
A line that must name it (a filter that refuses it) carries `model-ban: ok`.
"""
import os
import re

BANNED = r"(?:haiku)"
CODE_PATTERNS = [
    re.compile(r"claude-(?:\d+(?:[.-]\d+)*-)?" + BANNED, re.I),
    re.compile(r"--model[ =][\"']?" + BANNED + r"\b", re.I),
    re.compile(r"model.*[\"']" + BANNED + r"(?:,[\w.-]+)*[\"']", re.I),
]
SKIP_EXT = {".md", ".mdx", ".markdown", ".txt", ".rst", ".csv", ".log", ".jsonl", ".html", ".svg"}
SKIP_PARTS = ("/node_modules/", "/.next/", "/dist/", "/graphify-out/", "/_harvest/", "/output/", "/knowledge/")
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = {"Bash", "Write", "Edit", "MultiEdit", "NotebookEdit", "Agent", "Task", "Workflow"}
# T3 Code's tools that take a model. MCP names carry a prefix that differs by app, so the gate
# matches the name after the last "__".
T3_MODEL_TOOLS = {"delegate_task", "t3_thread_launch", "create_threads", "t3_thread_configure",
                  "schedule_task", "update_scheduled_task"}
REASON = (
    "Blocked by the model gate: {what}. The cheapest model (Haiku) is off in this setup, small jobs "
    "included: it makes the most mistakes. Use Sonnet (claude-sonnet-5-5), Opus (claude-opus-5-5) or "
    "Fable (claude-fable-5-1), or leave the model out so it inherits the chat's own. If the line must "
    "name it (a filter that refuses it), add `model-ban: ok` to that line."
)


def skip_path(path):
    if not path:
        return False
    p = os.path.abspath(path)
    if p.startswith(HERE + os.sep):
        return True
    if os.path.splitext(p)[1].lower() in SKIP_EXT:
        return True
    return any(s in p for s in SKIP_PARTS)


def bad_lines(text):
    hits = []
    for line in str(text).splitlines():
        if "model-ban: ok" in line:
            continue
        if any(p.search(line) for p in CODE_PATTERNS):
            hits.append(line.strip()[:160])
    return hits


def added_text(ti):
    path = str(ti.get("file_path") or ti.get("notebook_path") or "")
    parts = [ti.get("content"), ti.get("new_string"), ti.get("new_source")]
    for e in ti.get("edits") or []:
        if isinstance(e, dict):
            parts.append(e.get("new_string"))
    return path, "\n".join(str(x) for x in parts if x)


def patch_hits(patch):
    hits, path = [], ""
    for line in patch.splitlines():
        m = re.match(r"\*\*\* (?:Add|Update) File: (.+)", line)
        if m:
            path = m.group(1).strip()
            continue
        if line.startswith("+") and not line.startswith("+++") and not skip_path(path):
            hits += bad_lines(line[1:])
    return hits


def t3_tail(tool):
    tail = re.split(r"__|[./:]", tool)[-1]
    return tail if tail in T3_MODEL_TOOLS else ""


def model_values(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "model" and isinstance(v, str):
                yield v
            else:
                for x in model_values(v):
                    yield x
    elif isinstance(obj, list):
        for v in obj:
            for x in model_values(v):
                yield x


def verdict(inp):
    """What the call would do with the banned model, or None."""
    tool = str(inp.get("tool_name") or "")
    ti = inp.get("tool_input") or {}
    if not isinstance(ti, dict):
        ti = {"command": str(ti)}
    tail = t3_tail(tool)
    if tail:
        for m in model_values(ti):
            if re.search(BANNED, m, re.I):
                return "a T3 %s set to model '%s'" % (tail, m)
        return None
    if tool in ("Agent", "Task"):
        m = str(ti.get("model") or "").lower()
        return "a subagent set to model '%s'" % m if re.search(BANNED, m) else None
    if tool == "Workflow":
        hits = bad_lines(ti.get("script") or "")
        return "a workflow script names it (%s)" % hits[0] if hits else None
    path, text = added_text(ti)
    if text:
        if skip_path(path):
            return None
        hits = bad_lines(text)
        return "%s would add: %s" % (os.path.basename(path) or "the edit", hits[0]) if hits else None
    blob = "\n".join(str(v) for v in ti.values() if isinstance(v, (str, list)))
    if "*** Begin Patch" in blob:
        hits = patch_hits(blob)
        return "the patch would add: %s" % hits[0] if hits else None
    cmd = ti.get("command") or ti.get("cmd") or ""
    cmd = " ".join(map(str, cmd)) if isinstance(cmd, list) else str(cmd)
    if "model-ban: ok" in cmd:
        return None
    if re.search(r"--model[ =][\"']?(?:claude-(?:\d+(?:[.-]\d+)*-)?)?" + BANNED, cmd, re.I) \
            or re.search(r"ANTHROPIC_(?:DEFAULT_)?MODEL=[\"']?[\w.-]*" + BANNED, cmd, re.I):
        return "the command runs it"
    return None
