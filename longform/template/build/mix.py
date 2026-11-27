"""Mix the film's audio from build/plan.json in one ffmpeg graph. Four buses:

  VO     segments, each chapter's file gained to the film's mean VO loudness (--vo-match, default on; the raw Todd files
         span -17.0 .. -23.5 LUFS; cached in build/vo_lufs.json), then
         `highpass=80, acompressor(-20 dB, 2.5:1, 15/150 ms, +6 dB makeup), alimiter(0.95)`
  music  cue PIECES, each gained to -16 LUFS over the span it actually plays (cached in build/cue_lufs.json), equal-power
         crossfades, static trim --music-db, per-breather lift from plan["breathers"][i]["lift"] (1.0 = none, 1.33 when
         absent), then carved under the VO: sidechaincompress threshold --carve-thr, ratio --carve, attack/release
         --carve-attack/--carve-release ms. No per-cue envelopes: the hook bed equals the rest by construction.
  nat    plan["nat"] clip sound: source file, atrim from:to, atempo when speed < 1, gained to -16 LUFS over that window
         (cached in build/nat_lufs.json), --nat-db, 80 ms fades, ducked 2:1 under the VO (threshold 0.08: the detector compares smoothed power, so 0.25 never triggers on a −17 LUFS VO). The VO limiter ceiling is 0.56 (−5 dBFS) so loudnorm's +3 dB linear gain stays under −1.5 dBTP and never falls back to dynamic. Skipped when plan has no "nat".
  sfx    low-passed at 2500 Hz, --sfx-db.

Level targets (measured per chapter with build/levels.py on the stems):
  music 16-20 dB under speech while speaking, >= 12 dB under in VO gaps, breathers <= -10 dB vs that chapter's speech,
  hook bed equal to the rest; clip sound 8-12 dB under speech; SFX about level with the bed.

usage: python3 build/mix.py [--plan build/plan.json] [--music-db -14] [--carve 3] [--carve-thr 0.05]
         [--carve-attack 25] [--carve-release 400] [--sfx-db -26] [--nat-db -10] [--no-vo-match] [--out build/mix.wav]
         [--stems] [--stem-dir <dir, default: dir of --out>]
  --carve-thr is the sidechain detector level in linear units on the post-chain VO (0.05 = -26 dBFS); the VO sits at
  about -17 LUFS-M, so 0.25 (-12 dBFS) never triggers. Measured on the r13 edit: 0.05 carves ~5 dB, 0.08 ~3.5, 0.12 ~2.
  --stems writes stem_vo.wav (post-chain VO), stem_music.wav (post-carve/lift/trim), stem_nat.wav (post-duck, silent
  when there is no nat bus) and stem_sfx.wav in the same ffmpeg run, 48 kHz stereo pcm_s16le, each exactly `total` long.
  MIX_NOVO=1 renders music+nat+sfx only (the carve still keys on the VO).
  Every adelay is followed by asetpts=N/SR/TB: adelay stamps its leading silence NOPTS when the chain's atrim has not
  delivered a frame yet, and a later atrim would drop that silence (the clip then plays at 0 s)."""
import argparse, json, math, os, re, subprocess, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def path(p): return p if os.path.isabs(p) else os.path.join(HERE, p)

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--plan", default="build/plan.json")
ap.add_argument("--music-db", type=float, default=-14.0)
ap.add_argument("--carve", type=float, default=3.0, help="sidechain ratio")
ap.add_argument("--carve-thr", type=float, default=0.05, help="sidechain detector threshold, linear (0.05 = -26 dBFS)")
ap.add_argument("--no-vo-match", dest="vo_match", action="store_false", help="keep every VO file at 1.0 instead of levelling chapters to the film mean")
ap.add_argument("--carve-attack", type=float, default=25.0, help="ms")
ap.add_argument("--carve-release", type=float, default=400.0, help="ms")
ap.add_argument("--sfx-db", type=float, default=-26.0)
ap.add_argument("--nat-db", type=float, default=-10.0)
ap.add_argument("--out", default="build/mix.wav")
ap.add_argument("--stems", action="store_true")
ap.add_argument("--stem-dir", default=None)
A = ap.parse_args()
P = json.load(open(path(A.plan)))
MUS_DB, SFX_DB, NAT_DB, RATIO = A.music_db, A.sfx_db, A.nat_db, A.carve
OUT = path(A.out); STEM_DIR = path(A.stem_dir) if A.stem_dir else os.path.dirname(OUT)
TOTAL = P["total"]; XF = 1.6   # cue crossfade
inputs = []; fc = []
def inp(f): inputs.append(path(f)); return len(inputs) - 1
def pad(label_in, label_out): return f"{label_in}apad=whole_dur={TOTAL:.3f},atrim=0:{TOTAL:.3f}{label_out}"
def ebur_i(cmd):
    """integrated LUFS of an ffmpeg measurement command (list after 'ffmpeg -hide_banner -nostdin'); -16 when unreadable"""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin"] + cmd + ["-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"I:\s*(-?[\d.]+) LUFS", r.stderr)
    return float(m.group(1)) if m else -16.0
def has_audio(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", f], capture_output=True, text=True)
    return bool(r.stdout.strip())
NOVO = 0.0 if os.environ.get("MIX_NOVO") else 1.0   # MIX_NOVO=1: no VO in the mix (the carve still keys on it)

# ---- voiceover: segments -> one bus -> VO chain -> split (mix, music key, nat key, stem)
# --vo-match: each chapter file gained so its integrated loudness equals the duration-weighted energy mean of all files
vo_gain = {}
if A.vo_match:
    _vcache = os.path.join(HERE, "build", "vo_lufs.json"); _vl = json.load(open(_vcache)) if os.path.exists(_vcache) else {}
    files = sorted({s["file"] for s in P["vo"]})
    for f in files:
        st = os.stat(path(f)); key = f"{f}:{st.st_size}:{int(st.st_mtime)}"
        if key not in _vl: _vl[key] = ebur_i(["-i", path(f), "-af", "ebur128=framelog=quiet"])
        vo_gain[f] = _vl[key]
    json.dump(_vl, open(_vcache, "w"), indent=0)
    dur = {f: sum(s["to"] - s["from"] for s in P["vo"] if s["file"] == f) for f in files}
    ref = 10 * math.log10(sum(dur[f] * 10 ** (vo_gain[f] / 10) for f in files) / sum(dur.values()))
    vo_gain = {f: ref - vo_gain[f] for f in files}
    print("vo-match ref %.1f LUFS; gains dB:" % ref, " ".join(f"{os.path.basename(f).split('.')[0]} {g:+.1f}" for f, g in vo_gain.items()))
vo = []
for k, s in enumerate(P["vo"]):
    i = inp(s["file"]); ms = int(round(s["at"] * 1000))
    fc.append(f"[{i}:a]atrim={s['from']:.3f}:{s['to']:.3f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,volume={vo_gain.get(s['file'], 0.0):.2f}dB,adelay={ms}|{ms},asetpts=N/SR/TB[vo{k}]"); vo.append(f"[vo{k}]")
fc.append(f"{''.join(vo)}amix=inputs={len(vo)}:normalize=0:duration=longest,apad=whole_dur={TOTAL:.3f},atrim=0:{TOTAL:.3f},"
          f"highpass=f=80,acompressor=threshold=-20dB:ratio=2.5:attack=15:release=150:makeup=2,alimiter=limit=0.56:level=false[vo]")
nat_entries = [n for n in P.get("nat") or [] if n.get("file")]
for n in list(nat_entries):
    if not has_audio(path(n["file"])): print("WARNING nat source has no audio stream, skipped:", n["file"]); nat_entries.remove(n)
vo_taps = ["[voA0]", "[voB]"] + (["[voC]"] if nat_entries else []) + (["[voS]"] if A.stems else [])
fc.append(f"[vo]asplit={len(vo_taps)}{''.join(vo_taps)}")
fc.append(f"[voA0]volume={NOVO}[voA]")

# ---- music: cue k plays from its `at` until the next cue's `at` (+ crossfade), the last one to the film end.
# A cue may carry `splices`: [(film_t, cue_t)] meaning "at film time t jump to cue time" (used to land cue D's ending on the film's end).
cues = sorted(P["cues"], key=lambda c: c["at"]); mus = []
_cache = os.path.join(HERE, "build", "cue_lufs.json"); _lufs = json.load(open(_cache)) if os.path.exists(_cache) else {}
for k, c in enumerate(cues):
    end = cues[k + 1]["at"] + XF if k + 1 < len(cues) else TOTAL
    pieces = [(c["at"], c.get("cue_t", 0.0), end)]
    for (ft, ct) in c.get("splices", []): pieces[-1] = (pieces[-1][0], pieces[-1][1], ft + 0.6); pieces.append((ft, ct, end))
    for j, (f0, c0, f1) in enumerate(pieces):
        i = inp(c["file"]); ms = int(round(f0 * 1000)); L = f1 - f0
        # equal-loudness pieces: measure the span actually played and gain it to -16 LUFS before the trim and the carve
        key = f"{c['file']}:{c0:.2f}:{L:.2f}"
        if key not in _lufs: _lufs[key] = ebur_i(["-ss", f"{c0:.3f}", "-t", f"{L:.3f}", "-i", path(c["file"]), "-af", "ebur128=framelog=quiet"])
        gain = -16.0 - _lufs[key]
        fi = XF if k > 0 or j > 0 else 0.0; fo = XF if (k + 1 < len(cues) or j + 1 < len(pieces)) else 0.4
        fc.append(f"[{i}:a]atrim={c0:.3f}:{c0 + L:.3f},asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,volume={gain:.2f}dB,"
                  f"afade=t=in:st=0:d={fi:.2f}:curve=qsin,afade=t=out:st={max(0, L - fo):.3f}:d={fo:.2f}:curve=qsin,adelay={ms}|{ms},asetpts=N/SR/TB[m{k}_{j}]"); mus.append(f"[m{k}_{j}]")
json.dump(_lufs, open(_cache, "w"), indent=0)
# breathers: lift from the plan (build.py decides 1.0 / 1.33; 1.33 when the field is missing); the carve releases there anyway
lift_terms = [f"between(t,{b['at']:.2f},{b['at'] + b['dur']:.2f})*{b.get('lift', 1.33) - 1.0:.3f}" for b in (P.get("breathers") or []) if abs(b.get("lift", 1.33) - 1.0) > 1e-3]
lift = f",volume='1.0+({'+'.join(lift_terms)})':eval=frame" if lift_terms else ""
trim_terms = [f"between(t,{m['at']:.2f},{m['at'] + m['dur']:.2f})*{10 ** (m['db'] / 20) - 1.0:.4f}" for m in (P.get("music_trim") or [])]
if trim_terms: lift += f",volume='1.0+({'+'.join(trim_terms)})':eval=frame"   # per-chapter music_db from the edit list
fc.append(f"{''.join(mus)}amix=inputs={len(mus)}:normalize=0:duration=longest,apad=whole_dur={TOTAL:.3f},atrim=0:{TOTAL:.3f},volume={MUS_DB}dB{lift}[mus0]")
fc.append(f"[mus0][voB]sidechaincompress=threshold={A.carve_thr}:ratio={RATIO}:attack={A.carve_attack}:release={A.carve_release}:makeup=1:level_sc=1[mus]")

# ---- natural sound (clip audio) from plan["nat"]: {"file", "from", "to", "at", "dur", "speed", "id"}
nat = []
_ncache = os.path.join(HERE, "build", "nat_lufs.json"); _nlufs = json.load(open(_ncache)) if os.path.exists(_ncache) else {}
for k, n in enumerate(nat_entries):
    src = path(n["file"]); f0, f1 = float(n["from"]), float(n["to"]); speed = float(n.get("speed", 1.0) or 1.0)
    key = f"{n['file']}:{f0:.2f}:{f1:.2f}"
    if key not in _nlufs: _nlufs[key] = ebur_i(["-ss", f"{f0:.3f}", "-t", f"{f1 - f0:.3f}", "-i", src, "-vn", "-af", "ebur128=framelog=quiet"])
    L = (f1 - f0) / speed
    if n.get("dur") and float(n["dur"]) < L - 0.01: L = float(n["dur"])
    i = inp(n["file"]); ms = int(round(float(n["at"]) * 1000))
    tempo = f"atempo={speed:.3f}," if speed < 0.999 else ""
    fc.append(f"[{i}:a]atrim={f0:.3f}:{f1:.3f},asetpts=PTS-STARTPTS,{tempo}aresample=48000,aformat=channel_layouts=stereo,atrim=0:{L:.3f},"
              f"volume={-16.0 - _nlufs[key]:.2f}dB,volume={NAT_DB}dB,afade=t=in:st=0:d=0.08,afade=t=out:st={max(0, L - 0.08):.3f}:d=0.08,adelay={ms}|{ms},asetpts=N/SR/TB[n{k}]"); nat.append(f"[n{k}]")
if nat_entries:
    json.dump(_nlufs, open(_ncache, "w"), indent=0)
    fc.append(f"{''.join(nat)}amix=inputs={len(nat)}:normalize=0:duration=longest,apad=whole_dur={TOTAL:.3f},atrim=0:{TOTAL:.3f}[nat0]")
    fc.append(f"[nat0][voC]sidechaincompress=threshold=0.08:ratio=2:attack=25:release=400:makeup=1:level_sc=1[nat]")

# ---- sfx: low-passed hits, no bright transients
sfx = []
for k, s in enumerate(P["sfx"]):
    i = inp(s["file"]); ms = int(round(s["at"] * 1000))
    fc.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,lowpass=f=2500,volume={SFX_DB}dB,adelay={ms}|{ms},asetpts=N/SR/TB[s{k}]"); sfx.append(f"[s{k}]")
fc.append(f"{''.join(sfx)}amix=inputs={len(sfx)}:normalize=0:duration=longest,apad=whole_dur={TOTAL:.3f},atrim=0:{TOTAL:.3f}[sfx]")

# ---- stems (same run) + final sum
stem_paths = {}
if A.stems:
    os.makedirs(STEM_DIR, exist_ok=True)
    fc.append("[mus]asplit=2[musM][musS]"); fc.append("[sfx]asplit=2[sfxM][sfxS]")
    taps = {"vo": "[voS]", "music": "[musS]", "sfx": "[sfxS]"}
    if nat_entries: fc.append("[nat]asplit=2[natM][natS]"); taps["nat"] = "[natS]"
    else: fc.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{TOTAL:.3f}[natS]"); taps["nat"] = "[natS]"
    for name, tap in taps.items(): fc.append(pad(tap, f"[stem_{name}]")); stem_paths[name] = os.path.join(STEM_DIR, f"stem_{name}.wav")
    mix_in = "[voA][musM]" + ("[natM]" if nat_entries else "") + "[sfxM]"
else:
    mix_in = "[voA][mus]" + ("[nat]" if nat_entries else "") + "[sfx]"
fc.append(f"{mix_in}amix=inputs={3 + bool(nat_entries)}:normalize=0:duration=first[out]")
fmt = ["-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", "-t", f"{TOTAL:.3f}"]
cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-y"] + sum([["-i", f] for f in inputs], []) + ["-filter_complex", ";".join(fc), "-map", "[out]"] + fmt + [OUT]
for name, p in stem_paths.items(): cmd += ["-map", f"[stem_{name}]"] + fmt + [p]
r = subprocess.run(cmd, capture_output=True, text=True)
if r.returncode: sys.exit(r.stderr[-3000:])
print("wrote", OUT, "inputs", len(inputs), f"music {MUS_DB} dB carve {RATIO}:1 thr {A.carve_thr} {A.carve_attack:.0f}/{A.carve_release:.0f} ms sfx {SFX_DB} dB nat {NAT_DB} dB ({len(nat_entries)} clips) vo-match {'on' if A.vo_match else 'off'}")
for p in stem_paths.values(): print("stem", p)
