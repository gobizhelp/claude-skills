---
name: codebase-context
description: Deep-dive a codebase or GitHub repo and write a persistent context pack (architecture, features, use cases, code map, integrations like Supabase/Vercel/Stripe/n8n) into the project itself, then keep it current. Use this whenever the user points at a repo or GitHub URL and wants it understood, documented, mapped, onboarded, or indexed; whenever they say Claude "re-reads the whole project every time", wants Claude to "know the codebase", or asks for a CLAUDE.md / context files / project docs; and ALSO after shipping any change, feature, migration, or integration in a repo that already has a context pack — the pack must be updated in the same turn as the code. If a repo has a .claude/context/ directory, read it before touching code and update it after.
---

# Codebase Context

Two jobs, and the second one is the one that decays if you get lazy.

1. **BOOTSTRAP** — deep-dive a project once and write a context pack into it: what the product is, how it works, what it integrates with, and where to go to change any given thing.
2. **MAINTAIN** — every time you change that project afterward, update the pack in the same turn. A stale context pack is worse than none, because it makes confident wrong claims.

The point is economics. Reading 400 files to answer "where does billing live" costs an enormous amount of context and gets re-paid on every single session. A good context pack answers it in 2KB.

## Pick your mode

Check for `.claude/context/manifest.json` in the repo root.

| Situation | Mode |
|---|---|
| No manifest | BOOTSTRAP |
| Manifest exists, user is asking a question or making a change | MAINTAIN (read first, update after) |
| Manifest exists but `last_indexed_commit` is far behind HEAD | REINDEX (run staleness check, then patch the drifted docs) |
| User explicitly asks to re-do the deep dive | BOOTSTRAP (overwrite, preserving hand-written notes) |

---

# BOOTSTRAP

## Phase 0 — Get the code local

If given a GitHub URL rather than a local path: `git clone --depth 50 <url>` into a working directory. Depth 50 keeps churn analysis useful without pulling full history.

If the repo is large or unfamiliar, say what you're about to do and roughly how long the pass will take before disappearing into it.

## Phase 1 — Mechanical inventory (script, not reading)

Run the scanner instead of reading files by hand. It's deterministic, it costs no context, and it catches things a human skim misses:

```bash
python scripts/scan.py <repo-path> --json > /tmp/scan.json
python scripts/scan.py <repo-path>          # human-readable summary
```

It reports: stack and framework detection, dependency list, LOC by directory, entry points, route inventory, env vars referenced in code, integration fingerprints (Supabase, Vercel, Stripe, Clerk, Prisma/Drizzle, OpenAI/Anthropic, Twilio, Resend, n8n, and others), Supabase migrations and edge functions, and the most-churned files from git history.

Churn is the highest-signal thing in that output. The files that change every week are the files the next task will touch.

## Phase 2 — Targeted reading

Now read, guided by the scan. Budget roughly this order:

1. `README`, `package.json` scripts, `.env.example`, `docker-compose`, CI config — the intended way in.
2. Entry points and the routing layer — how a request becomes a response.
3. The data layer — schema, migrations, RLS policies, ORM models. **This is where most of the truth lives.** A schema tells you what the product actually does better than any README.
4. The top 10 churn files.
5. One representative example of each repeated pattern (one API route, one component, one background job) — enough to describe the pattern, not every instance.

Do **not** read every file. If you find yourself reading the 6th similar component, you already have the pattern.

Trace at least one complete flow end-to-end — a user action from click to database write to response. That single trace is what makes the architecture doc trustworthy instead of a directory listing with adjectives.

## Phase 3 — Ask what you can't infer

Some things aren't in the code. Batch them into one short round of questions rather than guessing:

- Who actually uses this and what's the business goal?
- Which parts are load-bearing vs. abandoned experiments?
- Known landmines — "don't touch X", "Y is a hack we're replacing"?
- Deploy/rollback process, and who gets paged.

If the user is unavailable or terse, write your inference and mark it `<!-- ASSUMPTION: ... -->` so it can be corrected later rather than silently becoming canon.

## Phase 4 — Write the pack

Layout, written into the target repo:

```
CLAUDE.md                        # short router + the maintenance contract (root, auto-loaded)
.claude/context/
├── 00-index.md                  # "task type → which docs to read" routing table
├── 01-overview.md               # product, users, use cases, business context
├── 02-architecture.md           # system design, one traced end-to-end flow, data model
├── 03-codemap.md                # directory index + "to change X, go to Y"
├── 04-conventions.md            # patterns, naming, gotchas, do-nots
├── integrations/
│   ├── supabase.md              # schema, RLS, functions, auth, gotchas
│   ├── vercel.md                # projects, env vars, build config, edge/serverless split
│   └── <service>.md             # one per meaningful third party
├── features/
│   └── <feature>.md             # one per major feature: what, why, where, how to extend
├── decisions.md                 # dated log of architectural choices + why
└── manifest.json                # path globs → owning doc; last_indexed_commit
```

Copy the templates from `assets/templates/` and fill them. Small projects don't need every file — collapse `features/` into `01-overview.md` if there are only two or three. Never create an empty file to satisfy the layout.

For integration docs, read `references/integrations.md` first — it lists exactly what to extract for Supabase, Vercel, Stripe, n8n, GoHighLevel, and others, including the non-obvious things (RLS policies, edge vs. node runtime, webhook idempotency) that cause the expensive bugs. `assets/examples/supabase.md` is a finished integration doc at the depth to aim for.

## Phase 5 — Verify before declaring done

The pack is only worth anything if it's accurate. Before finishing, self-check:

- Pick three claims from `03-codemap.md` at random and confirm the file paths exist.
- Confirm every env var in the integration docs appears in the scan output.
- Answer this from the pack alone, without re-reading source: *"Add a field to the user profile and surface it in the UI."* If the pack doesn't tell you every file to touch, the codemap is too shallow.

Then write `manifest.json` with the current HEAD as `last_indexed_commit`, and report to the user what you wrote and what you marked as an assumption.

## Quality bar

What makes these files earn their context cost:

**Write for a competent stranger with no time.** Not a tutorial, not marketing. "Auth is Supabase magic-link only; there is no password flow, and adding one means touching `lib/auth.ts` and the `profiles` RLS policy" beats three paragraphs about the importance of authentication.

**Every claim gets a path.** `src/lib/billing/webhook.ts:handleInvoicePaid` — not "the billing logic".

**Record the why, especially for weird things.** Anyone can re-derive what the code does. Nobody can re-derive why it does it that way, and that's the knowledge that prevents someone "cleaning up" a load-bearing hack.

**Prefer stable facts over volatile ones.** "Routes live in `app/api/*/route.ts`" survives; a list of all 47 current routes rots in a week. Describe the pattern, list only the ones that are exceptions to it.

**Say what's uncertain.** `<!-- ASSUMPTION -->` and "unverified" are cheap. A confidently wrong context file will send future sessions down a dead end and cost more than reading the source would have.

---

# MAINTAIN

This is the part that makes the whole thing worth building, and the part that quietly stops happening.

## The contract

**When you change a project that has a context pack, updating the pack is part of the change, not a follow-up task.** Same turn, same commit, before you report the work as done. Do not offer it as a suggestion ("want me to update the docs?") — just do it, then mention it in one line.

Before touching code: read `00-index.md`, then whichever docs it routes you to.

After changing code, consult `manifest.json` — it maps path globs to owning docs. Anything you touched that matches a glob means that doc needs a look.

What triggers what:

| You did this | Update |
|---|---|
| Added or changed a feature | `features/<name>.md`, `01-overview.md` if user-facing |
| Added/renamed/deleted files or dirs | `03-codemap.md`, `manifest.json` globs |
| Changed data flow, added a service | `02-architecture.md` |
| Migration, schema, or RLS change | `integrations/supabase.md`, plus the data model in `02-architecture.md` |
| New env var, new third-party service | relevant `integrations/*.md` (create if new) |
| Established or broke a pattern | `04-conventions.md` |
| Made a non-obvious tradeoff | `decisions.md` — dated entry, with the alternative you rejected |
| Only a bugfix inside existing structure | usually nothing — don't pad the changelog |

That last row matters. Not every change earns a doc edit. Reflexively appending to `decisions.md` turns it into a git log with extra steps.

Always bump `last_indexed_commit` in `manifest.json` when you finish.

## Detecting drift

Run this at the start of a session, or wire it into CI / a pre-commit hook:

```bash
python scripts/check_staleness.py <repo-path>
```

It diffs `last_indexed_commit..HEAD`, matches changed paths against the manifest globs, and lists which docs are behind. Exit code 1 when stale, so it can gate a hook. Read `references/maintenance.md` for hook installation and CI wiring.

If it reports drift, patch the affected docs before starting new work — a session that begins on stale context produces changes built on wrong assumptions.

## Editing style

Patch surgically. Rewriting a whole doc to add one line destroys hand-written notes the user added, and those are usually the most valuable content in the file. Preserve anything you didn't write.

---

## Reference files

- `references/discovery.md` — deeper technique for the Phase 2 read: reading a schema for intent, tracing flows, recognizing dead code, sizing the effort by repo scale.
- `references/integrations.md` — per-service extraction checklists (Supabase, Vercel, Stripe, n8n, GoHighLevel, auth providers, queues, AI APIs).
- `references/maintenance.md` — manifest schema, glob conventions, git hook and CI setup, handling conflicts between the pack and reality.
- `assets/templates/` — the file templates. Copy and fill; don't retype from memory.
- `assets/examples/supabase.md` — a worked `integrations/supabase.md` from a real project, showing the target level of detail.
