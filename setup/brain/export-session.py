"""Save each chat as raw notes for the distiller. A Stop hook for Claude Code and Codex, run through
../memory.sh export after every agent reply.

It writes <your NeoCortex>/_harvest/sessions/<harness>-session-YYYY-MM-DD-<id>.md: what the person
and the agent said, in order, each turn cut at 2,000 characters (tool calls and their output are
left out). The file is rewritten as the chat goes on. _harvest/ is kept out of the brain and out of
git: it is raw noise. The distiller (distill.py) later reads it and files only the durable facts as
dated notes in the area that owns them.

Only chats whose working folder is inside your NeoCortex folder are saved. Anything shaped like a
password or a key is masked (secret-scan.pl) before it touches the disk; if the masker cannot run,
nothing is written.

Off unless the person said yes to "notes from your chats" at setup (the distill step wires it).
Fail-open: any problem writes nothing and exits 0; it never blocks a reply.
"""
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import paths  # noqa: E402

SECRET_SCAN = os.path.join(HERE, "secret-scan.pl")
REDACTED = "[redacted-secret]"
TURN_CAP = 2000


def text_of(content):
    if isinstance(content, str):
        return content
    out = []
    for b in content or []:
        if isinstance(b, dict) and b.get("type") in ("text", "input_text", "output_text"):
            out.append(b.get("text") or "")
    return "".join(out)


def turns_from(path):
    """[(speaker, timestamp, text)] from a Claude Code transcript or a Codex session file."""
    turns = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if not isinstance(e, dict):
                continue
            ts = e.get("timestamp") or ""
            if e.get("type") in ("user", "assistant") and isinstance(e.get("message"), dict):   # Claude Code
                m = e["message"]
                if e.get("isMeta") or e.get("isSidechain"):
                    continue
                role, text = m.get("role"), text_of(m.get("content"))
            elif e.get("type") == "response_item" and isinstance(e.get("payload"), dict):       # Codex
                p = e["payload"]
                if p.get("type") != "message":
                    continue
                role, text = p.get("role"), text_of(p.get("content"))
            else:
                continue
            text = (text or "").strip()
            if role not in ("user", "assistant") or not text:
                continue
            if role == "user" and (text.startswith("<") and text.endswith(">")):
                continue  # harness wrappers (environment context, command output), not the person's words
            turns.append(("Person" if role == "user" else "Agent", ts, text))
    return turns


def mask(text):
    """Every credential-shaped value masked; raises if the masker cannot run (then nothing is written)."""
    p = subprocess.run(["/usr/bin/perl", SECRET_SCAN, "--mask=" + REDACTED], input=text.encode("utf-8"),
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    if p.returncode != 0 or p.stdout.count(b"\n") != text.encode("utf-8").count(b"\n"):
        raise RuntimeError("masker failed")
    return p.stdout.decode("utf-8", "replace")


def main():
    if os.environ.get("NEOCORTEX_DISTILL_RUN") or os.environ.get("NEOCORTEX_BRAIN_NIGHT"):
        return  # the distiller's and the night brain update's own headless runs are not chats
    try:
        payload = json.loads(sys.stdin.read() or "null")
    except ValueError:
        return
    if not isinstance(payload, dict):
        return
    folder = paths.estate()
    cwd = payload.get("cwd") or os.getcwd()
    if not paths.inside(cwd, folder):
        return
    transcript = payload.get("transcript_path") or ""
    if not (transcript and os.path.isfile(transcript)):
        return
    turns = turns_from(transcript)
    if not turns:
        return
    harness = "codex" if "/.codex/" in transcript or "rollout-" in os.path.basename(transcript) else "claude"
    sid = re.sub(r"[^A-Za-z0-9-]", "", str(payload.get("session_id") or os.path.basename(transcript)))[:8] or "chat"
    day = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d")
    out_dir = os.path.join(paths.harvest_dir(folder), "sessions")
    out = os.path.join(out_dir, "%s-session-%s-%s.md" % (harness, day, sid))
    lines = ["# Chat %s (%s)\n\n" % (day, harness)]
    for who, ts, text in turns:
        when = ""
        if ts:
            try:
                when = " (%s)" % datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().strftime("%H:%M")
            except ValueError:
                pass
        body = text if len(text) <= TURN_CAP else text[:TURN_CAP] + "..."
        lines.append("**%s**%s: %s\n\n" % (who, when, body))
    clean = mask("".join(lines))
    os.makedirs(out_dir, exist_ok=True)
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(clean)
    os.replace(tmp, out)


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001  fail-open
        pass
    sys.exit(0)
