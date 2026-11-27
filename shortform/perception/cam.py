"""Facecam signals: a face track (Haar at 5 fps, interpolated), mouth-motion energy per frame (mean |dY| over 1/30 s in
a mouth box that follows the face), the streamer's foreground against the room for headroom, and the per-word speaker
guess that combines Scribe's diarisation with the mouth."""
import subprocess
import concurrent.futures as cf
import numpy as np
from scipy import ndimage as ndi
from . import layout as LY

# mouth box inside a Haar face box (x, y, s): lips sit at ~0.72-0.95 of the box height, centred
MOUTH = (0.27, 0.70, 0.73, 0.97)


def decode_gray(src, rect, fps=None):
    x, y, w, h = rect
    vf = f"format=gray,crop={w}:{h}:{x}:{y}" + (f",fps={fps}" if fps else "")
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", src, "-vf", vf, "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w)


def decode_rgb(src, rect, fps):
    x, y, w, h = rect
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", src, "-vf", f"fps={fps},format=rgb24,crop={w}:{h}:{x}:{y}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def face_track(C, fps, det_fps=5, workers=10):
    """Detect every ~fps/det_fps frames; keep the detection nearest the running track (rejects a face in a poster or a
    hand); interpolate up to 0.8 s gaps. Returns per-frame arrays fx, fy, fs (NaN = no face) and the raw detections."""
    N, h, w = C.shape
    step = max(1, int(round(fps / det_fps)))
    idx = list(range(0, N, step))
    with cf.ThreadPoolExecutor(workers) as ex:
        dets = list(ex.map(lambda i: LY.faces(C[i], min_frac=0.12), idx))
    sizes = [d[0][2] for d in dets if d]
    if not sizes: return np.full(N, np.nan), np.full(N, np.nan), np.full(N, np.nan), []
    ms = float(np.median(sizes))
    trk = []; last = None
    for i, d in zip(idx, dets):
        d = [b for b in d if 0.5 * ms <= b[2] <= 2.4 * ms]   # a lean into the camera doubles the face
        if not d: trk.append((i, None)); continue
        if last is None: pick = max(d, key=lambda b: b[2])
        else: pick = min(d, key=lambda b: abs(b[0] + b[2] / 2 - last[0] - last[2] / 2) + abs(b[1] + b[2] / 2 - last[1] - last[2] / 2))
        if last is not None and abs(pick[0] - last[0]) + abs(pick[1] - last[1]) > 1.5 * ms and len(d) > 1: pick = max(d, key=lambda b: b[2])
        trk.append((i, pick)); last = pick
    ki = np.array([i for i, b in trk if b is not None]); kb = np.array([b for _, b in trk if b is not None])
    fx = np.full(N, np.nan); fy = np.full(N, np.nan); fs = np.full(N, np.nan)
    if len(ki) == 0: return fx, fy, fs, trk
    # light smoothing of the detections (Haar boxes jitter a few px), then linear interpolation inside short gaps
    if len(kb) >= 3: kb = np.stack([ndi.median_filter(kb[:, j], size=3, mode="nearest") for j in range(3)], 1)
    allf = np.arange(N)
    for arr, j in ((fx, 0), (fy, 1), (fs, 2)): arr[:] = np.interp(allf, ki, kb[:, j])
    # a frame counts as tracked only near a detection (one detection interval + 3 frames), or inside a gap of <= 0.6 s
    # whose two ends agree (same place, same size): a face that leaves the window must not leave a box on the wall
    lost = np.ones(N, bool)
    for i in ki: lost[max(0, i - step // 2 - 3):i + step // 2 + 4] = False
    for (i0, b0), (i1, b1) in zip(zip(ki[:-1], kb[:-1]), zip(ki[1:], kb[1:])):
        if i1 - i0 <= 0.6 * fps and abs(b1[0] - b0[0]) + abs(b1[1] - b0[1]) <= 0.3 * b0[2] and abs(b1[2] - b0[2]) <= 0.25 * b0[2]: lost[i0:i1 + 1] = False
    fx[lost] = np.nan; fy[lost] = np.nan; fs[lost] = np.nan
    return fx, fy, fs, trk


def mouth_boxes(fx, fy, fs, w, h):
    a, b, c, d = MOUTH
    x0 = np.clip(fx + a * fs, 0, w - 2); x1 = np.clip(fx + c * fs, 1, w); y0 = np.clip(fy + b * fs, 0, h - 2); y1 = np.clip(fy + d * fs, 1, h)
    return x0, y0, x1, y1


def mouth_energy(C, fx, fy, fs, fps):
    """Mean |Y_t - Y_(t-1/30 s)| inside the mouth box at t (luma levels). Also the same for a cheek-height box beside
    it is NOT subtracted: head motion is part of the reading and is handled at the word level (talk vs move)."""
    N, h, w = C.shape; lag = max(1, int(round(fps / 30)))
    x0, y0, x1, y1 = mouth_boxes(fx, fy, fs, w, h)
    e = np.full(N, np.nan)
    for i in range(lag, N):
        if np.isnan(fx[i]): continue
        a, b, c, d = int(x0[i]), int(y0[i]), int(x1[i]), int(y1[i])
        if c - a < 3 or d - b < 3: continue
        e[i] = np.abs(C[i, b:d, a:c].astype(np.int16) - C[i - lag, b:d, a:c]).mean()
    return e


def headroom(src, window, rect, bg, fps, sample_fps=15, thr=45.0):
    """The streamer's silhouette (head, raised arms, controller) crossing the top edge of the cam.
    Streams the cam window in RGB at 15 fps. Foreground = colour distance > 45 from the room (median of the 2 fps cam
    frames, bg) after removing the frame's overall exposure/white-balance shift; opened 3x3, closed 7x7. Only blobs that
    reach down >= 30 % of the window count (a person, not exposure flicker along a ceiling light strip). occupancy =
    fraction of the cam's columns (central 88 %) where such a blob covers the top 3 % of the cam picture (rows from the
    cam rect's top, so the window border never counts). Returns sample times and occupancy."""
    wx, wy, ww, wh = window; rx, ry, rw, rh = rect
    top0 = max(0, ry - wy); band = max(3, int(round(0.03 * rh)))
    xs = slice(max(0, rx - wx) + int(0.06 * rw), max(0, rx - wx) + int(0.94 * rw))
    bgf = bg.astype(np.float32)
    proc = subprocess.Popen(["ffmpeg", "-nostdin", "-v", "error", "-i", src, "-vf", f"fps={sample_fps},format=rgb24,crop={ww}:{wh}:{wx}:{wy}",
                             "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    nb = ww * wh * 3; T, occ = [], []; k = 0
    o3, c7 = np.ones((3, 3), bool), np.ones((7, 7), bool)
    while True:
        buf = proc.stdout.read(nb)
        if len(buf) < nb: break
        d = np.frombuffer(buf, np.uint8).reshape(wh, ww, 3).astype(np.float32) - bgf
        d -= np.median(d[::2, ::2].reshape(-1, 3), axis=0)
        fg = (d * d).sum(-1) > thr * thr
        fg[:top0] = False
        fg = ndi.binary_closing(ndi.binary_opening(fg, o3), c7)
        o = 0.0
        if fg[top0:top0 + band, xs].any():
            lab, n = ndi.label(fg)
            hit = np.unique(lab[top0:top0 + band, xs]); hit = hit[hit > 0]
            sl = ndi.find_objects(lab)
            big = [h for h in hit if sl[h - 1][0].stop - sl[h - 1][0].start >= 0.3 * wh]
            if big: o = float(np.isin(lab[top0:top0 + band, xs], big).any(axis=0).mean())
        T.append(k / sample_fps); occ.append(o); k += 1
    proc.wait()
    return np.array(T), np.array(occ), band


def headroom_events(T, occ, fx, fps, thr=0.03, bridge=0.2, face_ext=0.6):
    """Spans where the silhouette touches the top of the cam (occupancy >= thr), merged across gaps <= bridge s, then
    extended forward through the face track's face-lost run that continues past the touch (head out of frame, thrown
    back or turned away), by at most face_ext s. touch_start/touch_end keep the raw contact span."""
    on = occ >= thr
    dt = T[1] - T[0] if len(T) > 1 else 1 / 15
    segs, s = [], None
    for k, v in enumerate(np.append(on, False)):
        if v and s is None: s = k
        elif not v and s is not None: segs.append([T[s], T[k - 1] + dt, float(occ[s:k].max())]); s = None
    merged = []
    for g in segs:
        if merged and g[0] - merged[-1][1] <= bridge: merged[-1][1] = g[1]; merged[-1][2] = max(merged[-1][2], g[2])
        else: merged.append(g)
    lost = np.isnan(fx); n = len(lost)
    ev = []
    for t0, t1, mx in merged:
        a, b = int(t0 * fps), min(n, int(np.ceil(t1 * fps)))
        e0, e1 = t0, t1
        if b < n and lost[b - 1:b + 1].any():
            j = b
            while j < n and lost[j] and (j / fps - t1) <= face_ext: j += 1
            e1 = max(t1, j / fps)
        fl = float(lost[int(e0 * fps):max(int(e0 * fps) + 1, int(e1 * fps))].mean())
        ev.append({"t": round(float(e0), 3), "start": round(float(e0), 3), "end": round(float(e1), 3),
                   "touch_start": round(float(t0), 3), "touch_end": round(float(t1), 3), "max_top_occupancy": round(mx, 3),
                   "face_lost_frac": round(fl, 2),
                   "conf": round(min(1.0, 0.4 + 1.5 * mx + 0.2 * min((t1 - t0) / 0.3, 1) + 0.15 * (fl > 0.3)), 3)})
    return ev


def attribute(words, energy, fps):
    """Per word: mouth energy = mean over [t - 0.03, max(e, t + 0.2) + 0.03] of the frames with a tracked face, and an
    is_streamer guess. Everything is relative to this clip, because mouth energy scales with cam size and compression:

    1. speaker prior: the Scribe speaker with the highest median word mouth energy is the streamer when it clearly
       beats the rest (>= 1.8x the other speakers' median); another speaker joins only at >= 0.65x the top median.
       Speakers with < 3 measurable words are undecided (their words go by the mouth alone).
    2. decisions are made per phrase (same speaker, gaps < 0.6 s), from the phrase's median mouth energy (needs half
       its words measurable, else diarisation):
       - a streamer-speaker phrase flips to NOT streamer when the mouth is still (<= max(1.3x the non-streamer median,
         0.3x the streamer median)): Scribe often folds a nearby voice into the streamer's speaker id;
       - a non-streamer phrase flips to streamer only on very strong evidence (>= the streamer's own median over a
         phrase of 2+ measured words, >= 1.25x it for one word) - the streamer talks over NPC lines all the time, so
         a moving mouth during an NPC line is weak evidence that the line is his;
       - undecided speakers: above / below the geometric midpoint of the two medians.
    3. words with collapsed timings (zero length, 3+ stacked on one start) or no face keep the phrase / prior decision.
    mouth_rel = mouth / the streamer's median (1.0 = his typical talking level)."""
    N = len(energy)
    starts = {}
    for w in words: starts[round(w["t"], 2)] = starts.get(round(w["t"], 2), 0) + 1
    rows = []
    for i, w in enumerate(words):
        a = int(round((w["t"] - 0.03) * fps)); b = int(round((max(w["e"], w["t"] + 0.2) + 0.03) * fps)) + 1
        seg = energy[max(0, a):min(N, b)]
        vis = float(np.isfinite(seg).mean()) if len(seg) else 0.0
        m = float(np.nanmean(seg)) if np.isfinite(seg).any() and vis >= 0.5 else None
        collapsed = (w["e"] - w["t"] < 0.03) or starts[round(w["t"], 2)] >= 3
        rows.append({"i": i, "w": w["w"], "t": w["t"], "e": w["e"], "spk": w.get("spk"), "mouth": None if m is None else round(m, 2),
                     "face_visible": round(vis, 2), "timing_collapsed": collapsed})
    ok = lambda r: r["mouth"] is not None and not r["timing_collapsed"]
    spk_stats = {}
    for r in rows:
        st = spk_stats.setdefault(r["spk"], {"words": 0, "_m": []}); st["words"] += 1
        if ok(r): st["_m"].append(r["mouth"])
    meds = {s: float(np.median(st["_m"])) for s, st in spk_stats.items() if len(st["_m"]) >= 3}
    streamer_spk, undecided = [], [s for s in spk_stats if s not in meds]
    if meds:
        top = max(meds, key=meds.get)
        others = [m for s, st in spk_stats.items() if s != top for m in st["_m"]]
        if not others or meds[top] >= 1.8 * float(np.median(others)): streamer_spk = [top] + [s for s in meds if s != top and meds[s] >= 0.65 * meds[top]]
        else: undecided = list(spk_stats)   # no speaker stands out: every phrase goes by the mouth
    s_med = float(np.median([m for s in streamer_spk for m in spk_stats[s]["_m"]])) if streamer_spk else (max(meds.values()) if meds else None)
    npc_m = [m for s, st in spk_stats.items() if s not in streamer_spk for m in st["_m"]]
    n_med = float(np.median(npc_m)) if npc_m else (0.25 * s_med if s_med else None)
    for s, st in spk_stats.items():
        ms = st.pop("_m")
        st.update({"mouth_median": round(float(np.median(ms)), 2) if ms else None, "measured_words": len(ms),
                   "is_streamer": s in streamer_spk, "decided": s not in undecided})
    # phrases
    phrases = []
    for r in rows:
        if phrases and phrases[-1][-1]["spk"] == r["spk"] and r["t"] - phrases[-1][-1]["e"] < 0.6: phrases[-1].append(r)
        else: phrases.append([r])
    sw = [r for r in rows if r["spk"] in streamer_spk]
    for ph in phrases:
        spk = ph[0]["spk"]; prior = spk in streamer_spk; und = spk in undecided
        ms = [r["mouth"] for r in ph if ok(r)]
        pm = float(np.median(ms)) if ms and len(ms) >= 0.5 * len(ph) else None   # half the phrase must be measurable
        if s_med is None or pm is None:
            dec, conf, why = prior, 0.5, ("face not tracked for most of the phrase" if pm is None else "no mouth reference") + ": diarisation"
        elif und:
            mid = float(np.sqrt(s_med * max(n_med, 1e-3)))
            dec = pm >= mid; conf = round(min(0.9, 0.55 + 0.3 * abs(np.log(pm / mid))), 3); why = f"speaker undecided: phrase mouth {pm:.2f} vs midpoint {mid:.2f}"
        elif prior:
            lo = max(1.3 * n_med, 0.3 * s_med)
            if pm <= lo: dec, conf, why = False, round(min(0.95, 0.6 + 0.4 * (lo - pm) / lo), 3), f"mouth still over the phrase ({pm:.2f} <= {lo:.2f}): overrides diarisation"
            else: dec, conf, why = True, round(min(0.97, 0.65 + 0.3 * min(1, pm / s_med)), 3), "streamer speaker, mouth moving"
        else:
            need = s_med * (1.0 if len(ms) >= 2 else 1.25)
            overl = any(o["t"] < ph[-1]["e"] and o["e"] > ph[0]["t"] for o in sw)
            if pm >= need and not overl: dec, conf, why = True, 0.6, f"mouth moving as hard as the streamer's own lines ({pm:.2f}): overrides diarisation"
            else:
                dec = False; conf = round(min(0.95, 0.6 + 0.35 * max(0.0, 1 - pm / s_med)), 3)
                why = "other speaker" + (f" (mouth {pm:.2f}: the streamer may be talking over this line)" if pm >= max(1.3 * n_med, 0.3 * s_med) else ", mouth still")
        for r in ph:
            r["is_streamer"] = bool(dec); r["conf"] = conf; r["why"] = why
            r["mouth_rel"] = None if (r["mouth"] is None or not s_med) else round(r["mouth"] / s_med, 2)
            if r["timing_collapsed"]: r["why"] += " (timing collapsed)"
    return rows, spk_stats, streamer_spk, {"streamer_median": None if s_med is None else round(s_med, 2), "other_median": None if n_med is None else round(n_med, 2)}
