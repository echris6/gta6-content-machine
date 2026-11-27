"""Components: tuned HyperFrames presets (shortform/components/<name>) driven from the plan.

Each driver maps a plan spec onto the preset: CONFIG overrides (written to se-config.js, deep-merged into CONFIG), clip
attributes (durations), and plates (frames cut from the current composite). Two kinds:
  overlay  rendered with a transparent background and laid over the final video at a time (hook, captions)
  replace  rendered over its plates and spliced in for a frame range (police lights, time-skip card, BUSTED banner)
Renders are cached by a hash of everything that goes into them, so a fix only re-renders what it touches."""
import hashlib, json, os, re, shutil, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRESETS = os.path.join(ROOT, "components")
SHARED = os.path.join(PRESETS, "_shared")   # fonts + kit/look (shots/ is not shipped: see _placeholder_shots)
# The pipeline was validated on hyperframes 0.8.162; override with HF_VERSION=0.9.72 to match the component library.
HF = ["npx", "--yes", "hyperframes@" + os.environ.get("HF_VERSION", "0.8.162")]


def _copy_shared(dst):
    """The shared kit/fonts: an APFS clone on macOS (instant, no extra disk), a plain copy elsewhere."""
    if subprocess.run(["cp", "-cR", SHARED, dst], capture_output=True).returncode != 0:
        shutil.copytree(SHARED, dst, dirs_exist_ok=True)


def _placeholder_shots(d, html):
    """The presets reference sample game footage (assets/shots/*.mp4) as a preview background. It is hidden in every
    render the builder makes (bg:none overlays, or the plan's own plates), and the footage is not shipped, so a missing
    shot becomes a 6-second black 1080x1920 clip that only keeps the composition loadable."""
    for rel in sorted(set(re.findall(r'src="(assets/shots/[^"]+\.mp4)"', html))):
        out = os.path.join(d, rel)
        if os.path.isfile(out): continue
        os.makedirs(os.path.dirname(out), exist_ok=True)
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=1080x1920:r=30:d=6",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", out], check=True)


# ---------------- drivers ----------------
def drv_captions(plan, spec, ctx):
    T = plan.total
    return {"kind": "overlay", "at": 0.0,
            "se": {"words": ctx["words"], "lastOut": round(T - 0.25, 4), "end": round(T, 4),
                   "type": {"capCentreY": spec.get("y", plan.p["layout"]["seam"])}},
            "attrs": {"root": {"data-duration": round(T, 4)}, "ov": {"data-duration": round(T, 4)}}}


def drv_hook(plan, spec, ctx):
    se = {"line1": spec["line1"], "keyword": spec["keyword"]}
    tm = {k: spec[k] for k in ("out", "end") if k in spec}
    if tm: se["timing"] = tm
    return {"kind": "overlay", "at": 0.0, "trim_start": spec.get("trim_start", 0.45), "se": se, "attrs": {}}


def drv_police(plan, spec, ctx):
    F = plan.fps; f0 = plan.f(spec["at"])
    N = spec["frames"] if "frames" in spec else plan.f(spec["to"]) - f0
    D = round(N / F, 4)
    return {"kind": "replace", "f0": f0, "n": N,
            "se": {"seam": plan.p["layout"]["seam"], "timing": {"out": round(D - 0.4533, 4), "end": D}},
            "attrs": {"root": {"data-duration": D}, "plate": {"data-duration": D}},
            "plates": [{"file": "media/plate.mp4", "f0": f0, "n": N}]}


def drv_banner(plan, spec, ctx):
    F = plan.fps; s = plan.seg(spec["at"]); assert s["_kind"] == "hit", "banner sits on a hit segment"
    f0, N, n1 = s["_f0"], s["_n"], s["_n1"]; D = round(N / F, 4); hit = round(n1 / F, 4); b0 = round(hit - 0.4, 4)
    return {"kind": "replace", "f0": f0, "n": N, "keep_cam": spec.get("keep_cam", True),
            "se": {"title": spec.get("title", "BUSTED"),
                   "timing": {"hit": hit, "band": round(hit + 0.16, 4), "slam": round(hit + 0.3, 4), "exit": round(D - 0.4467, 4), "end": D}},
            "attrs": {"root": {"data-duration": D}, "shotA": {"data-duration": round(hit - 0.3333, 4)},
                      "shotB": {"data-start": b0, "data-duration": round(D - b0, 4), "data-media-start": b0},
                      "shotBband": {"data-start": b0, "data-duration": round(D - b0, 4), "data-media-start": b0}},
            "plates": [{"file": "media/plate.mp4", "f0": f0, "n": N},
                       {"file": "media/plate-glass.mp4", "derive": "media/plate.mp4", "vf": "gblur=sigma=40:steps=3"}]}


def drv_timeskip(plan, spec, ctx):
    F = plan.fps; hs = plan.seg(spec["hold"]); assert hs["_kind"] == "hold"
    lead, tail = spec.get("lead", 48), spec.get("tail", 18); hn = hs["_n"]
    f0 = hs["_f0"] - lead; N = lead + hn + tail; D = round(N / F, 4); s1d = round(lead / F, 4); s2s = round((lead + hn) / F, 4)
    return {"kind": "replace", "f0": f0, "n": N,
            "se": {"from": spec.get("from", 0), "to": spec.get("to", 10), "caption": spec.get("caption", "SECONDS LATER"),
                   "freeze": {"at": s1d},
                   "timing": {"in": s1d, "spin": round(s1d + 0.02, 4), "out": round(s2s - 0.1, 4), "end": D}},
            "attrs": {"root": {"data-duration": D}, "s1": {"data-duration": s1d},
                      "s2": {"data-start": s2s, "data-duration": round(tail / F, 4)}},
            "plates": [{"file": "media/s1.mp4", "f0": f0, "n": lead},
                       {"file": "media/freeze.jpg", "still": f0 + lead - 1},
                       {"file": "media/s2.mp4", "f0": f0 + lead + hn, "n": tail + 6}]}


DRIVERS = {"captions": drv_captions, "hook": drv_hook, "police": drv_police, "banner": drv_banner, "timeskip": drv_timeskip}


# ---------------- prepare / render ----------------
def _set_attr(html, el_id, attr, val):
    m = re.search(r'<[^>]*\bid="%s"[^>]*>' % re.escape(el_id), html)
    assert m, f"no element id={el_id}"
    tag = m.group(0)
    new = re.sub(r'%s="[^"]*"' % re.escape(attr), f'{attr}="{val}"', tag) if f'{attr}="' in tag else tag.replace(f'id="{el_id}"', f'id="{el_id}" {attr}="{val}"')
    return html[:m.start()] + new + html[m.end():]


def resolve(plan, ctx):
    """Plan component specs -> list of resolved component jobs (driver output + name)."""
    jobs = []
    for spec in plan.p.get("components", []):
        name = spec.get("name", spec["use"])
        j = DRIVERS[spec["use"]](plan, spec, ctx); j["name"] = name; j["use"] = spec["use"]; jobs.append(j)
    # a replace component depends on an EARLIER one (plan order) when its plates read that one's range (it must see it lit/carded)
    # or their ranges overlap (the later one is spliced over the earlier). Plan order breaks cycles by construction.
    reps = [j for j in jobs if j["kind"] == "replace"]
    for qi, j in enumerate(reps):
        j["deps"] = []
        for o in reps[:qi]:
            hit = j["f0"] < o["f0"] + o["n"] and o["f0"] < j["f0"] + j["n"]
            for pl in j.get("plates", []):
                if "f0" in pl and pl["f0"] < o["f0"] + o["n"] and o["f0"] < pl["f0"] + pl["n"]: hit = True
                if "still" in pl and o["f0"] <= pl["still"] < o["f0"] + o["n"]: hit = True
            if hit: j["deps"].append(o["name"])
    return jobs


def waves(jobs):
    reps = {j["name"]: j for j in jobs if j["kind"] == "replace"}; done, out = set(), []
    while len(done) < len(reps):
        w = [n for n, j in reps.items() if n not in done and all(d in done for d in j["deps"])]
        assert w, "unresolvable component dependencies"
        out.append([reps[n] for n in w]); done |= set(w)
    return out


def prepare(plan, job, composite=None):
    """Copy the preset into the work dir, write se-config.js and attributes, cut plates. -> (dir, cache key)."""
    src = os.path.join(PRESETS, job["use"]); d = plan.w("comps", job["name"])
    if os.path.isdir(d): shutil.rmtree(d)
    os.makedirs(os.path.dirname(d), exist_ok=True)
    shutil.copytree(src, d)
    html = open(os.path.join(d, "index.html")).read()
    if "assets/" in html:   # the shared kit/fonts/shots: an APFS clone (instant, no extra disk)
        _copy_shared(os.path.join(d, "assets"))
        _placeholder_shots(d, html)
    for el, attrs in job.get("attrs", {}).items():
        for a, v in attrs.items(): html = _set_attr(html, el, a, v)
    open(os.path.join(d, "index.html"), "w").write(html)
    open(os.path.join(d, "se-config.js"), "w").write("window.__SE = " + json.dumps(job.get("se", {})) + ";\n")
    h = hashlib.sha1()
    for root, _, files in sorted(os.walk(src)):
        for fn in sorted(files):
            if fn in ("index.html", "se-config.js"): continue
            h.update(fn.encode()); h.update(open(os.path.join(root, fn), "rb").read())
    h.update(html.encode()); h.update(json.dumps(job.get("se", {}), sort_keys=True).encode())
    for pl in job.get("plates", []):
        out = os.path.join(d, pl["file"]); os.makedirs(os.path.dirname(out), exist_ok=True)
        if "f0" in pl:
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", composite, "-vf", f"trim=start_frame={pl['f0']}:end_frame={pl['f0'] + pl['n']},setpts=PTS-STARTPTS",
                            "-c:v", "libx264", "-crf", "10", "-preset", "veryfast", "-an", out], check=True)
        elif "still" in pl:
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", composite, "-vf", f"select=eq(n\\,{pl['still']})", "-frames:v", "1", "-q:v", "2", out], check=True)
        elif "derive" in pl:
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", os.path.join(d, pl["derive"]), "-vf", pl["vf"],
                            "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", out], check=True)
        h.update(pl["file"].encode()); h.update(open(out, "rb").read())
    return d, h.hexdigest()[:16]


def render(plan, job, d, key, workers=3, log=print):
    ext = "webm" if job["kind"] == "overlay" else "mp4"
    os.makedirs(plan.w("cache"), exist_ok=True)
    cached = plan.w("cache", f"{job['name']}-{key}.{ext}")
    out = plan.w(f"{job['name']}.{ext}")
    if os.path.isfile(cached):
        shutil.copyfile(cached, out); log(f"{job['name']}: cached"); return out
    args = HF + ["render", ".", "-q", "looks", "--workers", str(workers), "-o", cached]
    args += (["--variables", '{"bg":"none"}', "--format", "webm"] if job["kind"] == "overlay" else ["--crf", "14"])
    env = dict(os.environ, PRODUCER_BROWSER_GPU_MODE="hardware")
    r = subprocess.run(args, cwd=d, env=env, capture_output=True, text=True)
    open(plan.w(f"render-{job['name']}.txt"), "w").write(r.stdout + r.stderr)
    if r.returncode != 0 or not os.path.isfile(cached):
        raise RuntimeError(f"render failed: {job['name']} (see {plan.w('render-' + job['name'] + '.txt')})")
    shutil.copyfile(cached, out); log(f"{job['name']}: rendered"); return out
