#!/usr/bin/python3
"""Download YouTube videos through Apify epctex/youtube-video-downloader (direct yt-dlp is bot-walled; don't work around it).

usage: tools/niche/with_keys.sh /usr/bin/python3 tools/niche/yt_download.py OUTDIR QUALITY ID [ID ...]
  QUALITY: 360 | 480 | 720 | 1080   (1440 falls back to 720; 2160 fails)
Writes OUTDIR/yt-<id>.mp4 and prints the run cost. The token comes from the environment and is only ever sent as a header."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); from lib.keys import key
import json, os, sys, time, urllib.request
out, q, ids = sys.argv[1], sys.argv[2], sys.argv[3:]
os.makedirs(out, exist_ok=True)
ids = [i for i in ids if not (os.path.isfile(f"{out}/yt-{i}.mp4") and os.path.getsize(f"{out}/yt-{i}.mp4") > 10000)]
if not ids: print("all cached"); sys.exit()
H = {"Authorization": f"Bearer {key('APIFY_TOKEN')}", "Content-Type": "application/json"}
def call(url, data=None):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None, headers=H, method="POST" if data is not None else "GET")
    return json.load(urllib.request.urlopen(req, timeout=120))
run = call("https://api.apify.com/v2/acts/epctex~youtube-video-downloader/runs?memory=4096", {"videoIds": ids, "quality": q, "storageType": "apify"})["data"]
rid, ds = run["id"], run["defaultDatasetId"]; print("run", rid, flush=True)
t0 = time.time()
while True:
    st = call(f"https://api.apify.com/v2/actor-runs/{rid}")["data"]["status"]
    if st not in ("READY", "RUNNING"): break
    if time.time() - t0 > 1800: print("timed out waiting; rerun later with the same ids"); sys.exit(1)
    time.sleep(10)
print("status", st, flush=True)
items = call(f"https://api.apify.com/v2/datasets/{ds}/items?clean=true&format=json")
for it in items:
    vid = it.get("videoId"); url = (it.get("output") or {}).get("url")
    if it.get("status") != "succeeded" or not url: print(vid, "FAILED", str(it.get("error"))[:120]); continue
    f = f"{out}/yt-{vid}.mp4"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"Authorization": H["Authorization"]}), timeout=900) as r, open(f, "wb") as o:
        while chunk := r.read(1 << 20): o.write(chunk)
    print(vid, os.path.getsize(f) // 1_000_000, "MB", flush=True)
print("cost", round(sum(i.get("totalCost") or 0 for i in items), 2), "USD for", len(items), "videos")
