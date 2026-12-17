"""message gate: no agent texts, iMessages or emails a person through the Mac's own apps on its own.

An agent that drives Messages or Mail by script can reach anyone in your contacts, and a message
cannot be taken back. So the gate refuses every scripted way to send one: AppleScript or JXA aimed
at Messages, AppleScript or JXA that sends from Mail, sms: and imessage: links, and a script file
that does the same. Reading your mail by script, and writing about any of this (a Markdown note),
stays fine.

When you asked for this exact message in this chat, to a person you named, the agent may add
`message-gate: ok` to the command. That is the only way through, and it is for your own ask, never
the agent's idea.
"""
import re

MESSAGES = [
    r'application\s+(id\s+)?\\*"(messages|com\.apple\.(mobilesms|messages|ichat))\\*"',
    r'\bapp\s+\\*"messages\\*"',
    r'application\(\s*\\*["\'](messages|com\.apple\.mobilesms)\\*["\']\s*\)',  # JXA
    r'com\.apple\.mobilesms',
    r'\bimessage://',
    r'\bsms:(//)?\+?\d',
]
MAIL = [
    r'application\s+(id\s+)?\\*"(mail|com\.apple\.mail)\\*"',
    r'\bapp\s+\\*"mail\\*"',
    r'application\(\s*\\*["\'](mail|com\.apple\.mail)\\*["\']\s*\)',
]
MAIL_SEND = r'outgoing\s*message|\bsend\b|\.send\s*\('
TOOLS = {"Bash", "Write", "Edit", "MultiEdit", "NotebookEdit"}
REASON = (
    "Blocked by the message gate: this would send a text, an iMessage or an email through the Mac's "
    "own apps. An agent never messages a person on its own. Write the message in your reply instead, "
    "and the person sends it. Only when the person asked in this chat for this exact message to a "
    "person they named, add `message-gate: ok` to the command."
)


def blocked(raw, inp):
    """True when the call drives Messages, or sends from Mail, by script."""
    ti = inp.get("tool_input") if isinstance(inp, dict) else None
    ti = ti if isinstance(ti, dict) else {}
    path = str(ti.get("file_path") or ti.get("notebook_path") or "")
    if path.endswith((".md", ".markdown", ".txt")):
        return False
    hay = raw + "\n" + "\n".join(str(v) for v in ti.values())
    if "message-gate: ok" in hay:
        return False
    hay = hay.lower()
    if any(re.search(p, hay) for p in MESSAGES):
        return True
    return any(re.search(p, hay) for p in MAIL) and re.search(MAIL_SEND, hay) is not None
