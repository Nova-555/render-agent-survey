"""Scan render.yaml files in Render's example repos for deprecated Blueprint fields.

Usage:  python3 blueprint_scan.py            # fetches and writes results/blueprint-scan.md
Repos:  REPOS below, checked on 30 November 2026. A repo is skipped if it has no
        render.yaml at the root of main or master.

Deprecated fields come from render.com/docs/blueprint-spec (30 Nov 2026):
  env -> runtime, type: redis -> keyvalue, autoDeploy -> autoDeployTrigger,
  afterFirstDeployCommand -> initialDeployHook,
  previewsEnabled / pullRequestPreviewsEnabled -> previews.generation.
Legacy plan names (starter, standard, basic-256mb ...) are reported separately.
Render renamed plans on 26 Aug 2026 and still accepts the old names, so they
are not errors.
"""
import re, urllib.request, yaml, pathlib

REPOS = """celery sidekiq rails-7 rails-6 rails-5 django fastapi flask-hello-world
express-hello-world go-gin-web-server nextjs-hello-world phoenix-hello-world
elixir-hello-world sveltekit remix fastify bun-hello-world openclaw
openhands-render n8n langflow umami pocketbase ruby-cron-job wikijs nocodb
infisical beszel pocket-id fusion slink rss-bridge jekyll strapi metabase ghost
wordpress directus plausible sentry-self-hosted mcp-server-python
mcp-server-typescript""".split()

LEGACY = {"starter", "standard", "pro", "pro_plus", "pro plus", "pro_max",
          "pro max", "pro_ultra", "pro ultra"}

def fetch(repo):
    for branch in ("main", "master"):
        url = f"https://raw.githubusercontent.com/render-examples/{repo}/{branch}/render.yaml"
        try:
            with urllib.request.urlopen(url, timeout=15) as r:
                return r.read().decode()
        except Exception:
            pass
    return None

def services(d):
    out = list(d.get("services") or [])
    for p in d.get("projects") or []:
        for e in p.get("environments") or []:
            out += e.get("services") or []
    return out

def databases(d):
    out = list(d.get("databases") or [])
    for p in d.get("projects") or []:
        for e in p.get("environments") or []:
            out += e.get("databases") or []
    return out

def check(d):
    dep, leg = set(), set()
    for s in services(d):
        if "env" in s: dep.add("env")
        if s.get("type") == "redis": dep.add("type: redis")
        if "autoDeploy" in s: dep.add("autoDeploy")
        if "afterFirstDeployCommand" in s: dep.add("afterFirstDeployCommand")
        if "pullRequestPreviewsEnabled" in s: dep.add("pullRequestPreviewsEnabled")
        if str(s.get("plan", "")) in LEGACY: leg.add(str(s["plan"]))
    if "previewsEnabled" in d: dep.add("previewsEnabled")
    for db in databases(d):
        p = str(db.get("plan", ""))
        if p and not re.match(r"^(free|\d)", p): leg.add(p)
    return sorted(dep), sorted(leg)

def main():
    rows = []
    for repo in REPOS:
        text = fetch(repo)
        if text is None:
            continue
        dep, leg = check(yaml.safe_load(text) or {})
        rows.append((repo, dep, leg))
    n = len(rows)
    lines = ["# Deprecated Blueprint fields in render-examples", "",
             f"{n} repos with a root render.yaml, of {len(REPOS)} checked.", "",
             "| Repo | Deprecated fields | Legacy plan names |", "|---|---|---|"]
    for repo, dep, leg in rows:
        lines.append(f"| {repo} | {', '.join(dep) or '-'} | {', '.join(leg) or '-'} |")
    count = lambda f: sum(f in r[1] for r in rows)
    lines += ["", f"- Any deprecated field: {sum(1 for r in rows if r[1])} of {n}",
              f"- autoDeploy: {count('autoDeploy')}", f"- env: {count('env')}",
              f"- type: redis: {count('type: redis')}",
              f"- Legacy plan names (still accepted): {sum(1 for r in rows if r[2])} of {n}",
              f"- Neither: {sum(1 for r in rows if not r[1] and not r[2])} of {n}"]
    out = pathlib.Path(__file__).parent / "results" / "blueprint-scan.md"
    out.write_text("\n".join(lines) + "\n")
    print(out)

if __name__ == "__main__":
    main()
