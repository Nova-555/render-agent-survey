#!/usr/bin/env python3
"""Count it up.

  python3 score.py

Reads results/answers.csv and results/claims-facts.csv and writes
results/summary.md.

The headline is one answer per question from each frontier engine (OpenAI,
Gemini, Claude Code): run 1 of each. Gemini answered every question three
times; its runs 2 and 3 are reported as a stability check, not added to the
headline. Qwen, a small local model with no web search, is reported on its
own as a baseline.

Queries marked names_render in queries.yaml are left out of mention and
first-named rates, because naming Render in the question guarantees it in
the answer. They still count for citations and accuracy.
"""
import csv
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
ANS = ROOT / "results" / "answers.csv"
FACTS = ROOT / "results" / "claims-facts.csv"
CLAIMS = ROOT / "results" / "claims-review.csv"
OUT = ROOT / "results" / "summary.md"

HEADLINE = ["openai", "gemini", "claude"]
BASELINE = ["qwen"]
PRIMARY_RUN = "1"


def pct(a, b):
    return f"{100 * a / b:.0f}%" if b else "n/a"


def wilson(k, n, z=1.96):
    """95% Wilson interval, as whole percentages. Small samples need a range, not a point."""
    if not n:
        return "n/a"
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return f"{100 * max(0, c - h):.0f}-{100 * min(1, c + h):.0f}%"


def truthy(v):
    return str(v).lower() == "true"


def main():
    queries = {q["id"]: q for q in yaml.safe_load((ROOT / "queries.yaml").read_text())["queries"]}
    rows = list(csv.DictReader(ANS.open(newline="")))
    if not rows:
        raise SystemExit("answers.csv is empty. Run extract.py first.")
    src = FACTS if FACTS.exists() else CLAIMS
    claims = list(csv.DictReader(src.open(newline=""))) if src.exists() else []

    neutral = lambda r: not queries.get(r["query_id"], {}).get("names_render")
    primary = [r for r in rows if str(r["run"]) == PRIMARY_RUN]
    engines_present = sorted({r["engine"] for r in rows})
    head = [e for e in HEADLINE if e in engines_present] or engines_present
    base = [e for e in BASELINE if e in engines_present]
    models = {r["engine"]: r["model"] for r in rows}
    dates = sorted(r["asked_at"][:10] for r in rows if r["asked_at"])

    def engine_row(e, rs):
        nr = [r for r in rs if neutral(r)]
        named = sum(truthy(r["render_named"]) for r in nr)
        first = sum(r["first_named"] == "Render" for r in nr)
        pos = [int(r["render_position"]) for r in rs if r["render_position"]]
        avg = f"{sum(pos) / len(pos):.1f}" if pos else "n/a"
        cited = sum(truthy(r["render_cited"]) for r in rs)
        all_doms = sum(int(r["n_citations"] or 0) for r in rs)
        keys = {(r["query_id"], str(r["run"])) for r in rs}
        ec = [c for c in claims if c["engine"] == e and (c["query_id"], str(c["run"])) in keys]
        checked = [c for c in ec if c["verdict"].strip().lower() in ("correct", "wrong", "outdated", "unclear")]
        bad = [c for c in checked if c["verdict"].strip().lower() in ("wrong", "outdated")]
        claim_cell = f"{len(bad)} of {len(checked)}" if checked else "none checked"
        return (f"| {e} | {len(rs)} | {pct(named, len(nr))} | {wilson(named, len(nr))} | "
                f"{pct(first, len(nr))} | {wilson(first, len(nr))} | {avg} | {pct(cited, len(rs))} | "
                f"{pct(cited, all_doms)} | {claim_cell} |")

    HDR = ["| Engine | Answers | Render named | 95% range | Named first | 95% range | Avg position when named | Answers citing render.com | render.com share of cited domains | Wrong or outdated Render claims |",
           "|---|---|---|---|---|---|---|---|---|---|"]

    L = ["# Where Render shows up in AI answers\n"]
    L.append(f"Answers collected {dates[0]}" + (f" to {dates[-1]}" if dates[-1] != dates[0] else "") +
             f". {len(queries)} questions. Headline: one answer per question from "
             + ", ".join(f"**{e}** ({models[e]})" for e in head) + ".\n")
    L.append("\"Render named\" is the headline measure. \"Named first\" is the first platform the answer "
             "names, skipping any platform the question itself names. It is a proxy for the recommendation: "
             "in a hand-checked sample of 40 answers (results/proxy-check.md), it matched the answer's one "
             "clear pick in 20 of 22 answers that made one, and the other 18 answers made no single pick.\n")
    L.append("Ranges are 95% confidence intervals. Rates are over the questions that don't name Render "
             f"({sum(neutral({'query_id': q}) for q in queries)} of {len(queries)}). Treat differences inside "
             "overlapping ranges as noise.\n")

    # ---- headline -------------------------------------------------------
    L.append("## Headline: frontier engines, one answer per question\n")
    L += HDR
    for e in head:
        L.append(engine_row(e, [r for r in primary if r["engine"] == e]))
    L.append("")

    # ---- stability ------------------------------------------------------
    multi = [e for e in head if len({r["run"] for r in rows if r["engine"] == e}) > 1]
    if multi:
        L.append("## Stability: repeat runs\n")
        L.append("Answers vary between runs, so these engines answered every question more than once. "
                 "Only run 1 counts in the headline.\n")
        L.append("| Engine | Run | Render named | Named first |")
        L.append("|---|---|---|---|")
        for e in multi:
            for run in sorted({r["run"] for r in rows if r["engine"] == e}):
                nr = [r for r in rows if r["engine"] == e and r["run"] == run and neutral(r)]
                L.append(f"| {e} | {run} | {sum(truthy(r['render_named']) for r in nr)} of {len(nr)} | "
                         f"{sum(r['first_named'] == 'Render' for r in nr)} of {len(nr)} |")
        L.append("")

    # ---- baseline -------------------------------------------------------
    if base:
        L.append("## Baseline: a small open model with no web search\n")
        L.append("Reported for contrast, not in the headline. Developers mostly ask frontier assistants, "
                 "and this model answers from training data alone.\n")
        L += HDR
        for e in base:
            L.append(engine_row(e, [r for r in primary if r["engine"] == e]))
        L.append("")

    hp = [r for r in primary if r["engine"] in head]

    # ---- by bucket ------------------------------------------------------
    L.append("## Render named, by question bucket (headline engines)\n")
    buckets = sorted({q["bucket"] for q in queries.values()})
    L.append("| Bucket | " + " | ".join(head) + " |")
    L.append("|---|" + "---|" * len(head))
    for b in buckets:
        cells = []
        for e in head:
            br = [r for r in hp if r["engine"] == e and neutral(r)
                  and queries.get(r["query_id"], {}).get("bucket") == b]
            cells.append(f"{sum(truthy(r['render_named']) for r in br)} of {len(br)}")
        L.append(f"| {b} | " + " | ".join(cells) + " |")
    L.append("")

    # ---- named first instead --------------------------------------------
    L.append("## Named first instead of Render (headline engines, neutral questions)\n")
    firsts = Counter(r["first_named"] for r in hp if neutral(r) and r["first_named"] and r["first_named"] != "Render")
    L.append("| Platform | Answers where it was named first |")
    L.append("|---|---|")
    for p, n in firsts.most_common(12):
        L.append(f"| {p} | {n} |")
    L.append("")

    # ---- gap map: cited instead -----------------------------------------
    L.append("## Most-cited domains where Render was not named (headline engines)\n")
    doms = Counter()
    for r in hp:
        if not truthy(r["render_named"]) and r["cited_domains"]:
            doms.update(r["cited_domains"].split("|"))
    L.append("| Domain | Answers citing it |")
    L.append("|---|---|")
    for d, n in doms.most_common(15):
        L.append(f"| {d} | {n} |")
    L.append("")

    # ---- per question ---------------------------------------------------
    L.append("## Per question (headline engines)\n")
    L.append("Sorted by how rarely Render is named. The top of this table is the start of the backlog.\n")
    byq = defaultdict(dict)
    for r in hp:
        byq[r["query_id"]][r["engine"]] = r
    table = []
    for qid, by in byq.items():
        q = queries.get(qid, {})
        n = sum(truthy(r["render_named"]) for r in by.values())
        table.append((n, qid, q.get("bucket", ""), q.get("text", ""),
                      " / ".join(by[e]["first_named"] or "none" for e in head if e in by),
                      bool(q.get("names_render")), len(by)))
    table.sort()
    L.append("| Query | Bucket | Question | Render named | First named (" + " / ".join(head) + ") |")
    L.append("|---|---|---|---|---|")
    for n, qid, b, text, firsts_s, nr, tot in table:
        flag = " (names Render)" if nr else ""
        L.append(f"| {qid} | {b} | {text}{flag} | {n} of {tot} | {firsts_s} |")
    L.append("")

    OUT.write_text("\n".join(L))
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
