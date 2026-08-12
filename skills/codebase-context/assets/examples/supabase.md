# Supabase

## What it's for

Auth (email + OAuth), Postgres for users/subscriptions/products, and the mirror target for all Stripe state.

## Where it's wired in

| Concern | File | Key used |
|---|---|---|
| Browser client | `utils/supabase/client.ts` | anon — RLS applies |
| Server client (RSC, actions, route handlers) | `utils/supabase/server.ts` | anon + session cookie — RLS applies |
| Admin client | `utils/supabase/admin.ts` | **service_role — RLS bypassed** |
| Queries | `utils/supabase/queries.ts` | cached read helpers |
| Generated types | `types_db.ts` | regenerate: `npm run supabase:generate-types` |

`utils/supabase/admin.ts` is the only service_role surface. It is called exclusively from the Stripe webhook handler. Anything else importing it is a security bug — nothing user-facing should touch it.

## Schema and RLS

| Table | RLS policy | Effect |
|---|---|---|
| `users` | select/update where `auth.uid() = id` | own row only; no insert policy — rows come from the trigger |
| `customers` | RLS enabled, **no policies at all** | client reads return empty, not an error. Service-role only by design. |
| `products` | select `using (true)` | public read; writes are webhook-only |
| `prices` | select `using (true)` | public read; writes are webhook-only |
| `subscriptions` | select where `auth.uid() = user_id` | own subs only; writes are webhook-only |

The empty-vs-error distinction on `customers` is the classic time-sink here: a query that looks correct silently returns `[]` from the browser client.

## Auth

- `handle_new_user()` trigger on `auth.users` inserts the matching `public.users` row on signup. Signup breaks if that trigger is dropped.
- Session lives in cookies via `@supabase/ssr`; server code must use `utils/supabase/server.ts`, never the browser client.
- Which methods are enabled is controlled in `utils/auth-helpers/settings.ts`, not in the Supabase dashboard.

## Env vars

| Var | Scope | Notes |
|---|---|---|
| `NEXT_PUBLIC_SUPABASE_URL` | public | |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | public | RLS-constrained |
| `SUPABASE_SERVICE_ROLE_KEY` | server only | never expose; used only by `admin.ts` |

## Gotchas

- **Products and prices are not authored here.** They're mirrored from Stripe by webhook. Inserting directly makes the tables drift from Stripe and nothing will correct it.
- **Types are generated, not hand-written.** Editing `types_db.ts` by hand gets overwritten on the next codegen.
- Local dev needs `supabase start` running or every request fails with a connection error that reads like an auth problem.
