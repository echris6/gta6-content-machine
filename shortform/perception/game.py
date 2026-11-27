"""Gameplay signals from every frame at 320x180: luma statistics over the gameplay crop (screen effects), frame
differences + structure correlation over all gameplay pixels (cuts), dense optical flow between distinct frames
(camera motion, local motion, the action's horizontal centre), and the events built from them.

Streams are often 30 fps content in a 60 fps container with an irregular duplicate cadence: motion is measured between
consecutive *distinct* frames and scaled to "per 1/30 s", so a duplicate never reads as a stop and two changes in one
frame-pair never read as a jolt."""
import subprocess
import concurrent.futures as cf
import numpy as np
import cv2

LW, LH = 320, 180
LUMA = np.array([0.299, 0.587, 0.114], np.float32)


def decode_small(src):
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", src, "-vf", f"scale={LW}:{LH}:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, LH, LW, 3)


def frame_stats(G, gmask, crop, workers=8):
    """Per frame: d1 (mean |dY| vs previous frame, gameplay pixels), ncc (structure correlation vs previous), hist (L1/2 of
    16-bin luma histograms vs previous), lum (gameplay mean luma); p10/p50/p90, r/g/b, sat over the crop."""
    N = len(G); x0, y0, x1, y1 = crop
    out = {k: np.zeros(N, np.float32) for k in ("d1", "ncc", "hist", "lum", "p10", "p50", "p90", "r", "g", "b", "sat")}
    out["ncc"][0] = 1.0
    gm = gmask.ravel(); ng = gm.sum()
    def job(a, b):
        a0 = max(0, a - 1)
        F = G[a0:b].astype(np.float32)
        Y = F @ LUMA
        Yg = Y.reshape(len(Y), -1)[:, gm]
        C = F[:, y0:y1, x0:x1]; Yc = Y[:, y0:y1, x0:x1].reshape(len(Y), -1)
        q = np.percentile(Yc, [10, 50, 90], axis=1)
        rgb = C.mean(axis=(1, 2)); sat = (C.max(axis=3) - C.min(axis=3)).mean(axis=(1, 2))
        h = np.stack([np.bincount(np.minimum(r.astype(np.int32) // 16, 15), minlength=16) for r in Yg]) / ng
        z = (Yg - Yg.mean(1, keepdims=True)) / (Yg.std(1, keepdims=True) + 1e-3)
        o = a - a0
        out["lum"][a:b] = Yg.mean(1)[o:]
        out["p10"][a:b], out["p50"][a:b], out["p90"][a:b] = q[0][o:], q[1][o:], q[2][o:]
        out["r"][a:b], out["g"][a:b], out["b"][a:b] = rgb[o:, 0], rgb[o:, 1], rgb[o:, 2]
        out["sat"][a:b] = sat[o:]
        if len(Yg) > 1:
            d = np.abs(np.diff(Yg, axis=0)).mean(1); nc = (z[1:] * z[:-1]).mean(1); hd = 0.5 * np.abs(np.diff(h, axis=0)).sum(1)
            s = a0 + 1
            out["d1"][s:b], out["ncc"][s:b], out["hist"][s:b] = d, nc, hd
    step = 240
    with cf.ThreadPoolExecutor(workers) as ex:
        list(ex.map(lambda ab: job(*ab), [(a, min(N, a + step)) for a in range(0, N, step)]))
    return out


def distinct_frames(d1, fps):
    """Indices of frames that carry new content. A duplicate differs from its predecessor only by encoding noise (here up
    to ~1 level), a real change by several: the threshold is 20 % of the local 90th-percentile change (+-0.25 s), at
    least 1.0. A still scene (everything under threshold) keeps one frame per 1/15 s so time never stalls."""
    from scipy import ndimage as ndi
    lag = max(1, int(round(fps / 30)))
    if lag == 1: return np.arange(len(d1)), 0.0
    win = max(5, int(0.5 * fps) | 1)
    p90 = ndi.percentile_filter(d1.astype(np.float64), 90, size=win, mode="nearest")
    thr = np.maximum(1.0, 0.2 * p90)
    keep = [0]
    for i in range(1, len(d1)):
        if d1[i] > thr[i] or i - keep[-1] >= 2 * lag: keep.append(i)
    return np.array(keep), float(np.median(thr))


def flow(G, gmask, crop, keep, fps, workers=10, grid=(6, 7)):
    """Farneback flow between consecutive distinct frames (gameplay pixels). Velocities are per 1/30 s.
    Returns times, global motion (median), residual-motion column profile (full width), and a cell grid over the crop
    (mean residual velocity per cell) for local motion."""
    Y = (G.astype(np.float32) @ LUMA).astype(np.uint8) if G.dtype == np.uint8 else G
    x0, y0, x1, y1 = crop; gx, gy = grid
    pairs = list(zip(keep[:-1], keep[1:]))
    K = len(pairs)
    gmo = np.zeros((K, 2), np.float32); col = np.zeros((K, LW), np.float32); cell = np.zeros((K, gy, gx, 2), np.float32)
    rmag_mean = np.zeros(K, np.float32)
    mk = gmask.astype(np.float32)
    def job(k):
        a, b = pairs[k]
        f = cv2.calcOpticalFlowFarneback(Y[a], Y[b], None, 0.5, 3, 13, 3, 5, 1.1, 0)
        f *= (fps / 30) / max(1, b - a)
        med = np.median(f[gmask], axis=0); gmo[k] = med
        r = f - med; rm = np.sqrt((r ** 2).sum(-1)) * mk
        col[k] = rm.sum(0); rmag_mean[k] = rm.sum() / mk.sum()
        hh, ww = (y1 - y0) // gy * gy, (x1 - x0) // gx * gx
        cell[k] = r[y0:y0 + hh, x0:x0 + ww].reshape(gy, hh // gy, gx, ww // gx, 2).mean(axis=(1, 3))
    with cf.ThreadPoolExecutor(workers) as ex:
        list(ex.map(job, range(K)))
    t = np.array([b for _, b in pairs]) / fps
    return {"t": t, "frame": np.array([b for _, b in pairs]), "gm": gmo, "col": col, "cell": cell, "rmag": rmag_mean}


def action_centre(FL, gmask, W_full, frac=0.35):
    """Horizontal centre of the action: per step, the centroid of residual (non-camera) motion over gameplay columns;
    median over steps with real motion, pulled toward the frame centre (third-person games keep the player near it)."""
    colmask = gmask.mean(0) > 0.5
    xs = np.arange(LW)
    cents = []
    for c in FL["col"]:
        c = c * colmask
        if c.sum() <= 0: continue
        cents.append((float((c * xs).sum() / c.sum()), float(c.sum())))
    if not cents: return W_full / 2, []
    cs = np.array(cents)
    strong = cs[:, 1] > np.percentile(cs[:, 1], 40)
    med = float(np.median(cs[strong, 0])) if strong.any() else float(np.median(cs[:, 0]))
    cx = (frac * med + (1 - frac) * LW / 2) * W_full / LW
    return cx, cs


def crop_track(FL, gmask, W_full, xr, w_full, dur, step=0.5, frac=0.35):
    """Optional moving crop: the action centre per 0.5 s (3 s median smoothing), clamped to the overlay-free x range."""
    colmask = gmask.mean(0) > 0.5; xs = np.arange(LW)
    out = []
    for t0 in np.arange(0, dur, step):
        sel = (FL["t"] >= t0 - 1.5) & (FL["t"] < t0 + 1.5)
        c = FL["col"][sel].sum(0) * colmask if sel.any() else None
        if c is None or c.sum() <= 0: cx = W_full / 2
        else: cx = (frac * float((c * xs).sum() / c.sum()) + (1 - frac) * LW / 2) * W_full / LW
        x = int(round(min(max(cx - w_full / 2, xr[0]), xr[1]) / 2) * 2)
        out.append({"t": round(float(t0), 2), "x": x})
    return out


# ---------------------------------------------------------------- events
def scene_cuts(S, fps):
    d1, ncc, hd = S["d1"], S["ncc"], S["hist"]
    N = len(d1); out = []
    for i in range(1, N):
        if d1[i] < 10 or ncc[i] > 0.45: continue
        nb = np.concatenate([d1[max(0, i - 12):i], d1[i + 1:i + 13]]); nb = nb[nb > 0.5]
        base = float(np.median(nb)) if len(nb) else 1.0
        ratio = d1[i] / (base + 1)
        if ratio < 2.5 and hd[i] < 0.35: continue
        conf = min(1.0, 0.3 + 0.25 * min(ratio / 3, 2) + 0.4 * (0.45 - ncc[i]) / 0.45 + 0.2 * min(hd[i] / 0.4, 1))
        out.append({"t": round(i / fps, 3), "frame": i, "conf": round(float(conf), 3), "diff": round(float(d1[i]), 1),
                    "structure_corr": round(float(ncc[i]), 3), "hist_change": round(float(hd[i]), 3)})
    # one cut per transition
    res = []
    for c in out:
        if res and c["frame"] - res[-1]["frame"] <= 3:
            if c["conf"] > res[-1]["conf"]: res[-1] = c
        else: res.append(c)
    return res


def screen_effects(S, fps, cuts, min_jump=40.0, cast_thr=0.15, cast_with_luma=0.06):
    """Game screen effects on the gameplay crop.
    luma_jump: the 10th-percentile luma rises >= 40 levels (and >= 1.6x + 10) within 0.1 s - a whiteout / bleach / flash
      lifting the blacks. Baseline = the second before; ends when the excess is back under 25 % of the peak excess, plus
      up to 1 s while a colour cast that came with it lingers; stops at a scene cut, 8 s at most.
    color_cast: chromaticity (mean RGB / its mean) off the clip's normal look by >= 0.15 for >= 0.4 s, starting sharply
      (>= 0.04 rise within 0.25 s) or at a scene cut (a graded shot, e.g. a blue BUSTED screen, a map). New scenery after a
      camera swing moves chromaticity by only ~0.07-0.11, real tints by 0.3-1.0; a cast that comes with a luma jump counts
      from 0.06 and is folded into it.
    blackout: the crop's mean luma under 25 for >= 0.3 s (fade to black, loading screen).
    Every event carries the per-frame curve (t, p10, r, g, b) from 0.25 s before to 0.5 s after, for the builder's fix."""
    p10 = S["p10"].astype(np.float64); rgb = np.stack([S["r"], S["g"], S["b"]], 1).astype(np.float64)
    chrom = rgb / (rgb.mean(1, keepdims=True) + 1e-6)
    N = len(p10); w = max(2, int(round(0.1 * fps))); base_n = int(round(1.0 * fps))
    cut_frames = np.array(sorted(c["frame"] for c in cuts))
    near_cut = lambda i, k=1: len(cut_frames) and np.abs(cut_frames - i).min() <= k
    mlum = rgb.mean(1); dark = mlum < 25           # chromaticity is meaningless on a near-black frame
    g_ch = np.median(chrom[~dark], axis=0) if (~dark).any() else np.median(chrom, axis=0)
    castg = np.linalg.norm(chrom - g_ch, axis=1); castg[dark] = 0
    normal = (castg < cast_with_luma / 2) & ~dark
    normal_rgb = np.median(rgb[normal], axis=0) if normal.any() else np.median(rgb, axis=0)
    def curve(a, b):
        return {"fields": ["t", "p10", "r", "g", "b"], "region": "gameplay crop",
                "rows": [[round(j / fps, 3), round(float(p10[j]), 1), round(float(rgb[j, 0]), 1), round(float(rgb[j, 1]), 1), round(float(rgb[j, 2]), 1)]
                         for j in range(max(0, a - int(0.25 * fps)), min(N, b + int(0.5 * fps)))]}
    out = []; i = w
    while i < N:
        mn = p10[i - w:i].min(); jump = p10[i] - mn
        if not (jump >= min_jump and p10[i] >= 1.6 * mn + 10) or near_cut(i):
            i += 1; continue
        on = i
        while on > i - w and p10[on - 1] > mn + 0.15 * jump: on -= 1
        bs = slice(max(0, on - base_n), max(1, on - w))
        b_p10 = float(np.median(p10[bs])); b_rgb = np.median(rgb[bs], axis=0)
        pe = on + int(np.argmax(p10[on:min(N, on + int(0.5 * fps))])); peak_ex = max(p10[pe] - b_p10, 1.0)
        nxt_cut = next((int(c) for c in cut_frames if c > on), N); lim = min(N, on + int(8 * fps), nxt_cut)
        e = pe
        while e < lim and p10[e] - b_p10 > 0.25 * peak_ex: e += 1
        lum_end = e
        pc = float(castg[on:max(on + 1, pe + 1)].max())
        while e < min(lim, lum_end + int(1.0 * fps)) and castg[e] > max(cast_with_luma, 0.5 * pc): e += 1
        kind = "luma_jump" + ("+color_cast" if pc >= cast_with_luma else "")
        conf = min(1.0, 0.5 + 0.4 * min(peak_ex / 100, 1) + 0.2 * min(pc / 0.12, 1))
        out.append({"t": round(on / fps, 3), "frame": int(on), "start": round(on / fps, 3), "end": round(e / fps, 3), "luma_recovered": round(lum_end / fps, 3),
                    "kind": kind, "conf": round(conf, 3), "baseline": {"p10": round(b_p10, 1), "rgb": [round(float(v), 1) for v in b_rgb], "from": "the second before"},
                    "peak": {"t": round(pe / fps, 3), "p10": round(float(p10[pe]), 1), "rgb": [round(float(v), 1) for v in rgb[pe]], "cast": round(pc, 3)},
                    "curve": curve(on, e)})
        i = max(e, pe) + 1
    # colour casts against the clip's normal look
    on_mask = castg >= cast_thr
    spans, st = [], None
    for k, v in enumerate(np.append(on_mask, False)):
        if v and st is None: st = k
        elif not v and st is not None: spans.append([st, k]); st = None
    merged = []
    for a, b in spans:
        if merged and a - merged[-1][1] <= int(0.2 * fps) and not near_cut(a, 2): merged[-1][1] = b
        else: merged.append([a, b])
    for a, b in merged:
        if b - a < 0.4 * fps: continue
        lum = next((o for o in out if o["frame"] - 3 <= a <= int(o["end"] * fps) + 3), None)
        if lum is not None:
            if "color_cast" not in lum["kind"]: lum["kind"] += "+color_cast"
            continue
        at_cut = bool(near_cut(a, 2))
        rise = castg[a + min(2, b - a - 1)] - castg[max(0, a - int(0.25 * fps)):a].min() if a > 0 else castg[a]
        if not (at_cut or rise >= 0.04): continue
        pk = a + int(np.argmax(castg[a:b]))
        conf = min(1.0, 0.4 + 0.4 * min((castg[pk] - cast_thr) / 0.1, 1) + (0.15 if at_cut else 0.1 * min(rise / 0.08, 1)))
        out.append({"t": round(a / fps, 3), "frame": int(a), "start": round(a / fps, 3), "end": round(b / fps, 3), "luma_recovered": None,
                    "kind": "color_cast", "at_cut": at_cut, "conf": round(conf, 3),
                    "baseline": {"p10": round(float(np.median(p10[normal])) if normal.any() else float(np.median(p10)), 1),
                                 "rgb": [round(float(v), 1) for v in normal_rgb], "from": "the clip's normal look"},
                    "peak": {"t": round(pk / fps, 3), "p10": round(float(p10[pk]), 1), "rgb": [round(float(v), 1) for v in rgb[pk]], "cast": round(float(castg[pk]), 3)},
                    "curve": curve(a, b)})
    # blackouts
    st = None
    for k, v in enumerate(np.append(dark, False)):
        if v and st is None: st = k
        elif not v and st is not None:
            if k - st >= 0.3 * fps:
                out.append({"t": round(st / fps, 3), "frame": int(st), "start": round(st / fps, 3), "end": round(k / fps, 3), "luma_recovered": round(k / fps, 3),
                            "kind": "blackout", "at_cut": bool(near_cut(st, 2)), "conf": 0.95,
                            "baseline": {"p10": round(float(np.median(p10[normal])) if normal.any() else float(np.median(p10)), 1),
                                         "rgb": [round(float(v), 1) for v in normal_rgb], "from": "the clip's normal look"},
                            "peak": {"t": round(st / fps, 3), "p10": round(float(p10[st]), 1), "rgb": [round(float(v), 1) for v in rgb[st]], "cast": 0.0},
                            "curve": curve(st, k)})
            st = None
    out.sort(key=lambda o: o["start"])
    return out


def _win_mean(t, x, a, b):
    i, j = np.searchsorted(t, a), np.searchsorted(t, b)
    return x[i:j].mean(axis=0) if j > i else None


def impacts(FL, S, fps, transients, cuts, effects, per_minute=20):
    """Impact candidates. In third-person games the camera reacts to a hit: a short jolt or reframe of the global motion
    that comes and goes (a pan does not come back down). Per flow step:
      jolt   = min(peak camera speed over the next 3 steps - mean speed over the 0.3 s before,
                   that peak - mean speed 0.2-0.45 s after)
      local  = the 3 fastest grid cells' residual speed now vs their mean over the 0.3 s before (a body flung / dropping)
      audio  = the strongest sharp audio attack (game hit sound) from 0.15 s before to 0.05 s after
      luma   = a game screen-effect onset (a hit flash / bleach) at the step
    score = log(1 + jolt/MAD) + 0.6 log(1 + local/MAD) + 0.04 * audio dB + 1.5 * luma. Peaks 0.35 s apart, not within 0.12 s of a
    scene cut, at most `per_minute` per minute. Time `t` = the hit sound when one leads the camera reaction by <= 0.15 s,
    else the reaction's onset (speed past 25 % of the jolt)."""
    t = FL["t"]; K = len(t)
    if K < 8: return []
    gm = FL["gm"]; sp = np.sqrt((gm ** 2).sum(1))
    cell = FL["cell"].reshape(K, -1, 2); csp = np.sqrt((cell ** 2).sum(-1))
    jolt = np.zeros(K); local = np.zeros(K); onset = t.copy()
    for k in range(K):
        pre = _win_mean(t, sp, t[k] - 0.3, t[k] - 0.04); post = _win_mean(t, sp, t[k] + 0.2, t[k] + 0.45)
        pk = sp[k:k + 3].max(); pre = sp[k] if pre is None else pre; post = pk if post is None else post
        jolt[k] = min(pk - pre, pk - post)
        j = k
        while j > max(0, k - 4) and sp[j - 1] > pre + 0.25 * (pk - pre): j -= 1
        onset[k] = t[j]
        pc = _win_mean(t, csp, t[k] - 0.3, t[k] - 0.04)
        if pc is not None: local[k] = np.sort(csp[k:k + 3].max(0) - pc)[-3:].mean()
    zj = np.clip(jolt, 0, None) / (1.4826 * np.median(np.abs(jolt)) + 0.05)
    zl = np.clip(local, 0, None) / (1.4826 * np.median(np.abs(local)) + 0.05)
    tr_t = np.array([x["t"] for x in transients]) if transients else np.zeros(0)
    tr_r = np.array([x["rise_db"] for x in transients]) if transients else np.zeros(0)
    aud = np.zeros(K); aud_t = np.full(K, np.nan)
    for k in range(K):
        if len(tr_t):
            m = (tr_t >= onset[k] - 0.15) & (tr_t <= t[k] + 0.05)
            if m.any(): i = int(np.argmax(np.where(m, tr_r, -1))); aud[k] = tr_r[i]; aud_t[k] = tr_t[i]
    eff_t = np.array([e["start"] for e in effects if "luma" in e["kind"]])
    lum = np.array([1.0 if len(eff_t) and np.abs(eff_t - tk).min() <= 0.05 else 0.0 for tk in t])
    score = np.log1p(zj) + 0.6 * np.log1p(zl) + 0.04 * aud + 1.5 * lum
    cut_t = np.array([c["t"] for c in cuts])
    cap = max(3, int(round(per_minute * (t[-1] - t[0]) / 60)))
    cand = []
    for k in np.argsort(-score):
        if len(cand) >= cap: break
        if len(cut_t) and np.abs(cut_t - t[k]).min() < 0.12: continue
        if any(abs(t[k] - c["_tk"]) < 0.35 for c in cand): continue
        hit = float(aud_t[k]) if np.isfinite(aud_t[k]) and aud_t[k] <= onset[k] + 0.05 else float(onset[k])
        c = {"t": round(hit, 3), "frame": int(round(hit * fps)), "score": round(float(score[k]), 2), "_tk": float(t[k]),
             "camera_reaction_t": round(float(onset[k]), 3),
             "cues": {"camera_jolt": round(float(jolt[k]), 2), "camera_jolt_z": round(float(zj[k]), 1), "local_burst": round(float(local[k]), 2),
                      "local_burst_z": round(float(zl[k]), 1)}}
        if aud[k] > 0: c["cues"]["audio_rise_db"] = round(float(aud[k]), 1); c["cues"]["audio_t"] = round(float(aud_t[k]), 3)
        if lum[k]: c["screen_effect_onset"] = True
        cand.append(c)
    if not cand: return []
    hi = cand[0]["score"]; lo = cand[-1]["score"]
    for r, c in enumerate(cand):
        c.pop("_tk"); c["rank"] = r + 1
        c["conf"] = round(0.25 + 0.7 * (c["score"] - lo) / max(hi - lo, 1e-3), 3)
    cand.sort(key=lambda c: c["t"])
    return cand
