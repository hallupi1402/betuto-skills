"""Helpers for hand-written outline lectures: shape beats (S2 plan) and scenes (S3 script) into the product's formats.
Paper-specific content stays in the per-paper build files in the scratchpad, never in the repo.
  import sys; sys.path.insert(0, "<repo>/.claude/skills/paper-lecture-vi/scripts"); from common import *"""

PATTERNS = ("statement", "concept", "flow", "compare", "equation", "worked_example", "chart", "recap", "text", "figure")
ORDER = ["intro", "problem", "background", "prior", "idea", "method", "results", "limits", "recap"]
TITLES = {"intro": "Opening", "problem": "The problem", "background": "What you need first",
          "prior": "Before this paper", "idea": "The key idea", "method": "How it works",
          "results": "Does it work?", "limits": "Limits and pitfalls", "recap": "Recap"}


def beat(id, move, objectives, content, explanation, introduces=(), uses=(), budget=35, analogy=None, limits=None,
         vf=None):
    return {"id": id, "move": move, "objectives": list(objectives), "introduces": list(introduces), "uses": list(uses),
            "content": [{"ref": r, "provenance": p} for r, p in content], "explanation": explanation,
            "analogy": analogy, "analogy_limits": limits, "visual_family": vf, "new_pattern_needed": False,
            "budget_s": {"min_s": budget, "max_s": budget}}


def vis(pattern, spec):
    v = {p: None for p in PATTERNS}
    v["pattern"], v[pattern] = pattern, spec
    return v


def seg(kind, refs, text):
    return {"id": "", "kind": kind, "refs": refs, "text": text}


def scene(id, ch, beats, title, v, segs, takeaway=None):
    return {"id": id, "chapter": ch, "beats": beats, "title": title, "visual": v, "segments": segs,
            "takeaway": takeaway}


def node(id, label, ref=None):
    return {"id": id, "label": label, "ref": ref}


def edge(a, b, label=None):
    return {"src": a, "dst": b, "label": label}


def cards(*tt):
    return vis("recap", {"cards": [{"title": t, "text": x, "scene": None} for t, x in tt]})


def roadmap(id, beats):
    names = ["The problem", "What you need first", "Before this paper", "The key idea", "How it works",
             "Does it work?", "Limits", "Recap"]
    ids = [f"r{i}" for i in range(8)]
    return scene(id, "intro", beats, "Our route through the paper",
                 vis("flow", {"nodes": [node(i, n) for i, n in zip(ids, names)],
                              "edges": [edge(a, b) for a, b in zip(ids, ids[1:])],
                              "steps": [ids[0:2], ids[2:4], ids[4:6], ids[6:8]], "layout": "LR"}),
                 [seg("BG", [], "▸0 Here is our route. First the problem, and the ideas you need before the method. "
                                "▸1 Then what earlier work did, and the key idea of this paper. ▸2 Then how it works, "
                                "step by step, and whether it works. ▸3 We finish with its limits and a short recap "
                                "with questions.")])


def finish(scenes, title):
    for sc in scenes:
        for k, g in enumerate(sc["segments"]):
            g["id"] = f"{sc['id']}{chr(97 + k)}"
    chs = []
    for sc in scenes:
        if sc["chapter"] not in chs:
            chs.append(sc["chapter"])
    print("scenes", len(scenes), "words", sum(len(g["text"].split()) for s in scenes for g in s["segments"]))
    return {"language": "en", "title": title, "chapters": [{"id": k, "title": TITLES[k]} for k in chs],
            "scenes": scenes}
