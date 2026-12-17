"""Rule cards: hand the agent the rule that fits the task, at the moment it is needed.

A prompt hook for Claude Code and Codex (UserPromptSubmit), run through ../memory.sh cards. It reads
your rule cards file, <your NeoCortex>/system/references/rule-cards.md, one rule per line:

  - kw: word, two words | The rule, in one or two sentences. (system/references/working-rules/<file>.md)

When a trigger word starts a word in the prompt (or in the last few turns of the chat), the rule after
the bar rides along with the prompt as "Rules for this task: ...". "calendar" also hits "calendars";
"ui" does not hit "build". At most MAX_CARDS rules a prompt; rows higher in the file win.

Why: a rule file the agent has to remember to open gets skipped. A rule that arrives with the task
does not. Long rules stay in their own file in system/references/working-rules/; the card is the
short form and points at it.

Fail-open: any problem (no file, bad input, a slow disk) prints nothing and exits 0. A message from
another agent (a background task notice, a child's result) is not a task and gets no cards.
Test by hand:
  echo '{"prompt":"remember this rule for next time"}' | python3 rule-cards.py
"""
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_CARDS = 4
TAIL_LINES = 60       # transcript lines read for the last turns
TAIL_CHARS = 1500
PROMPT_CHARS = 2000
CARDS_REL = os.path.join("system", "references", "rule-cards.md")
ROW = re.compile(r"^- kw:\s*(.*?)\s*\|\s*(.+?)\s*$")
NOTICE = re.compile(r"^\s*(<task-notification>|Delegated task node:|Update on pull request #|Pull request #[0-9]+ [(]http)")


def words(text):
    return " " + re.sub(r"[^a-z0-9]+", " ", text.lower()) + " "


def tail_text(path):
    """What the person and the agent said in the last turns (not hook output, so a card never re-fires
    itself). Claude Code transcripts; anything else is skipped."""
    if not path or not os.path.isfile(path):
        return ""
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - 400000))
            lines = f.read().decode("utf-8", "replace").splitlines()[-TAIL_LINES:]
    except OSError:
        return ""
    said = []
    for line in lines:
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if not isinstance(o, dict) or o.get("type") not in ("user", "assistant"):
            continue
        c = (o.get("message") or {}).get("content")
        texts = [c] if isinstance(c, str) else [b.get("text", "") for b in c or []
                                                  if isinstance(b, dict) and b.get("type") == "text"]
        said += [t for t in texts if t and not NOTICE.match(t)]
    return " ".join(said)[-TAIL_CHARS:]


def cards_for(text, rows):
    hits = []
    for kws, rule in rows:
        if any(k and (" " + k) in text for k in kws):
            hits.append(rule)
            if len(hits) == MAX_CARDS:
                break
    return hits


def read_rows(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = ROW.match(line.rstrip("\n"))
            if m:
                kws = [words(k).strip() for k in m.group(1).split(",")]
                rows.append(([k for k in kws if k], m.group(2)))
    return rows


def log_timing(t0, outcome):
    try:
        sys.path.insert(0, HERE)
        import paths
        os.makedirs(paths.LOGS, exist_ok=True)
        with open(os.path.join(paths.LOGS, "hook-timing.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "hook": "rule-cards",
                                "ms": int((time.time() - t0) * 1000), "outcome": outcome}) + "\n")
    except Exception:  # noqa: BLE001
        pass


def main():
    t0, outcome = time.time(), "skip"
    try:
        if os.environ.get("NEOCORTEX_RULE_CARDS", "on") == "off":
            return
        payload = json.loads(sys.stdin.read() or "null")
        if not isinstance(payload, dict):
            return
        prompt = payload.get("prompt") or ""
        if not isinstance(prompt, str) or not prompt.strip() or NOTICE.match(prompt[:300]):
            return
        sys.path.insert(0, HERE)
        import paths
        path = os.path.join(paths.estate(), CARDS_REL)
        if not os.path.isfile(path):
            return
        rows = read_rows(path)
        if not rows:
            return
        text = words(prompt[:PROMPT_CHARS] + " " + tail_text(payload.get("transcript_path") or ""))
        hits = cards_for(text, rows)
        if not hits:
            outcome = "ok"
            return
        out = {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                      "additionalContext": "Rules for this task: " + " ".join(hits)}}
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
        outcome = "ok"
    except Exception:  # noqa: BLE001  fail-open: never block or break a prompt
        outcome = "error"
    finally:
        log_timing(t0, outcome)


if __name__ == "__main__":
    main()
    sys.exit(0)
