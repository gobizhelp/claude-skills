# Feature: {{NAME}}

## What it does and for whom

{{2–3 sentences, user's perspective.}}

## Status

{{live / beta / behind flag `{{FLAG}}` / partially built}}

## Where it lives

| Layer | Path |
|---|---|
| UI | `{{...}}` |
| Routes/actions | `{{...}}` |
| Business logic | `{{...}}` |
| Data | table `{{...}}` |
| Background/side effects | `{{...}}` |

## How it works

{{The flow, with file paths at each hop. Reference `02-architecture.md` for the
general lifecycle rather than repeating it — only describe what's specific here.}}

## Extending it

To add {{the most likely next change}}, touch: {{ordered file list}}.

## Constraints and gotchas

{{Things that will bite someone modifying this. Rate limits, ordering requirements,
assumptions that aren't enforced in code.}}
