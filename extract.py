#!/usr/bin/env python3
"""Turn raw answers into rows you can count.

  python3 extract.py

Reads results/raw.jsonl and writes:
  results/answers.csv        one row per answer: platforms named in order,
                             whether Render appears, where, and what was cited
  results/claims-review.csv  every sentence that says something about Render,
                             with an empty verdict column for you to fill in

Platform detection is a fixed list of names (PLATFORMS below), not a model,
so every count can be checked by hand. "First named" is a proxy for
"recommended first". Say so wherever the number is used.

Re-running keeps any verdicts already typed into claims-review.csv.
"""
import csv, json, re
from collections import OrderedDict
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "results" / "raw.jsonl"
ANS = ROOT / "results" / "answers.csv"
CLAIMS = ROOT / "results" / "claims-review.csv"

# name -> (category, regex). Case-sensitive on purpose: "Render" the company,
# not "render" the verb. Add to this list when an answer names something new.
PLATFORMS = OrderedDict([
    ("Render",        ("paas", r"\bRender\b(?!ing|ed|s\b)|render\.com")),
    ("Railway",       ("paas", r"\bRailway\b|railway\.(?:app|com)")),
    ("Fly.io",        ("paas", r"\b[Ff]ly\.io\b|\bFly Machines\b")),
    ("Heroku",        ("paas", r"\bHeroku\b")),
    ("Vercel",        ("paas", r"\bVercel\b")),
    ("Netlify",       ("paas", r"\bNetlify\b")),
    ("DigitalOcean",  ("paas", r"\bDigital ?Ocean\b")),
    ("Koyeb",         ("paas", r"\bKoyeb\b")),
    ("Northflank",    ("paas", r"\bNorthflank\b")),
    ("Coolify",       ("paas", r"\bCoolify\b")),
    ("Porter",        ("paas", r"\bPorter\b")),
    ("Zeabur",        ("paas", r"\bZeabur\b")),
    ("Sevalla",       ("paas", r"\bSevalla\b")),
    ("Replit",        ("paas", r"\bReplit\b")),
    ("PythonAnywhere",("paas", r"\bPythonAnywhere\b")),
    ("Deno Deploy",   ("paas", r"\bDeno Deploy\b")),
    ("Dokku",         ("self-host", r"\bDokku\b")),
    ("Kamal",         ("self-host", r"\bKamal\b")),
    ("Hetzner",       ("self-host", r"\bHetzner\b")),
    ("AWS",           ("hyperscaler", r"\bAWS\b|Amazon Web Services|Elastic Beanstalk|App Runner|\bLambda\b|\bECS\b|\bFargate\b")),
    ("Google Cloud",  ("hyperscaler", r"Google Cloud|\bGCP\b|Cloud Run|App Engine")),
    ("Azure",         ("hyperscaler", r"\bAzure\b")),
    ("Cloudflare",    ("edge", r"\bCloudflare\b")),
    ("Supabase",      ("database", r"\bSupabase\b")),
    ("Neon",          ("database", r"\bNeon\b")),
    ("Modal",         ("ai-infra", r"\bModal\b")),
    ("E2B",           ("ai-infra", r"\bE2B\b")),
    ("Daytona",       ("ai-infra", r"\bDaytona\b")),
    ("Temporal",      ("workflows", r"\bTemporal\b")),
    ("Inngest",       ("workflows", r"\bInngest\b")),
    ("Trigger.dev",   ("workflows", r"\bTrigger\.dev\b")),
])
COMPILED = {k: re.compile(v[1]) for k, v in PLATFORMS.items()}

DOMAIN_TO_PLATFORM = {
    "render.com": "Render", "railway.com": "Railway", "railway.app": "Railway", "fly.io": "Fly.io",
    "heroku.com": "Heroku", "vercel.com": "Vercel", "netlify.com": "Netlify",
    "digitalocean.com": "DigitalOcean", "koyeb.com": "Koyeb", "northflank.com": "Northflank",
    "coolify.io": "Coolify", "aws.amazon.com": "AWS", "cloud.google.com": "Google Cloud",
    "azure.microsoft.com": "Azure", "learn.microsoft.com": "Azure", "cloudflare.com": "Cloudflare",
    "supabase.com": "Supabase", "neon.tech": "Neon", "neon.com": "Neon", "modal.com": "Modal",
    "e2b.dev": "E2B", "daytona.io": "Daytona", "temporal.io": "Temporal", "inngest.com": "Inngest",
    "trigger.dev": "Trigger.dev",
}
REDIRECT_HOSTS = {"vertexaisearch.cloud.google.com"}


def domain(c):
    host = (urlparse(c.get("url", "")).hostname or "").lower()
    if host in REDIRECT_HOSTS or not host:
        # Gemini grounding: the title carries the source domain.
        host = (c.get("title") or "").strip().lower()
    host = host.removeprefix("www.")
    # Collapse docs.x.com, community.x.com etc. to x.com for counting.
    parts = host.split(".")
    if len(parts) > 2 and not host.endswith((".co.uk", ".com.au")):
        host = ".".join(parts[-2:])
    return host


def platforms_in_order(text):
    hits = []
    for name, rx in COMPILED.items():
        m = rx.search(text or "")
        if m:
            hits.append((m.start(), name))
    return [n for _, n in sorted(hits)]


SENT_RE = re.compile(r"(?<=[.!?])\s+|\n+")


def render_sentences(text):
    out = []
    for s in SENT_RE.split(text or ""):
        s = s.strip(" -*#>\t")
        if s and COMPILED["Render"].search(s):
            out.append(s[:500])
    return out


def main():
    if not RAW.exists():
        raise SystemExit("No results/raw.jsonl yet. Run run.py first.")
    rows, claim_rows = [], []
    latest = {}
    for line in RAW.read_text().splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("error"):
            continue
        latest[(r["query_id"], r["engine"], r["run"])] = r  # a later re-run replaces an earlier one
    for (qid, eng, run), r in sorted(latest.items()):
        names = platforms_in_order(r.get("answer", ""))
        doms = []
        for c in r.get("citations", []):
            d = domain(c)
            if d and d not in doms:
                doms.append(d)
        cited_platforms = sorted({DOMAIN_TO_PLATFORM[d] for d in doms if d in DOMAIN_TO_PLATFORM})
        rows.append({
            "query_id": qid, "engine": eng, "model": r.get("model", ""), "run": run,
            "search": r.get("search"), "asked_at": r.get("asked_at", ""),
            "platforms_named": "|".join(names),
            "first_named": names[0] if names else "",
            "render_named": "Render" in names,
            "render_position": names.index("Render") + 1 if "Render" in names else "",
            "n_platforms": len(names),
            "cited_domains": "|".join(doms),
            "n_citations": len(doms),
            "render_cited": "render.com" in doms,
            "cited_platforms": "|".join(cited_platforms),
        })
        for i, s in enumerate(render_sentences(r.get("answer", "")), 1):
            claim_rows.append({"key": f"{qid}|{eng}|{run}|{i}", "query_id": qid, "engine": eng,
                               "run": run, "sentence": s, "verdict": "", "note": ""})

    ANS.parent.mkdir(exist_ok=True)
    with ANS.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["query_id"])
        w.writeheader()
        w.writerows(rows)

    # Keep verdicts already typed in.
    old = {}
    if CLAIMS.exists():
        with CLAIMS.open(newline="") as f:
            for r in csv.DictReader(f):
                old[r["key"]] = r
    for r in claim_rows:
        if r["key"] in old and old[r["key"]].get("sentence") == r["sentence"]:
            r["verdict"] = old[r["key"]].get("verdict", "")
            r["note"] = old[r["key"]].get("note", "")
    with CLAIMS.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["key", "query_id", "engine", "run", "sentence", "verdict", "note"])
        w.writeheader()
        w.writerows(claim_rows)
    print(f"{len(rows)} answers -> {ANS.relative_to(ROOT)}")
    print(f"{len(claim_rows)} Render sentences -> {CLAIMS.relative_to(ROOT)}")
    print("Verdicts: correct, wrong, outdated or unclear. Check each against render.com/docs.")


if __name__ == "__main__":
    main()
