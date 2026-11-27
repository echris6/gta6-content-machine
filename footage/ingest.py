#!/usr/bin/python3
"""Add a third-party (or own) gameplay capture to the footage library.

usage: ingest.py FILE --game gta6|gta5|rdr2 --key <slug> --title "..." --creator "..." --url "..."
                 --license youtube-standard|x|reddit|own --audio game|music|voice [--kind third_party] [--desc "..."]

Steps: copy FILE to footage/library/src/tp-<key>.mp4 (ffprobe res/fps/duration) -> append a sources.json entry
(key, vid = key, title, channel = creator, url, rockstar_channel false, reference_only false, kind, uploaded today,
res, fps, license, creator, audio) -> split.py <game>-<key> (scene split + thumbs + auto measurements) -> write a
minimal tags/<game>-<key>.json so every shot is usable with desc = --desc or the title -> merge.py -> print the ids.

The minimal tags are placeholders: the editor should replace `desc` per shot (and add subject/tod/flags/hero) in
tags/<game>-<key>.json, then re-run merge.py. Ids are <game>-<key>-NNN.

Rules of the library: third-party captures must be raw gameplay with nothing of the creator's in frame
(no captions, watermarks, face-cams, graphics) and no audible licensed music; only `audio: game` sources may lend
their sound to the edit. --license is the terms the capture was taken under (youtube-standard, x, reddit, own).
"""
import argparse, datetime, functools, json, os, re, shutil, subprocess, sys  # fcntl imported where the lock is taken
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]                     # the repo
LIB = Path(os.environ.get('FOOTAGE_LIB') or 'footage/library')   # the library folder (env FOOTAGE_LIB overrides; relative = to the repo)
LIB = LIB if LIB.is_absolute() else ROOT / LIB
print = functools.partial(print, flush=True)
TOOLS = Path(__file__).resolve().parent


def probe(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate,avg_frame_rate:format=duration',
                        '-of', 'json', str(path)], capture_output=True, text=True, check=True)
    d = json.loads(r.stdout); st = d['streams'][0]
    num, den = st.get('avg_frame_rate', st.get('r_frame_rate', '30/1')).split('/')
    fps = round(float(num) / float(den), 3) if float(den) else 30.0
    return f"{st['width']}x{st['height']}", fps, round(float(d['format']['duration']), 3)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('file')
    ap.add_argument('--game', required=True, choices=['gta6', 'gta5', 'rdr2'])
    ap.add_argument('--key', required=True, help='slug: lower-case letters, digits, hyphens')
    ap.add_argument('--title', required=True)
    ap.add_argument('--creator', required=True)
    ap.add_argument('--url', required=True)
    ap.add_argument('--license', required=True, choices=['youtube-standard', 'x', 'reddit', 'own'])
    ap.add_argument('--audio', required=True, choices=['game', 'music', 'voice'])
    ap.add_argument('--kind', default='third_party')
    ap.add_argument('--desc', help='placeholder desc for every shot (default: the title)')
    a = ap.parse_args()
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', a.key): sys.exit('key must be a slug: [a-z0-9-]')
    src = Path(a.file)
    if not src.is_file(): sys.exit(f'no such file: {src}')
    LIB.mkdir(parents=True, exist_ok=True)
    import fcntl; _lock = open(LIB / '.ingest.lock', 'w'); fcntl.flock(_lock, fcntl.LOCK_EX)   # one ingest at a time: sources.json, tags and merge.py are shared
    (LIB / 'src').mkdir(parents=True, exist_ok=True); (LIB / 'tags').mkdir(exist_ok=True)
    S = json.load(open(LIB / 'sources.json')) if (LIB / 'sources.json').exists() else []
    if any(s['game'] == a.game and s['key'] == a.key for s in S): sys.exit(f'{a.game}-{a.key} already in sources.json')
    dst = LIB / 'src' / f'tp-{a.key}.mp4'
    if dst.exists(): sys.exit(f'{dst} exists; pick another key or remove it')
    shutil.copy2(src, dst)
    res, fps, dur = probe(dst)
    entry = {'key': a.key, 'vid': a.key, 'game': a.game, 'title': a.title, 'channel': a.creator,
             'uploaded': datetime.date.today().isoformat(), 'kind': a.kind, 'file': str(dst.relative_to(ROOT)) if str(dst).startswith(str(ROOT)) else str(dst),
             'url': a.url, 'rockstar_channel': False, 'reference_only': False, 'res': res, 'fps': fps, 'dur': dur,
             'license': a.license, 'creator': a.creator, 'audio': a.audio}
    S.append(entry)
    json.dump(S, open(LIB / 'sources.json', 'w'), indent=1)
    print(f'copied -> {dst}  {res} {fps} fps {dur} s; sources.json +1')
    subprocess.run([sys.executable, str(TOOLS / 'split.py'), f'{a.game}-{a.key}'], check=True)
    auto = json.load(open(LIB / 'auto' / f'{a.game}-{a.key}.json'))
    desc = a.desc or a.title
    tags = {r['id']: {'subject': [], 'framing': 'wide', 'follow': False, 'tod': 'n/a', 'desc': desc,
                      'has_logo': False, 'has_title_card': False, 'has_hud': False, 'has_subtitles': False,
                      'usable': True, 'hero': 0} for r in auto['shots']}
    tf = LIB / 'tags' / f'{a.game}-{a.key}.json'
    json.dump(tags, open(tf, 'w'), indent=1)
    print(f'wrote {tf} ({len(tags)} placeholder records: replace desc per shot, add subject/tod/flags/hero, then re-run merge.py)')
    subprocess.run([sys.executable, str(TOOLS / 'merge.py')], check=True, stdout=subprocess.DEVNULL)
    ids = [r['id'] for r in auto['shots']]
    print(f'new ids ({len(ids)}):', ' '.join(ids))


if __name__ == '__main__':
    main()
