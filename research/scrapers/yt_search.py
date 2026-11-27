"""YouTube discovery for the GTA-niche component research.

Runs each query as a YouTube search sorted by view count, filtered to videos
uploaded this year, once per duration band (short <4m, medium 4-20m, long >20m),
and writes the flat results to research/gta-niche/search/<band>__<query>.json.
"""
import base64, json, subprocess, sys, urllib.parse, concurrent.futures as cf
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "research/gta-niche/search"
BANDS = {"short": 1, "long": 2, "medium": 3}

def sp(duration, upload=5):
    # protobuf: 1:sort=3 (views); 2:{1:upload date, 2:type=video, 3:duration}
    inner = bytes([0x08, upload, 0x10, 0x01, 0x18, duration])
    raw = bytes([0x08, 0x03, 0x12, len(inner)]) + inner
    return base64.b64encode(raw).decode()

def run(q, band):
    f = OUT / f"{band}__{q.replace(' ', '+')}.json"
    if f.exists() and f.stat().st_size > 1000:
        return f.name, "cached"
    url = f"https://www.youtube.com/results?search_query={urllib.parse.quote_plus(q)}&sp={urllib.parse.quote(sp(BANDS[band]))}"
    r = subprocess.run(["yt-dlp", url, "--flat-playlist", "-J", "--playlist-end", "50", "--no-warnings"],
                       capture_output=True, text=True, timeout=240)
    if r.returncode or not r.stdout.strip():
        return f.name, "ERR " + r.stderr[-200:]
    d = json.loads(r.stdout)
    keep = [{k: e.get(k) for k in ("id", "title", "channel", "channel_id", "view_count", "duration", "url")} for e in d.get("entries", [])]
    f.write_text(json.dumps({"query": q, "band": band, "entries": keep}, indent=1))
    return f.name, len(keep)

if __name__ == "__main__":
    queries = [l.strip() for l in open(sys.argv[1]) if l.strip()]
    bands = sys.argv[2].split(",") if len(sys.argv) > 2 else list(BANDS)
    jobs = [(q, b) for q in queries for b in bands]
    with cf.ThreadPoolExecutor(8) as ex:
        for name, res in ex.map(lambda j: run(*j), jobs):
            print(name, res, flush=True)
