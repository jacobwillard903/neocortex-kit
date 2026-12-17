#!/usr/bin/env bash
# icm-lint.sh: deterministic ICM drift scanner for a NeoCortex estate.
# Enforces the structure rules in ICM-CONVENTIONS.md so "stay in structure" is
# checkable, not remembered. Lives in <estate root>/scripts/; run from anywhere,
# it resolves the estate root itself.
#
# Usage:  scripts/icm-lint.sh            # scan, human output
#         scripts/icm-lint.sh --quiet    # same output today; flag reserved
# The organ roster comes from manifest.json at the estate root (override with
# the ICM_MANIFEST env var). Missing manifest = fall back to top-level folders
# that hold a CONTEXT.md, plus a WARN to create one.
# Exit 0 = clean (warnings allowed), 1 = at least one ERROR.

set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
MANIFEST="${ICM_MANIFEST:-$ROOT/manifest.json}"
ROUTER_MAX=60

errors=0
warns=0
err()  { echo "  ERROR  $*"; errors=$((errors+1)); }
warn() { echo "  WARN   $*"; warns=$((warns+1)); }
sec()  { echo; echo "== $* =="; }

# Authoritative organ roster from the manifest.
organs="$(python3 - "$MANIFEST" <<'PY' 2>/dev/null || true
import json,sys
try:
    print(" ".join(json.load(open(sys.argv[1]))["domainFolders"]))
except Exception:
    pass
PY
)"
if [ -z "$organs" ]; then
  warn "no readable manifest at $MANIFEST. Create manifest.json at the estate root (copy manifest.example.json; its domainFolders array is the authoritative organ roster). Falling back to top-level folders that hold a CONTEXT.md."
  organs="$(find . -mindepth 1 -maxdepth 1 -type d ! -name '.*' ! -name '_*' | while IFS= read -r d; do
      [ -f "$d/CONTEXT.md" ] && basename "$d"
    done | sort | tr '\n' ' ')"
fi

sec "Router leanness (CLAUDE.md <= ${ROUTER_MAX} lines)"
while IFS= read -r f; do
  n=$(wc -l < "$f" | tr -d ' ')
  if [ "$n" -gt "$ROUTER_MAX" ]; then
    warn "$f is $n lines (target <= $ROUTER_MAX). Push detail to L3 references/, keep L0 lean."
  fi
done < <(find . -maxdepth 2 -name CLAUDE.md -not -path '*/node_modules/*')

sec "Organ contracts (CONTEXT.md + Brain wire)"
for d in $organs; do
  [ -d "$d" ] || { err "manifest organ '$d' has no folder"; continue; }
  if [ ! -f "$d/CONTEXT.md" ]; then
    err "$d/ missing CONTEXT.md (every organ needs an L1 contract)"
  else
    grep -q '## Brain wire' "$d/CONTEXT.md" || err "$d/CONTEXT.md missing '## Brain wire' block (SENSE/RECALL contract)"
    grep -q '## Rooms'      "$d/CONTEXT.md" || err "$d/CONTEXT.md missing '## Rooms' block (the mid-level room map; see ICM-CONVENTIONS 'Organ rooms')"
  fi
done

sec "voice/ 3-file split (tone + format-patterns + constraints)"
# Empty voice/ = not built yet (warn). Partial voice/ = real drift (error).
while IFS= read -r vd; do
  present=0; missing=""
  for need in tone.md format-patterns.md constraints.md; do
    if [ -f "$vd/$need" ]; then present=$((present+1)); else missing="$missing $need"; fi
  done
  if [ "$present" -eq 0 ]; then
    warn "$vd has no voice yet (build the 3-file split when this organ gets one)"
  elif [ -n "$missing" ]; then
    err "$vd partial voice split, missing:$missing"
  fi
done < <(find . -maxdepth 2 -type d -name voice -not -path '*/node_modules/*')

sec "Non-canonical rooms (research/ notes/ misc/ drafts/ -> fold into knowledge/ or output/)"
# Drift: a findings/junk room that should collapse into the organ's knowledge/ (dated
# findings) or output/ (artifacts). WARN, not ERROR: the fold destination is a judgment
# call. Skips archives (_archive*), private/, app code, and deps.
found_stray=0
while IFS= read -r sd; do
  warn "$sd is a non-canonical room; fold dated findings into the organ's knowledge/ and artifacts into output/ (ICM-CONVENTIONS: Organ rooms)"
  found_stray=1
done < <(find . -maxdepth 3 -type d \( -name research -o -name notes -o -name misc -o -name drafts \) \
              -not -path '*/node_modules/*' -not -path '*/_archive*' -not -path '*/private/*' -not -path '*/app/*' 2>/dev/null)
[ "$found_stray" -eq 0 ] && echo "  (none)"

sec "Numbered stage folders (NN_name: underscores, output/, I/P/O contract)"
# -name matches the basename only, so children of a stage (db/, output/) are not mistaken for stages.
while IFS= read -r sd; do
  base="$(basename "$sd")"
  case "$base" in
    [0-9][0-9]-*) warn "$sd uses a hyphen; stages use underscores (01_research, not 01-research)";;
  esac
  [ -d "$sd/output" ] || err "$sd missing output/ (the review gate)"
  if [ ! -f "$sd/CONTEXT.md" ]; then
    err "$sd missing CONTEXT.md"
  else
    for h in '## Inputs' '## Process' '## Outputs'; do
      grep -q "$h" "$sd/CONTEXT.md" || err "$sd/CONTEXT.md missing '$h'"
    done
  fi
done < <(find . -maxdepth 4 -type d \( -name '[0-9][0-9]_*' -o -name '[0-9][0-9]-*' \) \
              -not -path '*/node_modules/*' -not -path '*/private/*')

sec "Duplicated lines across sibling CLAUDE.md / CONTEXT.md"
while IFS= read -r cl; do
  ctx="$(dirname "$cl")/CONTEXT.md"
  [ -f "$ctx" ] || continue
  # non-trivial shared lines (skip blanks, headings, list/table scaffolding)
  dup=$(comm -12 <(grep -vE '^\s*(#|-|\||```|$)' "$cl" | sed 's/^\s*//;s/\s*$//' | sort -u) \
                 <(grep -vE '^\s*(#|-|\||```|$)' "$ctx" | sed 's/^\s*//;s/\s*$//' | sort -u) \
        | grep -E '.{20,}' || true)
  if [ -n "$dup" ]; then
    warn "$cl and $ctx share lines (state a fact once, link instead):"
    echo "$dup" | sed 's/^/           /'
  fi
done < <(find . -maxdepth 2 -name CLAUDE.md -not -path '*/node_modules/*')

echo
echo "=================================================="
echo "icm-lint: $errors error(s), $warns warning(s)"
[ "$errors" -eq 0 ] && echo "Structure OK." || echo "Fix errors above to stay in ICM."
exit $([ "$errors" -eq 0 ] && echo 0 || echo 1)
