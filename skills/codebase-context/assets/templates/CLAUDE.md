# {{PROJECT_NAME}}

{{ONE_LINE_WHAT_THIS_IS}}

## Read this before you touch anything

This repo has a context pack at `.claude/context/`. It exists so you don't have to
re-read the codebase every session. Start at `.claude/context/00-index.md` — it
routes you to the right docs for the task at hand.

Quick links:
- Architecture and data flow → `.claude/context/02-architecture.md`
- Where to change X → `.claude/context/03-codemap.md`
- Patterns and gotchas → `.claude/context/04-conventions.md`
- Integrations → `.claude/context/integrations/`

## Maintenance contract

**The context pack is part of the code. Update it in the same turn as the change,
before reporting the work as done.**

After any change, check `.claude/context/manifest.json` — it maps path globs to the
docs that own them. Anything you touched that matches a glob means that doc needs a
look. Then bump `last_indexed_commit`.

- New/changed feature → `features/<name>.md` (and `01-overview.md` if user-facing)
- Files or directories added, renamed, removed → `03-codemap.md` + manifest globs
- Data flow or new service → `02-architecture.md`
- Migration, schema, or RLS change → `integrations/supabase.md` + data model section
- New env var or third-party service → `integrations/<service>.md`
- New pattern established or broken → `04-conventions.md`
- Non-obvious tradeoff made → dated entry in `decisions.md`
- Plain bugfix inside existing structure → usually nothing

Don't ask permission to update the pack; just do it and mention it in one line.
Patch surgically — hand-written notes in these files are the most valuable content
in them, so never regenerate a whole doc to change one line.

Check drift at any time:
```bash
python .claude/context/scripts/check_staleness.py .
```

## Commands

```bash
{{DEV_COMMAND}}     # local dev
{{BUILD_COMMAND}}   # build
{{TEST_COMMAND}}    # tests
```

## Hard rules for this repo

{{PROJECT_SPECIFIC_DO_NOTS}}
