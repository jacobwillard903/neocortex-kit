"""ask gate: the agent asks the person only real questions.

A question costs the person a context switch. Four kinds are worth it: a spend, a sign-in only they
can do, something that cannot be undone (deleting, sending, publishing), and a real choice between
two different answers. Everything else, the agent decides and shows the result.

Denied:
  - asking the person to hand over a password, a code, a token or a key in the chat (a sign-in
    happens in the app or page that needs it, and they type it there);
  - a permission question about reversible work ("Should I go ahead?", "Want me to run the
    tests?") whose answers are only yes, no, go or wait, and that names none of the four reasons.
Every other question is allowed, with a short reminder of the four kinds.

Claude Code: the AskUserQuestion tool. Codex: request_user_input, when its hooks see it.
"""
import re

TOOLS = {"AskUserQuestion", "request_user_input"}

SECRET = re.compile(r"\b(api key|access token|auth token|token|password|passcode|credential|secret|"
                    r"recovery code|2fa code|one-time code|verification code|private key|card number)s?\b")
# The person types it themselves, in the page or app: telling them so is fine.
SELF_TYPED = re.compile(r"\b(you|your|yourself)\b[^.?]{0,60}\b(type|enter|sign in|signing in|sign-in|log in|"
                        r"logging in|log-in)\b(?![^.?]{0,40}\b(chat|here|reply|message)\b)"
                        r"|\b(sign|log) ?(in|-in) (yourself|as you)\b|\byours to (type|enter)\b"
                        r"|\bi (never|don.t|do not) (see|type|enter|handle)\b")
PASTE = re.compile(r"\b(paste|share|send|give|tell|provide|type|enter)\b[^.?]{0,40}\b(here|in (the )?chat|"
                   r"in (your|a) (reply|message)|to me|with me)\b|\b(what is|what's|whats)\b[^.?]{0,30}\b"
                   r"(password|passcode|token|api key|code|secret)\b|\b(paste|share|send|give|provide)\b"
                   r"[^.?]{0,30}\b(password|passcode|token|api key|key|code|secret)\b")
PERMISSION = re.compile(r"\b(should i|shall i|do you want me to|want me to|would you like me to|can i go ahead|"
                        r"ok(ay)? to (go|proceed|continue|start|run)|ready (for me )?to (go|proceed|continue|start)|"
                        r"(go ahead|proceed|continue|keep going|start)\s*(with [^?]{0,60})?\?)", re.I)
YESNO_OPTION = re.compile(r"^\W*(yes|no|yep|nope|sure|ok(ay)?|go( ahead)?|do it|proceed|continue|keep going|"
                          r"start|run it|not (yet|now)|wait|hold( off)?|stop|cancel|skip( it)?|later)\b", re.I)
# Words that put a question in one of the four kinds.
REAL = re.compile(r"(\$\s?\d|\b\d+\s?(dollars|usd|eur|gbp)\b|\b(spend|cost|costs|pay|paid|buy|purchase|price|"
                  r"subscription|upgrade|charge|billing|card)\b"
                  r"|\b(sign in|signin|sign-in|log in|login|log-in|2fa|two-factor|authorize|approve on)\b"
                  r"|\b(delete|erase|wipe|remove (all|every|permanently)|permanent(ly)?|can.?t be undone|"
                  r"cannot be undone|irreversible|overwrite|force.?push|send|email|text|message|post|publish|"
                  r"tweet|invite|go live|deploy to (prod|production|live)|customer data|live data)\b)", re.I)

DENY_SECRET = (
    "Blocked by the ask gate: never ask the person to hand over a password, a code, a token or a key in "
    "the chat. Look for it first (their password vault, their saved logins, the app's own sign-in). A "
    "sign-in happens in the app or page that needs it, and the person types it there: open that page "
    "and tell them in one line what to do on it."
)
DENY_NEEDLESS = (
    "Blocked by the ask gate: this asks permission for reversible work. Do it, then show the result. "
    "Ask the person only for a spend, a sign-in only they can do, something that cannot be undone "
    "(deleting, sending, publishing), or a real choice between two different answers; if this is one "
    "of those, say which in the question."
)
REMIND = (
    "Ask gate: the person answers only four kinds of question: a spend, a sign-in only they can do, "
    "something that cannot be undone, and a real choice between two different answers. If this question "
    "is not one of those, cancel it, decide, and show the result instead."
)


def _texts(ti):
    qs = ti.get("questions") if isinstance(ti, dict) else None
    if not isinstance(qs, list):
        qs = [ti] if isinstance(ti, dict) else []
    questions, options = [], []
    for q in qs:
        if not isinstance(q, dict):
            continue
        questions.append(" ".join(str(q.get(k) or "") for k in ("question", "header", "prompt", "text")))
        for o in q.get("options") or []:
            if isinstance(o, dict):
                options.append((str(o.get("label") or ""), str(o.get("description") or "")))
            else:
                options.append((str(o), ""))
    return questions, options


def verdict(inp):
    """("deny", reason) or ("allow", context), or None when the tool is not a question."""
    tool = str(inp.get("tool_name") or "")
    if tool.rsplit("__", 1)[-1] not in TOOLS:
        return None
    ti = inp.get("tool_input") or {}
    questions, options = _texts(ti)
    q = " ".join(questions)
    every = (q + " " + " ".join(a + " " + b for a, b in options)).lower()
    if SECRET.search(every) and PASTE.search(every) and not SELF_TYPED.search(every):
        return ("deny", DENY_SECRET)
    if PERMISSION.search(q) and not REAL.search(every):
        labels = [a for a, _ in options]
        if not labels or all(YESNO_OPTION.search(a) for a in labels):
            return ("deny", DENY_NEEDLESS)
    return ("allow", REMIND)
