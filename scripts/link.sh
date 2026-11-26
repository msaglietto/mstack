#!/usr/bin/env bash
# Link every skills/<name>/ (with a SKILL.md) into ~/.claude/skills and ~/.agents/skills.
# Usage: scripts/link.sh [--dry-run] [--unlink]
set -euo pipefail

dry_run=0
unlink_mode=0
for arg in "$@"; do
  case "$arg" in
    --dry-run) dry_run=1 ;;
    --unlink) unlink_mode=1 ;;
    -h|--help) echo "Usage: $0 [--dry-run] [--unlink]"; exit 0 ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
repo_root="$(dirname "$script_dir")"
skills_dir="$repo_root/skills"
targets=("$HOME/.claude/skills" "$HOME/.agents/skills")
skipped=0

run() {
  if [ "$dry_run" -eq 1 ]; then echo "[dry-run] $*"; else "$@"; fi
}

link_one() {
  local src="$1" target_dir="$2" name dest current
  name="$(basename "$src")"
  dest="$target_dir/$name"
  if [ -L "$dest" ]; then
    current="$(readlink "$dest")"
    if [ "$current" = "$src" ]; then
      echo "ok: $dest"
      return
    fi
    echo "skip: $dest exists (points to $current)"
    skipped=1
    return
  fi
  if [ -e "$dest" ]; then
    echo "skip: $dest exists (points to a real file or directory, not a link)"
    skipped=1
    return
  fi
  if [ ! -d "$target_dir" ]; then
    run mkdir -p "$target_dir"
  fi
  run ln -s "$src" "$dest"
  [ "$dry_run" -eq 1 ] || echo "linked: $dest -> $src"
}

unlink_one() {
  local src="$1" target_dir="$2" name dest current
  name="$(basename "$src")"
  dest="$target_dir/$name"
  if [ -L "$dest" ]; then
    current="$(readlink "$dest")"
    case "$current" in
      "$skills_dir"/*)
        run rm "$dest"
        [ "$dry_run" -eq 1 ] || echo "removed: $dest"
        ;;
      *) echo "skip: $dest exists (points to $current)"; skipped=1 ;;
    esac
  fi
}

shopt -s nullglob
found=0
for dir in "$skills_dir"/*/; do
  dir="${dir%/}"
  [ -f "$dir/SKILL.md" ] || continue
  found=1
  for t in "${targets[@]}"; do
    if [ "$unlink_mode" -eq 1 ]; then unlink_one "$dir" "$t"; else link_one "$dir" "$t"; fi
  done
done

[ "$found" -eq 1 ] || echo "No skills found in $skills_dir"
if [ "$skipped" -eq 1 ]; then
  echo "Some links were skipped." >&2
  exit 1
fi
