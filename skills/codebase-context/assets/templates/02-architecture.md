# Architecture

## Shape

{{One paragraph: monolith / monorepo / client+API split, and what talks to what.}}

```
{{simple ascii box diagram — client → api → db, plus external services}}
```

## Request lifecycle

A traced example: **{{THE_CENTRAL_ACTION}}**

1. {{UI trigger}} — `path/to/file.tsx:handler`
2. {{transport}} — `path/to/route.ts`
3. {{validation}} — `path/to/schema.ts`
4. {{auth check}} — `path/to/auth.ts:requireUser`
5. {{business logic}} — `path/to/service.ts:doTheThing`
6. {{database write}} — table `{{table}}`
7. {{side effects}} — {{email / webhook / queue}}
8. {{response and UI update}}

Deviations from this path (and why): {{...}}

## Data model

| Table | Purpose | Key relationships |
|---|---|---|
| {{table}} | {{one line}} | {{fk → table}} |

Multi-tenancy: {{how tenant isolation works, or "single tenant"}}
Soft deletes: {{yes/no — and which tables}}
Source of truth for schema: {{migration path}}

## State and caching

- Server state: {{...}}
- Client state: {{...}}
- Caching layers and invalidation: {{...}}

## Background work

| Job | Trigger | What it does | Where it lives |
|---|---|---|---|

## Boundaries

What lives outside this repo and must not be duplicated inside it: {{n8n workflows,
edge functions, other services}}
