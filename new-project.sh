#!/bin/sh
# Set up the agent team in a new or existing project.
# Usage: new-project.sh <directory> [--pack flutter] [--pack expat-finance] [--no-install]
#
# Copies the template without overwriting anything, turns on the commit check, and
# installs the plugins for that project only. It never commits.
set -eu

root=$(cd "$(dirname "$0")" && pwd)
target= packs= install=yes
usage() { sed -n '2,6s/^# \{0,1\}//p' "$0"; exit "${1:-0}"; }

while [ $# -gt 0 ]; do
  case $1 in
    --pack) [ $# -gt 1 ] || usage 1
            [ -d "$root/templates/packs/$2" ] || { echo "Unknown pack: $2. Available: $(ls "$root/templates/packs" | tr '\n' ' ')" >&2; exit 1; }
            packs="$packs $2"; shift ;;
    --no-install) install=no ;;
    -h|--help) usage ;;
    -*) echo "Unknown option: $1" >&2; usage 1 ;;
    *) [ -z "$target" ] || usage 1; target=$1 ;;
  esac
  shift
done
[ -n "$target" ] || usage 1

mkdir -p "$target"
target=$(cd "$target" && pwd)
case "$target/" in "$root/"*) echo "Choose a directory outside the templates." >&2; exit 1 ;; esac

kept=
copy_tree() {
  list=$(mktemp)
  (cd "$1" && find . -type f) > "$list"
  while IFS= read -r file; do
    if [ -e "$target/$file" ]; then
      kept="$kept
  ${file#./}"
    else
      mkdir -p "$(dirname "$target/$file")"
      cp -p "$1/$file" "$target/$file"
    fi
  done < "$list"
  rm -f "$list"
}
copy_tree "$root/templates/project"
for pack in $packs; do copy_tree "$root/templates/packs/$pack"; done

cd "$target"
[ "$(git rev-parse --show-toplevel 2>/dev/null || true)" = "$target" ] || {
  git init -q
  git symbolic-ref HEAD refs/heads/main
}
hooks=$(git config core.hooksPath || true)
if [ -z "$hooks" ]; then
  git config core.hooksPath .githooks
elif [ "$hooks" != .githooks ]; then
  echo "Note: core.hooksPath is already '$hooks', so the commit check is off. Call .githooks/pre-commit from your own hook."
fi

if [ "$install" = yes ]; then
  claude plugin marketplace add "$root"
  for plugin in dev-team $packs; do
    claude plugin install "$plugin@agent-templates" --scope project
  done
fi

echo
echo "Project ready: $target"
[ -z "$kept" ] || echo "Already there and left unchanged. Compare these with the template yourself:$kept"
if grep -Eq '"Bash\(git (add|commit)[ :*]' "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json" 2>/dev/null; then
  echo "Warning: your user settings have a rule for 'git add' or 'git commit'. If it is a deny rule it overrides"
  echo "this project's allow rules, and the agents can't commit. See \"Your own git rules\" in the templates README."
fi
echo "Next: cd \"$target\" && claude, then run /dev-team:setup-project"
