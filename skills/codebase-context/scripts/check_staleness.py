#!/usr/bin/env python3
"""
Detect drift between the code and the context pack.

Reads .claude/context/manifest.json, diffs last_indexed_commit..HEAD,
matches changed paths against the manifest's glob map, and reports which
context docs are behind.

Exit codes:
    0 — pack is current
    1 — pack is stale (usable as a pre-commit / CI gate)
    2 — no manifest, or not a git repo

Usage:
    python check_staleness.py <repo-path>
    python check_staleness.py <repo-path> --staged   # check staged changes (pre-commit)
    python check_staleness.py <repo-path> --json
"""

import argparse
import fnmatch
import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

MANIFEST_REL = Path(".claude/context/manifest.json")

# Files that change constantly but never require a doc edit. Reporting these as
# "unmapped" trains people to ignore the check, which defeats the point.
NEVER_RELEVANT = [
    "*.lock", "*-lock.json", "*-lock.yaml", "go.sum", "*.lockb",
    ".gitignore", ".gitattributes", ".editorconfig", ".prettierrc*",
    "LICENSE*", "CHANGELOG*", "*.snap", "*.min.js", "*.map",
    ".github/ISSUE_TEMPLATE/*", "*.png", "*.jpg", "*.svg", "*.ico", "*.woff*",
]


def git(root: Path, *args):
    out = subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True, timeout=60
    )
    return out.stdout.strip() if out.returncode == 0 else None


def matches(path: str, pattern: str) -> bool:
    """Glob match that treats ** as 'any depth', like gitignore does."""
    if fnmatch.fnmatch(path, pattern):
        return True
    # `src/**` should match `src/a/b.ts`
    if pattern.endswith("/**") and path.startswith(pattern[:-3] + "/"):
        return True
    if pattern.endswith("**") and path.startswith(pattern[:-2]):
        return True
    # `**/*.sql` style
    if pattern.startswith("**/") and fnmatch.fnmatch(path, pattern[3:]):
        return True
    if pattern.startswith("**/"):
        tail = pattern[3:]
        return any(fnmatch.fnmatch(path[i:], tail) for i in range(len(path)))
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?", default=".")
    ap.add_argument("--staged", action="store_true", help="Check staged changes instead of committed ones")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    root = Path(args.path).resolve()
    manifest_path = root / MANIFEST_REL

    if not manifest_path.exists():
        msg = f"No context pack found at {MANIFEST_REL}. Bootstrap one with the codebase-context skill."
        print(json.dumps({"status": "no_manifest", "message": msg}) if args.json else msg)
        sys.exit(2)

    manifest = json.loads(manifest_path.read_text())
    last = manifest.get("last_indexed_commit")
    mapping = manifest.get("map", [])

    if git(root, "rev-parse", "--git-dir") is None:
        print("Not a git repository.")
        sys.exit(2)

    head = git(root, "rev-parse", "HEAD") or ""

    if args.staged:
        diff = git(root, "diff", "--cached", "--name-only")
        basis = "staged changes"
    elif not last:
        diff = git(root, "ls-files")
        basis = "entire tree (no last_indexed_commit recorded)"
    else:
        diff = git(root, "diff", "--name-only", f"{last}..HEAD")
        if diff is None:
            diff = git(root, "ls-files")
            basis = f"entire tree (commit {last[:10]} not found in history)"
        else:
            basis = f"{last[:10]}..HEAD"

    changed = [p for p in (diff or "").splitlines() if p.strip()]
    changed = [p for p in changed if not p.startswith(".claude/context/")]

    affected = defaultdict(list)
    unmapped = []
    for path in changed:
        hit = False
        for entry in mapping:
            for pattern in entry.get("paths", []):
                if matches(path, pattern):
                    affected[entry["doc"]].append(path)
                    hit = True
                    break
        if not hit and not any(
            fnmatch.fnmatch(path, pat) or fnmatch.fnmatch(Path(path).name, pat)
            for pat in NEVER_RELEVANT
        ):
            unmapped.append(path)

    stale = bool(affected) or bool(unmapped)
    result = {
        "status": "stale" if stale else "current",
        "basis": basis,
        "head": head,
        "last_indexed_commit": last,
        "changed_file_count": len(changed),
        "docs_needing_update": {k: v[:20] for k, v in affected.items()},
        "unmapped_changes": unmapped[:30],
    }

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Context pack check — comparing {basis}")
        print(f"{len(changed)} changed file(s)\n")
        if not stale:
            print("Context pack is current.")
        else:
            if affected:
                print("Docs needing an update:")
                for doc, paths in affected.items():
                    print(f"\n  .claude/context/{doc}")
                    for p in paths[:10]:
                        print(f"      {p}")
                    if len(paths) > 10:
                        print(f"      ...and {len(paths)-10} more")
            if unmapped:
                print("\nChanged files not covered by any manifest glob:")
                for p in unmapped[:20]:
                    print(f"      {p}")
                print("  → either add them to the manifest map or confirm they need no doc.")
            print(f"\nAfter updating, set last_indexed_commit to {head[:10] or 'HEAD'} in the manifest.")

    sys.exit(1 if stale else 0)


if __name__ == "__main__":
    main()
