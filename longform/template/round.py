"""Prepare a critic round: master the render to -14 LUFS / -1.5 dBTP, build the evidence pack, write rule-check.md.

Pass 1 of loudnorm prints its `normalization_type`; anything but `linear` means the linear gain would breach -1.5 dBTP
and loudnorm fell back to dynamic (the VO gets limited), which is reported as a WARNING here and in rule-check.md.
The build gates (build/shotlist.md, repeats.txt, pace.txt, levels.md) are copied into rounds/rNN/ when present and their
verdict lines appended to rule-check.md under "Gates".

usage: python3 round.py NN renders/rNN.mp4      (build/assemble.py NN calls it for you)
Writes rounds/rNN/: film.mp4 (mastered), evidence/ (gauntlet/evidence.py, --no-scribe), BRIEF.md, FACTS.md, CRITIC.md,
rule-check.md, and copies of the gate reports. That folder is all a critic may read (gauntlet/README.md).
"""
import glob, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
NN, SRC = sys.argv[1], os.path.abspath(sys.argv[2])
RD = os.path.join(HERE, "rounds", f"r{NN}")
os.makedirs(RD, exist_ok=True)
FILM = os.path.join(RD, "film.mp4")

def sh(cmd): return subprocess.run(cmd, capture_output=True, text=True)

# 1. two-pass loudnorm on the audio, video stream copied
p1 = sh(["ffmpeg", "-hide_banner", "-nostdin", "-i", SRC, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
m = json.loads(re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)[-1])
NORM = m.get("normalization_type", "?")
print(f"loudnorm pass 1: input {m['input_i']} LUFS, TP {m['input_tp']} dBTP, LRA {m['input_lra']}, normalization_type={NORM}")
WARN = [] if NORM == "linear" else ["WARNING: loudnorm fell back to dynamic (VO was limited); lower the music or tighten the VO chain"]
for w in WARN: print(w)
af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
      f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000")
vd = json.loads(sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames,r_frame_rate", "-of", "json", SRC]).stdout)["streams"][0]
n_, d_ = map(int, vd["r_frame_rate"].split("/")); VDUR = int(vd["nb_frames"]) * d_ / n_
r = sh(["ffmpeg", "-hide_banner", "-nostdin", "-y", "-i", SRC, "-c:v", "copy", "-af", af, "-c:a", "aac", "-b:a", "256k", "-t", f"{VDUR:.4f}", FILM])
if r.returncode: sys.exit(r.stderr[-2000:])

# 2. evidence pack
ev = os.path.join(RD, "evidence")
EVID = next((p for p in (os.path.join(ROOT, "gauntlet/evidence.py"), os.path.join(ROOT, "shortform/evidence.py")) if os.path.exists(p)), None)
if not EVID: sys.exit("no evidence.py (expected gauntlet/evidence.py)")
r = sh([sys.executable, EVID, FILM, ev, "--no-scribe"])
if r.returncode: sys.exit(r.stderr[-2000:])
for doc in ("BRIEF.md", "FACTS.md", "CRITIC.md"):
    if os.path.exists(os.path.join(HERE, doc)): shutil.copy(os.path.join(HERE, doc), RD)

# 3. rule-check.md
PLANNED = "no build/plan.json"
_pp = os.path.join(HERE, "build", "plan.json")
if os.path.exists(_pp):
    _P = json.load(open(_pp))
    PLANNED = (f"{len(_P['chapters'])} chapters, {_P['total']:.1f} s; {sum(1 for c in _P['chapters'] if c.get('card'))} chapter cards; "
               f"{len(_P['shots'])} footage slots ({len(_P.get('nat') or [])} with clip sound); breathers (no VO) at "
               + (", ".join(f"{b['at']:.1f}-{b['at'] + b['dur']:.1f}" for b in _P.get('breathers') or []) or "none") + " s")
probe = json.loads(sh(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate,nb_frames:format=duration", "-of", "json", FILM]).stdout)
v = [s for s in probe["streams"] if s["codec_type"] == "video"][0]
e = sh(["ffmpeg", "-hide_banner", "-nostdin", "-i", FILM, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
I = re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1]; TP = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)[-1]
stats = json.load(open(os.path.join(ev, "stats.json")))
lines = [f"# Rule check, round r{NN} (measured)", "",
         f"- Video: {v['width']}x{v['height']}, {v['r_frame_rate']} fps, {v.get('nb_frames')} frames, {float(probe['format']['duration']):.2f} s",
         f"- Loudness after mastering: {I} LUFS integrated, true peak {TP} dBTP (target -14 ±1, ≤ -1)",
         f"- Flagged flash/black/white frames: {json.dumps(stats.get('flagged_frames'))[:1200]}",
         f"- Frozen spans (6+ frames): {json.dumps(stats.get('frozen_spans_6plus_frames'))[:600]}",
         f"- Audio: {json.dumps(stats.get('audio'))[:800]}",
         f"- Cuts detected: {len(stats.get('cuts') or [])}",
         "- Planned: " + PLANNED,
         "- Facts: see FACTS.md / BRIEF.md (the only claims allowed)."]
lines += [f"- Mastering: loudnorm normalization_type={NORM}"] + [f"- {w}" for w in WARN]

# 4. build gates: copy the reports next to the round and quote their verdict lines
gates = []
for name in ("shotlist.md", "repeats.txt", "pace.txt", "levels.md"):
    src = os.path.join(HERE, "build", name)
    if not os.path.exists(src): gates.append(f"- {name}: not present"); continue
    shutil.copy(src, RD)
    body = [l.strip() for l in open(src, errors="replace").read().splitlines() if l.strip()]
    first, last = (body[0] if body else ""), (body[-1] if len(body) > 1 else "")
    gates.append(f"- {name}: {first[:200]}" + (f" … {last[:200]}" if last else ""))
lines += ["", "## Gates", *gates]
open(os.path.join(RD, "rule-check.md"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
