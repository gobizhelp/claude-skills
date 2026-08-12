# Discovery technique

Read this during Phase 2 of BOOTSTRAP, when the scan is done and you're deciding what to actually open.

## Contents
- Sizing the effort
- Reading the schema for intent
- Tracing one flow end to end
- Recognizing the pattern vs. the instance
- Spotting dead code and abandoned experiments
- Monorepos
- What to do when the code contradicts the README

## Sizing the effort

| Repo scale | Approach |
|---|---|
| < 50 source files | Read nearly everything. Cheap. |
| 50–300 | Scan + entry points + schema + top churn + one of each pattern. ~30–50 files. |
| 300–2000 | Same, but narrow hard by directory weight. Ignore anything under ~2% of LOC unless churn says otherwise. |
| 2000+ / monorepo | Index per package. Write a top-level codemap that routes to per-package packs; don't try to hold it all in one doc. |

If the user has an immediate task in mind ("I need to add X"), bias the whole pass toward the subsystem X lives in and mark the rest as "not yet indexed" in the codemap. A deep pack on one subsystem beats a shallow pack on all of them.

## Reading the schema for intent

Migrations and table definitions are the highest-density source of truth in most projects. A README describes what someone intended a year ago; the schema describes what shipped.

Extract:

- **Entities and cardinality.** What are the nouns, and which owns which? A `organizations` table with `org_id` on everything means multi-tenant, which changes every query you'll ever write.
- **Soft vs. hard delete.** `deleted_at` present means every query needs a filter and you'll break things by forgetting it.
- **Denormalized/cached columns.** A `post_count` on `users` means something has to keep it in sync — find that thing, it's usually a trigger or a background job, and it's usually fragile.
- **Enums and status columns.** These are the state machine of the product. `status IN ('draft','pending','active','cancelled')` tells you the lifecycle in one line.
- **What's missing.** No `updated_at` anywhere means no optimistic concurrency. No indexes on foreign keys means performance problems are coming.
- **RLS policies (Supabase/Postgres).** These *are* the authorization model. If you document nothing else about a Supabase project, document these. Code that looks like it should work will silently return zero rows when a policy doesn't match.

## Tracing one flow end to end

Pick the most central user action — signup, create-the-main-thing, checkout — and follow it all the way:

UI event → client handler → API route/server action → validation → auth check → business logic → database write → side effects (email, webhook, queue) → response → UI update.

Write that trace into `02-architecture.md` with file paths at each hop. It does more work than any diagram, because the next task is almost always "do something like this, but different", and the trace is the map for that.

While tracing, note where the layers actually live versus where you'd expect. Many real projects put business logic in the route handler, or validation in three different places. Document what is, not what should be.

## Pattern vs. instance

You need to describe **the pattern**, then only the **exceptions**.

Good: "Every API route in `app/api/*/route.ts` follows: zod-parse the body, call `requireUser()`, call a service in `lib/services/`, return `NextResponse.json`. Exceptions: `webhooks/stripe/route.ts` skips auth and verifies a signature instead; `cron/*` routes check a bearer secret."

Bad: a list of all 47 routes and what each does. That rots on the next PR and costs 10× the tokens.

## Dead code and abandoned experiments

Real repos are full of them, and documenting a dead path as if it's live is one of the most expensive mistakes you can make — it sends future sessions to modify code nothing calls.

Signals something is dead:
- Zero churn in git history while its neighbors change weekly
- Nothing imports it (grep the symbol name)
- Its route isn't reachable from any nav or client call
- Names like `-old`, `-v1`, `.bak`, `legacy/`, or a duplicate with a slightly different name
- References env vars that don't appear in `.env.example`

When you find something suspicious, ask rather than assume — then record the answer in `04-conventions.md` under a "dead / do not extend" heading. That single section saves more time than most of the rest of the pack.

## Monorepos

Index per package. Structure:

```
.claude/context/
├── 00-index.md          # which package owns what; cross-package dependency direction
├── 02-architecture.md   # how packages relate, shared infra, build pipeline
└── packages/
    ├── web.md
    ├── api.md
    └── shared.md
```

The single most valuable thing in a monorepo pack is the **dependency direction** — which packages import which, and which are leaves. Get that wrong and every refactor suggestion is wrong.

## When code contradicts the README

The code wins, always. Note the contradiction explicitly in the doc:

> `README` says auth is JWT-based. It isn't — as of `a3f9c21` it's Supabase session cookies (`lib/auth.ts`). README appears stale.

That note is worth writing because the user probably doesn't know, and because the next person to read the README will otherwise repeat the confusion.
