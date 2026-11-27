#!/usr/bin/env python3
"""Long-form idea research: what the GTA niche watches and argues about -> an aggregate -> 5-8 IDEA CARDS.

usage: python3 research/ideas.py [--n 6] [--queries research/queries/longform_gta6.txt] [--dry research/samples/longform_sample.json]
                                 [--out research/out/ideas-<date>.json] [--no-x] [--no-reddit]

What is DETERMINISTIC (this script):
  1. collect: YouTube search results per query in the medium + long bands (research/scrapers/yt_search.py, metadata only,
     cached in research/out/search/), X top posts (research/scrapers/x_search.py, Apify, needs APIFY_TOKEN, ~$0.02-0.1 a run),
     Reddit top posts (public search.json with a generic User-Agent, r/GTA6 + r/GTA), official Rockstar uploads (from the
     footage sources list). --dry reads all of it from one SYNTHETIC sample file instead (no network, no keys).
  2. aggregate: outlier ratio per video = views / median views of that channel's videos in the results (channels with one
     result fall back to the median of all results); title n-grams weighted by views; recurring questions (titles and posts
     ending in "?"); comparisons ("X vs Y"); a cluster per angle family (comparison, real-vs-game, map, timeline, essay).
  3. cards: one draft card per top cluster with the evidence (top videos/posts with views), format, est. runtime and the
     footage plan filled mechanically. title / hook_line / angle are DRAFTS made from the cluster's words.
What is CREATIVE (an agent, documented in research/IDEAS-PROMPT.md): rewriting each draft into a real idea with a thesis
the viewer can repeat, picking the honest angle, and the risk. Run the script, then have Claude Code follow IDEAS-PROMPT.md
on the output; it rewrites the same file (status "draft" -> "final").
Output JSON: {"generated", "dry", "aggregate": {...}, "ideas": [{id, title, hook_line, angle, format, evidence[], footage_plan,
facts_to_source[], est_runtime, risk, status}]}"""
import argparse, collections, datetime, json, os, re, statistics, subprocess, sys, urllib.parse, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
UA = "longform-research/0.1 (topic research) python-urllib"
STOP = set("the a an of in to and is it its for on with you your this that i we my vs vs. are be what how why gta 6 vi 5 v every all new".split())
FORMATS = [  # (format, regex on title/text, est_runtime, footage note)
    ("real-vs-game", r"\breal (life|florida|world)|vs real|real-life|is .* really|compared to real", "10-15 min", "official trailer shots + license-free real photos (Wikimedia Commons / Openverse)"),
    ("comparison", r"\bvs\.?\b|versus|compared|difference|smarter than|basically|is just", "15-20 min", "official footage of every game compared, side by side (library has GTA VI / RDR2 / GTA V trailers)"),
    ("map guide", r"\bmap\b|size|location|region", "12-18 min", "official trailer aerials + a rebuilt map (Three.js board); own map captures needed"),
    ("timeline", r"timeline|history|evolution|years|everything we know", "15-20 min", "official trailers in release order"),
    ("essay", r".", "15-20 min", "official footage + raw gameplay captures for the systems it names"),
]

def fmt_of(text):
    for f, rx, rt, fp in FORMATS:
        if re.search(rx, text, re.I): return f, rt, fp
    return FORMATS[-1][0], FORMATS[-1][2], FORMATS[-1][3]

def toks(t): return [w for w in re.findall(r"[a-z0-9']+", t.lower()) if w not in STOP and len(w) > 2]

def collect_live(queries, use_x, use_reddit):
    sys.path.insert(0, str(ROOT / "research/scrapers")); import yt_search
    yt_search.OUT = ROOT / "research/out/search"; yt_search.OUT.mkdir(parents=True, exist_ok=True)
    yt = []
    for q in queries:
        for band in ("medium", "long"):
            name, res = yt_search.run(q, band); print("yt", name, res, flush=True)
            f = yt_search.OUT / name
            if f.exists(): yt += [dict(e, band=band, query=q) for e in json.load(open(f))["entries"] if e.get("view_count")]
    x = []
    if use_x:
        out = ROOT / "research/out/x_longform.json"
        qs = [f'"{q}" min_faves:1000' for q in queries[:4]]
        r = subprocess.run([sys.executable, str(ROOT / "research/scrapers/x_search.py"), str(out)] + qs)
        if out.exists(): x = [{"text": t.get("text", ""), "likeCount": t.get("likeCount", 0), "viewCount": t.get("viewCount", 0), "url": t.get("url")} for t in json.load(open(out))]
    rd = []
    if use_reddit:
        for sub in ("GTA6", "GTA"):
            for q in queries[:4]:
                u = f"https://www.reddit.com/r/{sub}/search.json?q={urllib.parse.quote(q)}&restrict_sr=1&sort=top&t=year&limit=25"
                try:
                    d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=30))
                    rd += [{k: c["data"].get(k) for k in ("title", "score", "num_comments", "subreddit", "permalink")} for c in d["data"]["children"]]
                except Exception as e: print("reddit", sub, q, "failed:", str(e)[:80])
    off = []
    sx = ROOT / "footage/sources.example.json"
    if sx.exists(): off = [{"title": s["title"], "url": s["url"], "date": s.get("uploaded")} for s in json.load(open(sx)) if s.get("rockstar_channel")]
    return {"youtube": yt, "x": x, "reddit": rd, "official": off}

def aggregate(D):
    yt = [v for v in D["youtube"] if v.get("view_count")]
    allmed = statistics.median([v["view_count"] for v in yt]) if yt else 1
    bych = collections.defaultdict(list)
    for v in yt: bych[v.get("channel") or "?"].append(v["view_count"])
    for v in yt:
        c = bych[v.get("channel") or "?"]; base = statistics.median(c) if len(c) >= 2 else allmed
        v["outlier"] = round(v["view_count"] / max(base, 1), 2)
    grams = collections.Counter()
    for v in yt:
        t = toks(v["title"])
        for n in (1, 2, 3):
            for i in range(len(t) - n + 1): grams[" ".join(t[i:i + n])] += v["view_count"]
    texts = [(v["title"], v["view_count"]) for v in yt] + [(p["title"], p.get("score", 0) * 100) for p in D["reddit"]] + [(p["text"], p.get("viewCount", 0)) for p in D["x"]]
    questions = sorted([t for t in texts if t[0].strip().endswith("?")], key=lambda t: -t[1])
    comps = sorted([t for t in texts if re.search(r"\bvs\.?\b|versus|compared", t[0], re.I)], key=lambda t: -t[1])
    clusters = collections.defaultdict(lambda: {"views": 0, "items": []})
    for v in yt: f = fmt_of(v["title"])[0]; clusters[f]["views"] += v["view_count"] * v["outlier"]; clusters[f]["items"].append({"src": "youtube", "title": v["title"], "channel": v.get("channel"), "views": v["view_count"], "outlier": v["outlier"], "url": v.get("url") or f"https://www.youtube.com/watch?v={v['id']}"})
    for p in D["x"]: f = fmt_of(p["text"])[0]; clusters[f]["views"] += p.get("viewCount", 0) * 0.1; clusters[f]["items"].append({"src": "x", "title": p["text"][:140], "views": p.get("viewCount"), "likes": p.get("likeCount"), "url": p.get("url")})
    for p in D["reddit"]: f = fmt_of(p["title"])[0]; clusters[f]["views"] += p.get("score", 0) * 50; clusters[f]["items"].append({"src": "reddit", "title": p["title"], "score": p.get("score"), "comments": p.get("num_comments"), "url": p.get("permalink")})
    return {"videos": len(yt), "median_views": allmed,
            "top_outliers": sorted(({"title": v["title"], "channel": v.get("channel"), "views": v["view_count"], "outlier": v["outlier"]} for v in yt), key=lambda x: -x["outlier"])[:10],
            "top_ngrams": [{"gram": g, "weighted_views": w} for g, w in grams.most_common(25)],
            "questions": [q for q, _ in questions[:10]], "comparisons": [c for c, _ in comps[:10]],
            "clusters": {k: {"score": round(v["views"]), "items": sorted(v["items"], key=lambda i: -(i.get("views") or i.get("score") or 0))[:8]} for k, v in clusters.items()},
            "official": D["official"]}

def cards(A, n):
    out = []; order = sorted(A["clusters"].items(), key=lambda kv: -kv[1]["score"])
    angles = {"real-vs-game": "match game places to the real ones, the viewer does the comparing", "comparison": "one claim about which parent game it takes after, proven system by system",
              "map guide": "the map as the argument: regions, scale, what is new", "timeline": "the story in release order, what changed when", "essay": "one question the comments keep asking, answered with sources"}
    k = 0
    while len(out) < n and order:
        fmt, cl = order[k % len(order)]; it = cl["items"][(k // len(order)) % max(1, len(cl["items"]))] if cl["items"] else {"title": fmt}
        _, rt, fp = fmt_of(it["title"]) if fmt != "essay" else ("essay", FORMATS[-1][2], FORMATS[-1][3])
        rt = next(f[2] for f in FORMATS if f[0] == fmt); fp = next(f[3] for f in FORMATS if f[0] == fmt)
        if k >= 2 * len(order): break
        k += 1
        if any(c["evidence"][0]["title"] == it["title"] for c in out): continue
        out.append({"id": f"idea-{len(out) + 1:02d}", "status": "draft", "title": f"DRAFT: {it['title']}",
                    "hook_line": f"DRAFT (agent rewrites, <= 20 words): {it['title'].rstrip('?')}.",
                    "angle": angles[fmt], "format": fmt,
                    "evidence": [it] + [x for x in cl["items"] if x is not it][:3],
                    "footage_plan": {"official": fp, "captures_needed": "list per segment in the brief's see plan (agent)", "official_uploads": [o["title"] for o in A["official"][:4]]},
                    "facts_to_source": ["(agent) every claim in the hook and the segments, from Rockstar Newswire / official site first, then named outlets"],
                    "est_runtime": rt, "risk": "(agent) e.g. crowded topic, a claim that can't be sourced, footage that doesn't exist yet"})
    return out

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--n", type=int, default=6); ap.add_argument("--queries", default="research/queries/longform_gta6.txt")
ap.add_argument("--dry"); ap.add_argument("--out"); ap.add_argument("--no-x", action="store_true"); ap.add_argument("--no-reddit", action="store_true")
a = ap.parse_args()
n = max(5, min(8, a.n))
if a.dry: D = json.load(open(a.dry if os.path.isabs(a.dry) or os.path.exists(a.dry) else ROOT / a.dry))
else: D = collect_live([l.strip() for l in open(ROOT / a.queries if not os.path.exists(a.queries) else a.queries) if l.strip()], not a.no_x, not a.no_reddit)
A = aggregate(D); I = cards(A, n)
out = Path(a.out or ROOT / f"research/out/ideas-{datetime.date.today().isoformat()}{'-dry' if a.dry else ''}.json"); out.parent.mkdir(parents=True, exist_ok=True)
json.dump({"generated": datetime.datetime.now().isoformat(timespec="seconds"), "dry": bool(a.dry), "aggregate": A, "ideas": I}, open(out, "w"), indent=1)
print(f"{A['videos']} videos, {len(D['x'])} X posts, {len(D['reddit'])} Reddit posts -> {len(I)} draft cards -> {out}")
for c in I: print(f"  {c['id']}  [{c['format']}]  {c['title']}  (top evidence: {c['evidence'][0].get('views') or c['evidence'][0].get('score')})")
print("next: have Claude Code follow research/IDEAS-PROMPT.md on that file, then: python3 longform/new_film.py <idea-id> --ideas", out.relative_to(ROOT) if str(out).startswith(str(ROOT)) else out)
