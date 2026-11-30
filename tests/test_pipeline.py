"""Offline checks for the parsers and the counting. No network, no keys.

  python3 -m unittest discover tests
"""
import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import extract, run  # noqa: E402

OPENAI = {"output": [
    {"type": "web_search_call", "status": "completed"},
    {"type": "message", "content": [{"type": "output_text",
     "text": "Railway and Render both run FastAPI with Postgres. Render offers managed Postgres.",
     "annotations": [{"type": "url_citation", "url": "https://render.com/docs/deploy-fastapi", "title": "Deploy FastAPI"},
                     {"type": "url_citation", "url": "https://docs.railway.com/guides/fastapi", "title": "FastAPI"}]}]}]}
GEMINI = {"candidates": [{"content": {"parts": [{"text": "Fly.io or Heroku work well. Rendering is fast."}]},
          "groundingMetadata": {"webSearchQueries": ["fastapi hosting"], "groundingChunks": [
              {"web": {"uri": "https://vertexaisearch.cloud.google.com/grounding-api-redirect/abc", "title": "fly.io"}}]}}]}
CLAUDE = json.dumps({"is_error": False, "num_turns": 3, "total_cost_usd": 0.0,
                     "result": "Use Render (https://render.com/docs/cronjobs). Or AWS Lambda."})


class Parsers(unittest.TestCase):
    def test_openai(self):
        text, cites, meta = run.parse_openai_responses(OPENAI)
        self.assertIn("Render", text)
        self.assertEqual(len(cites), 2)
        self.assertEqual(meta["searches"], 1)

    def test_gemini_uses_title_for_domain(self):
        text, cites, meta = run.parse_gemini(GEMINI)
        self.assertEqual(extract.domain(cites[0]), "fly.io")

    def test_claude(self):
        text, cites, meta = run.parse_claude_code(CLAUDE)
        self.assertEqual(cites[0]["url"], "https://render.com/docs/cronjobs")

    def test_platform_order_and_verb(self):
        self.assertEqual(extract.platforms_in_order("Railway and Render both"), ["Railway", "Render"])
        self.assertEqual(extract.platforms_in_order("Rendering is fast. render the page."), [])
        self.assertEqual(extract.platforms_in_order("Try Cloud Run or fly.io"), ["Google Cloud", "Fly.io"])
        self.assertEqual(extract.platforms_in_order("pull jobs from AWS SQS, then Railway"), ["Railway"])

    def test_domain_collapse(self):
        self.assertEqual(extract.domain({"url": "https://docs.railway.com/x"}), "railway.com")
        self.assertEqual(extract.domain({"url": "https://www.render.com/docs"}), "render.com")
        self.assertEqual(extract.domain({"url": "http://127.0.0.1:5000/api"}), "")


class EndToEnd(unittest.TestCase):
    def test_extract_and_score(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            for f in ["extract.py", "score.py", "run.py", "queries.yaml", "config.json"]:
                shutil.copy(ROOT / f, t / f)
            (t / "results").mkdir()
            recs = []
            for eng, data, parse in [("openai", OPENAI, run.parse_openai_responses),
                                     ("gemini", GEMINI, run.parse_gemini)]:
                text, cites, meta = parse(data)
                recs.append({"query_id": "q01", "engine": eng, "model": "m", "run": 1, "search": True,
                             "prompt": "x", "asked_at": "2026-11-27T00:00:00+00:00",
                             "answer": text, "citations": cites, "meta": meta})
            recs.append({"query_id": "q02", "engine": "gemini", "run": 1, "error": "HTTP 500"})
            (t / "results" / "raw.jsonl").write_text("\n".join(json.dumps(r) for r in recs) + "\n")
            subprocess.run([sys.executable, "extract.py"], cwd=t, check=True, capture_output=True)
            subprocess.run([sys.executable, "score.py"], cwd=t, check=True, capture_output=True)
            summary = (t / "results" / "summary.md").read_text()
            self.assertIn("| openai | 1 | 100% | 21-100% | 0% |", summary)   # Render named, Railway first
            self.assertIn("| gemini | 1 | 0% | 0-79% | 0% |", summary)     # errored q02 ignored
            claims = (t / "results" / "claims-review.csv").read_text()
            self.assertIn("Render offers managed Postgres", claims)

    def test_platform_in_question_is_not_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            for f in ["extract.py", "score.py", "run.py", "queries.yaml", "config.json"]:
                shutil.copy(ROOT / f, t / f)
            (t / "results").mkdir()
            rec = {"query_id": "q21", "engine": "openai", "model": "m", "run": 1, "search": True,
                   "prompt": "What's the best Heroku alternative in 2026?", "asked_at": "2026-11-27T00:00:00+00:00",
                   "answer": "Heroku users usually move to Render, then Railway.", "citations": [], "meta": {}}
            (t / "results" / "raw.jsonl").write_text(json.dumps(rec) + "\n")
            subprocess.run([sys.executable, "extract.py"], cwd=t, check=True, capture_output=True)
            import csv as _csv
            row = next(_csv.DictReader((t / "results" / "answers.csv").open()))
            self.assertEqual(row["first_named"], "Render")


if __name__ == "__main__":
    unittest.main()
