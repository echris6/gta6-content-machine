"""Evidence pack for a blind Short critic: everything the critic brief asks it to look at, extracted mechanically in ~1 min.

usage: python3 shortform/critic/evidence.py VIDEO OUTDIR [--no-scribe]

Mechanical on purpose (fixed-rate sampling + automatic cut detection), so the pack never steers the critic toward
what the editor wants it to see. Writes OUTDIR/INDEX.md describing every file, plus:
  sheets/flip_XX.png     every 3rd frame (10 fps), 3 s per sheet, timestamped tiles - the whole video
  sheets/hook.png        0-3 s at 30 fps (every frame)
  sheets/contact.png     2 fps over the whole video
  sheets/phone_XX.png    1 fps at phone size (360x640, or 640x360 for a 16:9 film)
  cuts/cut_NNN.png       every detected cut (cam band or gameplay band), -3..+3 frames
  captions/words_XX.png  a frame 1 frame after each spoken word starts (from a fresh transcript of the Short itself),
                         labelled with the word heard and its time - compare with the caption on screen
  frames/tNN.N.jpg       full-size frames at 1 fps
  audio/waveform.png     RMS + peak envelope with cut markers; audio/levels.csv (50 ms RMS/peak); audio/ebur128.txt
  stats.json             duration, fps, loudness, flagged flash/black/white frames, freezes, silences, clipping, cut pops
"""
import json, os, subprocess, sys, time, concurrent.futures as cf
import numpy as np
from PIL import Image, ImageDraw, ImageFont

VIDEO, OUT = sys.argv[1], sys.argv[2]
SCRIBE = "--no-scribe" not in sys.argv
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # the repo root (shortform/critic/ -> ..)
sys.path.insert(0, ROOT)
for d in ("sheets", "cuts", "captions", "frames", "audio"): os.makedirs(os.path.join(OUT, d), exist_ok=True)
P = lambda *a: os.path.join(OUT, *a)

def run(cmd, **kw): return subprocess.run(cmd, check=True, capture_output=True, **kw)
probe = json.loads(run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,nb_frames:format=duration",
                        "-of", "json", VIDEO]).stdout)
st = probe["streams"][0]; W, H = st["width"], st["height"]; num, den = map(int, st["r_frame_rate"].split("/")); FPS = num / den
DUR = float(probe["format"]["duration"])
try: FONT = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22); SMALL = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 18)
except OSError: FONT = SMALL = ImageFont.load_default()

# ---------- decode every frame once at 216x384 ----------
LAND = W > H
TW, TH = (384, 216) if LAND else (216, 384)   # landscape films get 16:9 tiles
PW, PH = (640, 360) if LAND else (360, 640)   # phone-size view
raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", VIDEO, "-vf", f"scale={TW}:{TH}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                     check=True, capture_output=True).stdout
F = np.frombuffer(raw, np.uint8).reshape(-1, TH, TW, 3); N = len(F)
Y = F.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
yavg = Y.mean(axis=(1, 2))

def label(img, text, font=FONT):
    d = ImageDraw.Draw(img); x0, y0, x1, y1 = d.textbbox((0, 0), text, font=font)
    d.rectangle([0, 0, x1 - x0 + 10, y1 - y0 + 8], fill=(0, 0, 0)); d.text((5, 3 - y0), text, fill=(255, 230, 60), font=font); return img
def tile(i, text=None):
    im = Image.fromarray(F[min(max(i, 0), N - 1)]); return label(im, text if text is not None else f"{i / FPS:.2f}s f{i}")
def sheet(tiles, cols, path):
    rows = (len(tiles) + cols - 1) // cols; S = Image.new("RGB", (cols * TW, rows * TH), (20, 20, 20))
    for k, t in enumerate(tiles): S.paste(t, ((k % cols) * TW, (k // cols) * TH))
    S.save(path, optimize=True)

# ---------- cuts: per-band frame difference spikes (stacked layouts cut the bands independently) ----------
def band_cuts(y0, y1):
    d = np.abs(np.diff(Y[:, y0:y1], axis=0)).mean(axis=(1, 2)); cuts = []
    for i in range(len(d)):
        nb = np.concatenate([d[max(0, i - 6):i], d[i + 1:i + 7]])
        if d[i] > 14 and d[i] > 3.0 * (np.median(nb) + 1): cuts.append(i + 1)
    return cuts, d
seam = None
# a stacked layout has a dark seam row in the upper half; per-frame row means, median over frames (robust to captions crossing it)
dark = np.median(Y.mean(axis=2), axis=0)
lo, hi = int(TH * 0.15), int(TH * 0.55); r0 = lo + int(np.argmin(dark[lo:hi]))
seam = r0 if (not LAND and dark[r0] < 0.65 * np.median(dark[lo:hi])) else None
bands = [(0, seam), (seam + 2, TH)] if seam else [(0, TH)]
cutset = {}
for bi, (a, b) in enumerate(bands):
    cs, _ = band_cuts(a, b)
    for c in cs: cutset.setdefault(c, []).append(["cam/top", "gameplay/bottom"][bi] if seam else "frame")
CUTS = sorted(cutset)
dfull = np.abs(np.diff(Y, axis=0)).mean(axis=(1, 2))

# ---------- flags: flash / black / white frames, freezes ----------
flags = []
for i in range(1, N - 1):
    if yavg[i] < 18: flags.append({"t": round(i / FPS, 3), "frame": i, "what": f"near-black frame (mean luma {yavg[i]:.0f})"})
    elif yavg[i] > 235: flags.append({"t": round(i / FPS, 3), "frame": i, "what": f"near-white frame (mean luma {yavg[i]:.0f})"})
    elif abs(yavg[i] - yavg[i - 1]) > 30 and abs(yavg[i] - yavg[i + 1]) > 30 and np.sign(yavg[i] - yavg[i - 1]) == np.sign(yavg[i] - yavg[i + 1]):
        flags.append({"t": round(i / FPS, 3), "frame": i, "what": f"one-frame luma spike ({yavg[i - 1]:.0f} -> {yavg[i]:.0f} -> {yavg[i + 1]:.0f})"})
freezes, run_start = [], None
for i, v in enumerate(np.append(dfull, 99)):
    if v < 0.35 and run_start is None: run_start = i
    elif v >= 0.35 and run_start is not None:
        if i - run_start >= 6: freezes.append({"from": round(run_start / FPS, 3), "to": round((i + 1) / FPS, 3), "frames": i + 1 - run_start})
        run_start = None

# ---------- sheets ----------
jobs = []
def mk_flip():
    per = int(round(3 * FPS)); step = max(1, int(round(FPS / 10)))
    for k, s in enumerate(range(0, N, per)): sheet([tile(i) for i in range(s, min(N, s + per), step)], 10, P("sheets", f"flip_{k:02d}.png"))
def mk_hook(): sheet([tile(i) for i in range(0, min(N, int(3 * FPS)))], 15, P("sheets", "hook.png"))
def mk_contact(): sheet([tile(int(round(t * FPS))) for t in np.arange(0, DUR, 0.5) if int(round(t * FPS)) < N], 12, P("sheets", "contact.png"))
def mk_cuts():
    for k, c in enumerate(CUTS): sheet([tile(i, f"{i / FPS:.2f}s {'CUT ' if i == c else ''}{'+' if i > c else ''}{i - c}") for i in range(c - 3, c + 4)], 7, P("cuts", f"cut_{k:03d}.png"))
def mk_phone():
    ims = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", VIDEO, "-vf", f"select=not(mod(n\\,{int(round(FPS))})),scale={PW}:{PH}:flags=area", "-fps_mode", "vfr", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         check=True, capture_output=True).stdout
    A = np.frombuffer(ims, np.uint8).reshape(-1, PH, PW, 3)
    for k in range(0, len(A), 8):
        S = Image.new("RGB", ((4 if LAND else 8) * PW, ((2 if LAND else 1) * PH)), (20, 20, 20))
        for j, a in enumerate(A[k:k + 8]): S.paste(label(Image.fromarray(a), f"{k + j:.0f}s"), (((j % 4) * PW, (j // 4) * PH) if LAND else (j * PW, 0)))
        S.save(P("sheets", f"phone_{k // 8:02d}.png"), optimize=True)
def mk_frames():
    run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", VIDEO, "-vf", f"select=not(mod(n\\,{int(round(FPS))}))", "-fps_mode", "vfr", "-q:v", "3", P("frames", "t%03d.jpg")])
    for f in sorted(os.listdir(P("frames"))):
        if f.startswith("t") and f[1:4].isdigit(): os.rename(P("frames", f), P("frames", f"t{int(f[1:4]) - 1:02d}.0s.jpg"))

# ---------- audio ----------
AUD = {}
def mk_audio():
    pcm = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", VIDEO, "-vn", "-ac", "2", "-ar", "48000", "-f", "f32le", "-"], check=True, capture_output=True).stdout
    st2 = np.frombuffer(pcm, np.float32).reshape(-1, 2); clipped = int((np.abs(st2) >= 0.999).sum())
    a = np.abs(st2).max(axis=1) * np.sign(st2[:, 0] + 1e-12); hop = 2400; n = len(a) // hop   # per-sample max over channels (no downmix gain)
    blk = a[:n * hop].reshape(n, hop); rms = 20 * np.log10(np.sqrt((blk ** 2).mean(axis=1)) + 1e-9); pk = 20 * np.log10(np.abs(blk).max(axis=1) + 1e-9)
    with open(P("audio", "levels.csv"), "w") as f:
        f.write("t,rms_db,peak_db\n"); [f.write(f"{k * 0.05:.2f},{rms[k]:.1f},{pk[k]:.1f}\n") for k in range(n)]
    sil, s0 = [], None
    for k in range(n + 1):
        q = rms[k] < -45 if k < n else False
        if q and s0 is None: s0 = k
        elif not q and s0 is not None:
            if (k - s0) * 0.05 >= 0.25: sil.append({"from": round(s0 * 0.05, 2), "to": round(k * 0.05, 2)})
            s0 = None
    pops = []
    for c in CUTS:   # a click at an edit: a 5 ms burst far above the 50 ms around it
        i = int(c / FPS * 48000); w = a[max(0, i - 2400):i + 2400]
        if len(w) < 4800: continue
        env = np.abs(w).reshape(-1, 240).max(axis=1); base = np.median(env) + 1e-6
        if env.max() / base > 8 and env.max() > 0.2: pops.append({"t": round(c / FPS, 3), "ratio": round(float(env.max() / base), 1)})
    AUD.update({"clipped_samples": clipped, "silences_below_-45dB": sil, "possible_pops_at_cuts": pops})
    eb = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", VIDEO, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    summ = eb[eb.rindex("Summary:"):]; open(P("audio", "ebur128.txt"), "w").write(summ)
    import re
    g = lambda k: float(re.search(k + r":\s+(-?[0-9.]+)", summ).group(1))
    AUD.update({"integrated_lufs": g("I"), "lra_lu": g("LRA"), "true_peak_dbtp": g("Peak")})
    # waveform: RMS (filled) + peak (line), 1 px = 10 ms, cut markers in red, second ticks
    Wd = int(DUR * 100) + 1; Hd = 300; img = Image.new("RGB", (Wd, Hd + 24), (14, 14, 18)); d = ImageDraw.Draw(img)
    ydb = lambda v: int(Hd - (max(v, -60) + 60) / 60 * Hd)
    for x in range(Wd):
        k = int(x / 100 / 0.05)
        if k >= n: break
        d.line([(x, Hd), (x, ydb(rms[k]))], fill=(70, 150, 255)); d.point((x, ydb(pk[k])), fill=(255, 255, 255))
    for c in CUTS: d.line([(int(c / FPS * 100), 0), (int(c / FPS * 100), Hd)], fill=(255, 60, 60))
    for s in range(int(DUR) + 1):
        d.line([(s * 100, Hd), (s * 100, Hd + 6)], fill=(200, 200, 200)); d.text((s * 100 + 2, Hd + 4), f"{s}s", fill=(200, 200, 200), font=SMALL)
    for db in (-14, -24, -40): d.line([(0, ydb(db)), (Wd, ydb(db))], fill=(80, 80, 80)); d.text((2, ydb(db) - 18), f"{db} dB", fill=(150, 150, 150), font=SMALL)
    img.save(P("audio", "waveform.png"), optimize=True)

# ---------- fresh transcript of the Short itself + caption-check sheets ----------
WORDS = []
def mk_scribe():
    if not SCRIBE: return
    from lib.keys import key as _key
    key = _key("ELEVENLABS_API_KEY", required=False)
    if not key: print("no ELEVENLABS_API_KEY: skipping the fresh transcript (captions/ sheets)", file=sys.stderr); return
    mp3 = P("audio", "short.mp3"); run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", VIDEO, "-vn", "-ac", "1", "-b:a", "96k", mp3])
    for attempt in range(2):   # an API error comes back as JSON without "words": report it (never the key) and retry once
        r = subprocess.run(["curl", "-s", "-X", "POST", "https://api.elevenlabs.io/v1/speech-to-text", "-H", "@-",
                            "-F", "model_id=scribe_v1", "-F", "timestamps_granularity=word", "-F", "diarize=true", "-F", f"file=@{mp3}"],
                           input=f"xi-api-key: {key}\n", capture_output=True, text=True, check=True)   # header on stdin: never in the process list
        try: js = json.loads(r.stdout)
        except ValueError: js = {"detail": r.stdout[:300]}
        if "words" in js: break
        print("scribe error:", str(js.get("detail", js))[:300], file=sys.stderr); time.sleep(3)
    os.remove(mp3)
    if "words" not in js: raise SystemExit("scribe failed: no transcript (see error above); rerun, or pass --no-scribe")
    WORDS.extend([{"w": w["text"], "t": round(w["start"], 3), "e": round(w["end"], 3), "spk": w.get("speaker_id")} for w in js.get("words", []) if w.get("type") == "word"])
    json.dump(WORDS, open(P("audio", "transcript_of_short.json"), "w"), indent=0)
    tiles = [tile(int(round(w["t"] * FPS)) + 1, f'{w["t"]:.2f}s heard: "{w["w"]}"') for w in WORDS]
    for k in range(0, len(tiles), 20): sheet(tiles[k:k + 20], 10, P("captions", f"words_{k // 20:02d}.png"))

with cf.ThreadPoolExecutor(8) as ex:
    futs = [ex.submit(f) for f in (mk_flip, mk_hook, mk_contact, mk_cuts, mk_phone, mk_frames, mk_audio, mk_scribe)]
    for f in futs: f.result()

stats = {"video": os.path.basename(VIDEO), "width": W, "height": H, "fps": round(FPS, 3), "frames": N, "duration_s": round(DUR, 3),
         "stacked_layout_seam_y_fullres": round(seam * H / TH) if seam else None,
         "cuts": [{"t": round(c / FPS, 3), "frame": c, "bands": cutset[c], "file": f"cuts/cut_{k:03d}.png"} for k, c in enumerate(CUTS)],
         "flagged_frames": flags, "frozen_spans_6plus_frames": freezes, "audio": AUD, "words_heard": len(WORDS)}
json.dump(stats, open(P("stats.json"), "w"), indent=1)
open(P("INDEX.md"), "w").write(f"""# Evidence pack: {os.path.basename(VIDEO)}
{W}x{H}, {FPS:.3g} fps, {N} frames, {DUR:.2f} s. Generated mechanically: fixed-rate sampling + automatic cut detection. Every tile is labelled with its time.
If anything here looks off, extract more yourself from the video with ffmpeg - this pack is a starting point, not a limit.

- `sheets/hook.png`: every frame of 0-3 s (15 per row).
- `sheets/flip_XX.png`: every 3rd frame (10 fps), 3 s per sheet: the whole video, including every graphic's entrance, peak and exit.
- `sheets/contact.png`: 2 fps overview. `sheets/phone_XX.png`: 1 fps at 360x640 (phone size).
- `cuts/cut_NNN.png`: {len(CUTS)} detected cuts, frames -3..+3 (listed with which band cut in `stats.json`).
- `captions/words_XX.png`: one frame (1 frame after onset) per word in a fresh transcript of the Short's own audio, labelled with what is heard: compare with the caption on screen. Raw words: `audio/transcript_of_short.json` (machine transcript: may mishear, speakers machine-guessed).
- `frames/tNN.0s.jpg`: full-size frames at 1 fps.
- `audio/waveform.png`: RMS (blue) + peak (white) per 10 ms, red lines = detected cuts, grid at -14/-24/-40 dB. `audio/levels.csv`: 50 ms RMS/peak. `audio/ebur128.txt`: loudness summary.
- `stats.json`: loudness ({AUD.get('integrated_lufs')} LUFS, {AUD.get('true_peak_dbtp')} dBTP, LRA {AUD.get('lra_lu')}), clipped samples ({AUD.get('clipped_samples')}), silences, possible pops at cuts, flagged flash/black/white frames ({len(flags)}), frozen spans ({len(freezes)}).
""")
print(f"evidence pack: {N} frames, {len(CUTS)} cuts, {len(WORDS)} words, {len(flags)} flagged frames, {len(freezes)} freezes -> {OUT}")
