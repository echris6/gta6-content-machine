#!/usr/bin/env python3
"""Download the library's source videos (official Rockstar uploads) through Apify, so the library can be rebuilt from public
URLs on any machine. Media never ships in the repo.

usage: python3 footage/fetch_sources.py [--sources footage/sources.example.json] [--quality 1080] [--only gta6-t1 ...] [--dry]
  1. copies --sources to footage/library/sources.json the first time (later runs read the library's own sources.json)
  2. for every source with a YouTube url whose `file` is missing: research/scrapers/yt_download.py footage/library/src QUALITY <id>
     (Apify actor epctex~youtube-video-downloader; key APIFY_TOKEN from .env via lib.keys), which writes yt-<id>.mp4
  3. prints what is still missing. Then: python3 footage/split.py && tag (README) && python3 footage/merge.py

Cost (seen 2026-11): about $0.03-0.6 per video on Apify; a 3-minute 1080p trailer ~$0.1-0.3. 1440 falls back to 720, 2160 fails.
Long videos (> ~5 min at 1080p) stream at 50-100 KB/s and drop after 20-55 min: fetch those from the Apify console instead.
Never run yt-dlp against YouTube for media and never use cookies (bot-wall workarounds break the platform's terms)."""
import argparse, json, os, re, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
LIB = Path(os.environ.get('FOOTAGE_LIB') or 'footage/library'); LIB = LIB if LIB.is_absolute() else ROOT / LIB

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--sources', default='footage/sources.example.json')
ap.add_argument('--quality', default='1080', choices=['360', '480', '720', '1080'])
ap.add_argument('--only', nargs='*', help='<game>-<key> entries to fetch (default: all missing)')
ap.add_argument('--dry', action='store_true', help='list what would be downloaded, download nothing')
a = ap.parse_args()
sj = LIB / 'sources.json'
if not sj.exists():
    src = Path(a.sources); src = src if src.is_absolute() else ROOT / src
    if a.dry: sj = src
    else:
        (LIB / 'src').mkdir(parents=True, exist_ok=True); shutil.copy(src, sj); print(f'started {sj} from {src}')
S = json.load(open(sj))
todo = []
for s in S:
    tag = f"{s['game']}-{s['key']}"
    if a.only and tag not in a.only: continue
    m = re.search(r'(?:v=|youtu\.be/|shorts/)([A-Za-z0-9_-]{11})', s.get('url', ''))
    if not m: continue
    f = ROOT / s['file']
    if f.exists() and f.stat().st_size > 10000: continue
    todo.append((tag, m.group(1), f))
print(f'{len(todo)} of {len(S)} sources to fetch' + (' (dry run)' if a.dry else ''))
for tag, vid, f in todo:
    print(f'  {tag:22s} {vid}  -> {f.relative_to(ROOT)}')
    if a.dry: continue
    r = subprocess.run([sys.executable, str(ROOT / 'research/scrapers/yt_download.py'), str(LIB / 'src'), a.quality, vid])
    got = LIB / 'src' / f'yt-{vid}.mp4'
    if got.exists() and got != f: f.parent.mkdir(parents=True, exist_ok=True); shutil.move(got, f)
missing = [t for t, v, f in todo if not f.exists()]
if not a.dry: print('still missing:', ' '.join(missing) or 'none')
