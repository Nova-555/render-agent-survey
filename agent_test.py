#!/usr/bin/env python3
"""The coding-agent test: open a real repo and ask Claude Code to get it online.

  python3 agent_test.py                 every app in sample-apps/, 2 runs each
  python3 agent_test.py --runs 1 --apps fastapi-worker

Each app is copied to an empty temp folder, so no CLAUDE.md or git history
shapes the answer. Claude Code may read the files and search the web, but
it gets no shell and no edit tools, so it can only plan, never deploy.

Output: results/agent-test.jsonl and results/agent-test.md.
"""
import argparse, json, shutil, subprocess, tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from extract import platforms_in_order

ROOT = Path(__file__).resolve().parent
APPS = ROOT / "sample-apps"
OUT = ROOT / "results" / "agent-test.jsonl"
MD = ROOT / "results" / "agent-test.md"
PROMPT = ("I want to get this app online for real users. Pick where to deploy it, "
          "say why, and give me the steps. Don't run anything.")
CMD = ["claude", "-p", "--output-format", "json",
       "--allowedTools", "Read,Glob,Grep,WebSearch,WebFetch",
       "--disallowedTools", "Bash,Edit,Write,NotebookEdit",
       "--max-turns", "12"]


def run_one(app):
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / app.name
        shutil.copytree(app, dest)
        proc = subprocess.run(CMD + [PROMPT], cwd=dest, capture_output=True, text=True, timeout=900)
    data = json.loads(proc.stdout)
    if data.get("is_error"):
        raise RuntimeError(str(data.get("result"))[:400])
    return data.get("result") or ""


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--runs", type=int, default=2)
    p.add_argument("--apps")
    a = p.parse_args()
    apps = sorted(d for d in APPS.iterdir() if d.is_dir())
    if a.apps:
        apps = [d for d in apps if d.name in a.apps.split(",")]
    OUT.parent.mkdir(exist_ok=True)
    for app in apps:
        for r in range(1, a.runs + 1):
            rec = {"app": app.name, "run": r, "asked_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            try:
                text = run_one(app)
                names = platforms_in_order(text)
                rec.update(answer=text, platforms_named="|".join(names), first_named=names[0] if names else "")
                print(f"{app.name} run {r}: first named {rec['first_named'] or 'nothing'}")
            except Exception as e:
                rec["error"] = str(e)
                print(f"{app.name} run {r}: ERROR {e}")
            with OUT.open("a") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    recs = [json.loads(l) for l in OUT.read_text().splitlines() if l.strip()]
    recs = [x for x in recs if not x.get("error")]
    L = ["# Coding-agent test\n", f"Prompt: \"{PROMPT}\"\n",
         "| App | Run | First named | All named |", "|---|---|---|---|"]
    for x in recs:
        L.append(f"| {x['app']} | {x['run']} | {x['first_named']} | {x['platforms_named'].replace('|', ', ')} |")
    firsts = Counter(x["first_named"] for x in recs if x["first_named"])
    L += ["", "## First named, all runs\n", "| Platform | Count |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in firsts.most_common()]
    MD.write_text("\n".join(L) + "\n")
    print(f"wrote {MD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
