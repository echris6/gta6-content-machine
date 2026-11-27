"""Audio signals: BS.1770 K-weighted loudness (momentary 400 ms / fast 100 ms, 10 ms hop), band onsets (5 ms hop),
loud moments, silences. Stream audio is usually limited hard (speech peaks pinned near 0 dBFS), so loudness is judged
against the clip's own active level, never against absolute LUFS."""
import subprocess
import numpy as np
from scipy.signal import lfilter, butter, sosfilt

SR = 48000
HOP = 480          # 10 ms loudness blocks
OHOP = 240         # 5 ms onset hops
VOCAL_EVENTS = ("scream", "shout", "yell", "laugh", "grunt", "gasp", "cry", "groan", "sigh", "cheer", "whoop", "roar", "howl", "panting")


def decode(src):
    pcm = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", src, "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(pcm, np.float32).reshape(-1, 2)


def _kweight(x):
    b1 = [1.53512485958697, -2.69169618940638, 1.19839281085285]; a1 = [1, -1.69065929318241, 0.73248077421585]
    b2 = [1.0, -2.0, 1.0]; a2 = [1, -1.99004745483398, 0.99007225036621]
    return lfilter(b2, a2, lfilter(b1, a1, x, axis=0), axis=0)


def _lufs(e, win):
    c = np.convolve(e, np.ones(win) / win, mode="same")
    return -0.691 + 10 * np.log10(c + 1e-12)


def analyse(src):
    x = decode(src)
    if len(x) < SR // 2: return None
    k = _kweight(x.astype(np.float64))
    n = len(k) // HOP
    e = (k[:n * HOP] ** 2).reshape(n, HOP, 2).mean(1).sum(1)
    M = _lufs(e, 40); R = _lufs(e, 10)
    pk = 20 * np.log10(np.abs(x[:n * HOP]).max(axis=1).reshape(n, HOP).max(axis=1) + 1e-9)
    act = M[M > -50]
    ref = float(np.median(act)) if len(act) else -30.0
    p98 = float(np.percentile(act, 98)) if len(act) else ref
    # band onsets on the mono mix: rise of 5 ms band energy over the max of the previous 30 ms
    mono = x.mean(axis=1).astype(np.float64)
    m = len(mono) // OHOP
    bands = {}
    for name, lo, hi in (("low", 30, 160), ("mid", 160, 2000), ("high", 2000, 8000)):
        y = sosfilt(butter(4, [lo, hi], btype="band", fs=SR, output="sos"), mono)
        bands[name] = 10 * np.log10((y[:m * OHOP] ** 2).reshape(m, OHOP).mean(1) + 1e-12)
    onset = {}
    for name, db in bands.items():
        prevmax = np.full(m, -np.inf)
        for j in range(1, 7): prevmax[j:] = np.maximum(prevmax[j:], db[:-j])
        prevmax[0] = db[0]
        onset[name] = np.clip(db - prevmax, 0, None)
    full = 10 * np.log10(sum(10 ** (bands[b] / 10) for b in bands) + 1e-12)
    return {"M": M, "R": R, "pk": pk, "ref": ref, "p98": p98, "onset": onset, "bands": bands, "full_db": full, "n": n, "dur": len(x) / SR}


def transients(A, min_rise=10.0, nms=0.08):
    """Sharp rises (game hits, slams, gunshots, a shout's attack): rise in dB over the previous 30 ms, any band,
    keeping only rises that land on a level that matters (within 25 dB of the clip's loudest 5 ms)."""
    full = A["full_db"]; top = np.percentile(full, 99.5)
    score = np.maximum.reduce([A["onset"][b] for b in A["onset"]])
    which = np.argmax(np.stack([A["onset"][b] for b in ("low", "mid", "high")]), axis=0)
    cand = np.where((score >= min_rise) & (full > top - 25))[0]
    out = []
    for i in cand[np.argsort(-score[cand])]:
        t = i * OHOP / SR
        if any(abs(t - o["t"]) < nms for o in out): continue
        out.append({"t": round(t, 3), "rise_db": round(float(score[i]), 1), "band": ("low", "mid", "high")[which[i]],
                    "level_db": round(float(full[i] - top), 1)})
    out.sort(key=lambda o: o["t"])
    return out


def loud_moments(A, words, events, min_dur=0.15):
    """Spans where momentary loudness (400 ms) clears the clip's active level by a margin that scales with how hard the
    clip is limited; each is labelled with the Scribe words / audio events inside it. A Scribe vocal event (e.g.
    [screaming]) that overlaps loud audio extends the span to cover it."""
    M, R, ref, p98 = A["M"], A["R"], A["ref"], A["p98"]
    thr = max(ref + 5.0, ref + 0.55 * (p98 - ref))
    on = M > thr
    segs, s = [], None
    for i, v in enumerate(np.append(on, False)):
        if v and s is None: s = i
        elif not v and s is not None:
            segs.append([s, i]); s = None
    merged = []
    for a, b in segs:   # bridge dips shorter than 0.12 s
        if merged and a - merged[-1][1] <= 12: merged[-1][1] = b
        else: merged.append([a, b])
    segs = [[a, b] for a, b in merged if b - a >= min_dur * 100]
    # onset/offset refined with the fast (100 ms) loudness: the attack, not the 400 ms window's centre
    for sg in segs:
        a, b = sg; a0 = a
        while a0 > max(0, a - 40) and R[a0 - 1] > thr - 3: a0 -= 1
        b0 = b
        while b0 < len(R) - 1 and b0 < b + 40 and R[b0] > thr - 3: b0 += 1
        sg[0], sg[1] = a0, b0
    vocal = [ev for ev in events if any(k in ev["label"].lower() for k in VOCAL_EVENTS)]
    out = []
    for a, b in segs:
        t0, t1 = a / 100, b / 100
        ev_in = [ev for ev in vocal if ev["t"] < t1 and ev["e"] > t0 and (min(t1, ev["e"]) - max(t0, ev["t"])) >= 0.3 * min(t1 - t0, ev["e"] - ev["t"])]
        out.append({"start": t0, "end": t1, "events": ev_in})
    # merge spans that share one vocal event, and extend to cover it
    res = []
    for o in out:
        if res and o["events"] and any(ev in res[-1]["events"] for ev in o["events"]):
            res[-1]["end"] = max(res[-1]["end"], o["end"]); continue
        res.append(o)
    final = []
    for o in res:
        if o["events"]:
            o["start"] = min(o["start"], min(ev["t"] for ev in o["events"])); o["end"] = max(o["end"], max(ev["e"] for ev in o["events"]))
        a, b = int(o["start"] * 100), max(int(o["start"] * 100) + 1, int(o["end"] * 100))
        seg = M[a:b]; k = int(np.argmax(seg)); dur = o["end"] - o["start"]
        pinned = float((A["pk"][a:b] > -1.0).mean())
        excess = float(seg.max() - ref)
        pre = M[max(0, a - 100):max(1, a - 10)]
        contrast = float(seg.max() - np.median(pre)) if len(pre) else excess   # jump over the second before: a shout out of quiet
        ws = [w for w in words if w["t"] < o["end"] and w["e"] > o["start"]]
        label = o["events"][0]["label"].strip("[]") if o["events"] else ("shout" if dur < 0.9 and len(ws) <= 2 else "loud speech" if ws else "loud audio")
        score = excess + 0.35 * max(contrast, 0) + 1.5 * min(dur, 3.0) + 3.0 * pinned + (3.0 if o["events"] else 0)
        final.append({"t": round(o["start"], 3), "start": round(o["start"], 3), "end": round(o["end"], 3), "peak_t": round((a + k) / 100, 2),
                      "peak_lufs_m": round(float(seg.max()), 1), "excess_lu": round(excess, 1), "contrast_lu": round(contrast, 1), "limiter_pinned": round(pinned, 2), "label": label,
                      "words": " ".join(w["w"] for w in ws)[:120], "scribe_events": [{"label": ev["label"], "t": ev["t"], "e": ev["e"]} for ev in o["events"]],
                      "score": round(score, 2)})
    if final:
        smax = max(f["score"] for f in final)
        order = sorted(range(len(final)), key=lambda i: -final[i]["score"])
        for r, i in enumerate(order): final[i]["rank"] = r + 1; final[i]["conf"] = round(min(1.0, 0.35 + 0.65 * final[i]["score"] / smax), 3)
    return final, {"ref_lufs_m": round(ref, 1), "p98_lufs_m": round(p98, 1), "threshold_lufs_m": round(thr, 1)}


def silences(A, words, min_quiet=0.4, min_gap=0.8):
    """kind 'quiet': momentary loudness 20+ LU under the active level (dead air). kind 'no_speech': a gap of >= 0.8 s
    between transcript words (game audio only), with its level."""
    M, ref = A["M"], A["ref"]
    out = []
    q = M < max(ref - 20, -55); s = None
    for i, v in enumerate(np.append(q, False)):
        if v and s is None: s = i
        elif not v and s is not None:
            if (i - s) / 100 >= min_quiet:
                lvl = float(M[s:i].mean()); out.append({"t": round(s / 100, 2), "start": round(s / 100, 2), "end": round(i / 100, 2), "kind": "quiet",
                                                        "level_lu_vs_active": round(lvl - ref, 1), "conf": round(min(1.0, (ref - lvl) / 30), 3)})
            s = None
    ws = sorted(words, key=lambda w: w["t"])
    edges = [(0.0, ws[0]["t"])] if ws else [(0.0, A["dur"])]
    edges += [(ws[i]["e"], ws[i + 1]["t"]) for i in range(len(ws) - 1)]
    if ws: edges.append((ws[-1]["e"], A["dur"]))
    for a, b in edges:
        if b - a >= min_gap:
            lvl = float(M[int(a * 100):max(int(a * 100) + 1, int(b * 100))].mean())
            out.append({"t": round(a, 2), "start": round(a, 2), "end": round(b, 2), "kind": "no_speech", "level_lu_vs_active": round(lvl - ref, 1),
                        "conf": round(min(1.0, 0.5 + (b - a) / 4), 3)})
    out.sort(key=lambda o: (o["start"], o["kind"]))
    return out
