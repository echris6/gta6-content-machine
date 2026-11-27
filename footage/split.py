#!/usr/bin/python3
"""Shot-split + auto-analyse the official footage library (footage/library/).

For every source in footage/library/sources.json:
  1. ffmpeg scene detection (select=gt(scene,T)) -> cut points; shots < MIN_LEN dropped,
     shots > LONG split into ~CHUNK s pieces (gameplay long takes).
  2. per shot: mid-frame thumb (480 px wide JPG) -> footage/library/thumbs/<id>.jpg
     and auto measurements: letterbox, dominant colours, motion (Farneback optical flow
     around the mid-frame), text-safe sides (edge density), luma, near-black card hint.
Writes footage/library/auto/<key>.json. Visual tags (subject, camera, ...) are merged
later by footage/merge.py.
usage: python3 footage/split.py [key ...]   (needs opencv-python + numpy)
"""
import json, re, subprocess, sys, os
from multiprocessing import Pool
from pathlib import Path
import cv2, numpy as np

ROOT = Path(__file__).resolve().parents[1]                     # the repo
LIB = Path(os.environ.get('FOOTAGE_LIB') or 'footage/library')   # the library folder (env FOOTAGE_LIB overrides; relative = to the repo)
LIB = LIB if LIB.is_absolute() else ROOT / LIB
LIBREL = str(LIB.relative_to(ROOT)) if str(LIB).startswith(str(ROOT)) else str(LIB)
THUMBS, AUTO = LIB / 'thumbs', LIB / 'auto'
SCENE_T, MIN_LEN, LONG, CHUNK = 0.25, 0.5, 12.0, 7.0


def cuts(path, dur):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(path), '-an', '-vf',
                        f"scale=256:-2,select='gt(scene,{SCENE_T})',showinfo", '-f', 'null', '-'],
                       capture_output=True, text=True)
    ts = sorted(float(m) for m in re.findall(r'pts_time:([0-9.]+)', r.stderr))
    pts = [0.0] + [t for t in ts if 0.05 < t < dur - 0.05] + [dur]
    shots = []
    for a, b in zip(pts, pts[1:]):
        if b - a < MIN_LEN: continue
        if b - a > LONG:
            n = int(round((b - a) / CHUNK)); step = (b - a) / n
            shots += [(a + i * step, a + (i + 1) * step, True) for i in range(n)]
        else:
            shots.append((a, b, False))
    return shots


def grab(cap, t):
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000.0)
    ok, f = cap.read()
    return f if ok else None


def letterbox(gray):
    h = gray.shape[0]; rows = gray.mean(1)
    top = 0
    while top < h // 3 and rows[top] < 12: top += 1
    bot = 0
    while bot < h // 3 and rows[h - 1 - bot] < 12: bot += 1
    return top / h, bot / h


NAMES = [  # hue ranges (OpenCV H 0..180)
    (0, 8, 'red'), (8, 20, 'orange'), (20, 33, 'yellow'), (33, 78, 'green'), (78, 95, 'teal'),
    (95, 128, 'blue'), (128, 150, 'purple'), (150, 172, 'pink'), (172, 181, 'red')]


def cname(bgr):
    hsv = cv2.cvtColor(np.uint8([[bgr]]), cv2.COLOR_BGR2HSV)[0, 0]
    h, s, v = int(hsv[0]), int(hsv[1]), int(hsv[2])
    if v < 40: return 'black'
    if s < 40: return 'white' if v > 200 else 'grey'
    if 8 <= h < 25 and v < 150: return 'brown'
    for a, b, n in NAMES:
        if a <= h < b: return n
    return 'grey'


def colours(img):
    small = cv2.resize(img, (96, 54), interpolation=cv2.INTER_AREA).reshape(-1, 3).astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
    _, lab, cen = cv2.kmeans(small, 4, None, crit, 2, cv2.KMEANS_PP_CENTERS)
    share = np.bincount(lab.ravel(), minlength=4) / len(lab)
    out, seen = [], set()
    for i in np.argsort(-share):
        b, g, r = (int(x) for x in cen[i]); n = cname((b, g, r))
        out.append({'hex': f'#{r:02x}{g:02x}{b:02x}', 'name': n, 'share': round(float(share[i]), 2)})
    names = []
    for c in out:
        if c['name'] not in seen and c['share'] >= 0.1: seen.add(c['name']); names.append(c['name'])
    return out, names


def text_safe(img):
    g = cv2.cvtColor(cv2.resize(img, (480, int(480 * img.shape[0] / img.shape[1]))), cv2.COLOR_BGR2GRAY)
    e = cv2.Canny(g, 60, 160) > 0; h, w = g.shape
    zones = {'top': (slice(0, int(h * .25)), slice(None)), 'bottom': (slice(int(h * .75), h), slice(None)),
             'left': (slice(None), slice(0, int(w * .3))), 'right': (slice(None), slice(int(w * .7), w))}
    dens = {k: float(e[v].mean()) for k, v in zones.items()}
    std = {k: float(g[v].std()) for k, v in zones.items()}
    safe = [k for k in sorted(dens, key=dens.get) if dens[k] < 0.05 and std[k] < 55]
    return safe, {k: round(v, 3) for k, v in dens.items()}


def motion(a, b, dt):
    W = 320
    ga = cv2.cvtColor(cv2.resize(a, (W, W * a.shape[0] // a.shape[1])), cv2.COLOR_BGR2GRAY)
    gb = cv2.cvtColor(cv2.resize(b, (W, W * b.shape[0] // b.shape[1])), cv2.COLOR_BGR2GRAY)
    fl = cv2.calcOpticalFlowFarneback(ga, gb, None, 0.5, 3, 21, 3, 5, 1.2, 0)
    fl = fl / max(dt, 1e-3) * 0.1          # px per 0.1 s at 320 px width
    h, w = ga.shape
    dx, dy = float(np.median(fl[..., 0])), float(np.median(fl[..., 1]))
    mag = float(np.median(np.hypot(fl[..., 0], fl[..., 1])))
    yy, xx = np.mgrid[0:h, 0:w]; rx, ry = xx - w / 2, yy - h / 2; rn = np.hypot(rx, ry) + 1e-6
    div = float(np.mean((fl[..., 0] * rx + fl[..., 1] * ry) / rn))
    speed = 'static' if mag < 0.35 else 'slow' if mag < 1.6 else 'med' if mag < 5 else 'fast'
    if speed == 'static': d = 'none'
    elif abs(div) > 0.6 * max(abs(dx), abs(dy)) and abs(div) > 0.3: d = 'in' if div > 0 else 'out'
    elif abs(dx) >= abs(dy): d = 'right' if dx > 0 else 'left'
    else: d = 'down' if dy > 0 else 'up'
    return {'dir': d, 'speed': speed, 'flow_px': round(mag, 2), 'dx': round(dx, 2), 'dy': round(dy, 2), 'div': round(div, 2)}


def do_source(src):
    key, path = src['key'], ROOT / src['file']
    if not path.exists(): return f"{src['game']}-{key}", 'missing'
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    dur = cap.get(cv2.CAP_PROP_FRAME_COUNT) / fps
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    out = []
    for n, (a, b, chunk) in enumerate(cuts(path, dur), 1):
        sid = f"{src['game']}-{key}-{n:03d}"; mid = (a + b) / 2
        f = grab(cap, mid)
        if f is None: continue
        dt = min(0.2, (b - a) / 4)
        f2 = grab(cap, min(mid + dt, b - 0.04))
        th = cv2.resize(f, (480, int(480 * H / W)), interpolation=cv2.INTER_AREA)
        cv2.imwrite(str(THUMBS / f'{sid}.jpg'), th, [cv2.IMWRITE_JPEG_QUALITY, 85])
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        lt, lb = letterbox(g)
        act = f[int(lt * H): H - int(lb * H)] if (lt + lb) < 0.8 else f
        cols, names = colours(act)
        safe, dens = text_safe(act)
        ga = cv2.cvtColor(act, cv2.COLOR_BGR2GRAY)
        rec = {'id': sid, 'in': round(a, 3), 'out': round(b, 3), 'dur': round(b - a, 3), 'chunk_of_long_take': chunk,
               'thumb': f'{LIBREL}/thumbs/{sid}.jpg',
               'letterbox': {'top': round(lt, 3), 'bottom': round(lb, 3)},
               'has_letterbox': lt > 0.04 and lb > 0.04,
               'colors': cols, 'color_names': names, 'text_safe': safe, 'edge_density': dens,
               'luma': round(float(ga.mean()), 1), 'dark_frac': round(float((ga < 25).mean()), 3)}
        rec['motion'] = motion(f, f2, dt) if f2 is not None else {'dir': 'none', 'speed': 'static'}
        out.append(rec)
    cap.release()
    (AUTO / f"{src['game']}-{key}.json").write_text(json.dumps({'key': key, 'vid': src['vid'], 'dur': round(dur, 3), 'res': f'{W}x{H}', 'fps': round(fps, 3), 'shots': out}, indent=1))
    return f"{src['game']}-{key}", len(out)


if __name__ == '__main__':
    THUMBS.mkdir(parents=True, exist_ok=True); AUTO.mkdir(parents=True, exist_ok=True)
    S = json.load(open(LIB / 'sources.json'))
    want = set(sys.argv[1:])
    todo = [s for s in S if (not want or s['key'] in want or f"{s['game']}-{s['key']}" in want)]
    with Pool(8) as p:
        for k, n in p.imap_unordered(do_source, todo): print(k, n, flush=True)
