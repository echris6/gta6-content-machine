"""Base video: the stacked 9:16 layout (streamer cam over gameplay) cut frame-exact from the plan, with beat treatments.

Treatments ("fx" on a segment, each {"do": ..., "band": "cam"|"game"|"both", ...}; times are segment-local seconds):
  grade   look: guilt | bw | tension | warm                         a colour look for the whole segment
  push    z0 (1.0), rate (per s), until, fx, fy                      a slow continuous push-in (holds after "until")
  zoom    z, fx, fy                                                  a static reframe
  punch   at, amt, dur (0.1), fx, fy                                 snap in on a moment and hold
  jolt    at, amt (0.07), k (5), shake (decay, optional), flash      impact: zoom bump + decaying shake + brightness flash
  jitter  from, to, amp (0.36), zoom (0.05)                          per-frame electric shake (a shock)
  fix     auto true, effect (src s), strength (0.85)                 undo a game screen effect: per-frame levels/saturation/
                                                                     channel gains solved from the dossier curves (preferred)
          or curve [[t, k], ...], contrast, brightness, saturation,  the hand-tuned form (levels stretch + channel gains)
          cast {rr, gg, bb}
All zoom-type treatments on a band compose into one scale+crop; all eq-type terms into one eq."""
import os, subprocess

LOOKS = {
    "guilt": "eq=saturation=0.42:contrast=1.06:brightness=-0.03,colorbalance=rs=-0.04:bs=0.08:bm=0.04,vignette=angle=0.62",
    "bw": "hue=s=0,eq=contrast=1.25:brightness=-0.02",
    "tension": "eq=saturation=0.85:contrast=1.12,colorbalance=rs=-0.03:bs=0.05:rh=0.04:bh=-0.03,vignette=angle=0.5",
    "warm": "eq=saturation=1.15:contrast=1.05,colorbalance=rm=0.04:bm=-0.04",
}


def curve_expr(pts):
    """Piecewise-linear k(t) from [[t, k], ...]: 0 before the first point and after the last."""
    expr = "0"
    for (t0, k0), (t1, k1) in reversed(list(zip(pts, pts[1:]))):
        slope = (k1 - k0) / (t1 - t0) if t1 > t0 else 0
        expr = f"if(lt(t,{t1}),{k0}+{slope:.6f}*(t-{t0}),{expr})"
    return f"if(lt(t,{pts[0][0]}),0,{expr})"


def curve_val(pts, t):
    if t < pts[0][0]: return 0.0
    for (t0, k0), (t1, k1) in zip(pts, pts[1:]):
        if t < t1: return k0 + ((k1 - k0) / (t1 - t0) if t1 > t0 else 0) * (t - t0)
    return 0.0


class Band:
    """Accumulates treatment terms for one band of one segment and renders them as an ffmpeg chain."""

    def __init__(self, W, H, tag, workdir, fps):
        self.W, self.H, self.tag, self.work, self.fps = W, H, tag, workdir, fps
        self.pre, self.z, self.x, self.y = [], [], [], []
        self.b, self.c, self.s = [], [], []
        self.fx, self.fy = 0.5, 0.5
        self.cmd = None
        self.autofix = None

    def add(self, d):
        op = d["do"]
        if "fx" in d: self.fx = d["fx"]
        if "fy" in d: self.fy = d["fy"]
        if op == "grade":
            self.pre.append(LOOKS[d["look"]])
        elif op == "push":   # optional "until": the push stops (holds) at that local time
            tt = f"min(t,{d['until']})" if "until" in d else "t"
            self.z.append(f"{d.get('z0', 1.0) - 1:.4f}+{d['rate']}*{tt}")
        elif op == "zoom":
            self.z.append(f"{d['z'] - 1}")
        elif op == "punch":
            self.z.append(f"{d['amt']}*min(1,max(0,(t-{d['at']})/{d.get('dur', 0.1)}))")
        elif op == "jolt":
            t0, g = d["at"], f"gte(t,{d['at']})"
            self.z.append(f"{d.get('amt', 0.07)}*exp(-{d.get('k', 5)}*(t-{t0}))*{g}")
            if d.get("shake"):
                k = d["shake"]
                self.x.append(f"0.42*sin(71*(t-{t0}))*exp(-{k}*(t-{t0}))*{g}")
                self.y.append(f"0.42*cos(57*(t-{t0}))*exp(-{k}*(t-{t0}))*{g}")
            if d.get("flash"):
                self.b.append(f"{d['flash']}*exp(-22*(t-{t0}))*{g}")
        elif op == "jitter":
            w = f"between(t,{d['from']},{d['to']})"
            self.z.append(f"{d.get('zoom', 0.05)}*{w}")
            self.x.append(f"{d.get('amp', 0.36)}*sin(37.7*n)*{w}")
            self.y.append(f"{d.get('amp', 0.36)}*sin(23.3*n+1.7)*{w}")
        elif op == "fix" and "table" in d:   # auto: per-frame levels + saturation + channel gains, solved from the dossier curves
            path = os.path.join(self.work, f"fix_{self.tag}.txt")
            with open(path, "w") as f:
                for t, C, B, S, rr, gg, bb in d["table"]:   # a command fires on the first frame with pts >= its time: write it 1/3 frame early
                    f.write(f"{max(0, t - 0.33 / self.fps):.4f} eq@f{self.tag} contrast {C:.4f}, eq@f{self.tag} brightness {B:.4f}, eq@f{self.tag} saturation {S:.4f}, "
                            f"colorchannelmixer@c{self.tag} rr {rr:.4f}, colorchannelmixer@c{self.tag} gg {gg:.4f}, colorchannelmixer@c{self.tag} bb {bb:.4f};\n")
            self.autofix = path
        elif op == "fix":
            K = curve_expr(d["curve"])
            if d.get("contrast"): self.c.append(f"{d['contrast']}*({K})")
            if d.get("brightness"): self.b.append(f"{d['brightness']}*({K})")
            if d.get("saturation"): self.s.append(f"{d['saturation']}*({K})")
            if d.get("cast"):
                ca = d["cast"]; path = os.path.join(self.work, f"cast_{self.tag}.txt")
                with open(path, "w") as f:
                    for n in range(0, int(d.get("frames", 600))):
                        v = curve_val(d["curve"], n / self.fps)
                        f.write(f"{max(0, (n - 0.33) / self.fps):.4f} colorchannelmixer@c{self.tag} rr {1 + ca.get('rr', 0) * v:.4f}, "
                                f"colorchannelmixer@c{self.tag} gg {1 + ca.get('gg', 0) * v:.4f}, colorchannelmixer@c{self.tag} bb {1 + ca.get('bb', 0) * v:.4f};\n")
                self.cmd = path
        else:
            raise ValueError(f"unknown treatment {op}")

    def chain(self):
        out = []
        if self.autofix:   # first: undo the game's effect, then any look on top
            out.append(f"sendcmd=f='{self.autofix}',eq@f{self.tag}=eval=frame,colorchannelmixer@c{self.tag},format=yuv420p")
        out += self.pre
        if self.b or self.c or self.s:
            parts = []
            if self.b: parts.append(f"brightness='{'+'.join(self.b)}'")
            if self.c: parts.append(f"contrast='1+{'+'.join(self.c)}'")
            if self.s: parts.append(f"saturation='1+{'+'.join(self.s)}'")
            out.append("eq=" + ":".join(parts) + ":eval=frame")
        if self.cmd:
            out.append(f"sendcmd=f='{self.cmd}',colorchannelmixer@c{self.tag},format=yuv420p")
        if self.z or self.x or self.y:
            W, H = self.W, self.H
            Z = "1+" + "+".join(self.z or ["0"]) + "+0.0001"
            X = f"(iw-{W})*({self.fx}" + "".join("+" + e for e in self.x) + ")"
            Y = f"(ih-{H})*({self.fy}" + "".join("+" + e for e in self.y) + ")"
            out.append(f"scale=w='2*trunc({W}*({Z})/2)':h='2*trunc({H}*({Z})/2)':eval=frame:flags=lanczos")
            out.append(f"crop={W}:{H}:x='{X}':y='{Y}'")
        return ("," + ",".join(out)) if out else ""


def _curves(dos):
    import csv
    rows = list(csv.DictReader(open(os.path.join(dos["_dir"], dos.get("files", {}).get("curves", "curves.csv")))))
    return [{k: float(v) if v not in ("", None) else None for k, v in r.items()} for r in rows]


def auto_fix(plan, seg, d):
    """fix {"auto": true}: undo a dossier screen effect frame by frame. The target for each frame is the gameplay's own
    level just before the onset, eased linearly to its level just after recovery (the camera keeps moving, so the
    pre-effect level alone is wrong). Per frame: eq contrast C (1-2.2) and brightness B that land the measured p50 on
    the target p50 (p10 as the second point); saturation +0.15 at full severity; channel gains that restore the target
    colour balance (+-0.10). Calibrated on speed-scooter's taser bleach, whose hand-tuned fix passed review.
    "effect" (src s) picks one effect; otherwise every effect overlapping the segment. "strength" (0.85, matched to the hand fix) scales it."""
    import math, statistics as st
    dos = plan.dossier(seg["src"])
    if not dos: raise ValueError(f'{seg["id"]}: fix auto needs plan["dossiers"]["{seg["src"]}"]')
    R = _curves(dos); sfps = dos.get("probe", {}).get("fps") or (len(R) - 1) / (R[-1]["t"] - R[0]["t"])
    F = plan.fps; kind = seg["_kind"]
    if kind not in ("normal", "cold"): raise ValueError(f'{seg["id"]}: fix auto supports normal and cold segments')
    s0 = seg.get("game_in", seg["in"]) if d.get("band", "game") == "game" else seg["in"]
    n = seg["frames"] if kind == "cold" else seg["_n"]
    effs = [e for e in dos["events"].get("screen_effects", []) if e["start"] < s0 + n / F and e["end"] > s0]
    if "effect" in d: effs = [min(effs, key=lambda e: abs(e["start"] - d["effect"]))] if effs else []
    if not effs: raise ValueError(f'{seg["id"]}: fix auto found no dossier screen effect in {s0:.2f}-{s0 + n / F:.2f}')
    first = math.ceil(s0 * sfps - 1e-6); g = d.get("strength", 0.85); CMAX = d.get("max_contrast", 2.2)
    def lev(a, b):
        rows = [r for r in R if a <= r["t"] < b] or [min(R, key=lambda r: abs(r["t"] - (a + b) / 2))]
        return {k: st.median(r[k] for r in rows) for k in ("p10", "p50", "r", "g", "b")}
    table = []
    for e in effs:
        t0 = e["start"]; t1 = e.get("luma_recovered") or e["end"]
        if t1 - t0 < 2 / sfps: t1 = e["end"]
        pre, post = lev(t0 - 0.45, t0 - 0.12), lev(t1, t1 + 0.3)   # pre ends early: the reader's onset can be a frame or two late
        for k in range(n):
            i = first + round(k * sfps / F)
            if not (0 <= i < len(R)): continue
            r = R[i]
            if not (t0 - 0.12 <= r["t"] < t1): continue   # frames still at baseline solve to ~identity
            u = min(1, max(0, (r["t"] - t0) / (t1 - t0)))
            T = {q: pre[q] + u * (post[q] - pre[q]) for q in pre}
            if r["t"] < t0 and r["p10"] < pre["p10"] + 0.3 * (e["peak"]["p10"] - pre["p10"]): continue   # before the onset: only frames already in the jump
            lum, tl = (r["r"] + r["g"] + r["b"]) / 3, (T["r"] + T["g"] + T["b"]) / 3
            if "luma" in e.get("kind", "luma"):   # a white-out / flash: levels back to the target, then the tint
                p10, p50 = r["p10"], max(r["p50"], r["p10"] + 4)
                C = min(CMAX, max(1.0, (T["p50"] - T["p10"]) / (p50 - p10)))
                B = min(0.0, (T["p50"] / 255 - 0.5) - C * (p50 / 255 - 0.5))
                S = 1 + 0.15 * min(1.0, max(0.0, (p10 - T["p10"]) / 120)); base = tl
            else:                                 # a colour-only cast: the levels are the scene's own (the camera moved); fix the tint only
                if r["t"] < t0: continue
                C, B, S, base = 1.0, 0.0, 1.0, lum
            gains = []
            for q in "rgb":   # chroma rides through eq unchanged: the cast after the levels fix is (c - lum) * S on top of the new level
                after = (base + (r[q] - lum) * S) / base; want = T[q] / tl
                gains.append(min(1.10, max(0.90, want / after)))
            table.append((k / F, 1 + g * (C - 1), g * B, 1 + g * (S - 1), *[1 + g * (x - 1) for x in gains]))
    table.sort()
    if not table: return None
    out, last = [], None
    for row in table:
        if last is not None and row[0] - last > 1.5 / F: out.append((last + 1 / F, 1, 0, 1, 1, 1, 1))
        out.append(row); last = row[0]
    out.append((last + 1 / F, 1, 0, 1, 1, 1, 1))
    return {"do": "fix", "band": d.get("band", "game"), "table": out}


def bands_for(plan, seg, tag, extra=None):
    L = plan.p["layout"]; seam = L["seam"]
    cam = Band(1080, seam, f"{tag}c", plan.work, plan.fps); game = Band(1080, 1920 - seam, f"{tag}g", plan.work, plan.fps)
    fxs = [auto_fix(plan, seg, d) if d["do"] == "fix" and d.get("auto") else d for d in seg.get("fx", [])]
    for d in ([x for x in fxs if x] + (extra or [])):
        for b in ((cam, game) if d.get("band", "game") == "both" else ((cam,) if d.get("band", "game") == "cam" else (game,))):
            b.add(d)
    return cam, game


def fit_cam(rect, aspect, focus=(0.5, 0.42)):
    """Trim the cam rect to the band's aspect (never stretch a face): drop width or height around focus (fractions of the rect)."""
    x, y, w, h = rect
    if w / h > aspect + 0.01:
        nw = int(round(h * aspect / 2)) * 2; x = x + int(round(min(max(focus[0] * w - nw / 2, 0), w - nw))); w = nw
    elif w / h < aspect - 0.01:
        nh = int(round(w / aspect / 2)) * 2; y = y + int(round(min(max(focus[1] * h - nh / 2, 0), h - nh))); h = nh
    return x, y, w, h


def build_base(plan, log=print):
    """Render plan.w('base.mp4'): every segment stacked (cam over gameplay) and concatenated, frame-exact."""
    P = plan.p; F = plan.fps; L = P["layout"]; seam = L["seam"]; GH = 1920 - seam
    cx, cy, cw, ch = fit_cam(L["cam"], 1080 / seam, L.get("cam_focus", [0.5, 0.42]))
    IN = plan.src_index()
    cam_sharp = L.get("cam_sharpen", "unsharp=5:5:0.6")

    def camc(lbl, fxs=""):
        return f"crop={cw}:{ch}:{cx}:{cy},scale=1080:{seam}:flags=lanczos{(',' + cam_sharp) if cam_sharp else ''}{fxs}[cc{lbl}]"

    def gamec(lbl, src, fxs=""):
        gx, gy, gw, gh = L["game"][src]
        return f"crop={gw}:{gh}:{gx}:{gy},scale=1080:{GH}:flags=lanczos{fxs}[gg{lbl}]"

    fc, parts = [], []
    for i, s in enumerate(plan.segs):
        k = IN[s["src"]]; j = str(i); kind = s["_kind"]
        cam, game = bands_for(plan, s, j)
        if kind == "cold":
            n1, nr = s["frames"], s.get("rewind_frames", 0)
            fc.append(f"[{k}:v]trim={s['in']}:{s['in'] + n1 / F + 0.05},setpts=PTS-STARTPTS,fps={F},trim=end_frame={n1},{camc(j, cam.chain())}")
            fc.append(f"[{k}:v]trim={s['game_in']}:{s['game_in'] + n1 / F + 0.05},setpts=PTS-STARTPTS,fps={F},trim=end_frame={n1},{gamec(j, s['src'], game.chain())}")
            if nr:
                fc.append(f"[cc{j}][gg{j}]vstack,setsar=1,split[vf{j}][vr{j}];[vr{j}]reverse,framestep=2,trim=end_frame={nr},setpts=N/{F}/TB,"
                          f"rgbashift=rh=-10:bh=10,eq=brightness=0.06:contrast=1.08:saturation=1.25[vrr{j}];[vf{j}][vrr{j}]concat=n=2:v=1:a=0[v{i}]")
            else:
                fc.append(f"[cc{j}][gg{j}]vstack,setsar=1[v{i}]")
        elif kind == "hold":
            n = s["frames"]; ga = s.get("game_at", s["at"])
            wv = 1.5 / plan.src_fps(s["src"])   # the window must hold a source frame at any frame rate (0.02 s missed them at 30 fps)
            fc.append(f"[{k}:v]trim={s['at']}:{s['at'] + wv:.4f},setpts=PTS-STARTPTS,fps={F},trim=end_frame=1,{camc(j, cam.chain() + ',setsar=1')}")
            fc.append(f"[{k}:v]trim={ga}:{ga + wv:.4f},setpts=PTS-STARTPTS,fps={F},trim=end_frame=1,{gamec(j, s['src'], game.chain())}")
            fc.append(f"[cc{j}][gg{j}]vstack,setsar=1,tpad=stop_mode=clone:stop={n - 1},trim=end_frame={n}[v{i}]")
        elif kind == "hit":
            n1 = s["_n1"]; n2 = s["slow_frames"]; end2 = s["hit"] + n2 / 60 + 0.02
            ja = f"{i}a"
            fc.append(f"[{k}:v]trim={s['in']}:{s['hit']},setpts=PTS-STARTPTS,fps={F},trim=end_frame={n1},split[c{ja}][g{ja}];"
                      f"[c{ja}]{camc(ja, cam.chain())};[g{ja}]{gamec(ja, s['src'], game.chain())};[cc{ja}][gg{ja}]vstack,setsar=1[v{ja}]")
            jb = f"{i}b"; cuts = s.get("cam_cuts") or [[s["hit"], n2]]
            pops = list(s.get("react_pop", [0.06]));  pops += [0.045] * (len(cuts) - len(pops))   # one pop per reaction cut
            for q, (ci, nf) in enumerate(cuts):
                pb = Band(1080, seam, f"{jb}{q}", plan.work, F)
                if pops[q]: pb.add({"do": "jolt", "at": 0.0, "amt": pops[q], "k": 4, "fy": s.get("react_fy", 0.4)})
                fc.append(f"[{k}:v]trim={ci}:{ci + nf / F + 0.05},setpts=PTS-STARTPTS,fps={F},trim=end_frame={nf},{camc(f'{jb}{q}', pb.chain() + ',setsar=1')}")
            fc.append(f"{''.join(f'[cc{jb}{q}]' for q in range(len(cuts)))}concat=n={len(cuts)}:v=1:a=0[cc{jb}]")
            interp = s.get("interp", "mci" if plan.src_fps(s["src"]) < 50 else "none")
            if interp == "none":   # 60 fps source: 0.5x shows every real frame
                fc.append(f"[{k}:v]trim={s['hit']}:{end2},setpts=2*(PTS-STARTPTS),fps={F},trim=end_frame={n2},{gamec(jb, s['src'])}")
            else:                  # 30 fps source: synthesise the in-between frames (on the cropped band, before the upscale)
                gx, gy, gw, gh = L["game"][s["src"]]
                mi = ("minterpolate=fps={F}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1" if interp == "mci" else "framerate=fps={F}:interp_start=0:interp_end=255").format(F=F)
                fc.append(f"[{k}:v]trim={s['hit']}:{end2 + 0.1},setpts=2*(PTS-STARTPTS),crop={gw}:{gh}:{gx}:{gy},{mi},fps={F},trim=end_frame={n2},"
                          f"scale=1080:{GH}:flags=lanczos[gg{jb}]")
            fc.append(f"[cc{jb}][gg{jb}]vstack,setsar=1[v{jb}]")
            fc.append(f"[v{ja}][v{jb}]concat=n=2:v=1:a=0[v{i}]")
        else:
            n = s["_n"]
            if "game_in" in s:
                g = s["game_in"]
                fc.append(f"[{k}:v]trim={s['in']}:{s['out'] + 0.05},setpts=PTS-STARTPTS,fps={F},trim=end_frame={n},{camc(j, cam.chain() + ',setsar=1')}")
                fc.append(f"[{k}:v]trim={g}:{g + n / F + 0.05},setpts=PTS-STARTPTS,fps={F},trim=end_frame={n},{gamec(j, s['src'], game.chain())}")
                fc.append(f"[cc{j}][gg{j}]vstack,setsar=1[v{i}]")
            else:
                fc.append(f"[{k}:v]trim={s['in']}:{s['out'] + 0.05},setpts=PTS-STARTPTS,fps={F},trim=end_frame={n},split[c{j}][g{j}];"
                          f"[c{j}]{camc(j, cam.chain())};[g{j}]{gamec(j, s['src'], game.chain())};[cc{j}][gg{j}]vstack,setsar=1[v{i}]")
        parts.append(f"[v{i}]")
    fc.append("".join(parts) + f"concat=n={len(parts)}:v=1:a=0,format=yuv420p[out]")
    inputs = []
    for name in P["sources"]: inputs += ["-i", plan.src(name)]
    open(plan.w("base.filter.txt"), "w").write(";\n".join(fc))
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc),
                    "-map", "[out]", "-c:v", "libx264", "-crf", "10", "-preset", "veryfast", "-r", str(F), plan.w("base.mp4")], check=True)
    from se.assemble import count_frames
    nb = count_frames(plan.w("base.mp4"))
    assert nb == plan.total_frames, f"base.mp4 has {nb} frames, the plan needs {plan.total_frames}: a segment rendered short (check holds / trims)"
    # the seam between the bands
    sy = seam - 3
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", plan.w("base.mp4"), "-vf",
                    f"drawbox=x=0:y={sy}:w=1080:h=6:color=0x07080B@1:t=fill,drawbox=x=0:y={sy + 6}:w=1080:h=3:color=0x000000@0.35:t=fill",
                    "-c:v", "libx264", "-crf", "10", "-preset", "veryfast", plan.w("layout0.mp4")], check=True)
    log(f"base: {plan.total_frames} frames")
