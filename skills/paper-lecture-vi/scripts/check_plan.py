"""Check a hand-written S2 plan against the request schema (outline v1) before running the lecture job.
  cd backend && uv run python ../.claude/skills/paper-lecture-vi/scripts/check_plan.py ARXIV_ID DIR/plan.json"""
import json, sqlite3, sys, jsonschema
from collections import Counter
from paper_tutor.lecture.plan.stage import s2_request
from paper_tutor.rt15.schema import PaperAnalysis
from pathlib import Path
D = Path(__file__).resolve().parents[4] / "data" / f"robot_{sys.argv[1]}"
PLAN = sys.argv[2]
c = sqlite3.connect(f"{D}/paper_tutor.db")
rd = lambda k: json.load(open(f"{D}/" + c.execute("select path from artifacts where kind=? and status='valid' order by created_at desc", (k,)).fetchone()[0]))
a = PaperAnalysis.model_validate(rd("analysis"))
req = s2_request(a, rd("blocks"), rd("index"), "quick", model="x", effort="x", outline="v1")
errs = list(jsonschema.Draft202012Validator(req.json_schema).iter_errors(json.load(open(PLAN))))
print("S2 SCHEMA", "ok" if not errs else "")
for m, n in Counter((list(e.absolute_path)[-1:] and str(list(e.absolute_path)[-1]), e.message[:150]) for e in errs).most_common(30): print(n, m)
