# Integration extraction checklists

What to pull out for each service so the integration doc actually prevents bugs instead of restating the vendor's homepage.

## Contents
- Supabase
- Vercel
- Stripe
- n8n
- GoHighLevel
- Auth providers (Clerk, NextAuth, Auth0)
- Queues and background jobs
- AI APIs
- General rule for anything not listed

## Supabase

The one that most repays documentation, because most Supabase bugs are silent.

**Schema** — tables, key columns, relationships. Not every column; the shape and the foreign keys. Link to the migration files rather than transcribing them.

**RLS policies — do this properly.** For each table: is RLS enabled, and what does each policy allow for which role? This is the authorization model. Write it as a small table:

| Table | RLS | Policy summary |
|---|---|---|
| `profiles` | on | select: `auth.uid() = id`; update: same; no delete policy |
| `orders` | on | select/insert via `org_id in (select org_id from members where user_id = auth.uid())` |
| `audit_log` | on | service_role only — client reads return empty, not an error |

That last column is the whole point. "Returns empty instead of erroring" is the single most common Supabase time-sink.

**Client vs. server keys.** Which key is used where — `anon` (browser, RLS applies) vs. `service_role` (server only, RLS bypassed). Note every file that uses `service_role`, because each one is a place where an auth bug becomes a data breach.

**Auth setup** — providers enabled, whether there's a `profiles` table synced by trigger, what happens on signup, session storage (cookie vs. localStorage), and how server components get the session.

**Edge functions** — name, what triggers it, what it does, secrets it needs. They're Deno, not Node: no `process.env` (it's `Deno.env.get`), no npm-only packages without an import map. Record that, because it's a recurring stumble.

**Storage buckets** — names, public/private, and their policies.

**Realtime** — which tables have it enabled and who subscribes.

**Migration workflow** — how migrations get applied (`supabase db push`, CI, or by hand), and whether local dev uses `supabase start`. Getting this wrong corrupts environments.

## Vercel

**Project(s) and branch mapping** — which git branch deploys to which environment, what the preview URL pattern is.

**Env vars by scope.** Which are `NEXT_PUBLIC_` (shipped to the browser — flag any secret that's accidentally public), which exist only in production, and which are needed locally. List names only, never values.

**Runtime split.** Which routes run edge vs. node. This matters constantly: edge has no Node APIs, no `fs`, limited packages, and many SDKs break on it. Record any route with an explicit `export const runtime`.

**Rendering strategy** — static, ISR (with revalidate window), SSR, or client. And whether anything depends on `unstable_cache` / `revalidateTag`.

**Cron jobs** in `vercel.json` — schedule, endpoint, and what protects the endpoint from public calls.

**Build config** — install/build commands, monorepo root directory, ignored build step, and known build-time gotchas (env vars needed at build vs. runtime is a classic).

**Limits you're near** — function duration, payload size, if relevant.

## Stripe

**Mode** — test vs. live, and how keys are switched.

**Objects in use** — products, prices (with IDs if stable), whether it's Checkout, Payment Links, Elements, or Connect.

**Webhooks** — endpoint path, which events are handled, and *how idempotency is handled*. Stripe retries; if the handler isn't idempotent, that's a live bug. Say so explicitly.

**The local↔Stripe mapping** — which DB column holds `stripe_customer_id`, `subscription_id`, and what keeps subscription status in sync.

**Failure paths** — what happens on failed payment, cancellation, dunning.

## n8n

**Workflows in play** — name, ID/URL, trigger type (webhook, schedule, app event).

**The contract with this codebase** — exact webhook URLs called, the JSON payload shape sent and expected back, and auth (header token, HMAC, basic).

**Where the boundary sits** — what n8n owns vs. what the app owns. This is the thing people forget, and it leads to logic being implemented twice.

**Credentials** referenced by name (not value), and error/retry behavior — does a failed workflow surface anywhere or fail silently?

## GoHighLevel

**Location/sub-account** structure and which the app talks to.

**API version** (v1 vs. v2 differ substantially) and auth method (API key vs. OAuth).

**Objects touched** — contacts, opportunities, pipelines (with stage names), calendars, custom fields. Custom field IDs are opaque and non-obvious; record the mapping from human name → field ID, it saves an hour every time.

**Webhooks inbound** and what they trigger.

**Rate limits** and how they're handled.

## Auth providers (Clerk / NextAuth / Auth0)

- Which routes are protected and by what mechanism (middleware, layout check, per-route guard)
- Where the user record is mirrored locally and what syncs it
- Roles/permissions model and where it's enforced — client, server, or database
- Session lifetime and refresh behavior
- Public routes list (usually a matcher config — quote its location)

## Queues and background jobs

- What triggers each job, what it does, expected duration
- Retry policy and what happens on permanent failure
- Whether jobs are idempotent (assume no unless proven)
- Where you see that a job failed

## AI APIs (OpenAI / Anthropic / others)

- Which models, and where the model string is configured (hardcoded or env)
- Where prompts live — inline strings or a prompts directory. If inline, note it; it's a maintenance problem
- Streaming vs. blocking, and which routes therefore can't run on a short timeout
- Cost-sensitive paths and any caching
- Structured-output handling and what happens on a parse failure

## Anything not listed

Same skeleton every time:

1. **What it's for** — one line, in product terms.
2. **Where it's wired in** — file paths.
3. **Config** — env var names, config file locations.
4. **The contract** — what we send, what we get, what shape.
5. **Failure modes** — what breaks, how you'd notice, what to do.
6. **Gotchas** — the thing that cost someone an afternoon.

Section 6 is the one worth the most and the one usually left empty. If you found a surprise while reading the code, that's a gotcha — write it down.
