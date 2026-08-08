#!/usr/bin/env bash
# Symlink every skill in this repo into ~/.claude/skills/ for Claude Code.
# Safe to re-run. After a `git pull`, run this again to pick up new skills.
#
#   ./link.sh            link all skills
#   ./link.sh --dry-run  show what would happen, change nothing
#   ./link.sh --prune    also remove dead symlinks pointing back into this repo

set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$REPO/skills"
DEST="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"

DRY_RUN=0
PRUNE=0
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    --prune)   PRUNE=1 ;;
    -h|--help) sed -n '2,9p' "${BASH_SOURCE[0]}"; exit 0 ;;
    *) echo "unknown option: $arg" >&2; exit 2 ;;
  esac
done

run() { if [ "$DRY_RUN" -eq 1 ]; then echo "  would: $*"; else "$@"; fi; }

[ -d "$SRC" ] || { echo "no skills/ directory at $SRC" >&2; exit 1; }
run mkdir -p "$DEST"

linked=0 skipped=0

for dir in "$SRC"/*/; do
  [ -d "$dir" ] || continue
  name="$(basename "$dir")"
  target="$DEST/$name"

  if [ ! -f "$dir/SKILL.md" ]; then
    echo "!  $name — no SKILL.md, skipping"
    skipped=$((skipped + 1))
    continue
  fi

  if [ -L "$target" ]; then
    current="$(readlink "$target")"
    if [ "$current" = "${dir%/}" ]; then
      echo "=  $name — already linked"
      continue
    fi
    echo "~  $name — relinking (was: $current)"
    run rm "$target"
  elif [ -e "$target" ]; then
    echo "!  $name — a real file/dir already exists at $target, skipping"
    skipped=$((skipped + 1))
    continue
  fi

  run ln -s "${dir%/}" "$target"
  echo "+  $name"
  linked=$((linked + 1))
done

if [ "$PRUNE" -eq 1 ]; then
  for target in "$DEST"/*; do
    [ -L "$target" ] || continue
    resolved="$(readlink "$target")"
    case "$resolved" in
      "$SRC"/*)
        if [ ! -d "$resolved" ]; then
          echo "-  $(basename "$target") — pruning dead link"
          run rm "$target"
        fi
        ;;
    esac
  done
fi

# Agents are plain .md files, not folders, and live in a separate directory.
AGENT_SRC="$REPO/agents"
AGENT_DEST="${CLAUDE_AGENTS_DIR:-$HOME/.claude/agents}"
agents_linked=0

if [ -d "$AGENT_SRC" ] && compgen -G "$AGENT_SRC/*.md" >/dev/null; then
  run mkdir -p "$AGENT_DEST"
  for file in "$AGENT_SRC"/*.md; do
    name="$(basename "$file")"
    target="$AGENT_DEST/$name"

    if [ -L "$target" ]; then
      [ "$(readlink "$target")" = "$file" ] && { echo "=  agent $name — already linked"; continue; }
      echo "~  agent $name — relinking"
      run rm "$target"
    elif [ -e "$target" ]; then
      echo "!  agent $name — real file exists at $target, skipping"
      continue
    fi

    run ln -s "$file" "$target"
    echo "+  agent $name"
    agents_linked=$((agents_linked + 1))
  done
fi

echo
echo "skills linked: $linked   skipped: $skipped   dest: $DEST"
echo "agents linked: $agents_linked   dest: $AGENT_DEST"
[ "$DRY_RUN" -eq 1 ] && echo "(dry run — nothing changed)"
echo "Verify: run /doctor in Claude Code, or type / and look for the skill names."
