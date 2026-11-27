#!/usr/bin/env python3
"""Clip reader: a raw gaming-livestream clip (facecam window over gameplay + stream overlays) -> a machine-readable dossier
for the LLM director and the builder.

usage: python3 shortform/perceive.py SRC.mp4 OUTDIR [--streamer NAME] [--scribe-json PATH] [--no-cache]

Writes OUTDIR/dossier.json, OUTDIR/scribe.json (when Scribe was called), OUTDIR/curves.csv (per-frame gameplay luma/RGB/
motion + mouth energy), and OUTDIR/sheets/: contact_NN.png (2 fps full frame, 10 s per sheet), cam.png (2 fps cam window
with the face + mouth boxes), layout.png (cam window / crop rect / overlays / gameplay crop drawn on a frame),
events.png (frames around every impact, cut and screen-effect onset).

Every time is in seconds of SRC; every rect is [x, y, w, h] in SRC pixels. Field list: see SCHEMA at the bottom.
Decodes run in parallel (2 fps full-res gray for the layout; every frame at 320x180 for gameplay; the cam window at
native size for the face; audio at 48 kHz) - about 20 s for a 1-minute 1080p60 clip.
"""
import argparse, csv, json, os, sys, time
import concurrent.futures as cf
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)   # the repo root
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
from perception import layout as LY, game as GM, cam as CM, audio as AU, sheets as SH  # noqa: E402

T0 = time.time()
def log(m): print(f"[{time.time() - T0:5.1f}s] {m}", flush=True)
def run(cmd): import subprocess; return subprocess.run(cmd, check=True, capture_output=True)


# ---------------------------------------------------------------- probe
def probe(src):
    js = json.loads(run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate,avg_frame_rate,nb_frames,sample_rate,channels:format=duration",
                         "-of", "json", src]).stdout)
    v = next(s for s in js["streams"] if s["codec_type"] == "video"); a = next((s for s in js["streams"] if s["codec_type"] == "audio"), None)
    n, d = map(int, v["r_frame_rate"].split("/"))
    return {"fps": round(n / d, 3), "width": v["width"], "height": v["height"], "duration": round(float(js["format"]["duration"]), 3),
            "frames": int(v.get("nb_frames") or 0) or None,
            "audio": {"sample_rate": int(a["sample_rate"]), "channels": a["channels"]} if a else None}


# ---------------------------------------------------------------- transcript
def scribe(src, out, scribe_json=None):
    if scribe_json:
        js = json.load(open(scribe_json)); source = f"file:{os.path.relpath(os.path.abspath(scribe_json), ROOT)}"
    else:
        import requests
        from lib.keys import key as _key
        key = _key("ELEVENLABS_API_KEY", required=False)
        if not key: raise SystemExit("no ELEVENLABS_API_KEY in .env (run ./machine setup, or pass --scribe-json)")
        mp3 = os.path.join(out, "_scribe_upload.mp3")
        run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", src, "-vn", "-ac", "1", "-b:a", "96k", mp3])
        js = None
        for attempt in range(2):
            try:
                with open(mp3, "rb") as f:
                    r = requests.post("https://api.elevenlabs.io/v1/speech-to-text", headers={"xi-api-key": key},
                                      data={"model_id": "scribe_v1", "timestamps_granularity": "word", "diarize": "true", "tag_audio_events": "true"},
                                      files={"file": ("audio.mp3", f, "audio/mpeg")}, timeout=600)
                js = r.json() if r.headers.get("content-type", "").startswith("application/json") else {"detail": r.text[:300]}
                if r.status_code == 200 and "words" in js: break
                print(f"scribe error (HTTP {r.status_code}): {str(js.get('detail', js))[:300]}", file=sys.stderr)
            except Exception as e:   # never echo request headers
                print(f"scribe request failed: {type(e).__name__}", file=sys.stderr)
            time.sleep(3)
        key = None
        os.remove(mp3)
        if not js or "words" not in js: raise SystemExit("scribe failed: no transcript (see error above); rerun, or pass --scribe-json")
        json.dump(js, open(os.path.join(out, "scribe.json"), "w"), indent=0)
        source = "scribe_v1 (api; raw response saved as scribe.json)"
    words, events = [], []
    for w in js.get("words", []):
        if w.get("type") == "word":
            words.append({"i": len(words), "w": w["text"], "t": round(w["start"], 3), "e": round(w["end"], 3), "spk": w.get("speaker_id"),
                          **({"logprob": round(w["logprob"], 3)} if "logprob" in w else {})})
        elif w.get("type") == "audio_event":
            events.append({"label": w["text"], "t": round(w["start"], 3), "e": round(w["end"], 3), "spk": w.get("speaker_id")})
    return {"source": source, "model": "scribe_v1", "language": js.get("language_code"), "text": js.get("text", ""), "words": words, "audio_events": events}


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("--streamer"); ap.add_argument("--scribe-json"); ap.add_argument("--no-cache", action="store_true")
    a = ap.parse_args()
    src = os.path.abspath(a.src); OUT = os.path.abspath(a.out)
    os.makedirs(os.path.join(OUT, "sheets"), exist_ok=True)
    P = probe(src); W, H, FPS, DUR = P["width"], P["height"], P["fps"], P["duration"]
    log(f"probe {W}x{H} {FPS} fps {DUR} s")
    ex = cf.ThreadPoolExecutor(8)
    f_tr = ex.submit(scribe, src, OUT, a.scribe_json)
    f_au = ex.submit(AU.analyse, src) if P["audio"] else None
    f_g = ex.submit(GM.decode_small, src)
    f_tiles = ex.submit(lambda: np.frombuffer(run(["ffmpeg", "-nostdin", "-v", "error", "-i", src, "-vf", "fps=2,scale=384:216:flags=area", "-f", "rawvideo",
                                                   "-pix_fmt", "rgb24", "-"]).stdout, np.uint8).reshape(-1, 216, 384, 3))
    # ---- layout: 2 fps full-res gray
    Y2 = np.frombuffer(run(["ffmpeg", "-nostdin", "-v", "error", "-i", src, "-vf", "fps=2", "-f", "rawvideo", "-pix_fmt", "gray", "-"]).stdout,
                       np.uint8).reshape(-1, H, W)
    M = LY.compute_maps(Y2)
    notes = []
    cache = {"status": "disabled" if a.no_cache or not a.streamer else "miss"}
    cam = None; overlays = None; cached = None
    if a.streamer and not a.no_cache:
        cpath = LY.cache_path(HERE, a.streamer); cache["path"] = os.path.relpath(cpath, ROOT)
        cached = LY.load_cache(cpath)
        if cached and cached.get("frame") == [W, H] and cached.get("cam"):
            sc, info = LY.validate_cam(cached["cam"]["window"], M)
            cache["validation"] = {"score": round(sc, 3), **info}
            if sc >= 0.55:
                cam = {"window": cached["cam"]["window"], "rect": cached["cam"]["rect"], "conf": round(min(1.0, 0.5 + 0.5 * sc), 3), "source": "cache",
                       **info}
                cache["status"] = "hit"
            else:
                cache["status"] = "stale"; notes.append(f"cached layout for {a.streamer} no longer fits (score {sc:.2f}): re-detected")
    if cam is None:
        cam, dbg = LY.find_cam(Y2, M)
        if cam: cam["source"] = "detected"
        else: notes.append("no facecam window found: speakers fall back to diarisation only; no headroom events")
    overlays = LY.find_overlays(M, cam)
    if cache["status"] == "hit" and cached.get("overlays"):   # keep cached overlays still visible in this clip that detection missed
        for o in cached["overlays"]:
            x, y, w, h = o["rect"]
            if any(max(abs(p - q) for p, q in zip(o["rect"], d["rect"])) <= 12 for d in overlays): continue
            if LY.validate_overlay(o, M) >= 0.15: overlays.append({**o, "static_fill": round(LY.validate_overlay(o, M), 3), "conf": 0.6, "source": "cache"})
        for i, o in enumerate(sorted(overlays, key=lambda o: (o["rect"][1], o["rect"][0]))): o["id"] = f"ov{i}"
        overlays.sort(key=lambda o: o["id"])
    log(f"layout: cam {cam and cam['window']} ({cam and cam.get('source')}), {len(overlays)} overlays; cache {cache['status']}")

    # ---- cam: native-size gray at full fps + face track + mouth + headroom (in the background)
    def cam_job():
        if not cam: return None
        C = CM.decode_gray(src, cam["window"])
        fx, fy, fs, trk = CM.face_track(C, FPS)
        en = CM.mouth_energy(C, fx, fy, fs, FPS)
        rgb = CM.decode_rgb(src, cam["window"], 2)
        Th, occ, band = CM.headroom(src, cam["window"], cam["rect"], np.median(rgb, axis=0), FPS)
        fs_med = float(np.nanmedian(fs)) if np.isfinite(fs).any() else float("nan")
        hev = CM.headroom_events(Th, occ, fx, FPS)
        return {"fx": fx, "fy": fy, "fs": fs, "energy": en, "headroom": hev, "occ": (Th, occ), "band": band, "rgb": rgb,
                "face_rate": float(np.isfinite(fx).mean()), "fs_med": fs_med}
    f_cam = ex.submit(cam_job)

    # ---- gameplay
    G = f_g.result(); N = len(G); sx, sy = W / GM.LW, H / GM.LH
    log(f"gameplay frames {N} decoded")
    F_full = LY.forbidden_mask(H, W, cam, overlays)
    gmask = ~F_full[::int(round(sy)), ::int(round(sx))][:GM.LH, :GM.LW] if (sx == sy and sx == int(sx)) else \
        ~np.array(Image.fromarray(F_full.astype(np.uint8) * 255).resize((GM.LW, GM.LH), Image.BILINEAR)).astype(bool)
    # a provisional centred crop for the luma/cast curves until the action centre is known
    crop0, _ = LY.best_crop(F_full, W / 2)
    def lr(rect): x, y, w, h = rect; return (int(x / sx), int(y / sy), int((x + w) / sx), int((y + h) / sy))
    S = GM.frame_stats(G, gmask, lr(crop0))
    keep, dup_thr = GM.distinct_frames(S["d1"], FPS)
    FL = GM.flow(G, gmask, lr(crop0), keep, FPS)
    cx, _ = GM.action_centre(FL, gmask, W)
    crop, xr = LY.best_crop(F_full, cx)
    if crop != crop0: S2 = GM.frame_stats(G, gmask, lr(crop)); S.update({k: S2[k] for k in ("p10", "p50", "p90", "r", "g", "b", "sat")})
    content_fps = round(len(keep) / max(DUR, 1e-3), 1)
    log(f"gameplay: crop {crop} (action centre x {cx:.0f}), {len(keep)} distinct frames ({content_fps}/s), flow {len(FL['t'])} steps")
    track = GM.crop_track(FL, gmask, W, xr, crop[2], DUR)

    # ---- events
    A = f_au.result() if f_au else None
    TR = f_tr.result()
    words = TR["words"]
    cuts = GM.scene_cuts(S, FPS)
    effects = GM.screen_effects(S, FPS, cuts)
    trans = AU.transients(A) if A else []
    imps = GM.impacts(FL, S, FPS, trans, cuts, effects)
    loud, loud_info = AU.loud_moments(A, words, TR["audio_events"]) if A else ([], {})
    sil = AU.silences(A, words) if A else []
    log(f"events: {len(cuts)} cuts, {len(effects)} screen effects, {len(imps)} impacts, {len(loud)} loud, {len(sil)} silences, {len(trans)} transients")

    # ---- speakers
    CJ = f_cam.result()
    if CJ:
        rows, spk, streamer_spk, ref = CM.attribute(words, CJ["energy"], FPS)
        speakers = {"method": "mouth energy = mean |dY| (luma levels, over 1/30 s) in a mouth box that follows the Haar face track on the cam; "
                              "per-phrase decision against this clip's streamer / other-speaker medians, Scribe diarisation as the prior (see perception/cam.py attribute)",
                    "reference": ref, "face_visible_frac": round(CJ["face_rate"], 3),
                    "streamer_speaker_ids": streamer_spk, "per_speaker": spk, "words": rows}
        headroom = CJ["headroom"]
    else:
        speakers = {"method": "no facecam: Scribe diarisation only (the most frequent speaker is assumed to be the streamer)", "words": []}
        if words:
            from collections import Counter
            top = Counter(w["spk"] for w in words).most_common(1)[0][0]
            speakers["streamer_speaker_ids"] = [top]
            speakers["words"] = [{"i": w["i"], "w": w["w"], "t": w["t"], "e": w["e"], "spk": w["spk"], "mouth": None, "is_streamer": w["spk"] == top,
                                  "conf": 0.5, "why": "diarisation only"} for w in words]
        headroom = []
    log(f"speakers: streamer = {speakers.get('streamer_speaker_ids')}, {sum(1 for r in speakers['words'] if r['is_streamer'])}/{len(words)} words")

    if os.environ.get("PERCEIVE_DEBUG"):   # raw signals for offline tuning
        np.savez_compressed(os.path.join(OUT, "debug.npz"), fl_t=FL["t"], fl_frame=FL["frame"], fl_gm=FL["gm"], fl_cell=FL["cell"], fl_col=FL["col"],
                            **{f"s_{k}": v for k, v in S.items()}, keep=keep,
                            **({"a_M": A["M"], "a_R": A["R"], "a_pk": A["pk"], "a_full": A["full_db"], **{f"a_on_{k}": v for k, v in A["onset"].items()}} if A else {}),
                            **({"c_energy": CJ["energy"], "c_fx": CJ["fx"], "c_fy": CJ["fy"], "c_fs": CJ["fs"], "c_occ_t": CJ["occ"][0], "c_occ": CJ["occ"][1]} if CJ else {}))

    # ---- curves file
    with open(os.path.join(OUT, "curves.csv"), "w", newline="") as f:
        wr = csv.writer(f); wr.writerow(["frame", "t", "p10", "p50", "p90", "r", "g", "b", "sat", "gameplay_diff", "mouth_energy"])
        en = CJ["energy"] if CJ else None
        for i in range(N):
            wr.writerow([i, round(i / FPS, 4), round(float(S["p10"][i]), 1), round(float(S["p50"][i]), 1), round(float(S["p90"][i]), 1), round(float(S["r"][i]), 1),
                         round(float(S["g"][i]), 1), round(float(S["b"][i]), 1), round(float(S["sat"][i]), 1), round(float(S["d1"][i]), 2),
                         "" if en is None or i >= len(en) or not np.isfinite(en[i]) else round(float(en[i]), 2)])

    # ---- sheets
    tiles = f_tiles.result()
    sheets = make_sheets(OUT, src, tiles, CJ, cam, overlays, crop, G, imps, cuts, effects, loud, headroom, Y2, W, H, FPS)
    log(f"sheets: {len(sheets['contact'])} contact + cam + layout + events")

    # ---- cache write (only a confident detection replaces it)
    if a.streamer and not a.no_cache and cam and (cache["status"] != "hit") and cam.get("conf", 0) >= 0.6:
        LY.save_cache(LY.cache_path(HERE, a.streamer), a.streamer, W, H, cam, overlays, os.path.basename(src)); cache["written"] = True
    elif a.streamer and not a.no_cache and cache["status"] == "hit":
        LY.save_cache(LY.cache_path(HERE, a.streamer), a.streamer, W, H, cam, overlays, os.path.basename(src))

    P["content_fps"] = content_fps
    P["duplicate_frames"] = round(1 - len(keep) / max(N, 1), 3)
    if P["frames"] is None: P["frames"] = N
    cam_out = None
    if cam:
        cam_out = {k: cam[k] for k in ("window", "rect", "conf", "source") if k in cam}
        cam_out.update({k: cam[k] for k in ("edge_support", "frame_border", "static_frac", "face_rate", "face_median_in_window") if k in cam})
        if CJ: cam_out["face_track"] = {"detected_frac": round(CJ["face_rate"], 3), "median_face_px": None if CJ["fs_med"] != CJ["fs_med"] else round(CJ["fs_med"], 1)}
    dossier = {
        "version": 1,
        "source": {"path": os.path.relpath(src, ROOT) if src.startswith(ROOT) else src, "name": os.path.basename(src)},
        "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "probe": P,
        "transcript": TR,
        "layout": {"frame": [W, H], "streamer": a.streamer, "cache": cache, "cam": cam_out, "overlays": overlays,
                   "gameplay": {"crop": {"rect": crop, "target": [1080, 1256], "aspect": round(crop[2] / crop[3], 4),
                                          "action_centre_x": round(cx, 1), "x_range": xr,
                                          "why": "largest 1080:1256 rect clear of the cam window and every overlay (6 px margin), x as near the action centre as that allows"},
                                "crop_track": track}},
        "speakers": speakers,
        "events": {"scene_cuts": cuts, "impacts": imps, "loud": loud, "loud_reference": loud_info, "silences": sil, "screen_effects": effects,
                   "face_headroom": headroom, "audio_transients": trans},
        "sheets": sheets,
        "files": {"curves": "curves.csv", **({"scribe": "scribe.json"} if not a.scribe_json else {})},
        "notes": notes,
        "schema": SCHEMA,
    }
    dossier["runtime_s"] = round(time.time() - T0, 1)
    json.dump(dossier, open(os.path.join(OUT, "dossier.json"), "w"), indent=1, default=_np)
    log(f"dossier -> {os.path.join(OUT, 'dossier.json')}")
    ex.shutdown(wait=False)


def _np(o):
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating,)): return float(o)
    if isinstance(o, np.ndarray): return o.tolist()
    if isinstance(o, (np.bool_,)): return bool(o)
    raise TypeError(type(o))


# ---------------------------------------------------------------- sheets
def make_sheets(OUT, src, tiles, CJ, cam, overlays, crop, G, imps, cuts, effects, loud, headroom, Y2, W, H, FPS):
    out = {"contact": []}
    TW, TH = tiles.shape[2], tiles.shape[1]
    per = 20
    def contact(k):
        ts = [SH.tile(tiles[i], f"{i / 2:.1f}s") for i in range(k, min(len(tiles), k + per))]
        p = os.path.join(OUT, "sheets", f"contact_{k // per:02d}.png"); SH.sheet(ts, 5, p); return p
    jobs = []
    with cf.ThreadPoolExecutor(8) as ex:
        for k in range(0, len(tiles), per): jobs.append(ex.submit(contact, k))
        if CJ is not None:
            def camsheet():
                rgb = CJ["rgb"]; h, w = rgb.shape[1:3]; s = 0.5
                hr = [(e["start"], e["end"]) for e in headroom]
                ts = []
                for k in range(len(rgb)):
                    t = k / 2; i = min(int(round(t * FPS)), len(CJ["fx"]) - 1)
                    im = rgb[k]
                    boxes = []
                    if np.isfinite(CJ["fx"][i]):
                        fx, fy, fs = CJ["fx"][i], CJ["fy"][i], CJ["fs"][i]
                        boxes.append((fx, fy, fx + fs, fy + fs, (60, 220, 90)))
                        x0, y0, x1, y1 = CM.mouth_boxes(np.array([fx]), np.array([fy]), np.array([fs]), w, h)
                        boxes.append((float(x0[0]), float(y0[0]), float(x1[0]), float(y1[0]), (255, 60, 200)))
                    sm = np.array(Image.fromarray(im).resize((int(w * s), int(h * s)), Image.BILINEAR))
                    en = CJ["energy"][max(0, i - 3):i + 4]; en = en[np.isfinite(en)]
                    txt = f"{t:.1f}s" + (f" m{float(en.mean()):.1f}" if len(en) else " -")
                    if any(a <= t <= b for a, b in hr): txt += " HEAD"
                    ts.append(SH.tile(sm, txt, SH.SMALL, [(b[0] * s, b[1] * s, b[2] * s, b[3] * s, b[4]) for b in boxes]))
                p = os.path.join(OUT, "sheets", "cam.png"); SH.sheet(ts, 12, p, gap=2); return p
            fcam = ex.submit(camsheet)
        def layoutsheet():
            k = len(Y2) // 2
            fr = run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{k / 2:.2f}", "-i", src, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]).stdout
            im = Image.fromarray(np.frombuffer(fr, np.uint8).reshape(H, W, 3).copy()); d = ImageDraw.Draw(im)
            if cam:
                x, y, w, h = cam["window"]; d.rectangle([x, y, x + w - 1, y + h - 1], outline=(60, 220, 90), width=3)
                x, y, w, h = cam["rect"]; d.rectangle([x, y, x + w - 1, y + h - 1], outline=(255, 230, 60), width=2)
                d.text((x + 6, y + 6), "cam rect", fill=(255, 230, 60), font=SH.FONT)
            for o in overlays:
                x, y, w, h = o["rect"]; d.rectangle([x, y, x + w - 1, y + h - 1], outline=(255, 60, 60), width=3)
                d.text((x, y + h + 2 if y + h + 26 < H else y - 24), f"{o['id']} {o['kind']}", fill=(255, 90, 90), font=SH.SMALL)
            x, y, w, h = crop; d.rectangle([x, y, x + w - 1, y + h - 1], outline=(60, 200, 255), width=4)
            d.text((x + 8, y + h - 30), f"gameplay crop {crop}", fill=(60, 200, 255), font=SH.FONT)
            im = im.resize((W // 2, H // 2), Image.LANCZOS)
            p = os.path.join(OUT, "sheets", "layout.png"); SH.label(im, f"layout @ {k / 2:.1f}s").save(p, optimize=True); return p
        flay = ex.submit(layoutsheet)
        def eventsheet():
            evs = [("CUT", c["t"], c["frame"]) for c in cuts] + [("FX " + e["kind"], e["start"], e["frame"]) for e in effects] + \
                  [(f"IMPACT #{c['rank']}", c["t"], c["frame"]) for c in sorted(imps, key=lambda c: c["rank"])[:14]]
            evs.sort(key=lambda e: e[1])
            if not evs: return None
            sxx, syy = G.shape[2] / W, G.shape[1] / H
            x, y, w, h = crop; a, b, c2, d2 = int(x * sxx), int(y * syy), int((x + w) * sxx), int((y + h) * syy)
            offs = [-12, -6, -2, 0, 2, 6, 12]
            ts = []
            for lab, t, f in evs:
                for o in offs:
                    i = min(max(f + o, 0), len(G) - 1)
                    im = np.array(Image.fromarray(G[i, b:d2, a:c2]).resize(((c2 - a) * 2, (d2 - b) * 2), Image.BILINEAR))
                    ts.append(SH.tile(im, f"{lab} {i / FPS:.2f}s" if o == 0 else f"{o:+d}f {i / FPS:.2f}", SH.SMALL))
            p = os.path.join(OUT, "sheets", "events.png"); SH.sheet(ts, len(offs), p, gap=2); return p
        fev = ex.submit(eventsheet)
        out["contact"] = [os.path.relpath(j.result(), OUT) for j in jobs]
        if CJ is not None: out["cam"] = os.path.relpath(fcam.result(), OUT)
        out["layout"] = os.path.relpath(flay.result(), OUT)
        e = fev.result()
        if e: out["events"] = os.path.relpath(e, OUT)
    out["note"] = "contact_NN: 2 fps full frame, 10 s per sheet, tile label = time in SRC; cam: 2 fps, green = face, magenta = mouth box, m = mouth energy, HEAD = headroom event; layout: green cam window, yellow cam rect, red overlays, blue gameplay crop; events: gameplay crop at -12/-6/-2/0/+2/+6/+12 frames around each cut, screen-effect onset and top impact"
    return out


SCHEMA = {
    "probe": "fps (container), content_fps (distinct frames/s), duplicate_frames (fraction), width, height, duration, frames, audio{sample_rate,channels}",
    "transcript": "source, model, language, text, words[{i, w, t, e, spk, logprob}], audio_events[{label, t, e, spk}] (Scribe tags like [screaming])",
    "layout.cam": "window [x,y,w,h] (the drawn cam window, mixed border rows excluded) | rect [x,y,w,h] (crop to use: window inset ~1%, even) | conf | source detected/cache | edge_support{side: 0-1} | frame_border[sides flush with the frame] | face_track{detected_frac, median_face_px}",
    "layout.overlays": "[{id, kind (logo|counter|chat|text_bar|hud_corner|overlay), rect, static_fill, changing, conf}] outside the cam window",
    "layout.gameplay": "crop{rect, target [1080,1256], aspect, action_centre_x, x_range [min,max] of x at this size, why} | crop_track[{t, x}] (0.5 s, optional moving crop at the same size)",
    "layout.cache": "status hit|miss|stale|disabled, path, validation{score, edge_support, static_frac}",
    "speakers": "streamer_speaker_ids, per_speaker{spk: {words, mouth_median, measured_words, is_streamer (true|false|null undecided)}}, reference{streamer_median, other_median}, words[{i, w, t, e, spk, mouth, mouth_rel (mouth / streamer_median), face_visible, timing_collapsed, is_streamer, conf, why}]",
    "events.scene_cuts": "[{t, frame, conf, diff, structure_corr, hist_change}]",
    "events.impacts": "[{t, frame, score, rank, conf, camera_reaction_t, cues{camera_jolt, camera_jolt_z, local_burst, local_burst_z, audio_rise_db?, audio_t?}, screen_effect_onset?}] sorted by t; rank 1 = strongest; t = the audio hit when it leads the camera reaction",
    "events.loud": "[{t, start, end, peak_t, peak_lufs_m, excess_lu, contrast_lu, limiter_pinned, label, words, scribe_events, score, rank, conf}]; loud_reference{ref_lufs_m, p98_lufs_m, threshold_lufs_m}",
    "events.silences": "[{t, start, end, kind quiet|no_speech, level_lu_vs_active, conf}]",
    "events.screen_effects": "[{t, frame, start, end, luma_recovered (null if luma never jumped), kind luma_jump|luma_jump+color_cast|color_cast|blackout, conf, at_cut?, baseline{p10, rgb, from}, peak{t, p10, rgb, cast}, curve{fields [t,p10,r,g,b], region, rows per frame from start-0.25 s to end+0.5 s}}]",
    "events.face_headroom": "[{t, start, end, touch_start, touch_end, max_top_occupancy, face_lost_frac, conf}]: the streamer's silhouette (head/arms) crossing the top of the cam, extended through the face-lost run that follows",
    "events.audio_transients": "[{t, rise_db, band low|mid|high, level_db}] sharp audio attacks (5 ms resolution)",
    "files.curves": "curves.csv: per source frame t, p10/p50/p90 luma, mean r/g/b, saturation (gameplay crop), gameplay frame diff, mouth energy",
}

if __name__ == "__main__":
    main()
