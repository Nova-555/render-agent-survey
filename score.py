#!/usr/bin/env python3
"""Count it up.

  python3 score.py

Reads results/answers.csv and results/claims-review.csv and writes
results/summary.md: the four headline numbers per engine, the same by
question bucket, who gets named first instead, who gets cited instead, and
a per-question table that is the raw material for the content backlog.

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
CLAIMS = ROOT / "results" / "claims-review.csv"
OUT = ROOT / "results" / "summary.md"


def pct(a, b):
    return f"{100 * a / b:.0f}%" if b else "n/a"


def truthy(v):
    return str(v).lower() == "true"


def main():
    queries = {q["id"]: q for q in yaml.safe_load((ROOT / "queries.yaml").read_text())["queries"]}
    rows = list(csv.DictReader(ANS.open(newline="")))
    if not rows:
        raise SystemExit("answers.csv is empty. Run extract.py first.")
    claims = list(csv.DictReader(CLAIMS.open(newline=""))) if CLAIMS.exists() else []

    engines = sorted({r["engine"] for r in rows})
    models = {r["engine"]: r["model"] for r in rows}
    dates = sorted(r["asked_at"][:10] for r in rows if r["asked_at"])
    neutral = lambda r: not queries.get(r["query_id"], {}).get("names_render")

    L = []
    L.append("# Where Render shows up in AI answers\n")
    L.append(f"Answers collected {dates[0]} to {dates[-1]}. {len(rows)} answers across "
             f"{len(engines)} engines and {len(queries)} questions.\n")
    L.append("Engines: " + "; ".join(f"**{e}** ({models[e]})" for e in engines) + ".\n")
    L.append("\"First named\" means the first platform the answer names. It's a proxy for "
             "the recommendation, not a reading of intent. Engines without search answer from "
             "training data only.\n")

    # ---- headline -------------------------------------------------------
    L.append("## Headline, per engine\n")
    L.append("| Engine | Answers | Render named | Render named first | Avg position when named | Answers citing render.com | render.com share of cited domains | Wrong or outdated Render claims |")
    L.append("|---|---|---|---|---|---|---|---|")
    for e in engines:
        er = [r for r in rows if r["engine"] == e]
        nr = [r for r in er if neutral(r)]
        named = [r for r in nr if truthy(r["render_named"])]
        first = [r for r in nr if r["first_named"] == "Render"]
        pos = [int(r["render_position"]) for r in er if r["render_position"]]
        cited = [r for r in er if truthy(r["render_cited"])]
        all_doms = sum(int(r["n_citations"] or 0) for r in er)
        render_doms = sum(1 for r in er if truthy(r["render_cited"]))
        ec = [c for c in claims if c["engine"] == e]
        reviewed = [c for c in ec if c["verdict"].strip()]
        bad = [c for c in reviewed if c["verdict"].strip().lower() in ("wrong", "outdated")]
        claim_cell = f"{len(bad)} of {len(reviewed)} reviewed" if reviewed else f"{len(ec)} to review"
        L.append(f"| {e} | {len(er)} | {pct(len(named), len(nr))} | {pct(len(first), len(nr))} | "
                 f"{(sum(pos) / len(pos)):.1f} | {pct(len(cited), len(er))} | {pct(render_doms, all_doms)} | {claim_cell} |"
                 if pos else
                 f"| {e} | {len(er)} | {pct(len(named), len(nr))} | {pct(len(first), len(nr))} | n/a | "
                 f"{pct(len(cited), len(er))} | {pct(render_doms, all_doms)} | {claim_cell} |")
    L.append("")

    # ---- by bucket ------------------------------------------------------
    L.append("## Render named, by question bucket\n")
    buckets = sorted({q["bucket"] for q in queries.values()})
    L.append("| Bucket | " + " | ".join(engines) + " |")
    L.append("|---|" + "---|" * len(engines))
    for b in buckets:
        cells = []
        for e in engines:
            br = [r for r in rows if r["engine"] == e and neutral(r)
                  and queries.get(r["query_id"], {}).get("bucket") == b]
            cells.append(pct(sum(truthy(r["render_named"]) for r in br), len(br)))
        L.append(f"| {b} | " + " | ".join(cells) + " |")
    L.append("")

    # ---- who is named first instead -------------------------------------
    L.append("## Named first instead of Render (neutral questions)\n")
    firsts = Counter(r["first_named"] for r in rows if neutral(r) and r["first_named"]
                     and r["first_named"] != "Render")
    L.append("| Platform | Times named first |")
    L.append("|---|---|")
    for p, n in firsts.most_common(12):
        L.append(f"| {p} | {n} |")
    L.append("")

    # ---- who is cited instead -------------------------------------------
    L.append("## Most-cited domains where Render was not named\n")
    L.append("This is the gap map: the pages answer engines lean on for questions Render "
             "could own.\n")
    doms = Counter()
    for r in rows:
        if not truthy(r["render_named"]) and r["cited_domains"]:
            doms.update(r["cited_domains"].split("|"))
    L.append("| Domain | Answers citing it |")
    L.append("|---|---|")
    for d, n in doms.most_common(15):
        L.append(f"| {d} | {n} |")
    L.append("")

    # ---- per question ---------------------------------------------------
    L.append("## Per question\n")
    L.append("Sorted by how rarely Render is named. The top of this table is the start of the backlog.\n")
    by_q = defaultdict(list)
    for r in rows:
        by_q[r["query_id"]].append(r)
    table = []
    for qid, rs in by_q.items():
        q = queries.get(qid, {})
        rate = sum(truthy(r["render_named"]) for r in rs) / len(rs)
        f = Counter(r["first_named"] for r in rs if r["first_named"]).most_common(1)
        cd = Counter()
        for r in rs:
            if r["cited_domains"]:
                cd.update(r["cited_domains"].split("|"))
        table.append((rate, qid, q.get("bucket", ""), q.get("text", ""), f[0][0] if f else "",
                      ", ".join(d for d, _ in cd.most_common(3)), bool(q.get("names_render"))))
    table.sort()
    L.append("| Query | Bucket | Question | Render named | Usually first | Top cited |")
    L.append("|---|---|---|---|---|---|")
    for rate, qid, b, text, first, top, nr in table:
        flag = " (names Render)" if nr else ""
        L.append(f"| {qid} | {b} | {text}{flag} | {rate * 100:.0f}% | {first} | {top} |")
    L.append("")

    OUT.write_text("\n".join(L))
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
