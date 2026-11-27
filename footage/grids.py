#!/usr/bin/python3
"""Labelled thumbnail grids from footage/library/auto/*.json.
usage:
  grids.py review OUTDIR [N]         -> OUTDIR/<game>-<key>-NN.jpg, N thumbs per grid (default 20), for visual tagging
  grids.py sheets                    -> footage/library/sheets/<game>-NN.jpg contact sheets of usable shots (from index.json)
"""
import json, sys, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]                     # the repo
LIB = Path(os.environ.get('FOOTAGE_LIB') or 'footage/library')   # the library folder (env FOOTAGE_LIB overrides; relative = to the repo)
LIB = LIB if LIB.is_absolute() else ROOT / LIB
LIBREL = str(LIB.relative_to(ROOT)) if str(LIB).startswith(str(ROOT)) else str(LIB)
TW, TH, LB, COLS = 384, 216, 26, 5
def _font(size):
    for f in ('/System/Library/Fonts/Supplemental/Arial Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
        try: return ImageFont.truetype(f, size)
        except OSError: pass
    return ImageFont.load_default()
FONT = _font(19)


def grid(items, out, cols=COLS, title=None, tw=TW, th=TH, font=None):
    TW, TH = tw, th; f = font or FONT; LB = 26 if f is FONT else 18
    rows = (len(items) + cols - 1) // cols
    top = 34 if title else 0
    im = Image.new('RGB', (cols * TW, top + rows * (TH + LB)), (18, 18, 20))
    d = ImageDraw.Draw(im)
    if title: d.text((8, 6), title, fill=(255, 255, 255), font=FONT)
    for i, (label, thumb) in enumerate(items):
        x, y = (i % cols) * TW, top + (i // cols) * (TH + LB)
        try:
            t = Image.open(ROOT / thumb).convert('RGB').resize((TW - 4, TH - 4))
            im.paste(t, (x + 2, y + LB + 2))
        except Exception:
            pass
        d.text((x + 5, y + 2), label, fill=(255, 220, 90), font=f)
    im.save(out, quality=82)


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'review':
        outdir = Path(sys.argv[2]); outdir.mkdir(parents=True, exist_ok=True)
        n = int(sys.argv[3]) if len(sys.argv) > 3 else 20
        only = set(sys.argv[4:])
        for f in sorted((LIB / 'auto').glob('*.json')):
            if only and f.stem not in only: continue
            d = json.load(open(f)); sh = d['shots']
            for j in range(0, len(sh), n):
                part = sh[j:j + n]
                grid([(s['id'] + f"  {s['dur']:.1f}s", s['thumb']) for s in part], outdir / f'{f.stem}-{j // n:02d}.jpg')
            print(f.stem, len(sh))
    elif mode == 'sheets':
        idx = json.load(open(LIB / 'index.json'))
        (LIB / 'sheets').mkdir(exist_ok=True)
        for game in sorted({s['game'] for s in idx['shots']}):
            sh = [s for s in idx['shots'] if s['game'] == game and s['usable']]
            small = _font(14)
            out = LIB / 'sheets' / f'{game}.jpg'
            grid([(s['id'].split('-', 1)[1], s['thumb']) for s in sh], out, cols=10, tw=240, th=135, font=small,
                 title=f'{game.upper()}  all {len(sh)} usable official shots (label = id without the game prefix)')
            print(out.name, len(sh))
            per = 60
            for j in range(0, len(sh), per):
                part = sh[j:j + per]
                out = LIB / 'sheets' / f'{game}-{j // per + 1:02d}.jpg'
                grid([(s['id'], s['thumb']) for s in part], out, cols=6,
                     title=f'{game.upper()}  usable official shots {j + 1}-{j + len(part)} of {len(sh)}')
                print(out.name, len(part))
