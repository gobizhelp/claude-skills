#!/usr/bin/env python3
"""
Mechanical inventory of a repository.

Answers the questions you'd otherwise burn 50k context tokens discovering:
what stack, what deps, what integrations, what routes, what env vars,
where the code actually lives, and which files change constantly.

Stdlib only. Works on any repo, git or not.

Usage:
    python scan.py <repo-path>            # human-readable markdown
    python scan.py <repo-path> --json     # machine-readable
"""

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

SKIP_DIRS = {
    ".git", "node_modules", ".next", ".nuxt", "dist", "build", "out",
    "__pycache__", ".venv", "venv", "env", ".env.d", "vendor", "target",
    ".turbo", ".cache", "coverage", ".pytest_cache", ".mypy_cache",
    "Pods", ".gradle", ".idea", ".vscode", "tmp", ".svelte-kit",
    "public/assets", ".terraform", "site-packages", ".yarn",
}

CODE_EXT = {
    ".ts": "TypeScript", ".tsx": "TypeScript", ".js": "JavaScript",
    ".jsx": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
    ".py": "Python", ".rb": "Ruby", ".go": "Go", ".rs": "Rust",
    ".java": "Java", ".kt": "Kotlin", ".swift": "Swift", ".php": "PHP",
    ".cs": "C#", ".c": "C", ".cpp": "C++", ".h": "C/C++ header",
    ".sql": "SQL", ".sh": "Shell", ".vue": "Vue", ".svelte": "Svelte",
    ".astro": "Astro", ".dart": "Dart", ".ex": "Elixir", ".scala": "Scala",
}

CONFIG_FILES = [
    "package.json", "pnpm-workspace.yaml", "turbo.json", "nx.json",
    "requirements.txt", "pyproject.toml", "Pipfile", "poetry.lock",
    "go.mod", "Cargo.toml", "Gemfile", "composer.json", "pom.xml",
    "build.gradle", "Package.swift", "pubspec.yaml", "mix.exs",
    "tsconfig.json", "next.config.js", "next.config.mjs", "next.config.ts",
    "vite.config.ts", "vite.config.js", "svelte.config.js", "nuxt.config.ts",
    "astro.config.mjs", "remix.config.js", "tailwind.config.js",
    "tailwind.config.ts", "vercel.json", "netlify.toml", "railway.json",
    "fly.toml", "render.yaml", "Dockerfile", "docker-compose.yml",
    "docker-compose.yaml", "Makefile", "supabase/config.toml",
    ".env.example", ".env.sample", ".env.template", "prisma/schema.prisma",
    "drizzle.config.ts", "serverless.yml", "wrangler.toml", "app.json",
]

# dependency name fragment -> integration label
DEP_SIGNATURES = {
    "supabase": "Supabase",
    "@vercel": "Vercel",
    "vercel": "Vercel",
    "stripe": "Stripe",
    "@clerk": "Clerk (auth)",
    "next-auth": "NextAuth",
    "@auth0": "Auth0",
    "firebase": "Firebase",
    "prisma": "Prisma (ORM)",
    "drizzle-orm": "Drizzle (ORM)",
    "typeorm": "TypeORM",
    "sequelize": "Sequelize",
    "mongoose": "MongoDB/Mongoose",
    "redis": "Redis",
    "ioredis": "Redis",
    "bullmq": "BullMQ (queue)",
    "openai": "OpenAI API",
    "@anthropic-ai": "Anthropic API",
    "langchain": "LangChain",
    "@ai-sdk": "Vercel AI SDK",
    "twilio": "Twilio",
    "resend": "Resend (email)",
    "@sendgrid": "SendGrid",
    "nodemailer": "Nodemailer",
    "postmark": "Postmark",
    "@aws-sdk": "AWS SDK",
    "@google-cloud": "Google Cloud",
    "algolia": "Algolia",
    "@sentry": "Sentry",
    "posthog": "PostHog",
    "mixpanel": "Mixpanel",
    "segment": "Segment",
    "@tanstack/react-query": "TanStack Query",
    "zustand": "Zustand (state)",
    "redux": "Redux (state)",
    "trpc": "tRPC",
    "graphql": "GraphQL",
    "socket.io": "Socket.IO",
    "pusher": "Pusher",
    "playwright": "Playwright (e2e)",
    "cypress": "Cypress (e2e)",
    "vitest": "Vitest",
    "jest": "Jest",
    "shadcn": "shadcn/ui",
    "tailwindcss": "Tailwind CSS",
    "framer-motion": "Framer Motion",
    "react-native": "React Native",
    "expo": "Expo",
    "electron": "Electron",
    "fastapi": "FastAPI",
    "flask": "Flask",
    "django": "Django",
    "celery": "Celery (queue)",
    "sqlalchemy": "SQLAlchemy",
    "boto3": "AWS (boto3)",
}

# env var fragment -> integration label (catches services with no SDK dep)
ENV_SIGNATURES = {
    "SUPABASE": "Supabase",
    "VERCEL": "Vercel",
    "STRIPE": "Stripe",
    "CLERK": "Clerk (auth)",
    "N8N": "n8n",
    "GHL": "GoHighLevel",
    "HIGHLEVEL": "GoHighLevel",
    "TWILIO": "Twilio",
    "OPENAI": "OpenAI API",
    "ANTHROPIC": "Anthropic API",
    "RESEND": "Resend (email)",
    "SENDGRID": "SendGrid",
    "AWS_": "AWS",
    "CLOUDINARY": "Cloudinary",
    "SENTRY": "Sentry",
    "POSTHOG": "PostHog",
    "DATABASE_URL": "Direct Postgres/DB URL",
    "REDIS": "Redis",
    "GOOGLE_": "Google APIs",
    "META_": "Meta/Facebook API",
    "FACEBOOK": "Meta/Facebook API",
    "SLACK": "Slack",
    "NOTION": "Notion",
    "AIRTABLE": "Airtable",
    "SHOPIFY": "Shopify",
    "PLAID": "Plaid",
}

ENV_PATTERNS = [
    re.compile(r"process\.env\.([A-Z0-9_]+)"),
    re.compile(r"process\.env\[['\"]([A-Z0-9_]+)['\"]\]"),
    re.compile(r"import\.meta\.env\.([A-Z0-9_]+)"),
    re.compile(r"Deno\.env\.get\(['\"]([A-Z0-9_]+)['\"]\)"),
    re.compile(r"os\.environ\.get\(['\"]([A-Z0-9_]+)['\"]\)"),
    re.compile(r"os\.environ\[['\"]([A-Z0-9_]+)['\"]\]"),
    re.compile(r"os\.getenv\(['\"]([A-Z0-9_]+)['\"]\)"),
    re.compile(r"ENV\[['\"]([A-Z0-9_]+)['\"]\]"),
]

ROUTE_PATTERNS = [
    re.compile(r"""(?:app|router)\.(get|post|put|patch|delete|all)\s*\(\s*['"`]([^'"`]+)"""),
    re.compile(r"""@(?:app|router)\.(get|post|put|patch|delete)\s*\(\s*['"]([^'"]+)"""),
    re.compile(r"""(?:path|url)\s*\(\s*r?['"]([^'"]+)['"]"""),
]


def should_skip(path: Path, root: Path) -> bool:
    parts = path.relative_to(root).parts
    return any(p in SKIP_DIRS for p in parts)


def walk(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".") or d in {".github", ".claude"}]
        d = Path(dirpath)
        if should_skip(d, root) and d != root:
            continue
        for fn in filenames:
            yield d / fn


def read_text(p: Path, limit=400_000):
    try:
        return p.read_text(encoding="utf-8", errors="ignore")[:limit]
    except Exception:
        return ""


def count_lines(p: Path) -> int:
    try:
        with p.open("rb") as f:
            return sum(1 for _ in f)
    except Exception:
        return 0


def git(root: Path, *args):
    try:
        out = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True, text=True, timeout=60,
        )
        return out.stdout if out.returncode == 0 else ""
    except Exception:
        return ""


def parse_package_json(root: Path):
    deps, scripts, name = {}, {}, None
    pj = root / "package.json"
    if pj.exists():
        try:
            data = json.loads(read_text(pj))
            name = data.get("name")
            deps.update(data.get("dependencies", {}))
            deps.update(data.get("devDependencies", {}))
            scripts = data.get("scripts", {})
        except Exception:
            pass
    return name, deps, scripts


def parse_python_deps(root: Path):
    deps = {}
    req = root / "requirements.txt"
    if req.exists():
        for line in read_text(req).splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                pkg = re.split(r"[=<>!\[;]", line)[0].strip()
                if pkg:
                    deps[pkg] = line
    pt = root / "pyproject.toml"
    if pt.exists():
        for m in re.finditer(r'^\s*["\']?([A-Za-z0-9_.\-]+)["\']?\s*[=><~^"\']', read_text(pt), re.M):
            deps.setdefault(m.group(1), "")
    return deps


def detect_framework(root: Path, deps: dict) -> list:
    fw = []
    d = {k.lower() for k in deps}
    checks = [
        ("next", "Next.js"), ("react-native", "React Native"), ("expo", "Expo"),
        ("nuxt", "Nuxt"), ("@sveltejs/kit", "SvelteKit"), ("astro", "Astro"),
        ("@remix-run/react", "Remix"), ("vue", "Vue"), ("@angular/core", "Angular"),
        ("express", "Express"), ("fastify", "Fastify"), ("hono", "Hono"),
        ("@nestjs/core", "NestJS"), ("react", "React"), ("svelte", "Svelte"),
        ("fastapi", "FastAPI"), ("flask", "Flask"), ("django", "Django"),
        ("electron", "Electron"),
    ]
    for key, label in checks:
        if key in d:
            fw.append(label)
    if (root / "app").is_dir() and (root / "next.config.js").exists() or (root / "next.config.mjs").exists():
        if "Next.js" not in fw:
            fw.append("Next.js")
    if (root / "supabase" / "config.toml").exists():
        fw.append("Supabase (local dev configured)")
    # de-dup, keep the most specific first
    seen, out = set(), []
    for f in fw:
        if f not in seen:
            seen.add(f)
            out.append(f)
    return out


def find_routes(root: Path, files: list) -> dict:
    routes = defaultdict(list)

    # Next.js file-based routing
    for f in files:
        rel = f.relative_to(root).as_posix()
        if re.search(r"(^|/)app/.*/(route|page)\.(t|j)sx?$", rel):
            seg = re.sub(r"(^|/)app/", "/", rel.rsplit("/", 1)[0])
            kind = "api" if "/api/" in rel or rel.endswith("route.ts") or rel.endswith("route.js") else "page"
            routes[f"next-{kind}"].append((seg or "/", rel))
        elif re.search(r"(^|/)pages/.*\.(t|j)sx?$", rel) and "_app" not in rel and "_document" not in rel:
            seg = re.sub(r"(^|/)pages", "", rel)
            seg = re.sub(r"(index)?\.(t|j)sx?$", "", seg) or "/"
            kind = "api" if "/api/" in rel else "page"
            routes[f"next-{kind}"].append((seg, rel))
        elif re.search(r"supabase/functions/[^/]+/index\.ts$", rel):
            routes["supabase-edge-function"].append((rel.split("/")[-2], rel))

    # Imperative route definitions
    for f in files:
        if f.suffix not in {".ts", ".js", ".tsx", ".jsx", ".py", ".rb", ".go"}:
            continue
        rel = f.relative_to(root).as_posix()
        txt = read_text(f, 200_000)
        if not txt:
            continue
        for pat in ROUTE_PATTERNS[:2]:
            for m in pat.finditer(txt):
                routes["imperative"].append((f"{m.group(1).upper()} {m.group(2)}", rel))

    return {k: v[:80] for k, v in routes.items()}


def find_env_vars(files: list, root: Path) -> dict:
    found = defaultdict(set)
    for f in files:
        if f.suffix not in {".ts", ".tsx", ".js", ".jsx", ".mjs", ".py", ".rb", ".go", ".yml", ".yaml"}:
            if f.name not in {".env.example", ".env.sample", ".env.template"}:
                continue
        txt = read_text(f, 200_000)
        rel = f.relative_to(root).as_posix()
        if f.name.startswith(".env"):
            for line in txt.splitlines():
                m = re.match(r"^([A-Z0-9_]+)\s*=", line.strip())
                if m:
                    found[m.group(1)].add(rel)
            continue
        for pat in ENV_PATTERNS:
            for m in pat.finditer(txt):
                found[m.group(1)].add(rel)
    return {k: sorted(v)[:5] for k, v in sorted(found.items())}


def detect_integrations(deps: dict, env_vars: dict) -> dict:
    hits = defaultdict(set)
    for dep in deps:
        low = dep.lower()
        for frag, label in DEP_SIGNATURES.items():
            if frag in low:
                hits[label].add(f"dep:{dep}")
    for var in env_vars:
        for frag, label in ENV_SIGNATURES.items():
            if frag in var:
                hits[label].add(f"env:{var}")
    return {k: sorted(v)[:8] for k, v in sorted(hits.items())}


def supabase_details(root: Path, files: list) -> dict:
    out = {"migrations": [], "functions": [], "config": False, "sql_files": []}
    if (root / "supabase" / "config.toml").exists():
        out["config"] = True
    for f in files:
        rel = f.relative_to(root).as_posix()
        if "supabase/migrations/" in rel and rel.endswith(".sql"):
            out["migrations"].append(rel)
        elif re.search(r"supabase/functions/[^/]+/", rel) and f.name == "index.ts":
            out["functions"].append(rel.split("/")[-2])
        elif f.suffix == ".sql" and "supabase/migrations/" not in rel:
            out["sql_files"].append(rel)
    out["migrations"].sort()
    out["sql_files"] = out["sql_files"][:40]
    return out


CHURN_NOISE = re.compile(
    r"(^|/)(package-lock\.json|pnpm-lock\.yaml|yarn\.lock|poetry\.lock|Cargo\.lock|"
    r"Gemfile\.lock|composer\.lock|go\.sum|CHANGELOG(\.md)?|\.generated\.|"
    r"types\.generated\.ts|schema\.generated\.)",
    re.I,
)


def churn(root: Path, top=20) -> list:
    """Most-changed files. Lockfiles and changelogs are excluded — they top every
    list and tell you nothing about where the work happens."""
    log = git(root, "log", "--name-only", "--pretty=format:", "-n", "400")
    if not log:
        return []
    c = Counter(
        line.strip() for line in log.splitlines()
        if line.strip()
        and not any(s in line for s in SKIP_DIRS)
        and not CHURN_NOISE.search(line.strip())
    )
    return c.most_common(top)


def git_summary(root: Path) -> dict:
    head = git(root, "rev-parse", "HEAD").strip()
    branch = git(root, "rev-parse", "--abbrev-ref", "HEAD").strip()
    first = git(root, "log", "--reverse", "--pretty=format:%ad", "--date=short", "-n", "1").strip()
    last = git(root, "log", "-1", "--pretty=format:%ad", "--date=short").strip()
    authors = git(root, "log", "--pretty=format:%an", "-n", "400")
    n_commits = git(root, "rev-list", "--count", "HEAD").strip()
    shallow = (root / ".git" / "shallow").exists()
    return {
        "head": head, "branch": branch, "shallow": shallow,
        "first_commit": first, "last_commit": last,
        "commit_count": n_commits,
        "top_authors": [a for a, _ in Counter(authors.split("\n")).most_common(5) if a],
    }


def scan(root: Path) -> dict:
    files = [f for f in walk(root) if f.is_file()]

    langs = Counter()
    dir_loc = Counter()
    ext_count = Counter()
    for f in files:
        ext = f.suffix.lower()
        ext_count[ext] += 1
        if ext in CODE_EXT:
            n = count_lines(f)
            langs[CODE_EXT[ext]] += n
            rel = f.relative_to(root)
            top = rel.parts[0] if len(rel.parts) > 1 else "(root)"
            dir_loc[top] += n

    name, js_deps, scripts = parse_package_json(root)
    py_deps = parse_python_deps(root)
    deps = {**js_deps, **py_deps}
    env_vars = find_env_vars(files, root)

    present_config = []
    for cf in CONFIG_FILES:
        if (root / cf).exists():
            present_config.append(cf)

    return {
        "repo": {
            "path": str(root),
            "name": name or root.name,
            "file_count": len(files),
        },
        "git": git_summary(root),
        "languages": dict(langs.most_common()),
        "loc_by_top_dir": dict(dir_loc.most_common(25)),
        "file_types": dict(ext_count.most_common(20)),
        "config_files": present_config,
        "frameworks": detect_framework(root, deps),
        "scripts": scripts,
        "dependencies": dict(sorted(deps.items())),
        "dependency_count": len(deps),
        "integrations": detect_integrations(deps, env_vars),
        "env_vars": env_vars,
        "routes": find_routes(root, files),
        "supabase": supabase_details(root, files),
        "churn": churn(root),
    }


def render(r: dict) -> str:
    L = []
    a = L.append
    repo, g = r["repo"], r["git"]
    a(f"# Scan: {repo['name']}\n")
    a(f"- Path: `{repo['path']}`")
    a(f"- Files: {repo['file_count']}")
    if g.get("head"):
        depth = f"{g['commit_count']} commits available" + (" (shallow clone — history truncated)" if g.get("shallow") else "")
        a(f"- Branch `{g['branch']}` @ `{g['head'][:10]}` — {depth}, {g['first_commit']} → {g['last_commit']}")
        if g["top_authors"]:
            a(f"- Top authors: {', '.join(g['top_authors'])}")
    a("")

    if r["frameworks"]:
        a(f"## Stack\n{', '.join(r['frameworks'])}\n")

    a("## Languages (lines of code)")
    for k, v in list(r["languages"].items())[:10]:
        a(f"- {k}: {v:,}")
    a("")

    a("## Weight by top-level directory")
    for k, v in list(r["loc_by_top_dir"].items())[:15]:
        a(f"- `{k}/`: {v:,} LOC")
    a("")

    if r["config_files"]:
        a("## Config / entry files present")
        a(", ".join(f"`{c}`" for c in r["config_files"]))
        a("")

    if r["scripts"]:
        a("## npm scripts")
        for k, v in r["scripts"].items():
            a(f"- `{k}`: {v}")
        a("")

    if r["integrations"]:
        a("## Detected integrations")
        for k, v in r["integrations"].items():
            a(f"- **{k}** — {', '.join(v)}")
        a("")

    sb = r["supabase"]
    if sb["config"] or sb["migrations"] or sb["functions"]:
        a("## Supabase")
        a(f"- local config.toml: {'yes' if sb['config'] else 'no'}")
        a(f"- migrations: {len(sb['migrations'])}")
        for m in sb["migrations"][-10:]:
            a(f"  - `{m}`")
        if sb["functions"]:
            a(f"- edge functions: {', '.join(sb['functions'])}")
        if sb["sql_files"]:
            a(f"- other SQL files: {len(sb['sql_files'])}")
        a("")

    if r["routes"]:
        a("## Routes")
        for kind, entries in r["routes"].items():
            a(f"### {kind} ({len(entries)})")
            for path, src in entries[:40]:
                a(f"- `{path}` → `{src}`")
            if len(entries) > 40:
                a(f"- ...and {len(entries)-40} more")
        a("")

    if r["env_vars"]:
        a(f"## Env vars referenced ({len(r['env_vars'])})")
        for k, srcs in r["env_vars"].items():
            a(f"- `{k}` — {', '.join(f'`{s}`' for s in srcs[:3])}")
        a("")

    if r["churn"]:
        a("## Most-churned files (last 400 commits)")
        a("_These are the files the next task will probably touch._")
        for path, n in r["churn"]:
            a(f"- {n}× `{path}`")
        a("")

    a(f"## Dependencies ({r['dependency_count']})")
    a(", ".join(f"`{k}`" for k in list(r["dependencies"])[:120]))
    a("")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description="Mechanical inventory of a repository.")
    ap.add_argument("path", help="Path to the repo root")
    ap.add_argument("--json", action="store_true", help="Emit JSON instead of markdown")
    args = ap.parse_args()

    root = Path(args.path).resolve()
    if not root.is_dir():
        sys.exit(f"Not a directory: {root}")

    result = scan(root)
    print(json.dumps(result, indent=2) if args.json else render(result))


if __name__ == "__main__":
    main()
