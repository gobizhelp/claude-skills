# claude-skills

One repo, one source of truth for my Claude skills. Edit skills **here and
nowhere else**, then push. Local Claude Code picks changes up via symlinks;
Claude Chat and Cowork pick them up because this repo doubles as a plugin
marketplace.

## Layout

```
claude-skills/
├── .claude-plugin/
│   ├── marketplace.json    # makes the repo a marketplace
│   └── plugin.json         # makes the repo itself the plugin
├── skills/
│   └── <skill-name>/
│       ├── SKILL.md        # required
│       ├── references/     # optional, loaded on demand
│       ├── scripts/        # optional, executed not read
│       └── assets/         # optional, templates and files
├── link.sh                 # symlinks skills into ~/.claude/skills/
└── README.md
```

> Skills live in `skills/`, not at the repo root. Claude Code discovers a
> plugin's skills by looking in `<plugin>/skills/`, so this layout is what makes
> the plugin half work. The symlinks in `link.sh` point at `skills/<name>`, so
> the local half works identically.

## Setup: local (Claude Code)

Clone once, then link:

```bash
git clone git@github.com:<owner>/claude-skills.git ~/GitHub/claude-skills
cd ~/GitHub/claude-skills
./link.sh
```

`link.sh` creates `~/.claude/skills/<name> -> ~/GitHub/claude-skills/skills/<name>`
for every skill. Because they're symlinks, editing a file in the repo is live
immediately — no re-linking needed.

**Updating:**

```bash
cd ~/GitHub/claude-skills && git pull && ./link.sh
```

The `git pull` updates every skill at once. Re-run `link.sh` only to pick up
skills that are brand new (or `./link.sh --prune` to also clear links for skills
you deleted).

**Verify:** run `/doctor` in Claude Code, or type `/` and confirm the skill
names appear.

## Setup: Claude Chat + Cowork

Wrap the repo as a plugin marketplace, then install from it:

1. Push this repo to GitHub. **It must be public** for the desktop app to read it.
2. In the desktop app: **Customize → Plugins → Add marketplace**
3. Paste the repo URL — either form works:
   - `https://github.com/<owner>/claude-skills`
   - `<owner>/claude-skills`
4. Install **gobizhelp-skills** from the marketplace that appears.

From then on, a push to `main` propagates. Cowork checks the marketplace for
updates and offers the new version.

> If you'd rather keep the repo private, the local symlink route still works
> fine — only the marketplace half needs public read access.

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
- Keep `SKILL.md` under ~500 lines; push depth into `references/`.
- Bump `version` in **both** `.claude-plugin/plugin.json` and the plugin entry
  in `.claude-plugin/marketplace.json` when you want Cowork to offer an update.

See `skills/example-skill/SKILL.md` for the full template. Delete that folder
once you have real skills.

## Notes

- HyperFrames skills (`gsap`, `hyperframes`, `hyperframes-cli`,
  `hyperframes-registry`, `website-to-hyperframes`) are **not** in this repo.
  They're upstream from `heygen-com/hyperframes`, installed via the `skills` CLI
  and tracked in `~/.agents/.skill-lock.json`. Leave them on that update path —
  copying them here would fork them off upstream fixes.
- `link.sh` never overwrites a real directory in `~/.claude/skills/`, only its
  own symlinks. Existing installs are safe.
