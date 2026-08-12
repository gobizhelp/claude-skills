# Code map

## Directory guide

| Path | Contains | Touch it when |
|---|---|---|
| `{{dir}}/` | {{what}} | {{when}} |

## To change X, go to Y

The most-used section. Add a row every time you have to hunt for something.

| I want to... | Files |
|---|---|
| Add a database field | {{migration dir}}, {{type/schema file}}, {{form}}, {{display}} |
| Add an API endpoint | {{route dir}} + {{service dir}} |
| Add a page/screen | {{route dir}} + {{nav config}} |
| Change auth rules | {{middleware}}, {{RLS policy migration}} |
| Add an env var | `.env.example`, {{config module}}, hosting dashboard |
| Change the email templates | {{...}} |
| Add a background job | {{...}} |

## Entry points

- Dev server: `{{command}}` → `{{file}}`
- Build: `{{command}}`
- Deploy: {{trigger}}

## Where the weight is

{{Top directories by LOC from the scan, with one line each on what dominates them.}}

## Hot files

Highest git churn — expect to touch these:

- `{{path}}` — {{what it is, why it changes so often}}

## Not indexed

{{Anything deliberately skipped, so nobody assumes this map is complete.}}
