"""Pull finished epctex/youtube-video-downloader outputs into research/gta-niche/clips/yt-<id>/full.mp4.
Usage: APIFY_TOKEN=... apify_fetch.py <datasetId> [<datasetId> ...]  (token only ever sent as a header)"""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); from lib.keys import key
import json, os, sys, urllib.request, concurrent.futures as cf
from pathlib import Path
R = Path(__file__).resolve().parents[2] / "research/gta-niche"
H = {"Authorization": f"Bearer {key('APIFY_TOKEN')}"}
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=600)
items = []
for ds in sys.argv[1:]:
    items += json.load(get(f"https://api.apify.com/v2/datasets/{ds}/items?clean=true&format=json"))
def one(it):
    vid = it.get("videoId"); url = (it.get("output") or {}).get("url")
    if it.get("status") != "succeeded" or not url: return vid, f"skip {it.get('status')} {str(it.get('error'))[:80]}"
    d = R / "clips" / f"yt-{vid}"; d.mkdir(parents=True, exist_ok=True); f = d / "full.mp4"
    if f.exists() and f.stat().st_size > 10000: return vid, "cached"
    with get(url) as r, open(f, "wb") as o:
        while chunk := r.read(1 << 20): o.write(chunk)
    return vid, f"{f.stat().st_size // 1_000_000} MB"
with cf.ThreadPoolExecutor(6) as ex:
    for vid, res in ex.map(one, items): print(vid, res, flush=True)
print("cost", round(sum(i.get("totalCost") or 0 for i in items), 2), "USD for", len(items), "items")
