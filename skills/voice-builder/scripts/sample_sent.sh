#!/usr/bin/env bash
# voice-builder sampler.
# Pulls a representative sample of SENT mail, strips quotes/signatures, and writes
# clean plain-text bodies plus a manifest for the model to analyze.
# It does NOT analyze. It only collects raw text.
#
# Usage:
#   sample_sent.sh --account <name> [--max 120] [--out <dir>]
#
# PRIVACY: this writes 120 RAW SENT EMAIL BODIES to disk - client correspondence
# included. It used to default to /tmp/voice-builder. On this Mac /tmp is
# drwxrwxrwt and SHARED with the second macOS user, and `mkdir -p`
# there produces a drwxr-xr-x directory, so the sample was world-readable to that
# account until somebody remembered the "delete it after" line in the skill. A
# rule with no mechanism is not a protection. The default is now $TMPDIR, which
# macOS makes per-user and drwx------, and the dir is chmod 700 either way.
#
# Account is REQUIRED and is always a parameter. Nothing is hardcoded.
set -euo pipefail

GMAIL_BIN="${GMAIL_BIN:-$HOME/.config/gmail/venv/bin/python3 $HOME/.config/gmail/gmail.py}"
ACCOUNT=""
MAX=120
OUT="${TMPDIR:-/tmp}/voice-builder"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --account) ACCOUNT="$2"; shift 2 ;;
    --max)     MAX="$2"; shift 2 ;;
    --out)     OUT="$2"; shift 2 ;;
    -h|--help)
      grep '^#' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown arg: $1" >&2; exit 2 ;;
  esac
done

if [[ -z "$ACCOUNT" ]]; then
  echo "error: --account is required (no default account)." >&2
  exit 2
fi

MSG_DIR="$OUT/messages"
rm -rf "$OUT"
mkdir -p "$MSG_DIR"
# Lock it down before a single body is written, and do it even when --out points
# somewhere shared: the caller choosing a bad path must not undo the protection.
chmod 700 "$OUT" "$MSG_DIR"

# Build a diverse sample: recent + spread over time so we are not skewed to one thread.
# We over-fetch recent ids, then keep a strided slice across the list for diversity.
RAW_IDS="$OUT/_ids.json"
$GMAIL_BIN --account "$ACCOUNT" gmail search "in:sent -in:chats" --max "$((MAX * 2))" > "$RAW_IDS" 2>/dev/null \
  || $GMAIL_BIN --account "$ACCOUNT" gmail list --query "in:sent" --max "$((MAX * 2))" > "$RAW_IDS"

python3 - "$RAW_IDS" "$MAX" "$MSG_DIR" "$OUT/manifest.json" "$ACCOUNT" "$GMAIL_BIN" <<'PY'
import json, sys, subprocess, re, os, shlex

raw_path, max_n, msg_dir, manifest_path, account, gmail_bin = sys.argv[1:7]
max_n = int(max_n)

with open(raw_path) as f:
    data = json.load(f)

# The CLI returns JSON. Normalize to a list of message dicts with an id.
def extract_ids(obj):
    if isinstance(obj, dict):
        for k in ("messages", "results", "items", "data"):
            if k in obj and isinstance(obj[k], list):
                obj = obj[k]; break
    ids = []
    if isinstance(obj, list):
        for m in obj:
            if isinstance(m, dict):
                mid = m.get("id") or m.get("messageId") or m.get("message_id")
                if mid: ids.append(mid)
            elif isinstance(m, str):
                ids.append(m)
    return ids

ids = extract_ids(data)

# Stride across the (recent-first) list so the sample spans time, not just the newest thread.
if len(ids) > max_n:
    step = len(ids) / max_n
    ids = [ids[int(i * step)] for i in range(max_n)]
ids = ids[:max_n]

SIG_MARKERS = re.compile(r"(?im)^\s*(--\s*$|sent from my |get outlook for |this email and any|confidential)")
QUOTE_HEADER = re.compile(r"(?im)^\s*(on .+wrote:|from:\s|-{2,}\s*original message|_{5,}|>{1,})")

# Heuristics for spotting source code / markup so we do not learn a voice from
# pasted assignment dumps (MATLAB, Python, Racket, BNF, etc.). These are
# intentionally lightweight and conservative: the goal is to drop messages that
# are MOSTLY code, not to nuke a prose email that happens to mention one symbol.
FENCE = re.compile(r"```")
# Strong per-line code signals. A line trips this if it clearly reads as code.
CODE_LINE = re.compile(
    r"""(?x)
    ^\s{4,}\S                                   # deep leading indentation (4+ spaces)
  | ^\t+\S                                       # tab indentation
  | [;{}]\s*$                                     # line ends in ; { or }
  | ^\s*(def|class|function|return|import|from|public|private|static|void|
         int|float|double|char|var|let|const|for|while|elif|else\s+if|switch|
         case|end|fn|fun|struct|impl|use|package|namespace)\b   # keyword starts
  | ^\s*\#\s*(include|define|pragma|import)\b     # C preprocessor
  | ^\s*(\(define|\(lambda|\(let|\(cond|\(if|\(car|\(cdr)   # Racket / Lisp / Scheme
  | ::=                                            # BNF / grammar productions
  | ^\s*[A-Za-z_][A-Za-z0-9_]*\s*=\s*.*[;{(]       # assignment with code-ish RHS
  | =>                                             # arrow (lambdas, match arms)
  | ^\s*</?[a-zA-Z][^>]*>\s*$                       # a lone HTML/XML tag line
    """
)
# Density of code-ish punctuation across the whole body. Prose rarely leans on
# these; code leans on them constantly.
CODE_PUNCT = re.compile(r"[{}<>;]|::|==|!=|->|=>|\+\+|&&|\|\|")

def clean(body: str) -> str:
    lines = body.replace("\r", "").split("\n")
    out = []
    for ln in lines:
        if QUOTE_HEADER.match(ln):      # quoted reply chain starts here, drop rest
            break
        if SIG_MARKERS.match(ln):       # signature / disclaimer, drop rest
            break
        if ln.lstrip().startswith(">"): # inline quote line
            continue
        out.append(ln)
    text = "\n".join(out).strip()
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text

def looks_like_code(text: str) -> bool:
    """True if the body is mostly code/markup rather than prose.

    We combine three cheap signals so no single one over-fires:
      - a fenced code block that dominates the message,
      - a high fraction of lines that individually read as code,
      - heavy code-punctuation density per word.
    A normal email that quotes one line of code, or uses a couple of braces,
    stays prose. Only when multiple signals agree (or one is extreme) do we drop.
    """
    stripped = text.strip()
    if not stripped:
        return True

    nonblank = [ln for ln in stripped.split("\n") if ln.strip()]
    if not nonblank:
        return True

    # 1) Fenced code block that makes up most of the message.
    fences = len(FENCE.findall(stripped))
    if fences >= 2:
        fenced_chars = sum(len(m) for m in re.findall(r"```.*?```", stripped, re.DOTALL))
        if fenced_chars > len(stripped) * 0.5:
            return True

    # 2) Fraction of lines that look like code.
    code_lines = sum(1 for ln in nonblank if CODE_LINE.search(ln))
    code_ratio = code_lines / len(nonblank)

    # 3) Code-punctuation density relative to word count.
    words = stripped.split()
    punct_hits = len(CODE_PUNCT.findall(stripped))
    punct_density = punct_hits / max(len(words), 1)

    # Decision: any one extreme signal, or two moderate ones agreeing.
    if code_ratio >= 0.6:
        return True
    if punct_density >= 0.5:
        return True
    if code_ratio >= 0.35 and punct_density >= 0.25:
        return True
    return False

def run_read(mid):
    cmd = shlex.split(gmail_bin) + ["--account", account, "gmail", "read", mid]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return json.loads(r.stdout) if r.stdout.strip() else {}
    except Exception:
        return {}

kept = []
dropped_short = 0
dropped_code = 0
for mid in ids:
    msg = run_read(mid)
    body = ""
    if isinstance(msg, dict):
        body = msg.get("body") or msg.get("text") or msg.get("snippet") or ""
        if isinstance(msg.get("payload"), dict):
            body = body or msg["payload"].get("body", "")
    body = clean(str(body))
    words = len(body.split())
    if words < 8:        # skip near-empty / auto-generated
        dropped_short += 1
        continue
    if looks_like_code(body):   # pasted code / assignment dump, not their voice
        dropped_code += 1
        continue
    fn = os.path.join(msg_dir, f"{len(kept):04d}.txt")
    with open(fn, "w") as out:
        out.write(body)
    subj = ""
    if isinstance(msg, dict):
        subj = msg.get("subject") or msg.get("Subject") or ""
    kept.append({"id": mid, "file": fn, "words": words, "subject": subj})

manifest = {
    "account": account,
    "requested": max_n,
    "fetched_ids": len(ids),
    "kept": len(kept),
    "dropped_short": dropped_short,
    "dropped_code": dropped_code,
    "low_sample": len(kept) < 25,
    "messages": kept,
}
with open(manifest_path, "w") as f:
    json.dump(manifest, f, indent=2)

print(f"voice-builder: kept {len(kept)} sent message(s) from account '{account}'.")
print(f"  dropped: {dropped_short} too-short, {dropped_code} mostly-code/markup.")
print(f"  bodies: {msg_dir}")
print(f"  manifest: {manifest_path}")
if manifest["low_sample"]:
    print("  NOTE: low sample. Profile will be provisional.")
PY
