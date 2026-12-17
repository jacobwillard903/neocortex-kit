#!/usr/bin/env bash
# structure-scan.sh — generic, repo-agnostic ICM drift scanner.
# The deterministic backstop for /neo when a repo has no linter of its own.
# Detects mechanical structure drift; it reports, it does NOT fix.
#
# Usage:  structure-scan.sh [repo-root]      # defaults to current dir
# Exit 0 = no errors (warnings allowed), 1 = at least one ERROR.

set -uo pipefail

ROOT="${1:-$PWD}"
cd "$ROOT" || { echo "cannot cd to $ROOT"; exit 2; }
ROUTER_MAX=60

errors=0; warns=0
err()  { echo "  ERROR  $*"; errors=$((errors+1)); }
warn() { echo "  WARN   $*"; warns=$((warns+1)); }
sec()  { echo; echo "== $* =="; }

# Paths we never audit (code, deps, secrets, build output, vcs).
# An array (not a string) so the globs are NOT expanded against the cwd.
PRUNE=( -path '*/node_modules/*' -o -path '*/.git/*' -o -path '*/app/*' \
        -o -path '*/site/*' -o -path '*/demos/*' -o -path '*/src/*' \
        -o -path '*/dist/*' -o -path '*/build/*' -o -path '*/out/*' \
        -o -path '*/.next/*' -o -path '*/target/*' -o -path '*/vendor/*' \
        -o -path '*/.venv/*' -o -path '*/venv/*' -o -path '*/__pycache__/*' \
        -o -path '*/coverage/*' -o -path '*/.cache/*' -o -path '*/graphify-out/*' \
        -o -path '*/secrets/*' -o -path '*/private/*' -o -path '*/_archive*' )

sec "Router leanness (CLAUDE.md <= ${ROUTER_MAX} lines)"
found=0
while IFS= read -r f; do
  n=$(wc -l < "$f" | tr -d ' ')
  if [ "$n" -gt "$ROUTER_MAX" ]; then warn "$f is $n lines (target <= $ROUTER_MAX). Push detail to references/, keep the router lean."; found=1; fi
done < <(find . -maxdepth 3 \( "${PRUNE[@]}" \) -prune -o -name CLAUDE.md -print 2>/dev/null)
[ "$found" -eq 0 ] && echo "  (clean)"

sec "Silent folders (a content folder with no contract)"
# A folder is documented if it has a CONTEXT.md, a CLAUDE.md, OR a README.md
# (a README serves as the human contract). Only flag genuinely undocumented ones.
found=0
while IFS= read -r d; do
  case "$d" in ./|.) continue;; esac
  if [ -d "$d/knowledge" ] || [ -d "$d/references" ] || [ -d "$d/output" ] || [ -d "$d/voice" ]; then
    if [ ! -f "$d/CONTEXT.md" ] && [ ! -f "$d/CLAUDE.md" ] && [ ! -f "$d/README.md" ]; then
      warn "$d holds core rooms but has no CONTEXT.md/README (give it a contract)"; found=1
    fi
  fi
done < <(find . -maxdepth 3 \( "${PRUNE[@]}" \) -prune -o -type d -print 2>/dev/null)
[ "$found" -eq 0 ] && echo "  (none)"

sec "Top-level domain CONTEXT.md missing a ## Rooms map"
# Only TOP-LEVEL domains (./<domain>/CONTEXT.md) need a Rooms table. Sub-folders
# are documented by their parent's Rooms table or prose; numbered stages use the
# Inputs/Process/Outputs contract instead (checked separately below).
found=0
while IFS= read -r ctx; do
  d="$(dirname "$ctx")"
  case "$(basename "$d")" in [0-9][0-9]_*|[0-9][0-9]-*) continue;; esac
  if [ -d "$d/knowledge" ] || [ -d "$d/references" ]; then
    grep -q '## Rooms' "$ctx" || { warn "$ctx missing a '## Rooms' table (map its mid-level folders)"; found=1; }
  fi
done < <(find . -mindepth 2 -maxdepth 2 \( "${PRUNE[@]}" \) -prune -o -name CONTEXT.md -print 2>/dev/null)
[ "$found" -eq 0 ] && echo "  (clean)"

sec "Non-canonical rooms (research/ notes/ misc/ drafts/ temp/ stuff/ -> fold into knowledge/ or output/)"
found=0
while IFS= read -r sd; do
  warn "$sd is a non-canonical room; fold dated findings into knowledge/ and artifacts into output/"; found=1
done < <(find . -maxdepth 4 \( "${PRUNE[@]}" \) -prune -o -type d \( -name research -o -name notes -o -name misc -o -name drafts -o -name temp -o -name stuff \) -print 2>/dev/null)
[ "$found" -eq 0 ] && echo "  (none)"

sec "Numbered stage folders (NN_name: underscores, output/, Inputs/Process/Outputs)"
found=0
while IFS= read -r sd; do
  found=1
  base="$(basename "$sd")"
  case "$base" in [0-9][0-9]-*) warn "$sd uses a hyphen; new stages use underscores (NN_name)";; esac
  [ -d "$sd/output" ] || err "$sd missing output/ (the review gate)"
  if [ ! -f "$sd/CONTEXT.md" ]; then
    err "$sd missing CONTEXT.md"
  else
    for h in '## Inputs' '## Process' '## Outputs'; do
      grep -q "$h" "$sd/CONTEXT.md" || err "$sd/CONTEXT.md missing '$h'"
    done
  fi
done < <(find . -maxdepth 4 \( "${PRUNE[@]}" \) -prune -o -type d \( -name '[0-9][0-9]_*' -o -name '[0-9][0-9]-*' \) -print 2>/dev/null)
[ "$found" -eq 0 ] && echo "  (none)"

sec "voice/ 3-file split (tone + format-patterns + constraints)"
found=0
while IFS= read -r vd; do
  found=1
  present=0; missing=""
  for need in tone.md format-patterns.md constraints.md; do
    if [ -f "$vd/$need" ]; then present=$((present+1)); else missing="$missing $need"; fi
  done
  if [ "$present" -eq 0 ]; then warn "$vd has no voice files yet (build the 3-file split when this gets a voice)"
  elif [ -n "$missing" ]; then err "$vd partial voice split, missing:$missing"; fi
done < <(find . -maxdepth 3 \( "${PRUNE[@]}" \) -prune -o -type d -name voice -print 2>/dev/null)
[ "$found" -eq 0 ] && echo "  (none)"

echo
echo "=================================================="
echo "structure-scan: $errors error(s), $warns warning(s)"
[ "$errors" -eq 0 ] && echo "No structural errors." || echo "Fix errors above to stay in structure."
exit $([ "$errors" -eq 0 ] && echo 0 || echo 1)
