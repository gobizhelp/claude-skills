# Conventions and gotchas

## Patterns in use

**{{Pattern name}}** — {{the rule}}. Example: `{{file:symbol}}`. Exceptions: {{...}}

Describe the pattern once. Don't enumerate every file that follows it.

## Naming

| Thing | Convention | Example |
|---|---|---|
| Files | {{...}} | {{...}} |
| Components | {{...}} | {{...}} |
| Database columns | {{...}} | {{...}} |
| API routes | {{...}} | {{...}} |

## Error handling

{{How errors propagate, what the user sees, what gets logged and where.}}

## Types and validation

{{Where types are defined, whether they're generated (e.g. from Supabase), and the
command to regenerate them. Validation library and where schemas live.}}

## Testing

{{What's tested, what isn't, how to run it, what CI enforces.}}

## Gotchas

The expensive-lesson section. Each entry should be something that cost someone real time.

- **{{Gotcha}}** — {{what happens, why, what to do instead}}

## Dead / do not extend

- `{{path}}` — {{why it's dead, what replaced it}}

## Do-nots

- {{Hard rule, with the reason. Rules without reasons get ignored.}}
