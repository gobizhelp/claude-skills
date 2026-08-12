# claude-skills

One repo, one source of truth for my Claude skills. Edit skills **here and
nowhere else**, then push. Local Claude Code picks changes up via symlinks;
Claude Chat and Cowork pick them up because this repo doubles as a plugin
marketplace.

## Contents

| Skill | Origin |
|---|---|
| `codebase-context` | mine |
| `karpathy-guidelines` | mine |
| `landing-page-cro` | mine |
| `impeccable` | vendored from [pbakaus/impeccable](https://github.com/pbakaus/impeccable) v4.0.4, Apache-2.0 |

Plus four `impeccable-*` subagents in `agents/`, from the same upstream.

## Layout

```
claude-skills/
├── .claude-plugin/
│   ├── marketplace.json    # makes the repo a marketplace
│   └── plugin.json         # makes the repo itself the plugin
├── skills/
│   └── <skill-name>/
│       ├── SKILL.md        # required
│       ├── reference/      # optional, loaded on demand
│       ├── scripts/        # optional, executed not read
│       └── assets/         # optional, templates and files
├── agents/                 # subagent .md files, auto-discovered by the plugin
├── link.sh                 # symlinks skills + agents into ~/.claude/
├── sync-impeccable.sh      # re-pulls vendored impeccable from upstream
└── README.md
```

> Skills live in `skills/`, not at the repo root. Claude Code discovers a
> plugin's skills by looking in `<plugin>/skills/` and its agents in
> `<plugin>/agents/`, so this layout is what makes the plugin half work. The
> symlinks in `link.sh` point at the same paths, so the local half is identical.

## Setup: local (Claude Code)

```bash
git clone git@github.com:gobizhelp/claude-skills.git ~/GitHub/claude-skills
cd ~/GitHub/claude-skills
./link.sh
```

`link.sh` creates `~/.claude/skills/<name> -> <repo>/skills/<name>` for every
skill, and `~/.claude/agents/<name>.md` for every agent. Because they're
symlinks, editing a file in the repo is live immediately.

**Updating:**

```bash
cd ~/GitHub/claude-skills && git pull && ./link.sh
```

The `git pull` updates every skill at once. Re-run `link.sh` only to pick up
things that are brand new, or `./link.sh --prune` to clear links for skills you
deleted. `--dry-run` shows what would happen without touching anything.

**Verify:** run `/doctor` in Claude Code, or type `/` and confirm the names appear.

## Setup: Claude Chat + Cowork

1. Push to GitHub. **The repo must be public** for the desktop app to read it.
2. Desktop app: **Customize → Plugins → Add marketplace**
3. Paste `gobizhelp/claude-skills` (or the full `https://github.com/...` URL)
4. Install **gobizhelp-skills**

### The update gotcha

Pushing to GitHub and the app noticing are **two separate events**.

- Bump `version` in **both** `.claude-plugin/plugin.json` and the plugin entry in
  `.claude-plugin/marketplace.json`. Without a bump the app has no signal that
  anything changed, and Update stays greyed out.
- The app installs from a *crawled snapshot* of this repo, not from GitHub
  directly. Right after a push there's a window where it still serves the old
  version. Reinstalling the plugin re-pulls that same stale snapshot — it does
  not help.
- If it's stuck, remove the **marketplace** (not the plugin) and re-add it. That
  forces a fresh crawl. The marketplace and the plugin are separate objects.
- Plugin skills load at session start, so open a **new session** afterwards.

## Adding a skill

```bash
mkdir -p skills/my-new-skill
$EDITOR skills/my-new-skill/SKILL.md
./link.sh
```

Minimum viable `SKILL.md`:

```markdown
---
name: my-new-skill
description: What it does and when to use it. This is the only text Claude sees when deciding whether to load the skill, so name concrete trigger phrases the user might say.
---

# My New Skill

Instructions to Claude, written in the imperative.
```

Rules that actually bite:

- `name` must match the folder name exactly. Lowercase, hyphens, no spaces.
- `description` does all the routing work. Write triggers, not a summary.
- Keep `SKILL.md` under ~500 lines; push depth into `reference/`.
- If `SKILL.md` points at `reference/foo.md`, that file must exist. A skill whose
  supporting files are missing will load, trigger, and then fail — which is worse
  than not installing it.

## Updating vendored impeccable

```bash
./sync-impeccable.sh            # latest upstream
./sync-impeccable.sh v4.1.0     # a specific tag
```

Re-copies `skills/impeccable/` and `agents/impeccable-*.md`, refreshes
LICENSE/NOTICE, rewrites the provenance table in
`skills/impeccable/VENDORED.md`, and stages the result. Review the diff, then
bump the plugin version and push.

**Never hand-edit `skills/impeccable/`** — the sync script overwrites it wholesale.
To customise, fork it into a new skill under a different name.

## Notes

- HyperFrames skills (`gsap`, `hyperframes`, `hyperframes-cli`,
  `hyperframes-registry`, `website-to-hyperframes`) are **not** here. They're
  upstream from `heygen-com/hyperframes`, installed via the `skills` CLI and
  tracked in `~/.agents/.skill-lock.json`. Leave them on that update path.
- `link.sh` never overwrites a real directory or file in `~/.claude/` — only its
  own symlinks. Existing installs are safe.
