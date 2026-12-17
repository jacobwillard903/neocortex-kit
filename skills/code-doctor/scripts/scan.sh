#!/usr/bin/env bash
# scan.sh — read-only mechanical security/hygiene scan for code-doctor.
# Finds the things a non-coder ships by accident. It NEVER changes anything and
# NEVER prints a secret's value (only its location). Deep code-logic vulns
# (injection, auth, XSS) are handled by the model layer / /security-review, not here.
#
# Usage:  scan.sh [repo-root]     # defaults to current dir

set -uo pipefail
ROOT="${1:-$PWD}"
cd "$ROOT" || { echo "cannot cd to $ROOT"; exit 2; }

sec(){ echo; echo "== $* =="; }
hit(){ echo "  ! $*"; }
ok(){  echo "  ok $*"; }

is_git=0; git rev-parse --is-inside-work-tree >/dev/null 2>&1 && is_git=1
# Tracked files only when in git, else a find fallback; never scan deps/build.
PRUNE=( -path '*/node_modules/*' -o -path '*/.git/*' -o -path '*/dist/*' -o -path '*/build/*' -o -path '*/.next/*' -o -path '*/out/*' -o -path '*/.venv/*' -o -path '*/venv/*' )
list_files(){
  if [ "$is_git" -eq 1 ]; then git ls-files; else
    find . \( "${PRUNE[@]}" \) -prune -o -type f -print 2>/dev/null | sed 's|^\./||'
  fi
}

sec "Secrets committed to the repo (CRITICAL)"
# Patterns for common live credentials. We print location + kind, never the value.
# Provider patterns are high-precision. The generic keyword pattern requires the
# value to be a QUOTED string literal of 12+ secret-ish chars, so it does NOT
# match function calls (password = generate()) or ternaries (x ? "password" : y).
PAT='AKIA[0-9A-Z]{16}|sk_live_[0-9A-Za-z]{8,}|sk_test_[0-9A-Za-z]{8,}|sk-ant-[0-9A-Za-z_-]{8,}|sk-[0-9A-Za-z]{20,}|AIza[0-9A-Za-z_-]{35}|xox[baprs]-[0-9A-Za-z-]{8,}|gh[ps]_[0-9A-Za-z]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|(api[_-]?key|secret|client[_-]?secret|access[_-]?token|auth[_-]?token|passwd|password)["'\'' ]*[:=] *["'\''][A-Za-z0-9_/+.-]{12,}["'\'']'
secret_found=0
while IFS= read -r f; do
  [ -f "$f" ] || continue
  case "$f" in *.lock|*lock.json|*.min.js|*.map|*.png|*.jpg|*.svg|*.pdf) continue;; esac
  while IFS=: read -r ln _; do
    [ -n "$ln" ] && { hit "$f:$ln contains something that looks like a live secret (value hidden)"; secret_found=1; }
  done < <(grep -nEi "$PAT" "$f" 2>/dev/null | cut -d: -f1 | sed 's/$/:/')
done < <(list_files)
[ "$secret_found" -eq 0 ] && ok "no obvious hardcoded secrets in tracked files"

sec "Tracked .env files (CRITICAL — these usually hold secrets)"
envf=0
while IFS= read -r f; do hit "$f is committed to git (should be ignored, not tracked)"; envf=1; done < <(list_files | grep -E '(^|/)\.env($|\.)' | grep -v '\.env\.example')
[ "$envf" -eq 0 ] && ok "no .env files are tracked"

if [ "$is_git" -eq 1 ]; then
  sec "Secrets in git HISTORY (rotation may be needed even if deleted now)"
  histf="$(git log --all --diff-filter=A --name-only --pretty=format: 2>/dev/null | grep -E '(^|/)\.env($|\.)' | grep -v '\.env\.example' | sort -u)"
  if [ -n "$histf" ]; then
    echo "$histf" | sed 's/^/  ! /;s/$/ was committed at some point — if it held live keys, ROTATE them (history can'\''t be erased)/'
  else ok "no .env files found in git history"; fi
fi

sec ".gitignore coverage"
if [ ! -f .gitignore ]; then hit "no .gitignore at all — secrets and junk will get committed"
else
  for need in '.env' 'node_modules' ; do
    grep -qE "(^|/)${need}" .gitignore || hit ".gitignore does not cover '$need'"
  done
  grep -qE '(^|/)(dist|build|\.next|out)' .gitignore || hit ".gitignore may not cover build output (dist/build/.next/out)"
fi

sec "Committed dependencies / build artifacts (bloat + risk)"
art=0
for d in node_modules dist build .next out; do
  if [ "$is_git" -eq 1 ] && git ls-files "$d" 2>/dev/null | grep -q .; then hit "$d/ is tracked in git (should not be)"; art=1; fi
done
[ "$art" -eq 0 ] && ok "no build artifacts tracked"

sec "Leftover debug code (can leak data)"
dbg=$(list_files | grep -E '\.(js|jsx|ts|tsx|py)$' | xargs grep -nE 'console\.(log|debug)|debugger|print\(' 2>/dev/null | wc -l | tr -d ' ')
[ "${dbg:-0}" -gt 0 ] && hit "$dbg leftover debug/log statements (review for ones that print user data)" || ok "no obvious leftover debug statements"

sec "Dependency vulnerabilities"
if [ -f package.json ] && command -v npm >/dev/null 2>&1; then
  summary=$(npm audit --omit=dev 2>/dev/null | grep -iE 'vulnerabilit' | head -1)
  [ -n "$summary" ] && hit "npm:${summary}" || ok "npm audit found nothing (or no lockfile)"
elif [ -f requirements.txt ] || [ -f pyproject.toml ]; then
  hit "Python deps present — run 'pip-audit' to check (not run automatically here)"
else ok "no JS/Python dependency manifest detected"; fi

sec "Security headers (often missing in vibe-coded apps)"
if list_files | grep -E '\.(js|ts)$' | xargs grep -liE 'helmet|content-security-policy|strict-transport-security' 2>/dev/null | grep -q .; then
  ok "some security-header config found"
else hit "no security-header config found (helmet / CSP / HSTS) — flag for a developer"; fi

sec "World-writable files (too-open permissions)"
ww=$(find . \( "${PRUNE[@]}" \) -prune -o -type f -perm -002 -print 2>/dev/null | head -10)
[ -n "$ww" ] && { echo "$ww" | sed 's/^/  ! /'; } || ok "no world-writable files"

echo; echo "scan complete — this is detection only. code-doctor classifies + fixes per VULNERABILITIES.md."
