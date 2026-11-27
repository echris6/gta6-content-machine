"""Download each sampled video (long-form: 4 sections; shorts/TikTok: whole)
at low resolution, extract timestamped frames and build labelled contact sheets.

research/gta-niche/clips/<key>/      downloaded media (video only)
research/gta-niche/frames/<key>/     t00012.jpg = frame at 12 s of the source
research/gta-niche/sheets/<key>-NN.jpg  contact sheets, each cell stamped with its frame name
Usage: fetch_frames.py [limit]  (reads research/gta-niche/sample.json)
"""
import json, subprocess, sys, glob, os, concurrent.futures as cf
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageStat

R = Path(__file__).resolve().parents[2] / "research/gta-niche"
YT = []
FONT = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 18)

def key(s): return ("tt-" if s["src"] == "tiktok" else "yt-") + s["id"]

def sh(cmd, timeout=900):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)

def download(s):
    d = R / "clips" / key(s); d.mkdir(parents=True, exist_ok=True)
    if [f for f in d.iterdir() if f.suffix in (".mp4", ".webm", ".mkv") and f.stat().st_size > 10000]: return d
    if s["src"] != "tiktok" and os.environ.get("NO_YT_DL"): return d  # YouTube media comes from Apify (apify_fetch.py)
    if s["src"] == "tiktok":
        sh(["yt-dlp", s["url"], "-f", "best[height<=1024]/best", "-o", str(d / "full.%(ext)s"), "--no-warnings"])
    elif s["src"] == "yt-short":
        sh(["yt-dlp", f"https://www.youtube.com/watch?v={s['id']}", *YT, "-f", "18/b[height<=640]", "-o", str(d / "full.%(ext)s"), "--no-warnings"])
    else:
        dur = int(s["dur"]); secs = [(0, min(150, dur))]
        for frac in (0.35, 0.65):
            a = int(dur * frac); secs.append((a, min(a + 60, dur)))
        secs.append((max(dur - 75, 0), dur))
        args = []
        for a, b in secs: args += ["--download-sections", f"*{a}-{b}"]
        sh(["yt-dlp", f"https://www.youtube.com/watch?v={s['id']}", *YT, "-f", "18/b[height<=480]",
            *args, "--force-keyframes-at-cuts", "-o", str(d / "s%(section_start)05d.%(ext)s"), "--no-warnings"], timeout=1800)
    return d

def frames(s, d):
    out = R / "frames" / key(s); out.mkdir(parents=True, exist_ok=True)
    if list(out.glob("t*.jpg")): return out
    step = 4 if s["src"] == "yt-long" else 1.5
    full = [f for f in d.iterdir() if f.stem == "full" and f.suffix in (".mp4", ".webm", ".mkv")]
    if s["src"] == "yt-long" and full:  # whole file (Apify): sample the same four sections
        dur = int(s["dur"]); secs = [(0, min(150, dur))]
        for frac in (0.35, 0.65):
            a = int(dur * frac); secs.append((a, min(a + 60, dur)))
        secs.append((max(dur - 75, 0), dur))
        for a, b in secs:
            tmp = out / f"_{a}"; tmp.mkdir(exist_ok=True)
            sh(["ffmpeg", "-loglevel", "error", "-ss", str(a), "-t", str(b - a), "-i", str(full[0]), "-vf", f"fps=1/{step},scale=640:-2", "-q:v", "4", str(tmp / "%05d.jpg")])
            for i, g in enumerate(sorted(tmp.glob("*.jpg"))):
                g.rename(out / f"t{a + i * step:05d}.jpg")
            tmp.rmdir()
        return out
    for f in sorted(list(d.glob("*.mp4")) + list(d.glob("*.webm")) + list(d.glob("*.mkv"))):
        start = int(f.stem[1:]) if f.stem.startswith("s") and f.stem[1:].isdigit() else 0
        tmp = out / f"_{f.stem}"; tmp.mkdir(exist_ok=True)
        sh(["ffmpeg", "-loglevel", "error", "-i", str(f), "-vf", f"fps=1/{step},scale='if(gt(iw,ih),640,360)':-2", "-q:v", "4", str(tmp / "%05d.jpg")])
        for i, g in enumerate(sorted(tmp.glob("*.jpg"))):
            t = start + i * step
            g.rename(out / (f"t{int(t):05d}.jpg" if float(t).is_integer() else f"t{t:07.1f}.jpg"))
        tmp.rmdir()
    return out

def sheets(s, fdir):
    if glob.glob(str(R / "sheets" / f"{key(s)}-*.jpg")): return
    (R / "sheets").mkdir(exist_ok=True)
    fs = sorted(fdir.glob("t*.jpg"))
    kept, prev = [], None
    for f in fs:  # drop near-duplicate consecutive frames
        im = Image.open(f).convert("L").resize((64, 64))
        if prev is not None and ImageStat.Stat(ImageChops.difference(im, prev)).mean[0] < 2.0: continue
        kept.append(f); prev = im
    if not kept: return
    w0, h0 = Image.open(kept[0]).size
    portrait = h0 > w0
    cols, rows = (6, 2) if portrait else (4, 3)
    cw, ch = (300, int(300 * h0 / w0)) if portrait else (480, int(480 * h0 / w0))
    per = cols * rows
    for n in range(0, len(kept), per):
        sheet = Image.new("RGB", (cols * cw, rows * (ch + 26)), "white")
        dr = ImageDraw.Draw(sheet)
        for i, f in enumerate(kept[n:n + per]):
            x, y = (i % cols) * cw, (i // cols) * (ch + 26)
            sheet.paste(Image.open(f).convert("RGB").resize((cw, ch)), (x, y + 26))
            dr.text((x + 6, y + 3), f.stem, fill="black", font=FONT)
        sheet.save(R / "sheets" / f"{key(s)}-{n // per + 1:02d}.jpg", quality=82)

def one(s):
    try:
        d = download(s); fd = frames(s, d); sheets(s, fd)
        return key(s), len(list(fd.glob("t*.jpg")))
    except Exception as e:
        return key(s), f"ERR {e}"

if __name__ == "__main__":
    S = json.load(open(R / "sample.json"))
    if len(sys.argv) > 1: S = [s for s in S if s["src"] == sys.argv[1]]  # tiktok | yt-short | yt-long
    with cf.ThreadPoolExecutor(6) as ex:
        for k, n in ex.map(one, S): print(k, n, flush=True)
