---
name: example-skill
description: Template showing the structure of a skill in this repo. Replace this whole folder with a real skill. Use when the user explicitly asks to see the example skill template.
---

# Example Skill

Delete this folder once you have real skills. It exists so the repo installs
cleanly as a plugin on day one and so you have a shape to copy.

## Frontmatter rules

Only two fields are required, and both matter:

- `name` — must match the folder name exactly, lowercase, hyphens only.
- `description` — this is the **only** thing Claude sees when deciding whether
  to load the skill. Write it as trigger conditions, not a summary. Say what the
  task looks like and what words the user might use. Third person, one paragraph.

Bad: `description: Helps with invoices.`

Good: `description: Generate, review, and reconcile client invoices. Use when
the user mentions "invoice", "bill the client", "AR aging", or asks to chase an
unpaid invoice.`

## Body rules

The body loads *after* the description triggers. Keep it under ~500 lines.
Write it as instructions to Claude, not documentation for a human.

Push detail into supporting files and reference them by relative path — they
load only when needed:

```
skills/example-skill/
  SKILL.md              <- always loaded once triggered
  references/
    deep-dive.md        <- loaded on demand
  scripts/
    do-the-thing.py     <- executed, not read into context
  assets/
    template.docx       <- copied or filled, not read
```

Reference them inline like: see `references/deep-dive.md` for the full field list.

## Checklist before committing a new skill

- [ ] Folder name == frontmatter `name`
- [ ] Description names concrete trigger phrases
- [ ] No secrets, API keys, or client names in any file
- [ ] Scripts are executable (`chmod +x`) and have a shebang
- [ ] `./link.sh` run, then `/doctor` in Claude Code shows it
