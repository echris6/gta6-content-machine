"""Stream layout from 2 fps full-resolution gray samples: the facecam window, static overlays, and the gameplay crop.

Two per-pixel maps over the whole clip carry everything:
  std       temporal std of luma: gameplay moves (high), a webcam room / a logo / a counter does not (low)
  eh / ev   fraction of samples with a horizontal / vertical luma step > 10 at that pixel: a window border or an overlay
            outline is a step in nearly every sample ("persistent edge"); gameplay edges move, so they are not
The cam window is the rectangle of persistent-edge lines (frame borders count) whose inside is mostly static and holds a
face in most samples. Line rows map to pixel bounds exactly: an edge at row y sits between rows y-1 and y; a 2-row edge
(an anti-aliased border) has its middle row mixed, and that row is left out of the window.
"""
import json, os, time
import threading
import numpy as np
import cv2
from scipy import ndimage as ndi

EDGE_STEP = 10      # luma step that counts as an edge in one sample
LINE_FRAC = 0.3     # fraction of samples with that step for a pixel to be on a persistent line
ASPECT_BAND = 1080 / 1256

_tls = threading.local()
def cascade(name):
    """One classifier per thread: a CascadeClassifier shared across threads gives racy, run-to-run different boxes."""
    c = getattr(_tls, "casc", None)
    if c is None: c = _tls.casc = {}
    if name not in c: c[name] = cv2.CascadeClassifier(cv2.data.haarcascades + name)
    return c[name]


def faces(gray, min_frac=0.12, up=None):
    """Haar faces in a gray crop (alt2, then default as fallback): [(x, y, s)] in crop pixels, largest first."""
    h, w = gray.shape
    if up is None: up = 2.0 if w < 520 else (1.0 if w < 1100 else 0.5)
    g = cv2.resize(gray, (int(w * up), int(h * up)), interpolation=cv2.INTER_LINEAR if up > 1 else cv2.INTER_AREA) if up != 1 else gray
    g = cv2.equalizeHist(g)
    ms = max(24, int(min_frac * min(g.shape)))
    for name in ("haarcascade_frontalface_alt2.xml", "haarcascade_frontalface_default.xml"):
        r = cascade(name).detectMultiScale(g, 1.1, 4, minSize=(ms, ms))
        if len(r):
            out = sorted([(x / up, y / up, ww / up) for x, y, ww, hh in r], key=lambda b: -b[2])
            return out
    return []


def compute_maps(Y, workers=8):
    """Y: (N, H, W) uint8. Returns std (float32), eh, ev (float32 fractions). Row-chunked across threads."""
    import concurrent.futures as cf
    N, H, W = Y.shape
    S = np.zeros((H, W), np.float32); EH = np.zeros((H, W), np.float32); EV = np.zeros((H, W), np.float32)
    def job(a, b):
        a0 = max(a - 1, 0)
        s1 = np.zeros((b - a, W), np.float64); s2 = np.zeros((b - a, W), np.float64)
        eh = np.zeros((b - a0, W), np.uint16); ev = np.zeros((b - a, W), np.uint16)
        for k in range(N):
            blk = Y[k, a0:b].astype(np.int16)
            own = blk[a - a0:]
            f = own.astype(np.float32); s1 += f; s2 += f * f
            eh[1:] += (np.abs(blk[1:] - blk[:-1]) > EDGE_STEP)
            ev[:, 1:] += (np.abs(own[:, 1:] - own[:, :-1]) > EDGE_STEP)
        m = s1 / N
        S[a:b] = np.sqrt(np.maximum(s2 / N - m * m, 0))
        EH[a:b] = eh[a - a0:] / N if a > 0 else np.vstack([np.zeros((1, W)), eh[1:] / N])
        EV[a:b] = ev / N
    step = (H + workers - 1) // workers
    with cf.ThreadPoolExecutor(workers) as ex:
        list(ex.map(lambda ab: job(*ab), [(a, min(H, a + step)) for a in range(0, H, step)]))
    return {"std": S, "eh": EH, "ev": EV, "n": N}


# ---------------------------------------------------------------- lines
def _runs(mask_row, min_len):
    m = np.concatenate([[0], mask_row.astype(np.int8), [0]]); d = np.diff(m)
    a = np.where(d == 1)[0]; b = np.where(d == -1)[0]
    return [(int(x), int(y)) for x, y in zip(a, b) if y - x >= min_len]


def lines(E, axis, min_len, gap=5):
    """Persistent-edge lines. axis 0: horizontal lines from eh (rows); axis 1: vertical from ev (columns).
    Returns [{'p0','p1' (first/last edge index across the line), 'a','b' (extent along the line, half-open)}]."""
    M = E > LINE_FRAC
    if axis == 1: M = M.T
    M = ndi.binary_closing(M, structure=np.ones((1, gap + 1), bool))
    raw = []
    for p in range(M.shape[0]):
        if M[p].sum() < min_len: continue
        for a, b in _runs(M[p], min_len): raw.append([p, p, a, b])
    raw.sort()
    out = []
    for p, _, a, b in raw:   # merge runs on adjacent rows that overlap (an anti-aliased border is 2 rows)
        for L in out:
            if 0 < p - L[1] <= 2 or p == L[1]:
                ov = min(b, L[3]) - max(a, L[2])
                if ov >= 0.7 * min(b - a, L[3] - L[2]):
                    L[1] = p; L[2] = min(a, L[2]); L[3] = max(b, L[3]); break
        else:
            out.append([p, p, a, b])
    return [{"p0": L[0], "p1": L[1], "a": L[2], "b": L[3]} for L in out]


def side_cov(E, p0, p1, a, b, axis):
    """Fraction of [a,b) where the edge map exceeds LINE_FRAC on any of the edge rows/cols p0..p1."""
    if b <= a: return 0.0
    blk = E[p0:p1 + 1, a:b] if axis == 0 else E[a:b, p0:p1 + 1].T
    return float((blk.max(axis=0) > LINE_FRAC).mean())


# ---------------------------------------------------------------- cam window
def find_cam(Y, M, log=print):
    """Return (cam dict or None, debug). Y: 2 fps full-res gray samples, M: compute_maps output."""
    N, H, W = Y.shape
    S, EH, EV = M["std"], M["eh"], M["ev"]
    Sg = float(np.median(S))
    hl = lines(EH, 0, int(0.08 * W)); vl = lines(EV, 1, int(0.08 * H))
    # frame borders as virtual lines (a cam flush with the frame edge has no drawn line there)
    H_ = [dict(L, virt=False) for L in hl] + [{"p0": 0, "p1": 0, "a": 0, "b": W, "virt": True}, {"p0": H, "p1": H, "a": 0, "b": W, "virt": True}]
    V_ = [dict(L, virt=False) for L in vl] + [{"p0": 0, "p1": 0, "a": 0, "b": H, "virt": True}, {"p0": W, "p1": W, "a": 0, "b": H, "virt": True}]
    cands = []
    for T in H_:
        for B in H_:
            if B["p0"] <= T["p1"]: continue
            y0 = T["p1"]; y1 = B["p0"]          # window rows [y0, y1)
            if not 0.1 * H <= y1 - y0 <= 0.95 * H: continue
            xa, xb = max(T["a"], B["a"]), min(T["b"], B["b"])
            if xb - xa < 0.1 * W: continue
            for Lf in V_:
                if abs(Lf["p1"] - xa) > 10 and not (Lf["virt"] and Lf["p0"] == 0 and xa <= 10): continue
                if Lf["virt"] and Lf["p0"] == W: continue
                for R in V_:
                    if R["virt"] and R["p0"] == 0: continue
                    if abs(R["p0"] - xb) > 10 and not (R["virt"] and xb >= W - 10): continue
                    x0 = Lf["p1"]; x1 = R["p0"]
                    if not 0.1 * W <= x1 - x0 <= 0.95 * W: continue
                    w, h = x1 - x0, y1 - y0
                    if not (0.012 <= w * h / (W * H) <= 0.6 and 0.6 <= w / h <= 3.5): continue
                    covs = []
                    for L, ax, ext in ((T, 0, (x0, x1)), (B, 0, (x0, x1)), (Lf, 1, (y0, y1)), (R, 1, (y0, y1))):
                        if L["virt"]: covs.append(0.85)
                        else: covs.append(side_cov(EH if ax == 0 else EV, L["p0"], L["p1"], ext[0], ext[1], ax))
                    if min(covs) < 0.5: continue
                    inner = S[y0 + 4:y1 - 4, x0 + 4:x1 - 4]
                    stat = float((inner < 0.5 * Sg).mean()); moving = float((inner > 0.5 * Sg).mean())
                    if stat < 0.3: continue
                    cands.append({"rect": [x0, y0, w, h], "covs": [round(c, 3) for c in covs], "static": round(stat, 3), "moving": round(moving, 3),
                                  "score": float(np.mean(covs)) * (0.3 + 0.7 * stat), "virt": [T["virt"], B["virt"], Lf["virt"], R["virt"]]})
    # dedupe near-identical rects
    cands.sort(key=lambda c: -c["score"]); uniq = []
    for c in cands:
        if not any(max(abs(a - b) for a, b in zip(c["rect"], u["rect"])) <= 6 for u in uniq): uniq.append(c)
    uniq = uniq[:8]
    # face check on the best few: a webcam holds a face in most samples
    ks = np.linspace(0, N - 1, min(N, 12)).astype(int)
    for c in uniq:
        x, y, w, h = c["rect"]; hits = []
        for k in ks:
            f = faces(Y[k, y:y + h, x:x + w], min_frac=0.08)
            f = [b for b in f if b[2] >= 0.1 * h]
            if f: hits.append(f[0])
        c["face_rate"] = round(len(hits) / len(ks), 3)
        c["face_med"] = [round(float(np.median([b[i] for b in hits])), 1) for i in range(3)] if hits else None
        c["score2"] = c["score"] * (0.25 + c["face_rate"]) * (1 + 0.15 * min(1, w * h / (0.05 * W * H)))
    uniq.sort(key=lambda c: -c.get("score2", 0))
    best = next((c for c in uniq if c["face_rate"] >= 0.25), None)
    if best is None:
        # a well-framed window with a still room inside: a cam whose streamer sits still or turns side-on (Haar is
        # frontal-only) still shows some motion or an occasional frontal face
        best = next((c for c in uniq if np.mean(c["covs"]) > 0.85 and c["static"] > 0.5 and (c["moving"] > 0.05 or c["face_rate"] > 0)), None)
        if best is not None: best["no_face"] = True
    if best is None: return None, {"candidates": uniq, "lines": [len(hl), len(vl)]}
    x, y, w, h = best["rect"]
    conf = round(float(min(1.0, np.mean(best["covs"])) * (0.5 + 0.5 * min(1, best["face_rate"] / 0.6)) * (0.6 + 0.4 * best["static"])), 3)
    cam = {"window": [int(x), int(y), int(w), int(h)], "conf": conf, "edge_support": dict(zip(["top", "bottom", "left", "right"], best["covs"])),
           "frame_border": [s for s, v in zip(["top", "bottom", "left", "right"], best["virt"]) if v],
           "static_frac": best["static"], "face_rate": best["face_rate"], "face_median_in_window": best["face_med"]}
    cam["rect"] = inset_rect(cam["window"])
    return cam, {"candidates": uniq, "lines": [len(hl), len(vl)]}


def inset_rect(win, frac=0.01, lo=3):
    """The crop the builder should use: the window minus a ~1% safety inset (the border's anti-aliased / compressed
    rows bleed gameplay colour), aligned to even pixels for yuv420 crops."""
    x, y, w, h = win; k = max(lo, int(round(frac * w)))
    x0, y0, x1, y1 = x + k, y + k, x + w - k, y + h - k
    x0 += x0 % 2; y0 += y0 % 2; x1 -= x1 % 2; y1 -= y1 % 2
    return [int(x0), int(y0), int(x1 - x0), int(y1 - y0)]


def validate_cam(win, M):
    """Does a (cached) cam window still fit this clip? Edge support on its drawn sides + a static inside."""
    H, W = M["std"].shape
    x, y, w, h = win
    if x < 0 or y < 0 or x + w > W or y + h > H: return 0.0, {}
    Sg = float(np.median(M["std"])); cov = {}
    if y > 2: cov["top"] = max(side_cov(M["eh"], yy, yy, x, x + w, 0) for yy in range(y - 2, y + 2))
    if y + h < H - 2: cov["bottom"] = max(side_cov(M["eh"], yy, yy, x, x + w, 0) for yy in range(y + h - 1, y + h + 3))
    if x > 2: cov["left"] = max(side_cov(M["ev"], xx, xx, y, y + h, 1) for xx in range(x - 2, x + 2))
    if x + w < W - 2: cov["right"] = max(side_cov(M["ev"], xx, xx, y, y + h, 1) for xx in range(x + w - 1, x + w + 3))
    inner = M["std"][y + 4:y + h - 4, x + 4:x + w - 4]; stat = float((inner < 0.5 * Sg).mean())
    score = (np.mean(list(cov.values())) if cov else 0.5) * min(1.0, stat / 0.5)
    return float(score), {"edge_support": {k: round(v, 3) for k, v in cov.items()}, "static_frac": round(stat, 3)}


# ---------------------------------------------------------------- overlays
def find_overlays(M, cam, log=print):
    """Static stream/HUD elements outside the cam window: persistent outlines or near-constant pixels."""
    S, EH, EV = M["std"], M["eh"], M["ev"]
    H, W = S.shape; Sg = float(np.median(S))
    stat = (np.maximum(EH, EV) > 0.5) | (S < 0.15 * Sg)
    q = 4; h4, w4 = H // q, W // q
    s4 = stat[:h4 * q, :w4 * q].reshape(h4, q, w4, q).mean(axis=(1, 3)) > 0.12   # no opening: it would erase 1-2 px outlines (a minimap frame)
    s4 = ndi.binary_closing(s4, np.ones((5, 5), bool))
    if cam:
        x, y, w, h = cam["window"]; s4[max(0, y // q - 1):(y + h) // q + 2, max(0, x // q - 1):(x + w) // q + 2] = False
    lab, n = ndi.label(s4)
    out = []
    cx0, cy0, cw0, ch0 = cam["window"] if cam else (0, 0, 0, 0)
    for i, sl in enumerate(ndi.find_objects(lab)):
        if sl is None: continue
        area = int((lab[sl] == i + 1).sum())
        if area < 25: continue
        ys, xs = sl
        # tight full-res bbox from the static pixels inside the coarse box
        X0, X1, Y0, Y1 = xs.start * q, min(W, xs.stop * q), ys.start * q, min(H, ys.stop * q)
        sub = stat[Y0:Y1, X0:X1]
        rr = np.where(sub.mean(axis=1) > 0.04)[0]; cc = np.where(sub.mean(axis=0) > 0.04)[0]
        if len(rr) == 0 or len(cc) == 0: continue
        y0, y1, x0, x1 = Y0 + rr[0], Y0 + rr[-1] + 1, X0 + cc[0], X0 + cc[-1] + 1
        w, h = x1 - x0, y1 - y0
        if w * h < 600: continue
        box_std = S[y0:y1, x0:x1]
        changing = float((box_std > 0.5 * Sg).mean()); fill = float(sub.mean())
        # kind, from position and shape
        near_cam = cam is not None and (x0 < cx0 + cw0 + 30 and x1 > cx0 - 30) and (abs(y1 - cy0) < 40 or abs(y0 - (cy0 + ch0)) < 40)
        if near_cam and h <= 70: kind = "counter"
        elif y1 < 0.16 * H and abs((x0 + x1) / 2 - W / 2) < 0.18 * W: kind = "logo"
        elif h > 1.3 * w and (x0 > 0.75 * W or x1 < 0.25 * W) and h > 0.12 * H: kind = "chat"
        elif w >= 3 * h and h <= 90: kind = "text_bar"
        elif (x1 < 0.3 * W or x0 > 0.7 * W) and (y1 < 0.25 * H or y0 > 0.7 * H): kind = "hud_corner"
        else: kind = "overlay"
        conf = round(min(1.0, 0.4 + fill) * (0.7 if changing > 0.5 else 1.0), 3)
        o = {"kind": kind, "rect": [int(x0), int(y0), int(w), int(h)], "static_fill": round(fill, 3), "changing": round(changing, 3), "conf": conf}
        if kind == "chat":   # only a chat's avatar/badge column is reliably static; its scrolling text runs to the frame edge it hugs
            if x0 > 0.75 * W: o["rect"] = [int(x0), int(y0), int(W - x0), int(h)]
            else: o["rect"] = [0, int(y0), int(x1), int(h)]
            o["note"] = "extent beyond the static badge column guessed to the frame edge"
        out.append(o)
    out.sort(key=lambda o: (o["rect"][1], o["rect"][0]))
    for i, o in enumerate(out): o["id"] = f"ov{i}"
    return out


def validate_overlay(o, M):
    S, EH, EV = M["std"], M["eh"], M["ev"]; Sg = float(np.median(S))
    x, y, w, h = o["rect"]
    sub = ((np.maximum(EH, EV) > 0.5) | (S < 0.15 * Sg))[y:y + h, x:x + w]
    return float(sub.mean()) if sub.size else 0.0


# ---------------------------------------------------------------- gameplay crop
def forbidden_mask(H, W, cam, overlays, margin=6):
    F = np.zeros((H, W), bool)
    rects = ([cam["window"]] if cam else []) + [o["rect"] for o in overlays]
    for x, y, w, h in rects:
        F[max(0, y - margin):min(H, y + h + margin), max(0, x - margin):min(W, x + w + margin)] = True
    return F


def best_crop(F, cx, cy=None, aspect=ASPECT_BAND):
    """Largest even-sized crop of the given aspect containing no forbidden pixel, centred as near (cx, cy) as the
    overlays allow. Returns (rect, feasible x-range of its left edge at that size)."""
    H, W = F.shape
    II = np.zeros((H + 1, W + 1), np.int32); II[1:, 1:] = F.astype(np.int32).cumsum(0).cumsum(1)
    cy = H / 2 if cy is None else cy
    def ok(h):
        w = int(h * aspect) // 2 * 2
        if w > W or h > H: return None
        ys = np.arange(0, H - h + 1); xs = np.arange(0, W - w + 1)
        s = II[ys[:, None] + h, xs[None, :] + w] - II[ys[:, None], xs[None, :] + w] - II[ys[:, None] + h, xs[None, :]] + II[ys[:, None], xs[None, :]]
        v = np.argwhere(s == 0)
        if not len(v): return None
        return w, ys[v[:, 0]], xs[v[:, 1]]
    hmax = H - H % 2
    h = hmax; found = None
    while h >= 200:          # coarse: 16 px steps, then back up in 2 px steps
        r = ok(h)
        if r: found = h; break
        h -= 16
    if found is None: return None, None
    h = found
    while h + 2 <= hmax and ok(h + 2): h += 2
    w, ys, xs = ok(h)
    cost = np.abs(xs + w / 2 - cx) + 0.25 * np.abs(ys + h / 2 - cy)
    k = int(np.argmin(cost))
    y0 = int(ys[k]); same = xs[ys == y0]
    return [int(xs[k]), y0, int(w), int(h)], [int(same.min()), int(same.max())]


# ---------------------------------------------------------------- cache
def cache_path(root, streamer):
    safe = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in streamer.lower())
    return os.path.join(root, "layouts", f"{safe}.json")


def load_cache(path):
    try: return json.load(open(path))
    except (OSError, ValueError): return None


def save_cache(path, streamer, W, H, cam, overlays, clip):
    old = load_cache(path) or {}
    clips = sorted(set(old.get("clips", []) + [clip]))
    json.dump({"streamer": streamer, "frame": [W, H], "cam": {k: cam[k] for k in ("window", "rect")} if cam else None,
               "overlays": [{k: o[k] for k in ("kind", "rect")} for o in overlays], "clips": clips,
               "updated": time.strftime("%Y-%m-%d %H:%M:%S")}, open(path, "w"), indent=1)
