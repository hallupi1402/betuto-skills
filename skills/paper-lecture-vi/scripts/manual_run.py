"""Run the product's own job code with the model's part written by Claude Code (no OpenAI call, $0).
A local provider returns hand-written JSON files instead of calling the model; ledger provider "claude-code-manual".
Every gate, cache and compile step is the product's own. Outline v1 is on. Data dir: data/robot_<ARXIV_ID>.

  cd backend && VOICE=hai_dang uv run python ../.claude/skills/paper-lecture-vi/scripts/manual_run.py ARXIV_ID DIR FLAG
    --analysis  enqueue + run the analysis job (needs DIR/analysis.json)
    --new       create a new Vietnamese lecture and run it (needs plan.json, script.json, later vi.json)
    (no flag)   retry the latest failed lecture_vi job (after fixing a gate error or writing vi.json)
    --run-only  only run the oldest queued job
  VOICE: hai_dang (Hải Đăng) or truc_ly (Trúc Ly, default)."""
import json
import sys
import time
from pathlib import Path

from sqlalchemy import select

from paper_tutor.core.config import REPO_ROOT, Settings
from paper_tutor.core.db import make_engine, session_factory
from paper_tutor.core.models import Job, Lecture, LlmCall, Paper
from paper_tutor.jobs import queue
from paper_tutor.jobs.kinds import REGISTRY
from paper_tutor.jobs.runner import Worker
from paper_tutor.llm.contract import ProviderResponse
from paper_tutor.llm.providers import ProviderError

arxiv, d = sys.argv[1], Path(sys.argv[2])
FILES = {"s1": "analysis.json", "s2": "plan.json", "s3": "script.json", "translate": "vi.json"}


class ManualProvider:
    name, is_live = "claude-code-manual", False

    def send(self, req):
        f = d / FILES.get(req.stage, "-")
        if not f.exists():
            raise ProviderError(f"manual output for {req.stage} not written yet")
        obj = json.loads(f.read_text())
        if req.stage == "translate":
            obj = {"segments": obj}
        import jsonschema   # what the provider's structured output would enforce
        errs = sorted(jsonschema.Draft202012Validator(req.json_schema).iter_errors(obj), key=str)
        if errs:
            raise ProviderError(f"manual {req.stage} output breaks the request schema: {errs[0].message[:300]}")
        return ProviderResponse(status="completed", text=json.dumps(obj, ensure_ascii=False),
                                request_id=f"manual-{req.stage}")


EXP = REPO_ROOT / "experiments"
import os
st = Settings(data_dir=REPO_ROOT / "data" / f"robot_{arxiv}", llm_live_enabled=False, lecture_outline="v1",
              vieneu_voice=os.environ.get("VOICE", "truc_ly"),
              kokoro_python=EXP / "reference_lecture/.venv/bin/python",
              vieneu_python=EXP / "tts/vi_voices/.venv/bin/python",
              docling_python=EXP / "pdf_parsing/.venv-docling/bin/python",
              docling_artifacts=EXP / "pdf_parsing/models/docling")
sessions = session_factory(make_engine(st.db_url))
with sessions.begin() as s:
    if "--analysis" in sys.argv:
        from paper_tutor.core.models import Paper
        pid = s.scalar(select(Paper.id))
        j = queue.enqueue(s, "analysis", pid, {"summary_source": "analysis"})
        lec = None
    elif "--new" in sys.argv:
        pid = s.scalar(select(Lecture.paper_id)) or s.scalar(select(Paper.id))
        lec = Lecture(paper_id=pid, mode="quick", language="vi", status="queued")
        s.add(lec)
        s.flush()
        params = {"mode": "quick", "language": "vi", "lecture_id": lec.id, "voice": os.environ.get("VOICE", "truc_ly")}
    elif "--run-only" in sys.argv:
        lec = None
    else:
        old = s.scalar(select(Job).where(Job.kind == "lecture_vi", Job.status == "failed")
                       .order_by(Job.created_at.desc()))
        lec, params = s.get(Lecture, old.params["lecture_id"]), dict(old.params)
    if lec is not None:
        j = queue.enqueue(s, "lecture_vi", lec.paper_id, params)
        lec.job_id, lec.status, pid, lid = j.id, "queued", lec.paper_id, lec.id
w = Worker(st, sessions, REGISTRY, "manual", llm_provider=ManualProvider())
t = time.time()
jid = w.run_once()
with sessions() as s:
    j = s.get(Job, jid)
    print(j.kind, j.status, j.error_code, round(time.time() - t, 1), "s", [x["step"] for x in j.steps_done])
    if j.error_message:
        print(j.error_message[:1500])
    for c in s.scalars(select(LlmCall).where(LlmCall.job_id == jid)):
        print("call", c.stage, c.provider, c.status, c.error_code, c.usd)
    if lec is not None:
        x = s.get(Lecture, lid)
        print("lecture", x.id, x.language, x.status)
