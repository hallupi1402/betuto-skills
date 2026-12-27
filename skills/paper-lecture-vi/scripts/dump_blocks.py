"""Write the parsed blocks of data/robot_<ARXIV_ID> to OUTDIR/blocks.json and a readable OUTDIR/blocks.txt
(one line per block: id, page, type, text). Read blocks.txt to write the analysis; cite block ids from it.
  python3 .claude/skills/paper-lecture-vi/scripts/dump_blocks.py ARXIV_ID OUTDIR"""
import json
import sqlite3
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[4]
d = root / "data" / f"robot_{sys.argv[1]}"
out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
c = sqlite3.connect(f"file:{d / 'paper_tutor.db'}?mode=ro", uri=True)
path = c.execute("select path from artifacts where kind='blocks' and status='valid' order by created_at desc").fetchone()[0]
blocks = json.load(open(d / path))
json.dump(blocks, open(out / "blocks.json", "w"), ensure_ascii=False)
with open(out / "blocks.txt", "w") as f:
    for x in blocks:
        f.write(f"{x['id']} p{x.get('page')} {x.get('type') or x.get('kind')} | {x['text']}\n")
print(len(blocks), "blocks,", max(x.get("page") or 0 for x in blocks), "pages ->", out)
