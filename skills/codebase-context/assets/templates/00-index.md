# Context index

Routing table. Find your task, read only those docs.

| If you're doing this | Read |
|---|---|
| Getting oriented for the first time | `01-overview.md`, then `02-architecture.md` |
| Adding or changing a feature | `03-codemap.md`, `features/<closest>.md`, `04-conventions.md` |
| Touching the database | `integrations/supabase.md`, data model in `02-architecture.md` |
| Adding an API endpoint | `02-architecture.md` (request lifecycle), `04-conventions.md` |
| Debugging something broken in prod | `integrations/`, `02-architecture.md`, `decisions.md` |
| Wiring a new third-party service | `04-conventions.md`, then create `integrations/<name>.md` |
| Changing auth or permissions | `integrations/supabase.md` (RLS), `02-architecture.md` |
| Deploying / release | `integrations/vercel.md` |
| Wondering "why is it like this" | `decisions.md` |

## What this project is, in one paragraph

{{ELEVATOR}}

## Stack at a glance

- **Runtime/framework:** {{FRAMEWORK}}
- **Database:** {{DATABASE}}
- **Hosting:** {{HOSTING}}
- **Auth:** {{AUTH}}
- **Key third parties:** {{INTEGRATIONS}}

## Map freshness

Last indexed: `{{COMMIT}}` on {{DATE}}.
Areas not yet indexed: {{UNINDEXED_OR_NONE}}
