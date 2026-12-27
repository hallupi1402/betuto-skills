"""Resume an interrupted job in data/robot_<ARXIV_ID>: requeue stale jobs, then run one. Local, live calls off.
  cd backend && uv run python ../.claude/skills/paper-lecture-vi/scripts/resume.py ARXIV_ID"""
import sys
import time

from paper_tutor.core.config import REPO_ROOT, Settings
from paper_tutor.core.db import make_engine, session_factory
from paper_tutor.core.models import Job
from paper_tutor.jobs import queue
from paper_tutor.jobs.kinds import REGISTRY
from paper_tutor.jobs.runner import Worker

EXP = REPO_ROOT / "experiments"
st = Settings(data_dir=REPO_ROOT / "data" / f"robot_{sys.argv[1]}", llm_live_enabled=False, lecture_outline="v1",
              vieneu_python=EXP / "tts/vi_voices/.venv/bin/python",
              docling_python=EXP / "pdf_parsing/.venv-docling/bin/python",
              docling_artifacts=EXP / "pdf_parsing/models/docling")
sessions = session_factory(make_engine(st.db_url))
with sessions.begin() as s:
    print("requeued", queue.recover_stale(s, 0))
t = time.time()
jid = Worker(st, sessions, REGISTRY, "skill").run_once()
with sessions() as s:
    j = s.get(Job, jid)
    print(j.kind, j.status, j.error_code, j.error_message, round(time.time() - t, 1), "s",
          [d["step"] for d in j.steps_done])
