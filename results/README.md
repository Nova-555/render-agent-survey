# What's in results/

All answers were collected on 27 November 2026. Fact checks were done on
27 and 28 November 2026 against render.com.

| File | What it is |
|---|---|
| `raw.jsonl` | Every answer, one per line: question, engine, model, run, full text, citations. The source for everything else. |
| `answers.csv` | One row per answer: platforms named in order, whether Render was named and where, what was cited. Made by extract.py. |
| `summary.md` | The headline (first run of OpenAI, Gemini and Claude Code), Gemini's repeat runs as a stability check, Qwen as a baseline, the gap map and the per-question table. Made by score.py. |
| `claims-facts.csv` | Every sentence that makes a checkable claim about Render, with a verdict, a source and a note saying which check pass set it. |
| `claims-flagged.md` | The claims from claims-facts.csv marked wrong, outdated or unclear, in readable form. |
| `claims-review.csv` | Every sentence that mentions Render at all, unreviewed. Kept for completeness; the review sample is claims-facts.csv. |
| `agent-test.jsonl` | Claude Code's full answers for the five sample apps, two runs each. |
| `agent-test.md` | Which platform Claude Code picked for each app. |
| `agent-test-claims.md` | Every Render instruction in those answers, checked against Render's docs. |
| `proxy-check.md` | A hand check of whether "named first" matches the answer's actual pick. |
