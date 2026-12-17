"""The safety gates in one Python process: message, open, focus, model, and the ask gate.

gate-front.sh starts this only when a tool call holds one of the gates' trigger words, so most tool
calls never start Python. Each gate keeps its own rules in its own file; this file asks each one for
its verdict and prints one deny carrying every reason, or nothing. Fail-open: a gate that breaks is
skipped, and any other error prints nothing, so a broken gate never blocks a tool call.

Which gate sees which tool (Claude Code names):
  message  Bash Write Edit MultiEdit NotebookEdit
  open     Bash
  focus    Bash
  model    Bash Write Edit MultiEdit NotebookEdit Agent Task Workflow, and T3 Code's model tools
  ask      AskUserQuestion (Codex: request_user_input)
--codex: every gate sees every tool (Codex tool names differ, and its hook sees them all).
A gate the person turned off (guards.json "off": ["focus"]) is skipped.

  gates.py [--codex] < payload.json
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
NC_HOME = os.path.expanduser(os.environ.get("NEOCORTEX_HOME") or "~/.neocortex")


def turned_off():
    try:
        with open(os.path.join(NC_HOME, "guards.json")) as f:
            off = json.load(f).get("off") or []
        return {str(x) for x in off}
    except Exception:
        return set()


def deny(reason):
    return {"decision": "block", "reason": reason,
            "hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": reason}}


def decide(raw, codex=False):
    """The JSON the hook prints, or None."""
    try:
        inp = json.loads(raw)
    except Exception:
        inp = None
    if not isinstance(inp, dict):
        inp = None
    tool = str((inp or {}).get("tool_name") or "")
    tail = tool.rsplit("__", 1)[-1]
    off = turned_off()
    out = []

    def sees(name, tools, extra=False):
        return name not in off and (codex or tool in tools or extra)

    try:
        import message_gate as g
        if sees("message", g.TOOLS) and g.blocked(raw, inp or {}):
            out.append(g.REASON)
    except Exception:
        pass
    if inp is not None:
        try:
            import model_gate as g
            if sees("model", g.TOOLS, g.t3_tail(tool) != ""):
                what = g.verdict(inp)
                if what:
                    out.append(g.REASON.format(what=what))
        except Exception:
            pass
        try:
            import open_gate as g
            if sees("open", g.TOOLS):
                why = g.verdict(inp)
                if why:
                    out.append(why)
        except Exception:
            pass
        try:
            import focus_gate as g
            if sees("focus", {"Bash"}):
                what = g.verdict(inp, raw)
                if what:
                    out.append(g.REASON.format(what=what))
        except Exception:
            pass
    if out:
        return deny("\n\n".join(out))
    if inp is not None and "ask" not in off:
        try:
            import ask_gate as g
            if tail in g.TOOLS:
                v = g.verdict(inp)
                if v and v[0] == "deny":
                    return deny(v[1])
                if v:
                    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
                                                   "additionalContext": v[1]}}
        except Exception:
            pass
    return None


def main():
    res = decide(sys.stdin.read(), "--codex" in sys.argv)
    if res:
        print(json.dumps(res))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
