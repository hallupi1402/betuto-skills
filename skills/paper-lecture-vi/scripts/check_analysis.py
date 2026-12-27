"""Check a hand-written S1 analysis before running the job: request schema, then the product's analysis checks.
  cd backend && uv run python ../.claude/skills/paper-lecture-vi/scripts/check_analysis.py ARXIV_ID DIR/analysis.json"""
import json, sqlite3, sys, jsonschema
from collections import Counter
from paper_tutor.analysis.stage import meta, parse_s1, s1_request
from paper_tutor.extraction.blocks import context_text
from paper_tutor.rt15 import checks
from pathlib import Path
D = Path(__file__).resolve().parents[4] / "data" / f"robot_{sys.argv[1]}"
F = sys.argv[2]
c = sqlite3.connect(f"{D}/paper_tutor.db")
rd = lambda k: json.load(open(f"{D}/" + c.execute("select path from artifacts where kind=? order by created_at desc", (k,)).fetchone()[0]))
blocks, index = rd("blocks"), rd("index")
raw = json.load(open(F))
req = s1_request(context_text(blocks), index, model="x", effort="x")
errs = list(jsonschema.Draft202012Validator(req.json_schema).iter_errors(raw))
print("SCHEMA", "ok" if not errs else [(list(e.absolute_path), e.message[:160]) for e in errs[:8]])
a, pf = parse_s1(raw, meta("paper_analysis/v0", paper_id="x", blocks_sha256="x", model="manual", effort="none"))
_, f = checks.check_analysis(a, blocks, index, act=False, pdf_text="")
for x in pf + f:
    print(x.get("severity"), x["rule"], x["item"], x["action"], x["detail"][:150])
print(Counter((x["rule"], x["action"]) for x in pf + f))
pr = checks.priorities(a, blocks, index)
print("CORE", [x["id"] for x in pr["core_contributions"]])
