"""Upload a paper PDF into data/robot_<ARXIV_ID> and run the paper job (parse, index, crops). Local only, live
model calls off. Use only for papers the owner asked to process.
  cd backend && uv run python ../.claude/skills/paper-lecture-vi/scripts/ingest.py ARXIV_ID [PDF]
PDF defaults to data/robot_papers/<ARXIV_ID>/paper.pdf. If interrupted, run resume.py."""
import sys
import time
from pathlib import Path

from paper_tutor.core import migrate
from paper_tutor.core.config import REPO_ROOT, Settings
from paper_tutor.core.db import make_engine, session_factory
from paper_tutor.core.models import Job
from paper_tutor.core.store import ArtifactStore
from paper_tutor.ingestion import upload
from paper_tutor.ingestion.disclosure import DISCLOSURE_VERSION
from paper_tutor.jobs.kinds import REGISTRY
from paper_tutor.jobs.runner import Worker

AID = sys.argv[1]
PDF = Path(sys.argv[2]) if len(sys.argv) > 2 else REPO_ROOT / "data/robot_papers" / AID / "paper.pdf"
EXP = REPO_ROOT / "experiments"
st = Settings(data_dir=REPO_ROOT / "data" / f"robot_{AID}", llm_live_enabled=False, lecture_outline="v1",
              kokoro_python=EXP / "reference_lecture/.venv/bin/python",
              vieneu_python=EXP / "tts/vi_voices/.venv/bin/python",
              docling_python=EXP / "pdf_parsing/.venv-docling/bin/python",
              docling_artifacts=EXP / "pdf_parsing/models/docling")
migrate.upgrade(st)
sessions = session_factory(make_engine(st.db_url))
store = ArtifactStore(st.data_dir)
with sessions.begin() as s:
    paper, job, dup = upload.create(s, st, store, PDF, f"{AID}.pdf", True, DISCLOSURE_VERSION, None)
    print("paper", paper.id, "pages", paper.page_count, "dup", dup)
t = time.time()
jid = Worker(st, sessions, REGISTRY, "skill").run_once()
with sessions() as s:
    j = s.get(Job, jid)
    print(j.kind, j.status, j.error_code, j.error_message, round(time.time() - t, 1), "s",
          [d["step"] for d in j.steps_done])
