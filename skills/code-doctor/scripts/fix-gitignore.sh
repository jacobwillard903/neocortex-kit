#!/usr/bin/env bash
# fix-gitignore.sh — the ONE safe auto-fix: make sure secrets and junk are
# git-ignored. Idempotent and inert (only appends to .gitignore; never deletes
# code, never touches git history, never removes a tracked file). Tier-A.
#
# Usage:  fix-gitignore.sh [repo-root]

set -uo pipefail
ROOT="${1:-$PWD}"
cd "$ROOT" || { echo "cannot cd to $ROOT"; exit 2; }

NEEDS=( ".env" ".env.local" ".env*.local" "node_modules/" "dist/" "build/" ".next/" "out/" "*.log" ".DS_Store" )
touch .gitignore
added=0
for entry in "${NEEDS[@]}"; do
  # match the exact line, allowing an optional leading slash
  if ! grep -qxE "/?${entry//./\\.}" .gitignore 2>/dev/null; then
    echo "$entry" >> .gitignore
    echo "  + added '$entry' to .gitignore"
    added=$((added+1))
  fi
done
[ "$added" -eq 0 ] && echo "  .gitignore already covers the essentials (no change)."

# Report (do NOT auto-remove) anything already tracked that now should be ignored.
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  for d in node_modules dist build .next out; do
    if git ls-files "$d" 2>/dev/null | grep -q .; then
      echo "  NOTE: $d/ is already tracked. To stop tracking it (keeps files on disk):"
      echo "        git rm -r --cached $d && git commit -m 'stop tracking $d'"
    fi
  done
  if git ls-files 2>/dev/null | grep -qE '(^|/)\.env($|\.)' ; then
    echo "  WARNING: a .env file is already tracked. Adding it to .gitignore does NOT untrack it."
    echo "           Untrack: git rm --cached <the .env file>   (then ROTATE any keys it held)."
  fi
fi
