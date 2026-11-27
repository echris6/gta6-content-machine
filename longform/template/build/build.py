"""Build the HyperFrames project from build/edit.py: cut footage (ffmpeg), write compositions/chNN.html, index.html and
build/plan.json (chapter spans, VO segments, music cues, SFX events, every footage slot, natural-sound slots) for mix.py and
the gates (repeats.py, pace.py, shotlist.py).
usage: python3 build/build.py [--dry] [ch00 ch01 ...]   (default: all chapters; run from the film folder or anywhere)
  --dry   do every calculation and write build/plan.json, but run no ffmpeg and write no compositions/index (under 5 s).
          In --dry a chapter whose VO mp3 does not exist yet takes its length from <VO_DIR>/chNN.words.json (last word
          end + 0.25 s), so the gates can run on a word table alone.
  env EDIT=<module or path> (default edit: build/edit.py; a path like build/sample/edit_sample.py also works),
      VO_DIR=<dir> (default assets/vo), PLAN_OUT=<path> (default build/plan.json),
      FOOTAGE_LIB=<dir> (default footage/library, relative to the repo root; holds index.json)
Optional module-level settings in the edit list:
  CUE_SPLICES = {"cue_c": [(94.0, 101.5)]}   at cue time 94.0 jump to cue time 101.5 (skip a quiet bar), every use of that cue
  CUE_LEN = {"cue_d": 152.6}                 if the film's LAST cue is named here, splice it so its ending lands on the
                                             film's last second (the jump happens at the last chapter's start)
Per-slot opts (plain shots and split clips, the free dict after the shot id):
  off       seconds into the library shot to start
  see       the VO words this picture shows (shotlist.py gates on it)
  src       True: the shot string is a file path (relative to the repo or this folder), not a library id
  speed     0.6-1.0 retime (under 0.75 is motion-interpolated); the cache name gains _xS.SS
  still     zoom (1.08) or {"zoom": 1.08, "dir": "in"|"out"}: the shot string is an image path, rendered as a Ken Burns mp4
  nat       True: keep the natural sound (only sources tagged audio=game; the overlapping breather lift drops to 1.0)
  callback  True: a deliberate reuse (repeats.py --allow-callback exempts it)"""
import math, json, os, re, subprocess, sys, hashlib, html
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib, importlib.util
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))          # film project (films/<slug>)
ROOT = os.path.dirname(os.path.dirname(HERE))                                # repo root
EDIT_MOD = os.environ.get("EDIT", "edit"); VO_DIR = os.environ.get("VO_DIR", "assets/vo")   # EDIT=edit_r02 VO_DIR=assets/vo/r02 build.py --dry: build another list/voice without touching the current ones
def _load_edit(name):
    if name.endswith(".py") or "/" in name:
        p = name if os.path.isabs(name) else (name if os.path.exists(name) else os.path.join(HERE, name))
        spec = importlib.util.spec_from_file_location("edit_list", p); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
    return importlib.import_module(name)
EDIT = _load_edit(EDIT_MOD); CH = EDIT.CH
LIBDIR = os.environ.get("FOOTAGE_LIB") or "footage/library"; LIBDIR = LIBDIR if os.path.isabs(LIBDIR) else os.path.join(ROOT, LIBDIR)
if not os.path.exists(os.path.join(LIBDIR, "index.json")):
    sys.exit(f"no footage index at {os.path.join(LIBDIR, 'index.json')}: build the library (footage/README.md) or set FOOTAGE_LIB")
IDX = {r["id"]: r for r in json.load(open(os.path.join(LIBDIR, "index.json")))["shots"]}
CROPS = os.path.join(HERE, "build/cropcache.json"); crops = json.load(open(CROPS)) if os.path.exists(CROPS) else {}
FOOT = os.path.join(HERE, "assets/footage"); os.makedirs(FOOT, exist_ok=True)
DRY = "--dry" in sys.argv; ARGS = [a for a in sys.argv[1:] if a != "--dry"]
ONLY = set(ARGS) or set(CH.keys())   # chapters whose footage is (re)cut now; every chapter is still written with its sources (cuts are cached)
GAME_OF = {"gta5": "g5", "rdr2": "rdr", "gta6": "g6"}
DRYP = "assets/footage/DRY.mp4"

def sh(cmd): return subprocess.run(cmd, capture_output=True, text=True)
def probe_dur(f): return float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).stdout.strip() or 0)
def probe_media(f):
    """(res "WxH", duration s) of a local video or image (an image has no duration: 0.0)."""
    r = sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration", "-of", "json", f])
    j = json.loads(r.stdout or "{}"); st = (j.get("streams") or [{}])[0]
    try: d = float((j.get("format") or {}).get("duration") or 0)
    except ValueError: d = 0.0
    return f"{st.get('width', 0)}x{st.get('height', 0)}", d
def slug(p): return (re.sub(r"[^A-Za-z0-9]+", "-", os.path.splitext(os.path.basename(p))[0]).strip("-").lower() or "file")[:48]
def resolve_path(p):
    """A `src`/`still` path: absolute, or relative to the repo, or relative to the film folder."""
    for q in ([p] if os.path.isabs(p) else [os.path.join(ROOT, p), os.path.join(HERE, p)]):
        if os.path.exists(q): return os.path.abspath(q)
    sys.exit(f"source not found: {p} (give it relative to the repo or to the film folder)")

def shot_rec(spec, opts):
    """The index record for a library id; for `src`/`still` slots a synthetic record for the local file, registered in IDX so
    the following-shot and scenes lookups still work (no following shots, no scenes: no snapping)."""
    if not (opts.get("src") or opts.get("still")): return IDX[spec]
    path = resolve_path(spec); rel = os.path.relpath(path, ROOT) if path.startswith(ROOT + os.sep) else path
    sid = "x-" + slug(spec)
    if sid in IDX and IDX[sid]["src"]["file"] != rel: sid += "-" + hashlib.md5(path.encode()).hexdigest()[:6]   # two files with one basename
    if sid not in IDX:
        res, d = probe_media(path)
        IDX[sid] = {"id": sid, "src": {"file": rel, "res": res, "dur": d, "title": os.path.basename(path), "channel": "", "url": "", "kind": "local", "audio": "unknown"},
                    "in": 0.0, "out": d, "dur": d, "flags": {}, "usable": True}
    return IDX[sid]

def crop_for(shot):
    """Letterbox crop of the source around this shot (cached). Returns (w,h,x,y) or None."""
    if shot["id"] in crops: return crops[shot["id"]]
    if DRY: return None
    src = os.path.join(ROOT, shot["src"]["file"]); mid = (shot["in"] + shot["out"]) / 2
    r = sh(["ffmpeg", "-hide_banner", "-ss", f"{mid:.3f}", "-i", src, "-frames:v", "5", "-vf", "cropdetect=24:2:0", "-f", "null", "-"])
    m = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", r.stderr)
    c = list(map(int, m[-1])) if m else None
    W, H = map(int, shot["src"]["res"].split("x"))
    if c and c[1] >= H * 0.97 and c[0] >= W * 0.97: c = None          # no bars
    if c: c = [W, c[1], 0, c[3]]                                            # only strip top/bottom bars, keep full width
    crops[shot["id"]] = c; json.dump(crops, open(CROPS, "w")); return c

SCENES = json.load(open(os.path.join(HERE, "build", "scenes.json"))) if os.path.exists(os.path.join(HERE, "build", "scenes.json")) else {}
FR = 1 / 30.0; SNAP = 0.2; SCORE = 0.15   # the library's in/out points sit up to 5 frames past the real cut: look this far into the head/tail for a source cut (scene score >= SCORE: near a boundary even a soft cut is the cut)
CUTS = {}      # clip path -> {"file", "src_in", "src_end", "L", "want", "speed"} (what was really cut, for plan["shots"])
LAST = None    # the record of the most recent cut()/cut_still() (in --dry every cut returns the same placeholder path)
def cut(shot_id, off, dur, speed=1.0):
    """Cut [in+off, in+off+dur] of the shot's source into assets/footage (1920x1080, 30 fps, silent). Cached by name.
    speed < 1 retimes (slow motion): the source span grows by `speed`, the output length is the slot's."""
    global LAST
    shot = IDX[shot_id]; src = os.path.join(ROOT, shot["src"]["file"])
    if speed < 0.6: sys.exit(f"{shot_id}: speed {speed} under 0.6; use a still or another clip")
    if speed > 1.0: print(f"  WARNING {shot_id}: speed {speed} over 1.0 (a speed-up)")
    # A slot longer than the library shot continues into the source's following shots (the trailer's own next cut), but
    # never into a title/logo card and never so that the last shot shown is an orphan of under 0.2 s (a flash frame).
    want = dur - 0.05   # visible output seconds: `dur` is the slot plus the 0.05 s overlap under the next shot; the clip's last frame lands on the next cut (a late-painting cut just holds this clip's last frame)
    src_in = shot["in"] + off + 0.04; end = src_in + want * speed   # `end` is the last visible source time
    following = sorted([x for x in IDX.values() if x["src"]["file"] == shot["src"]["file"] and x["in"] > shot["in"] + 0.01], key=lambda x: x["in"])
    for x in following:
        if x["in"] >= end - 0.01: break
        fl = x.get("flags") or {}
        if (not x.get("usable", True)) or fl.get("has_title_card") or fl.get("has_logo"):
            print(f"  WARNING {shot_id} off {off:.2f}: slot {dur:.2f} s would run into {x['id']} (card/logo/unusable) at +{x['in'] - src_in:.2f} s; clamped"); end = x["in"] - FR; break
        if end - x["in"] < 0.25: end = x["in"] - FR; break      # no orphan head of the next shot (under 8 visible frames)
    end = min(end, shot["src"].get("dur", 1e9) or 1e9)
    # Snap to the source's real cuts (build/scenes.py): a detected cut inside the head means our first frames belong to the
    # previous shot (start after it); one inside the tail means our last frames are the next shot's head (end before it).
    # Fades to black are never shown: start after one, end before one (a long freeze is reported so the slot gets a new shot).
    sc = SCENES.get(shot["src"]["file"], {}); tag = "_v2"
    cuts = [t for t, v in sc.get("scores", [])  if v >= SCORE] or sc.get("cuts", [])
    head = [c for c in cuts if src_in - 0.05 < c < src_in + SNAP]
    if head: src_in = max(head) + 0.02; tag = "_v3"
    tail = [c for c in cuts if end - SNAP < c < end + 0.05]
    if tail: end = min(tail) - FR; tag = "_v3"
    for a, b in sc.get("black", []):
        if a - 0.02 <= src_in < b: src_in = b + 0.005; tag = "_v3"
        if src_in < a < end:
            if end - a > 0.15: print(f"  WARNING {shot_id} off {off:.2f}: fade to black at +{a - src_in:.2f} s, freezes the last {end - a:.2f} s; give the slot another shot")
            end = a - FR; tag = "_v3"
    # whole frames only (a length rounded up to 0.01 s used to leak the next shot's first frame); every snap above already ends a full frame before the cut
    L = max(0.3, math.floor((end - src_in) / speed * 30 + 1e-6) / 30.0)
    xs = f"_x{speed:.2f}" if speed != 1.0 else ""   # the speed-1.0 names are the r13 cache
    name = f"{shot_id}_{off:.2f}_{L:.3f}{tag}{xs}.mp4"; out = os.path.join(FOOT, name); rel = "assets/footage/" + name
    LAST = CUTS[rel] = {"file": src, "src_in": src_in, "src_end": end, "L": L, "want": want, "speed": speed}
    if L / want < 0.9: print(f"  WARNING {shot_id} off {off:.2f}: underfilled L/want={L / want:.2f} ({L:.2f} of {want:.2f} s: the render holds the last frame)")
    if DRY: return DRYP
    if os.path.exists(out) and os.path.getsize(out) > 1000: return rel
    start = src_in; c = crop_for(shot)
    vf = (f"crop={c[0]}:{c[1]}:{c[2]}:{c[3]}," if c else "") + "scale=1920:1080:flags=lanczos,setsar=1"
    if speed == 1.0:
        cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-y", "-ss", f"{start:.3f}", "-t", f"{L:.4f}", "-i", src, "-an", "-vf", vf, "-r", "30"]
    else:   # retime: decode the whole source span, stretch the timestamps, interpolate under 0.75x (LEARNINGS 3.16), cut exactly L*30 frames
        vf += f",setpts=PTS/{speed}" + (",minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1" if speed < 0.75 else "")
        # two extra source frames are decoded so the stretched timeline reaches the last output frame (the Nth frame of a retimed
        # clip was one short without them); -frames:v cuts it to exactly L*30, and that last frame is interpolated from source frames
        # that all sit before `end` + 1 frame, never from the cut that `end` was snapped away from
        cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-y", "-ss", f"{start:.3f}", "-t", f"{end - start + 2 * FR:.4f}", "-i", src, "-an", "-vf", vf, "-r", "30", "-frames:v", str(int(round(L * 30)))]
    r = sh(cmd + ["-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out])
    if r.returncode: sys.exit(f"cut failed {shot_id}: {r.stderr[-800:]}")
    return rel

def cut_still(path, dur, zoom, direction="in"):
    """A still image as a Ken Burns clip (an <img> first visible mid-render paints black, LEARNINGS 3.12): a 1920x1080 30 fps
    mp4 of the slot's length zooming `zoom` in or out about the centre. Cached by name."""
    global LAST
    img = resolve_path(path)
    want = dur - 0.05; L = max(FR, math.floor(want * 30 + 1e-6) / 30.0); D = int(round(L * 30))
    name = f"still_{slug(path)}_{L:.3f}_z{zoom:.2f}{direction}.mp4"; out = os.path.join(FOOT, name); rel = "assets/footage/" + name
    LAST = CUTS[rel] = {"file": img, "src_in": 0.0, "src_end": L, "L": L, "want": want, "speed": 1.0, "still": True}
    if DRY: return DRYP
    if os.path.exists(out) and os.path.getsize(out) > 1000: return rel
    n = max(D - 1, 1); z = f"1+({zoom}-1)*on/{n}" if direction == "in" else f"{zoom}-({zoom}-1)*on/{n}"
    # 4x oversampled, cover-fit to 16:9 (zoompan pans in whole pixels; an image that is not 16:9 is cropped, never stretched)
    vf = (f"scale=7680:4320:force_original_aspect_ratio=increase:flags=lanczos,crop=7680:4320,"
          f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={D}:s=1920x1080:fps=30,setsar=1")
    r = sh(["ffmpeg", "-hide_banner", "-nostdin", "-y", "-loop", "1", "-i", img, "-vf", vf, "-t", f"{L:.4f}", "-frames:v", str(D), "-an",
            "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out])
    if r.returncode: sys.exit(f"still failed {path}: {r.stderr[-800:]}")
    return rel

def jattr(d): return html.escape(json.dumps(d, ensure_ascii=False), quote=True)
def f(x): return f"{x:.3f}"

# library objects that passed the gauntlet (gta/7N-*) and replaced their film-kit DOM versions: gfx type -> composition
PORTED = {"report": "report.html", "focus": "focus.html", "slider": "slider.html", "tiles": "tiles.html", "card": "card.html"}
plan = {"chapters": [], "vo": [], "cues": [], "sfx": [], "breathers": [], "shots": [], "nat": [], "words": []}
hosts = []; t_abs = 0.0

def place(ch, k, eid, kind, spec, opts, off, t0, d, vo_t, abs0, g=None):
    """Cut one footage slot (plain shot, split clip or still), record it in plan["shots"] (and plan["nat"]); returns the clip path."""
    still = opts.get("still")
    if still:
        zo = still if isinstance(still, dict) else {"zoom": float(still)}
        path = cut_still(spec, d, float(zo.get("zoom", 1.08)), zo.get("dir", "in")); rec = None; kind = "still"
    else:
        rec = shot_rec(spec, opts); path = cut(rec["id"], off, d, float(opts.get("speed", 1.0)))
    c = LAST
    if g is None or not g.endswith("-full"):   # a split3 exit clip is cut twice under two names: one slot, one record
        srcd = rec["src"] if rec else {}
        plan["shots"].append({"ch": ch, "k": k, "eid": eid, "id": rec["id"] if rec else spec, "g": g, "kind": kind, "at": abs0 + t0, "dur": d, "vo_t": vo_t,
                              "see": opts.get("see"), "off": off, "speed": c["speed"], "still": still, "nat": bool(opts.get("nat")), "callback": bool(opts.get("callback")),
                              "file": c["file"], "span": [c["src_in"], c["src_end"]], "fill": round(c["L"] / c["want"], 4) if c["want"] > 0 else 1.0, "L": c["L"], "want": c["want"],
                              "title": srcd.get("title"), "channel": srcd.get("channel"), "url": srcd.get("url"), "license": srcd.get("license"), "game": rec.get("game") if rec else None})
    if opts.get("nat"):
        audio = rec["src"].get("audio") if rec else "still"
        if audio != "game": sys.exit(f"nat refused: {rec['id'] if rec else spec} source audio is {audio!r} (only raw gameplay captures tagged audio=game may carry sound)")
        plan["nat"].append({"file": c["file"], "from": c["src_in"], "to": c["src_end"], "at": abs0 + t0, "dur": d, "speed": c["speed"], "id": rec["id"]})
    return path

def vo_length(ch):
    """Seconds of the chapter's VO: the mp3's duration, or in --dry (no mp3 yet) the word table's last end + 0.25 s."""
    mp3 = os.path.join(HERE, f"{VO_DIR}/{ch}.mp3"); wj = os.path.join(HERE, f"{VO_DIR}/{ch}.words.json")
    if os.path.exists(mp3): return probe_dur(mp3)
    if DRY and os.path.exists(wj):
        w = json.load(open(wj)); print(f"  {ch}: no {VO_DIR}/{ch}.mp3, length from the word table"); return w[-1]["e"] + 0.25
    sys.exit(f"{ch}: no VO at {VO_DIR}/{ch}.mp3 (voice it first: tts.py / build/voice_all.py; in --dry a {ch}.words.json is enough)")

for ch, E in CH.items():
    vo_len = vo_length(ch)
    inserts = sorted(E.get("inserts", [])); vo_off = E["vo_off"]
    def L(t, strict=True):  # VO seconds -> composition-local seconds (build/plantime.py repeats this for the gates)
        return vo_off + t + sum(d for (it, d) in inserts if (t > it if strict else t >= it))
    dur = vo_off + vo_len + sum(d for _, d in inserts) + E["tail"]
    # ---- shots -> timed elements
    ev = E["shots"]; items = []; z = 1
    for i, e in enumerate(ev):
        t0 = L(e[0]); t1 = L(ev[i + 1][0]) if i + 1 < len(ev) else dur
        if i == 0 and E.get("card"): t0 = 1.50 if "card" in PORTED else 2.55   # the first shot shows through the card's window from 1.5 s (ported card), or sits under it as it slides off
        d = t1 - t0 + 0.05
        items.append((t0, d, e))
    body = []; sfx = []; abs0 = t_abs
    for k, (t0, d, e) in enumerate(items):
        spec = e[1]; eid = f"{ch}-s{k:02d}"
        if isinstance(spec, str):
            o = e[2] if len(e) > 2 else {}
            src = place(ch, k, eid, "shot", spec, o, o.get("off", 0.0), t0, d, e[0], abs0)
            body.append(f'<video id="{eid}" class="clip shot" src="{src}" muted playsinline data-start="{f(t0)}" data-duration="{f(d)}" data-track-index="0" style="z-index:{z}"></video>'); z += 1
        elif "split3" in spec or "split2" in spec:
            kind = "split3" if "split3" in spec else "split2"; p = dict(spec[kind]); clips = p.pop("clips")
            vids = []
            if kind == "split3" and p.get("exit"): clips[p["exit"] + "-full"] = clips[p["exit"]]
            for g, cl in clips.items():
                sid, off, *rest = cl; o = rest[0] if rest else {}
                src = place(ch, k, eid, kind, sid, o, off, t0, d, e[0], abs0, g=g)
                gkey = g if g in ("g5", "rdr", "g6") else g[:2]
                vids.append(f'<video id="{eid}-{g}" class="clip" src="{src}" muted playsinline data-game="{g if kind=="split3" else (p["a"] if g==p["a"] else p["b"])}" data-start="{f(t0)}" data-duration="{f(d)}" data-track-index="1"></video>')
            p["type"] = kind
            body.append(f'<div id="{eid}" class="fk fkw" data-fk="{jattr(p)}" data-s="{f(t0)}" data-d="{f(d)}" style="z-index:{z}">{"".join(vids)}</div>'); z += 1
            sfx.append((abs0 + t0 + 0.05, "whoosh")); 
            if kind == "split2": sfx.append((abs0 + t0 + p.get("wipeAt", 1.5), "swoosh_short"))
        elif "lineage" in spec or "board" in spec:
            kind = "lineage" if "lineage" in spec else "board"; p = dict(spec[kind]); p["type"] = kind
            body.append(f'<div id="{eid}" class="clip fk" data-fk="{jattr(p)}" data-start="{f(t0)}" data-duration="{f(d)}" data-track-index="2" style="z-index:{z}"></div>'); z += 1
            plan["shots"].append({"ch": ch, "k": k, "eid": eid, "kind": kind, "at": abs0 + t0, "dur": d, "vo_t": e[0]})
            # the Three.js lineage board is its own composition, mounted over this chapter in index.html
            if kind == "lineage":
                hosts.append(f'<div id="{eid}-3d" data-composition-id="{eid}-3d" data-composition-src="compositions/lineage.html" data-start="{f(abs0 + t0)}" data-duration="{f(d)}" data-track-index="0" data-track-kind="graphics" style="z-index:0" data-width="1920" data-height="1080" data-variable-values="{jattr({"mode": p.get("mode", "stuck"), "cid": eid + "-3d", "dur": round(d, 3), "t0": p.get("t0", 0), "tot": p.get("tot", 0)})}"></div>')
    # ---- card
    gfx_nodes = []
    if E.get("card"):
        p = dict(E["card"]); p["type"] = "card"; p.setdefault("of", sum(1 for e in CH.values() if e.get("card")))   # the NN / of counter
        if "card" in PORTED:   # the gauntlet card owns the chapter's whole duration (its docked drum is the persistent NN / 14 chip)
            cfg = {kk: vv for kk, vv in p.items() if kk != "type"}
            hosts.append(f'<div id="{ch}-card-ov" data-composition-id="{ch}-card-ov" data-composition-src="compositions/{PORTED["card"]}" data-start="{f(abs0)}" data-duration="{f(dur)}" data-track-index="2" data-track-kind="graphics" style="z-index:900" data-width="1920" data-height="1080" data-variable-values="{jattr({"cid": f"{ch}-card-ov", "dur": round(dur, 3), "cfg": json.dumps(cfg, ensure_ascii=False)})}"></div>')
        else:
            gfx_nodes.append(f'<div id="{ch}-card" class="clip fk" data-fk="{jattr(p)}" data-start="0" data-duration="3.0" data-track-index="3" style="z-index:900"></div>')
        sfx.append((abs0 + 1.08, "lock_soft")); sfx.append((abs0 + 2.55, "whoosh"))
    # ---- graphics
    for k, (a, b, p) in enumerate(E["gfx"]):
        t0 = L(a); t1 = L(b); p = dict(p)
        if p.get("type") == "prog" and "card" in PORTED and E.get("card"): continue   # the ported card carries the chip
        if p.get("type") in PORTED:
            # gauntlet-passed library objects are their own compositions (Three.js), mounted OVER this chapter from index.html
            cfg = {kk: vv for kk, vv in p.items() if kk != "type"}; cfg.setdefault("out", round(t1 - t0 - 0.5, 3))
            hosts.append(f'<div id="{ch}-g{k:02d}-ov" data-composition-id="{ch}-g{k:02d}-ov" data-composition-src="compositions/{PORTED[p["type"]]}" data-start="{f(abs0 + t0)}" data-duration="{f(t1 - t0)}" data-track-index="2" data-track-kind="graphics" style="z-index:900" data-width="1920" data-height="1080" data-variable-values="{jattr({"cid": f"{ch}-g{k:02d}-ov", "dur": round(t1 - t0, 3), "cfg": json.dumps(cfg, ensure_ascii=False)})}"></div>')
        else:
            gfx_nodes.append(f'<div id="{ch}-g{k:02d}" class="clip fk" data-fk="{jattr(p)}" data-start="{f(t0)}" data-duration="{f(t1 - t0)}" data-track-index="4" style="z-index:{500 + k}"></div>')
        if p.get("type") == "label" and p.get("stamp"): sfx.append((abs0 + t0 + 0.1, "tick"))
        if p.get("type") in ("quote",): sfx.append((abs0 + t0, "air_swoosh"))
        if p.get("type") == "focus":
            for key in ("t1", "t2"): sfx.append((abs0 + t0 + p[key] + 0.1, "tick"))
            sfx.append((abs0 + t0 + p["t3"] + 0.56, "lock_soft")); sfx.append((abs0 + t0 + p["t4"] + 0.1, "tick_one"))
        if p.get("type") == "slider": sfx.append((abs0 + t0 + p["flipAt"] + 0.2, "lock_soft")) if p["flipAt"] < 50 else sfx.append((abs0 + t0 + p["slideAt"] + 1.0, "lock_soft"))
        if p.get("type") == "report":
            for ic in p["icons"]: sfx.append((abs0 + t0 + ic["at"] + 0.1, "tick"))
            sfx.append((abs0 + t0 + p["dockAt"] + 0.2, "swoosh_short"))
        if p.get("type") == "tally": sfx.append((abs0 + t0 + 0.05, "tick"))
        if p.get("type") == "title": sfx.append((abs0 + t0 + p["ruleAt"], "title_thud"))
    # ---- composition file
    comp = f"""<template>
  <style>
    #{ch} {{ position: absolute; inset: 0; overflow: hidden; background: transparent; }}
    #{ch} .shake {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; }}
    #{ch} .shot {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; object-fit: cover; }}
    #{ch} .fk {{ position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; font-family: "Oswald", sans-serif; }}
    #{ch} .oswald {{ font-family: "Oswald", sans-serif; font-weight: 400; }} #{ch} .oswald5 {{ font-family: "Oswald", sans-serif; font-weight: 500; }} #{ch} .oswald6 {{ font-family: "Oswald", sans-serif; font-weight: 600; }} #{ch} .oswald7 {{ font-family: "Oswald", sans-serif; font-weight: 700; }}
  </style>
  <link rel="stylesheet" href="assets/kit/film.css" />
  <div id="{ch}" data-composition-id="{ch}" data-width="1920" data-height="1080" data-layout-allow-overflow data-layout-allow-overlap>
    <div class="shake">
      {chr(10).join(body)}
      {chr(10).join(gfx_nodes)}
    </div>
  </div>
  <script src="assets/kit/film.js"></script>
  <script>
    (function () {{
      const tl = gsap.timeline({{ paused: true }});
      FK.init(tl, "#{ch}");
      window.__timelines["{ch}"] = tl;
    }})();
  </script>
</template>
"""
    if not DRY: open(os.path.join(HERE, f"compositions/{ch}.html"), "w").write(comp)
    hosts.append(f'<div id="{ch}" data-composition-id="{ch}" data-composition-src="compositions/{ch}.html" data-start="{f(abs0)}" data-duration="{f(dur)}" data-track-index="1" data-track-kind="graphics" data-width="1920" data-height="1080"></div>')
    # ---- audio plan
    seg_t = 0.0; off = vo_off
    for (it, idur) in inserts:
        plan["vo"].append({"file": f"{VO_DIR}/{ch}.mp3", "from": seg_t, "to": it, "at": abs0 + off + seg_t}); off += idur; seg_t = it
        plan["breathers"].append({"at": abs0 + vo_off + it + sum(d for (jt, d) in inserts if jt < it), "dur": idur, "lift": E.get("breather_lift", 1.33)})
    plan["vo"].append({"file": f"{VO_DIR}/{ch}.mp3", "from": seg_t, "to": vo_len, "at": abs0 + off + seg_t})
    if E.get("cue"): plan["cues"].append({"file": f"assets/music/{E['cue'][0]}.mp3", "at": abs0 + E["cue"][1]})
    if E["tail"] > 1.5 and ch != list(CH.keys())[-1]: plan["breathers"].append({"at": abs0 + vo_off + vo_len + sum(d for _, d in inserts), "dur": E["tail"], "lift": E.get("breather_lift", 1.33)})
    plan["sfx"] += [{"at": t, "file": f"assets/sfx/{n}.wav", "name": n} for t, n in sfx]   # build/sfx_make.py synthesises these
    plan["chapters"].append({"id": ch, "start": abs0, "dur": dur, "vo_len": vo_len, "card": E.get("card")})
    plan["words"].append({"ch": ch, "start": abs0, "vo_off": vo_off, "inserts": [list(x) for x in inserts], "vo_len": vo_len, "dur": dur, "tail": E["tail"], "card": bool(E.get("card")), "words": f"{VO_DIR}/{ch}.words.json"})
    t_abs += dur
    print(f"{ch}: start {abs0:7.2f}  dur {dur:6.2f}  vo {vo_len:5.1f}  shots {len(items)}  gfx {len(E['gfx'])}")

plan["total"] = t_abs
# per-chapter music trim (dB) from the edit list's `music_db`, for chapters whose cue window sits off the levels targets
plan["music_trim"] = [{"ch": c["id"], "at": c["start"], "dur": c["dur"], "db": CH[c["id"]]["music_db"]} for c in plan["chapters"] if CH[c["id"]].get("music_db")]
# a breather under natural sound is the game's sound, not a music swell: no lift there
for b in plan["breathers"]:
    if any(n["at"] < b["at"] + b["dur"] and n["at"] + n["dur"] > b["at"] for n in plan["nat"]): b["lift"] = 1.0
# CUE_SPLICES: skip a quiet bar of a cue on every use (in the example film cue C dropped ~11 dB for a bar, which read as a hole
# under the carve); the jump must start before the bar's fade so the 1.6 s crossfade sits on full-level bars
for c in plan["cues"]:
    name = os.path.splitext(os.path.basename(c["file"]))[0]
    for (a, b) in getattr(EDIT, "CUE_SPLICES", {}).get(name, []): c.setdefault("splices", []).append((c["at"] + a, b))
# CUE_LEN: the LAST cue carries the film's ending; splice so its last bars land on the film's last second (jump at the last chapter's start)
if plan["cues"]:
    chL = plan["chapters"][-1]; lastcue = sorted(plan["cues"], key=lambda c: c["at"])[-1]
    L_end = getattr(EDIT, "CUE_LEN", {}).get(os.path.splitext(os.path.basename(lastcue["file"]))[0])
    if L_end: lastcue["splices"] = lastcue.get("splices", []) + [(chL["start"], L_end - (t_abs - chL["start"]))]
# ---- root
index = f"""<!doctype html>
<!-- {os.path.basename(HERE)} ({t_abs:.2f} s, 1920x1080, 30 fps). Generated by build/build.py from the edit list: one
     sub-composition per chapter (compositions/chNN.html) plus the ported Three.js objects (compositions/card.html,
     lineage.html, ...) mounted over their chapters. Audio is mixed outside HyperFrames (build/mix.py) and muxed after the render. -->
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: 1920px; height: 1080px; overflow: hidden; background: #0B0E1C; }}
      #root {{ position: relative; width: 100%; height: 100%; overflow: hidden; background: #0B0E1C; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{f(t_abs)}" data-width="1920" data-height="1080">
      {chr(10).join("      " + h for h in hosts)}
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
"""
if not DRY: open(os.path.join(HERE, "index.html"), "w").write(index)
PLAN_OUT = os.environ.get("PLAN_OUT", "build/plan.json")   # parallel dry builds write their own plan (gates take --plan)
json.dump(plan, open(os.path.join(HERE, PLAN_OUT), "w"), indent=1)
nf = sum(1 for s in plan["shots"] if s["kind"] != "lineage" and s["kind"] != "board")
print(f"total {t_abs:.2f} s = {t_abs/60:.2f} min; footage slots {nf} ({len(plan['nat'])} nat); footage files: {len(os.listdir(FOOT))}" + ("  [dry: plan.json only]" if DRY else ""))
