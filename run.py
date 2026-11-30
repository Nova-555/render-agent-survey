#!/usr/bin/env python3
"""Ask every engine every question and keep the raw answers.

  python3 run.py check                         one tiny call per engine, to test keys and search
  python3 run.py run                           every engine, every query, every run (skips ones done)
  python3 run.py run --engines openai,gemini   just those engines
  python3 run.py run --queries q01,q02 --runs 1
  python3 run.py status                        what's done and what's missing

Output: results/raw.jsonl, one line per answer. Nothing else is written here.
extract.py and score.py read that file.

Standard library plus PyYAML (already on your Mac, build.py uses it).
"""
import argparse, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.request
from datetime import datetime, timezone
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("PyYAML is missing. Run: python3 -m pip install pyyaml")

ROOT = Path(__file__).resolve().parent
CFG = json.loads((ROOT / "config.json").read_text())
RAW = ROOT / "results" / "raw.jsonl"
URL_RE = re.compile(r"https?://[^\s\)\]\}>\"'`]+")


def load_queries():
    qs = yaml.safe_load((ROOT / "queries.yaml").read_text())["queries"]
    return [q for q in qs if not q.get("retired")]


def done_keys():
    keys = set()
    if RAW.exists():
        for line in RAW.read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if not r.get("error"):
                keys.add((r["query_id"], r["engine"], r["run"]))
    return keys


def post(url, body, headers, timeout):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:600]
        raise RuntimeError(f"HTTP {e.code}: {detail}") from None


def key_for(eng):
    env = eng.get("key_env")
    if not env:
        return None
    k = os.environ.get(env)
    if not k:
        raise RuntimeError(f"{env} is not set. export {env}=\"...\" in this Terminal first.")
    return k


# ---- one function per engine kind. Each returns (answer_text, citations, meta) ----

def ask_openai_responses(eng, prompt):
    key = key_for(eng)
    body = {"model": eng["model"], "input": prompt}
    if eng.get("search"):
        body["tools"] = [{"type": eng.get("search_tool", "web_search")}]
    data = post(eng["url"], body, {"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
                CFG["timeout_seconds"])
    return parse_openai_responses(data)


def parse_openai_responses(data):
    texts, cites, searches = [], [], 0
    for item in data.get("output", []):
        if item.get("type") == "web_search_call":
            searches += 1
        if item.get("type") == "message":
            for part in item.get("content", []):
                if part.get("type") == "output_text":
                    texts.append(part.get("text", ""))
                    for a in part.get("annotations", []) or []:
                        if a.get("type") == "url_citation" and a.get("url"):
                            cites.append({"url": a["url"], "title": a.get("title", "")})
    return "\n".join(texts), cites, {"searches": searches, "usage": data.get("usage")}


def ask_gemini_grounded(eng, prompt):
    key = key_for(eng)
    url = eng["url"].format(model=eng["model"])
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}]}
    if eng.get("search"):
        body["tools"] = [{"google_search": {}}]
    data = post(url, body, {"Content-Type": "application/json", "x-goog-api-key": key}, CFG["timeout_seconds"])
    return parse_gemini(data)


def parse_gemini(data):
    cands = data.get("candidates") or [{}]
    c = cands[0]
    text = "".join(p.get("text", "") for p in (c.get("content") or {}).get("parts", []))
    gm = c.get("groundingMetadata") or {}
    cites = []
    for ch in gm.get("groundingChunks", []) or []:
        w = ch.get("web") or {}
        if w.get("uri"):
            # Gemini returns redirect URIs. The title is usually the source domain,
            # so it is what extract.py uses as the cited domain.
            cites.append({"url": w["uri"], "title": w.get("title", "")})
    return text, cites, {"searches": len(gm.get("webSearchQueries", []) or []),
                         "search_queries": gm.get("webSearchQueries", []),
                         "usage": data.get("usageMetadata")}


def ask_openai_chat(eng, prompt):
    key = key_for(eng)
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    body = {"model": eng["model"], "messages": [{"role": "user", "content": prompt}]}
    data = post(eng["url"], body, headers, CFG["timeout_seconds"])
    text = data["choices"][0]["message"].get("content") or ""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    return text, [], {"searches": 0, "usage": data.get("usage")}


def ask_claude_code(eng, prompt):
    # An empty folder, so no CLAUDE.md or project files shape the answer.
    with tempfile.TemporaryDirectory() as tmp:
        proc = subprocess.run(eng["command"] + [prompt], cwd=tmp, capture_output=True, text=True,
                              timeout=CFG["timeout_seconds"] * 3)
    if proc.returncode != 0 and not proc.stdout.strip():
        raise RuntimeError(f"claude exited {proc.returncode}: {proc.stderr[:600]}")
    return parse_claude_code(proc.stdout)


def parse_claude_code(stdout):
    data = json.loads(stdout)
    if data.get("is_error"):
        raise RuntimeError(f"claude error: {str(data.get('result'))[:600]}")
    text = data.get("result") or ""
    seen, cites = set(), []
    for u in URL_RE.findall(text):
        u = u.rstrip(".,;:")
        if u not in seen:
            seen.add(u)
            cites.append({"url": u, "title": ""})
    return text, cites, {"num_turns": data.get("num_turns"), "cost_usd": data.get("total_cost_usd"),
                         "models": sorted((data.get("modelUsage") or {}).keys())}


ASK = {
    "openai_responses": ask_openai_responses,
    "gemini_grounded": ask_gemini_grounded,
    "openai_chat": ask_openai_chat,
    "claude_code": ask_claude_code,
}


def model_label(eng):
    return eng.get("model") or eng.get("model_label", "")


def append(rec):
    RAW.parent.mkdir(exist_ok=True)
    with RAW.open("a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def cmd_run(a):
    engines = a.engines.split(",") if a.engines else list(CFG["engines"])
    queries = load_queries()
    if a.queries:
        want = set(a.queries.split(","))
        queries = [q for q in queries if q["id"] in want]
    done = done_keys()
    todo = []
    for name in engines:
        if name not in CFG["engines"]:
            sys.exit(f"Unknown engine '{name}'. Known: {', '.join(CFG['engines'])}")
        eng = CFG["engines"][name]
        n = a.runs or eng.get("runs_per_query") or CFG["runs_per_query"]
        for q in queries:
            for r in range(1, n + 1):
                if a.force or (q["id"], name, r) not in done:
                    todo.append((name, q, r))
    print(f"{len(todo)} answers to fetch.")
    for i, (name, q, r) in enumerate(todo, 1):
        eng = CFG["engines"][name]
        rec = {"query_id": q["id"], "engine": name, "model": model_label(eng), "run": r,
               "search": bool(eng.get("search")), "prompt": q["text"],
               "asked_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        t0 = time.time()
        try:
            text, cites, meta = ASK[eng["kind"]](eng, q["text"])
            rec.update(answer=text, citations=cites, meta=meta)
            status = f"{len(cites)} citations"
        except Exception as e:  # keep going; the failed one is retried next run
            rec.update(error=str(e))
            status = f"ERROR {str(e)[:120]}"
        rec["seconds"] = round(time.time() - t0, 1)
        append(rec)
        print(f"[{i}/{len(todo)}] {name} {q['id']} run {r}: {status}")
        time.sleep(CFG.get("pause_seconds", 0))


def cmd_check(a):
    engines = a.engines.split(",") if a.engines else list(CFG["engines"])
    for name in engines:
        eng = CFG["engines"][name]
        try:
            text, cites, meta = ASK[eng["kind"]](eng, "Where can I host a small Python web app? Answer in two sentences.")
            searched = meta.get("searches")
            print(f"OK   {name:7} {model_label(eng)}: {len(text)} chars, {len(cites)} citations, searches={searched}")
            if eng.get("search") and not cites:
                print(f"     warning: {name} is meant to search but returned no citations. Check the search settings.")
        except Exception as e:
            print(f"FAIL {name:7} {e}")


def cmd_status(a):
    done = done_keys()
    queries = load_queries()
    for name, eng in CFG["engines"].items():
        n = eng.get("runs_per_query") or CFG["runs_per_query"]
        want = len(queries) * n
        have = sum(1 for (q, e, r) in done if e == name and r <= n)
        print(f"{name:7} {have}/{want}")


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--engines")
    r.add_argument("--queries")
    r.add_argument("--runs", type=int)
    r.add_argument("--force", action="store_true")
    c = sub.add_parser("check")
    c.add_argument("--engines")
    sub.add_parser("status")
    a = p.parse_args()
    {"run": cmd_run, "check": cmd_check, "status": cmd_status}[a.cmd](a)


if __name__ == "__main__":
    main()
