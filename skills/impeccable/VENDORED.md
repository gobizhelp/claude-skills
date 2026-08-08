# Vendored code — do not hand-edit

This directory is a verbatim copy of the `impeccable` skill from an upstream
project. Local edits will be **silently destroyed** the next time anyone runs
`./sync-impeccable.sh`.

| | |
|---|---|
| Upstream | https://github.com/pbakaus/impeccable |
| Author | Paul Bakaus |
| Version | 4.0.4 |
| Commit | `aee6ce9352b842217b3f57c78296a7a4fa35a7f3` |
| Vendored | 2026-08-07 |
| License | Apache-2.0 (see `LICENSE`, `NOTICE.md`) |
| Copied from | `plugin/skills/impeccable/` |

The four `impeccable-*` subagents in this repo's top-level `agents/` directory
come from `plugin/agents/` in the same upstream commit and are covered by the
same license.

## Why it's vendored rather than a submodule

The desktop app installs this repo by crawling its file tree, not by cloning it.
A git submodule stores only a commit pointer, so a crawler would see an empty
directory and the skill would install broken. Vendoring keeps the actual files
in the tree where any consumer can read them.

## Updating

```bash
./sync-impeccable.sh          # latest upstream default branch
./sync-impeccable.sh v4.1.0   # a specific tag
```

The script re-copies the skill and agents, rewrites the table above, and leaves
the result staged for review. Read the diff before committing — upstream may
have added or removed reference files.

## Making changes

Don't edit in place. Either send the change upstream, or fork it into a new
skill under a different name so the sync script won't clobber it.
