"""Fetch title/channel/views/date/size for a list of YouTube ids (one per line)
into <outdir>/<id>.json. Usage: yt_meta.py ids.txt outdir [shorts|watch]"""
import json, subprocess, sys, concurrent.futures as cf
from pathlib import Path
ids = [l.strip() for l in open(sys.argv[1]) if l.strip()]
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
kind = sys.argv[3] if len(sys.argv) > 3 else "watch"
KEYS = ["id","title","channel","channel_follower_count","view_count","like_count","comment_count","duration","upload_date","width","height","chapters","language"]
def one(i):
    f = out / f"{i}.json"
    if f.exists() and f.stat().st_size > 50: return "cached"
    url = f"https://www.youtube.com/shorts/{i}" if kind == "shorts" else f"https://www.youtube.com/watch?v={i}"
    r = subprocess.run(["yt-dlp", url, "--skip-download", "-j", "--no-warnings"], capture_output=True, text=True, timeout=120)
    if r.returncode: return "err"
    d = json.loads(r.stdout)
    f.write_text(json.dumps({k: d.get(k) for k in KEYS}))
    return "ok"
with cf.ThreadPoolExecutor(10) as ex:
    res = list(ex.map(one, ids))
print({k: res.count(k) for k in set(res)})
