#!/usr/bin/env bash
# Re-sync the vendored impeccable skill + agents from upstream.
#
#   ./sync-impeccable.sh            # upstream default branch
#   ./sync-impeccable.sh v4.1.0     # a specific tag or commit
#
# Overwrites skills/impeccable/ and agents/impeccable-*.md wholesale, refreshes
# LICENSE/NOTICE/VENDORED.md, then stages the result. Review the diff before
# committing — upstream can add or drop reference files.

set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
UPSTREAM="https://github.com/pbakaus/impeccable.git"
REF="${1:-}"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

if [ -n "$REF" ]; then
  echo "Cloning $UPSTREAM at $REF ..."
  git clone -q --depth 1 --branch "$REF" "$UPSTREAM" "$tmp/src"
else
  echo "Cloning $UPSTREAM (default branch) ..."
  git clone -q --depth 1 "$UPSTREAM" "$tmp/src"
fi

src="$tmp/src"
sha="$(cd "$src" && git rev-parse HEAD)"
version="$(python3 -c "import json;print(json.load(open('$src/plugin/.claude-plugin/plugin.json'))['version'])")"
today="$(date +%Y-%m-%d)"

for p in plugin/skills/impeccable plugin/agents LICENSE NOTICE.md; do
  [ -e "$src/$p" ] || { echo "upstream layout changed — missing $p" >&2; exit 1; }
done

echo "Syncing impeccable $version ($sha) ..."

rm -rf "$REPO/skills/impeccable"
mkdir -p "$REPO/agents"
rm -f "$REPO"/agents/impeccable-*.md

cp -R "$src/plugin/skills/impeccable" "$REPO/skills/impeccable"
cp "$src"/plugin/agents/*.md "$REPO/agents/"
cp "$src/LICENSE" "$REPO/skills/impeccable/LICENSE"
cp "$src/NOTICE.md" "$REPO/skills/impeccable/NOTICE.md"

python3 - "$REPO/skills/impeccable/VENDORED.md" "$version" "$sha" "$today" <<'PY'
import re, sys
path, version, sha, today = sys.argv[1:5]
try:
    text = open(path).read()
except FileNotFoundError:
    sys.exit(0)
text = re.sub(r'(\| Version \| )[^|]*(\|)',  rf'\g<1>{version} \g<2>', text)
text = re.sub(r'(\| Commit \| )[^|]*(\|)',   rf'\g<1>`{sha}` \g<2>',   text)
text = re.sub(r'(\| Vendored \| )[^|]*(\|)', rf'\g<1>{today} \g<2>',   text)
open(path, 'w').write(text)
PY

refs=$(ls "$REPO/skills/impeccable/reference" 2>/dev/null | wc -l | tr -d ' ')
scripts=$(find "$REPO/skills/impeccable/scripts" -type f 2>/dev/null | wc -l | tr -d ' ')
agents=$(ls "$REPO"/agents/impeccable-*.md 2>/dev/null | wc -l | tr -d ' ')

cd "$REPO"
git add -A skills/impeccable agents >/dev/null 2>&1 || true

echo
echo "impeccable $version — reference: $refs   scripts: $scripts   agents: $agents"
echo "Staged. Review with: git diff --cached --stat"
echo "Remember to bump version in .claude-plugin/plugin.json AND marketplace.json."
