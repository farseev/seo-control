#!/usr/bin/env python3
"""Score the candidate articles, drop repeats, and pick the final set.
Usage: score_candidates.py candidates.json --customer <customer_dir> --pick 12 -o plan.json [--md plan.md] [--existing urls.json]
Unknown inputs stay null: their weight is shared among the known ones and the candidate is marked low evidence."""
import argparse, math
from seo_lib import load, save, similarity, today
W = {"demand": 25, "opportunity": 20, "trend": 15, "narrative": 20, "people": 15, "business": 15, "gap": 5}

def clamp(x): return max(0.0, min(1.0, x))
def parts(c, use_narr, use_people):
    m = c.get("metrics", {}); vol, imp, pos, gr = (m.get(k) for k in ("volume", "impressions", "position", "growth"))
    d = [math.log10(vol + 1) / 4 if vol is not None else None, math.log10(imp + 1) / 3.5 if imp is not None else None]
    d = [clamp(x) for x in d if x is not None]
    o = None
    if pos is not None: o = .15 if pos <= 3 else 1.0 if pos <= 12 else .8 if pos <= 20 else .5
    return {"demand": max(d) if d else None, "opportunity": o, "trend": clamp((gr + .2) / 1.2) if gr is not None else None,
            "narrative": c.get("narrative_fit") if use_narr else None, "people": c.get("people_fit") if use_people else None, "business": c.get("business_fit"), "gap": c.get("answer_gap")}

def main():
    a = argparse.ArgumentParser(description=__doc__); a.add_argument("candidates"); a.add_argument("--customer", required=True)
    a.add_argument("--pick", type=int, required=True); a.add_argument("-o", required=True); a.add_argument("--md"); a.add_argument("--existing"); o = a.parse_args()
    data = load(o.candidates); cs = data["candidates"]; hist = load(f"{o.customer}/history.json", {"articles": []})["articles"]
    known = [(h.get("target_query") or h.get("title") or "", h.get("url", "")) for h in hist]
    if o.existing: known += [(e.get("query") or e.get("title") or "", e.get("url", "")) for e in load(o.existing)]
    use = data.get("narratives_status") == "used"; people = data.get("listening_status") == "used"; drop, keep = [], []
    for c in cs:
        for k in ("id", "title", "target_query", "lanes", "cluster", "intent", "why"):
            if not c.get(k): raise SystemExit(f"candidate {c.get('id') or c.get('title')}: {k} is missing")
        if set(c["lanes"]) - {"site", "industry", "narrative", "people"}: raise SystemExit(f"{c['id']}: lanes must be site, industry, narrative or people")
        if "narrative" in c["lanes"] and not use: raise SystemExit(f"{c['id']}: narrative lane used, but narratives were skipped")
        if "people" in c["lanes"]:
            if not people: raise SystemExit(f"{c['id']}: people lane used, but social listening was skipped")
            if c.get("feeling") not in ("pain", "joy") or not c.get("listening_ids"): raise SystemExit(f"{c['id']}: people lane needs feeling (pain or joy) and listening_ids")
        x = parts(c, use, people); w = {k: W[k] for k in W if x[k] is not None}
        c["parts"] = {k: (round(v, 2) if v is not None else None) for k, v in x.items()}
        c["score"] = round(100 * sum(x[k] * w[k] for k in w) / sum(w.values()), 1) if w else 0.0
        c["evidence"] = "ok" if sum(x[k] is not None for k in ("demand", "opportunity", "trend")) >= 2 else "low"
        if c["evidence"] == "low": c["score"] = round(c["score"] * .8, 1)
        hit = max(((similarity(c["target_query"], t), u) for t, u in known if t), default=(0, ""))
        if hit[0] >= .75: drop.append({"id": c["id"], "title": c["title"], "reason": "already covered: consider updating the page instead", "url": hit[1]}); continue
        keep.append(c)
    keep.sort(key=lambda c: (-c["score"], c["id"])); uniq = []
    for c in keep:
        d = next((u for u in uniq if similarity(c["target_query"], u["target_query"]) >= .75), None)
        if d: drop.append({"id": c["id"], "title": c["title"], "reason": f"same search as {d['id']}"})
        else: uniq.append(c)
    n = min(o.pick, len(uniq)); cap = max(2, math.ceil(n * .4)); chosen, per = [], {}
    def take(c): chosen.append(c); per[c["cluster"]] = per.get(c["cluster"], 0) + 1
    if n >= 3:                                   # every available source gets a voice
        for lane in ("site", "industry", "narrative", "people"):
            c = next((c for c in uniq if lane in c["lanes"] and c not in chosen), None)
            if c and len(chosen) < n and not any(lane in x["lanes"] for x in chosen): take(c)
        for feel in ("pain", "joy"):             # a batch shows both sides of people's lives
            c = next((c for c in uniq if "people" in c["lanes"] and c["feeling"] == feel and c not in chosen), None)
            if c and len(chosen) < n and not any("people" in x["lanes"] and x["feeling"] == feel for x in chosen): take(c)
    for limit in (cap, len(uniq)):               # variety first, then fill
        for c in uniq:
            if len(chosen) < n and c not in chosen and per.get(c["cluster"], 0) < limit: take(c)
    chosen.sort(key=lambda c: (-c["score"], c["id"])); ids = {c["id"] for c in chosen}
    plan = {"built": today(), "requested": o.pick, "narratives_status": data.get("narratives_status"), "listening_status": data.get("listening_status", "skipped"), "selected": chosen,
            "reserve": [c for c in uniq if c["id"] not in ids], "dropped": drop}
    save(o.o, plan)
    if o.md:
        L = ["| # | Article | Target search | From | Score | Why now |", "|---|---|---|---|---|---|"]
        esc = lambda s: str(s).replace("|", "\\|").replace("\n", " ")
        for i, c in enumerate(chosen + plan["reserve"], 1):
            L.append(f"| {i}{' ✓' if c['id'] in ids else ''} | {esc(c['title'])} | {esc(c['target_query'])} | {' + '.join(c['lanes'])}{' (' + c['feeling'] + ')' if 'people' in c['lanes'] else ''} | {c['score']}{' (low evidence)' if c['evidence'] == 'low' else ''} | {esc(c['why'])} |")
        open(o.md, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(f"{len(cs)} candidates, {len(drop)} dropped, {len(chosen)} selected, {len(plan['reserve'])} in reserve")
    if len(cs) < 30: print(f"NOTE: only {len(cs)} candidates; the target is 30")
    if n < o.pick: print(f"NOTE: asked for {o.pick}, only {n} are distinct enough. Do not pad the list.")
if __name__ == "__main__": main()
