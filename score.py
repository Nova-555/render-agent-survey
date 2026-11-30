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
FACTS = ROOT / "results" / "claims-facts.csv"
OUT = ROOT / "results" / "summary.md"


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
    # Accuracy comes from the facts sample when it exists, else the full sheet.
    src = FACTS if FACTS.exists() else CLAIMS
    claims = list(csv.DictReader(src.open(newline=""))) if src.exists() else []

    engines = sorted({r["engine"] for r in rows})
    models = {r["engine"]: r["model"] for r in rows}
    dates = sorted(r["asked_at"][:10] for r in rows if r["asked_at"])
    neutral = lambda r: not queries.get(r["query_id"], {}).get("names_render")

    L = []
    L.append("# Where Render shows up in AI answers\n")
    L.append(f"Answers collected {dates[0]} to {dates[-1]}. {len(rows)} answers across "
             f"{len(engines)} engines and {len(queries)} questions.\n")
    L.append("Engines: " + "; ".join(f"**{e}** ({models[e]})" for e in engines) + ".\n")
    L.append("\"Render named\" is the headline measure. \"Named first\" is the first platform the answer "
             "names, skipping any platform the question itself names. It is a proxy for the recommendation: "
             "in a hand-checked sample of 40 answers (results/proxy-check.md), it matched the answer's one "
             "clear pick in 20 of 22 answers that made one, and the other 18 answers made no single pick. "
             "Engines without search answer from training data only.\n")

    # ---- headline -------------------------------------------------------
    L.append("## Headline, per engine\n")
    L.append("Ranges are 95% confidence intervals. With 37 to 111 neutral answers per engine, treat differences inside overlapping ranges as noise.\n")
    L.append("| Engine | Answers | Render named | 95% range | Render named first | 95% range | Avg position when named | Answers citing render.com | render.com share of cited domains | Wrong or outdated Render claims |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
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
        # "n/a" marks a sentence that names Render but makes no checkable claim.
        reviewed = [c for c in ec if c["verdict"].strip().lower() in ("correct", "wrong", "outdated", "unclear")]
        bad = [c for c in reviewed if c["verdict"].strip().lower() in ("wrong", "outdated")]
        pending = [c for c in ec if not c["verdict"].strip()]
        claim_cell = (f"{len(bad)} of {len(reviewed)} checked claims" + (f", {len(pending)} unchecked" if pending else "")
                      if reviewed else f"{len(ec)} to check")
        avg = f"{(sum(pos) / len(pos)):.1f}" if pos else "n/a"
        L.append(f"| {e} | {len(er)} | {pct(len(named), len(nr))} | {wilson(len(named), len(nr))} | "
                 f"{pct(len(first), len(nr))} | {wilson(len(first), len(nr))} | {avg} | "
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
    L.append("Counts every answer, so Gemini's three runs count three times. Read it as who leads, not as a share.\n")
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
