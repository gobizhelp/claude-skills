# Maintenance

How the pack stays true after bootstrap. Read this when setting up enforcement, or when the staleness check reports drift.

## Contents
- Manifest schema
- Glob conventions
- The update pass, step by step
- Git hook installation
- CI setup
- Handling conflicts and hand-written notes
- Failure modes to avoid

## Manifest schema

`.claude/context/manifest.json`:

```json
{
  "version": 1,
  "generated": "2026-08-12",
  "last_indexed_commit": "a3f9c21e4b8d7f0a1c2e5b6d9f8a7c4e3b2d1a0f",
  "repo_name": "acme-app",
  "map": [
    {
      "doc": "02-architecture.md",
      "paths": ["src/app/api/**", "src/lib/services/**", "middleware.ts"],
      "why": "request lifecycle and service layer"
    },
    {
      "doc": "integrations/supabase.md",
      "paths": ["supabase/**", "src/lib/supabase/**", "**/*.sql"],
      "why": "schema, RLS, edge functions, client setup"
    },
    {
      "doc": "features/billing.md",
      "paths": ["src/app/(app)/billing/**", "src/lib/billing/**"],
      "why": "billing feature surface"
    },
    {
      "doc": "03-codemap.md",
      "paths": ["src/**", "app/**", "lib/**"],
      "why": "any structural change to the tree"
    }
  ],
  "assumptions": [
    { "doc": "01-overview.md", "note": "inferred target user from landing copy; unconfirmed" }
  ]
}
```

`assumptions` is a running list of things marked `<!-- ASSUMPTION -->` in the docs, so they're visible in one place and can be resolved as the user confirms them.

A path can legitimately match several docs — that means several docs need review. Overlap is fine; gaps are not.

## Glob conventions

- `dir/**` — everything under `dir` at any depth
- `**/*.sql` — any file with that extension anywhere
- `exact/path.ts` — one file
- Keep globs at directory granularity where possible. Per-file globs go stale on the first rename.
- Include a broad catch-all mapped to `03-codemap.md` so structural changes never slip through unmapped.

The staleness checker reports files matching **no** glob under "unmapped changes". Treat a growing unmapped list as a signal that the manifest itself needs widening — not as noise to ignore.

## The update pass, step by step

After making a code change in a repo with a pack:

1. Run `python scripts/check_staleness.py <repo> --staged` (or diff mentally if the change is small and obvious).
2. Open each doc it names.
3. Patch the specific lines that are now wrong. Surgical edits — do not regenerate the file.
4. If you added something with no owning doc, add a glob to the manifest, or create the doc if it's a genuinely new area (a new integration, a new feature).
5. Update `last_indexed_commit` to the new HEAD.
6. Tell the user in one line: "Updated `features/billing.md` and the supabase RLS table."

Step 6 in one line, not a report. The user asked for a feature, not a documentation ceremony.

## Git hook installation

Pre-commit hook that blocks a commit when the pack is behind:

```bash
cat > .git/hooks/pre-commit <<'EOF'
#!/bin/sh
python .claude/context/scripts/check_staleness.py . --staged || {
  echo ""
  echo "Context pack is behind. Update .claude/context/ or commit with --no-verify."
  exit 1
}
EOF
chmod +x .git/hooks/pre-commit
```

Copy `check_staleness.py` into `.claude/context/scripts/` in the target repo so the hook doesn't depend on the skill being installed.

Offer this; don't install it unasked. A hook that blocks commits is an intrusive thing to add to someone's repo without permission, and a hook the user finds annoying gets deleted along with the habit it was protecting.

## CI setup

GitHub Actions, advisory rather than blocking:

```yaml
name: context-pack
on: [pull_request]
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }
      - run: python .claude/context/scripts/check_staleness.py . || echo "::warning::Context pack may be stale"
```

`fetch-depth: 0` matters — the checker needs history to diff against `last_indexed_commit`.

## Handling conflicts and hand-written notes

Users add their own notes to these files. Those notes are usually the most valuable content in the pack, because they encode things that aren't in the code at all.

- Never wholesale-rewrite a doc that has content you didn't author.
- If a hand-written note contradicts what you observe in code, don't silently delete it. Flag it: `<!-- NOTE: the line above says X, but as of <commit> the code does Y. -->` and mention it to the user.
- Preserve `<!-- ASSUMPTION -->` markers until the user actually confirms them.

## Failure modes to avoid

**Documentation theater.** Appending an entry to `decisions.md` for every bugfix makes the file useless. Only non-obvious tradeoffs go there.

**Growth without pruning.** The pack has a budget — if it grows past roughly 25–30% of the effort of just reading the source, it has failed at its one job. When a doc gets long, cut the volatile detail, not the durable structure.

**Stale confidence.** A doc that says "auth is X" when auth is now Y is actively worse than no doc, because it will be believed. When in doubt about a section, mark it `<!-- UNVERIFIED as of <date> -->` rather than leaving a confident stale claim.

**Deferring the update.** "I'll update the docs at the end" means the docs never get updated. Same turn as the code, every time.
