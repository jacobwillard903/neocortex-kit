#!/usr/bin/env bash
# survey.sh -- fast, READ-ONLY snapshot of a business folder for `business-doctor`.
# It gathers cheap signals (structure, file inventory, which business artifacts
# are present vs ABSENT, what changed recently, prior review notes) so the
# consultant spends judgment on diagnosis, not on running ls. It analyzes
# nothing and modifies nothing.
#
# Usage: survey.sh [target-dir]   (defaults to current directory)

# best-effort signal gatherer: a failed find/pipe should never abort the run,
# so we deliberately do NOT use -e or pipefail (head closing a pipe is normal).
set -u

TARGET="${1:-.}"

if [ ! -d "$TARGET" ]; then
  echo "survey: target is not a directory: $TARGET" >&2
  exit 1
fi

cd "$TARGET"
ROOT="$(pwd)"

# Prune noise directories everywhere below.
PRUNE='-name .git -o -name node_modules -o -name .venv -o -name venv -o -name __pycache__ -o -name dist -o -name build -o -name .next -o -name target -o -name vendor'

echo "=== BUSINESS DOCTOR SURVEY: $ROOT ==="
echo

echo "--- top-level (2 levels, noise pruned) ---"
find . -maxdepth 2 \( $PRUNE \) -prune -o -print 2>/dev/null \
  | grep -v '^\.$' | sort | head -120
echo

echo "--- file type counts (by extension) ---"
find . \( $PRUNE \) -prune -o -type f -print 2>/dev/null \
  | sed -n 's/.*\.\([A-Za-z0-9]\{1,8\}\)$/\1/p' \
  | sort | uniq -c | sort -rn | head -25
echo

echo "--- total files / words (rough folder richness signal) ---"
NFILES="$(find . \( $PRUNE \) -prune -o -type f -print 2>/dev/null | wc -l | tr -d ' ')"
echo "  files: $NFILES   (a handful = sparse folder, dozens+ with numbers = rich)"
echo

echo "--- business artifacts present / ABSENT ---"
check() {
  # check "<label>" <grep-pattern>  -> matches against file PATHS (names + dirs)
  local label="$1"; shift
  local pat="$1"
  local found=""
  found="$(find . \( $PRUNE \) -prune -o -type f -print 2>/dev/null \
    | grep -iE "$pat" | head -1)"
  if [ -n "$found" ]; then
    printf '  [x] %-22s %s\n' "$label" "$found"
  else
    printf '  [ ] %-22s ABSENT\n' "$label"
  fi
}
check "overview/about"   'readme|overview|about|context|one.?pager|summary|pitch'
check "offer/product"    'offer|product|service|deliverabl|what.?we|menu'
check "pricing"          'pric|/rate|quote|proposal|tier|plan.*price'
check "customers/clients" 'customer|client|lead|crm|contact|account|testimon|case.?stud|review'
check "financials/metrics" 'financ|revenue|metric|number|kpi|p.?and.?l|pnl|budget|sales|mrr|arr|\.csv$|\.xlsx$'
check "marketing/funnel" 'market|ad(s|vert)|campaign|funnel|content|social|seo|email|outreach|channel'
check "plans/goals"      'plan|goal|roadmap|okr|rock|priorit|strategy|q[1-4]|quarter|todo|to.?do'
check "operations/SOP"   'ops|operation|sop|process|workflow|playbook|team|hire|role'
check "execution/results" 'sent|reply|replied|booked|result|outcome|call.?log|meeting|closed|won|pipeline'
echo
echo "  (artifacts present = capacity built. execution/results present = throughput"
echo "   achieved. rich on the first but ABSENT on the second = the unplugged-machine"
echo "   pattern: the constraint is activation, not leads.)"
echo

echo "--- prior diagnose notes (your memory; read the newest first) ---"
PRIORS="$(find . \( $PRUNE \) -prune -o -type f -name '*-business-doctor*.md' -print 2>/dev/null | sort)"
if [ -n "$PRIORS" ]; then
  echo "$PRIORS" | tail -8
else
  echo "  none found -- this is a first review (skip the 'Since last review' section)"
fi
echo

echo "--- most recently modified files (top 12; shows what's alive vs stale) ---"
find . \( $PRUNE \) -prune -o -type f -print0 2>/dev/null \
  | xargs -0 ls -1t 2>/dev/null | head -12
echo

echo "--- least recently modified files (top 8; shows what's been abandoned) ---"
find . \( $PRUNE \) -prune -o -type f -print0 2>/dev/null \
  | xargs -0 ls -1t 2>/dev/null | tail -8
echo

if [ -d .git ]; then
  echo "--- recent git activity (last 8 commits) ---"
  git --no-pager log --oneline -8 2>/dev/null || echo "  (git log unavailable)"
else
  echo "--- git ---"
  echo "  no .git directory (folder isn't a git repo; rely on file mtimes above)"
fi
echo
echo "=== end survey ==="
exit 0
