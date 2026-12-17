#!/bin/bash
# The folder: ~/NeoCortex (or $NEOCORTEX_ESTATE) as a git folder holding the
# kit's root template files, the project icon for T3 Code (t3.json), and the
# kit's skills installed for both Claude Code (~/.claude/skills) and Codex
# (~/.codex/skills, links to the same folders). Nothing that is already there is
# overwritten. The install interview in the first chat builds the rest.
. "$(dirname "$0")/../lib/common.sh"

TEMPLATE="$NC_KIT/template"
ROOT_FILES="CLAUDE.md CONTEXT.md ICM-CONVENTIONS.md .graphifyignore"
ICON_REL=".neocortex/icon.png"

kit_skills() {
  local d
  for d in "$NC_KIT"/skills/*/; do
    [ -f "$d/SKILL.md" ] && basename "$d"
  done
}

skills_ok() {
  local s
  for s in $(kit_skills); do
    [ -e "$HOME/.claude/skills/$s/SKILL.md" ] || return 1
    [ -e "$HOME/.codex/skills/$s/SKILL.md" ] || return 1
  done
}

check() {
  [ -d "$NC_ESTATE/.git" ] || return 1
  local f
  for f in $ROOT_FILES; do [ -e "$NC_ESTATE/$f" ] || return 1; done
  [ -e "$NC_ESTATE/AGENTS.md" ] || return 1
  [ -f "$NC_ESTATE/t3.json" ] && grep -q iconPath "$NC_ESTATE/t3.json" || return 1
  skills_ok
}

run() {
  local f s copied="" kept=""
  [ -d "$TEMPLATE" ] || { fail "The kit has no template folder."; return 1; }
  say "Making your NeoCortex folder."
  mkdir -p "$NC_ESTATE" || { fail "Could not make the folder $NC_ESTATE."; return 1; }
  [ -d "$NC_ESTATE/.git" ] || git -C "$NC_ESTATE" init -q -b main >&2 || { fail "Could not start version history in the folder."; return 1; }

  for f in $ROOT_FILES; do
    if [ -e "$NC_ESTATE/$f" ]; then kept="$kept $f"
    else cp "$TEMPLATE/$f" "$NC_ESTATE/$f" && copied="$copied $f"; fi
  done
  [ -e "$NC_ESTATE/AGENTS.md" ] || ln -s CLAUDE.md "$NC_ESTATE/AGENTS.md"
  step_set templateCopied "$(NC_JSON='{}' json eval 'a.filter(Boolean)' $copied 2>/dev/null || echo '[]')"

  # The project icon T3 Code shows next to the folder.
  if [ ! -f "$NC_ESTATE/t3.json" ]; then
    mkdir -p "$NC_ESTATE/.neocortex"
    [ -f "$NC_KIT/assets/icon.png" ] && cp "$NC_KIT/assets/icon.png" "$NC_ESTATE/$ICON_REL"
    cat > "$NC_ESTATE/t3.json" <<EOF
{
  "\$schema": "https://t3.codes/schema/t3.json",
  "iconPath": "$ICON_REL",
  "defaultThreadEnvMode": "local"
}
EOF
  fi

  say "Installing the skills."
  mkdir -p "$HOME/.claude/skills" "$HOME/.codex/skills"
  local n=0
  for s in $(kit_skills); do
    if [ ! -e "$HOME/.claude/skills/$s" ]; then
      ditto "$NC_KIT/skills/$s" "$HOME/.claude/skills/$s" && n=$((n + 1))
    fi
    [ -e "$HOME/.codex/skills/$s" ] || ln -s "$HOME/.claude/skills/$s" "$HOME/.codex/skills/$s"
  done
  step_set skillsInstalled "$n"
  step_set_str path "$NC_ESTATE"
  step_set_str summary "Your folder is ready at $NC_ESTATE."
  return 0
}

case "${1:-}" in
  check) check ;;
  run) run ;;
  *) echo "usage: $0 check|run" >&2; exit 2 ;;
esac
