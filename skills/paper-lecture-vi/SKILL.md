---
name: paper-lecture-vi
description: Make a Vietnamese teaching lecture (English slides, Vietnamese voice) from a paper PDF or arXiv id, with Claude writing the model's part (analysis, plan, script, translation) instead of calling OpenAI. Use when the owner asks to "làm bài giảng", "chạy paper mới", "tạo lecture" for a paper, or to run a paper without OpenAI.
---

# Paper → Vietnamese lecture, model part written by Claude

The product pipeline is `paper` (Docling parse, index, crops) → `analysis` (S1) → `lecture_vi`
(plan S2 → script S3 → storyboard → translate → VieNeu narration → assembly). Here Claude writes the four
model outputs by hand as JSON; `scripts/manual_run.py` feeds them to the product's own job code through a
local provider. Every gate, cache and compile step stays the product's own. No paid call, $0, ledger provider
`claude-code-manual`.

## Rules (always)

- No paid API calls. Never open, print or commit `.env` or any key.
- Do not modify repo code, frozen prompts or schemas while making a lecture. A product bug found on the way is a
  separate, generic fix (with a test), never paper-specific logic.
- Paper content lives only in a scratchpad dir (`<scratch>/<short-name>/`). Never commit anything derived from a
  paper (arXiv licences); screenshots and videos stay local.
- Ground everything in the paper's blocks. Mark Claude's own conclusions as `analysis`, background as `BG`,
  made-up example numbers as illustrative. Never invent numbers.
- Each paper gets its own data dir `data/robot_<ARXIV_ID>`. Do not run `manual_run.py` against another paper's dir.
- Do not start/stop processes you did not start. Do not commit or push unless asked.

All commands below run from `backend/` with `uv run`; `K=../.claude/skills/paper-lecture-vi/scripts`.

## Steps

1. **Get the PDF.** Download into a new dir `data/robot_papers/<ARXIV_ID>/paper.pdf` (downloads are untrusted:
   own new dir). Check the licence on the arXiv abs page; keep everything local.
2. **Ingest.** `uv run python $K/ingest.py <ARXIV_ID>` (3–15 min on CPU; ~60 s per formula). If interrupted:
   `uv run python $K/resume.py <ARXIV_ID>`.
3. **Read the paper.** `python3 $K/dump_blocks.py <ARXIV_ID> <scratch>/<name>` → read `blocks.txt` (main body
   first, appendix only if needed). Note block ids of the key equations, tables (charts need clean numeric rows)
   and figures.
4. **Analysis (S1).** Write `build_analysis.py` in the scratch dir that builds `analysis.json` and asserts every
   `P` quote is a verbatim substring of its block. Shape: `PaperAnalysis` in
   `backend/src/paper_tutor/rt15/schema.py`. Check: `uv run python $K/check_analysis.py <ARXIV_ID> <dir>/analysis.json`
   (schema must be `ok`; fix every `blocked`/`dropped`; X-1/X-5 warnings are acceptable). Run:
   `VOICE=hai_dang uv run python $K/manual_run.py <ARXIV_ID> <dir> --analysis` until `analysis succeeded`.
5. **Plan (S2, outline v1).** `build_plan.py` → `plan.json`. Nine chapters in this order: intro, problem,
   background, prior, idea, method, results, limits, recap. Use `common.beat(...)`. Shape: `TeachingPlanV04` in
   `rt15/schema.py`; outline rules in `lecture/plan/outline.py`. Check:
   `uv run python $K/check_plan.py <ARXIV_ID> <dir>/plan.json`.
6. **Script (S3).** `build_script.py` → `script.json` with `common.scene/seg/vis/cards/roadmap/finish`
   (~1,600–1,800 words, ~24–28 scenes). Shape: `Script` in `lecture/script/schema.py`; checks in
   `lecture/script/checks.py`. Each segment's `▸N` markers drive the build steps on the slide.
7. **Run the lecture.** `VOICE=hai_dang uv run python $K/manual_run.py <ARXIV_ID> <dir> --new`. It stops at the first
   failing gate; fix the JSON and rerun **with no flag** (retries the latest failed job). It then stops at
   `translate` (LLM_UNAVAILABLE) until `vi.json` exists.
8. **Translate.** Write `vi.json`: a list of `{"id": <segment id>, "text": <Vietnamese>}` for every English segment.
   Plain, natural Vietnamese; keep the usual English terms (token, LoRA, fine-tune, model names); keep every `▸N`
   marker and every number exactly as in English. Rerun with no flag → narration (~0.7–1 s of CPU per second of
   audio, ~10–20 min) → assembly → `lecture <id> vi ready`.
9. **Show it.** Serve that data dir and give the owner the link:
   `PAPER_TUTOR_DATA_DIR=<repo>/data/robot_<ARXIV_ID> PAPER_TUTOR_LLM_LIVE_ENABLED=false PAPER_TUTOR_PORT=<port> uv run paper-tutor serve`
   → `http://127.0.0.1:<port>/#/lectures/<lecture id>`. Run `make build-web` first if the frontend changed.

## Gate errors seen before, and the fix

| Rule | Meaning | Fix |
|---|---|---|
| K-12 | A concept is used before its prerequisite is introduced | Move the beat, or add a beat that introduces the prerequisite first |
| O-2 | Total beat budget outside 480–720 s | Scale `budget_s` of all beats |
| G1 | A derivation is spoken outside a `DV` segment | Split it into its own segment with kind `DV` citing `derivations.*` |
| G2 | A spoken number is not in the cited blocks | Cite the table/block that holds it (`tables.Bxx`), or drop the number; model names with digits (e.g. "P100") count as numbers |
| G5 | `▸N` markers do not match the visual's build steps | statement 1+emphasis · concept 1+parts · flow = steps · compare 2+verdict · equation 1+terms · worked_example = len(show) · chart = rows · recap = cards · figure 1+look_at |
| G6 | An equation in `math_plan` is not shown in its beat's scene | Use an `equation` visual for that block in that scene |
| — | Segment over 70 words | Split it |
| — | compare without verdict | Set `"verdict": None` explicitly |

Charts need table rows whose cells are numbers (a trailing `± err` is fine). Rows with an empty or garbled first
cell cannot be charted: pick the clean rows.

## Report to the owner (in plain Vietnamese)

Lecture link, length, number of slides/chapters, voice, and honest notes: which points are Claude's own
analysis rather than the paper's, which numbers come only from figures, illustrative examples, rows left out.
