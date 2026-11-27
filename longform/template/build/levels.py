"""Measure the mix stems (build/mix.py --stems) per chapter against the level targets and write build/levels.md.

Momentary loudness (ebur128 M, 400 ms window, every 100 ms) is read once per stem; windows in film time come from the
VO word tables ({"w","t","e"} in VO seconds: plan["words"][i]["words"] when set, else <vo file>.words.json next to the
chapter's VO mp3, else --words-dir/chNN.words.json) mapped through plan["words"] (ch, start, vo_off, inserts) or, when
that is absent, through the plan["vo"] segments:
  speaking  = word spans merged across pauses < 0.35 s            gaps = pauses >= 0.8 s between words (breathers removed)
  breathers = plan["breathers"], assigned to the chapter they fall in   hook = ch00's whole span
Each window set is energy-averaged (dB -> power -> mean -> dB). Deltas are relative to that chapter's VO while speaking:
  d speak = VO - music(speaking)   target [--speak lo,hi]   fail outside by > 1 dB
  d gap   = VO - music(gaps)       target >= --gap          fail below
  d brth  = music(breather) - VO   target <= --breather     fail above (music within 10 dB of speech)
  d nat   = VO - nat(where nat has signal)  target [--nat lo,hi] +- 1 dB
  hook    = ch00's d speak within --hook-same dB of the median d speak of the other chapters
Exit 1 when any check fails.

usage: python3 build/levels.py [--plan build/plan.json] [--stems build] [--speak 16,20] [--gap 12] [--breather -10]
         [--nat 8,12] [--hook-same 2] [--out build/levels.md] [--words-dir assets/vo]"""
import argparse, json, math, os, re, subprocess, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def path(p): return p if os.path.isabs(p) else os.path.join(HERE, p)

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--plan", default="build/plan.json")
ap.add_argument("--stems", default="build", help="directory holding stem_vo/music/nat/sfx.wav")
ap.add_argument("--speak", default="16,20")
ap.add_argument("--gap", type=float, default=12.0)
ap.add_argument("--breather", type=float, default=-10.0)
ap.add_argument("--nat", default="8,12")
ap.add_argument("--hook-same", type=float, default=2.0)
ap.add_argument("--out", default="build/levels.md")
ap.add_argument("--words-dir", default="assets/vo")
A = ap.parse_args()
SPK = tuple(float(x) for x in A.speak.split(",")); NAT = tuple(float(x) for x in A.nat.split(","))
P = json.load(open(path(A.plan))); SD = path(A.stems)
SILENT = -69.0   # ebur128 reports -70 / -inf for silence

# ---- momentary loudness per stem: [(t, M)] every 100 ms
def momentary(wav):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", wav, "-af", "ebur128=metadata=1,ametadata=mode=print:key=lavfi.r128.M", "-f", "null", "-"],
                       capture_output=True, text=True)
    out, t = [], None
    for ln in (r.stderr + r.stdout).splitlines():
        m = re.search(r"pts_time:(-?[\d.]+)", ln)
        if m: t = float(m.group(1)); continue
        m = re.search(r"lavfi\.r128\.M=(-?[\d.]+|-?inf|nan)", ln)
        if m and t is not None:
            v = m.group(1); out.append((t, -120.0 if v in ("-inf", "nan") else float(v))); t = None
    return out
stems = {}
for name in ("vo", "music", "nat", "sfx"):
    f = os.path.join(SD, f"stem_{name}.wav")
    if os.path.exists(f): stems[name] = momentary(f)
    elif name in ("vo", "music"): sys.exit(f"missing {f}")
if "nat" not in stems: stems["nat"] = []

# ---- film-time windows per chapter
CH = P["chapters"]
words_meta = {w["ch"]: w for w in P.get("words") or []}
def mapper(ch):
    """VO seconds -> film seconds for chapter ch (build.py's L(t) = start + vo_off + t + inserts before t)"""
    if ch["id"] in words_meta:
        w = words_meta[ch["id"]]; start = w.get("start", ch["start"]); off = w["vo_off"]; ins = sorted(tuple(x) for x in w.get("inserts", []))
        return lambda t: start + off + t + sum(d for (it, d) in ins if t > it)
    segs = sorted([s for s in P["vo"] if os.path.basename(s["file"]).split(".")[0] == ch["id"]], key=lambda s: s["from"])
    if not segs: return None
    def L(t):
        s = next((s for s in segs if s["from"] <= t < s["to"]), None) or (segs[-1] if t >= segs[-1]["from"] else segs[0])
        return s["at"] + (t - s["from"])
    return L
def merge(spans, gap):
    out = []
    for a, b in sorted(spans):
        if out and a - out[-1][1] < gap: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return [tuple(x) for x in out]
def subtract(spans, cuts):
    out = []
    for a, b in spans:
        parts = [(a, b)]
        for c0, c1 in cuts:
            nxt = []
            for x, y in parts:
                if c1 <= x or c0 >= y: nxt.append((x, y)); continue
                if x < c0: nxt.append((x, c0))
                if c1 < y: nxt.append((c1, y))
            parts = nxt
        out += [p for p in parts if p[1] - p[0] > 0.05]
    return out
def words_file(ch):
    w = words_meta.get(ch["id"], {})
    if w.get("words"): return path(w["words"])
    segs = [s for s in P["vo"] if os.path.basename(s["file"]).split(".")[0] == ch["id"]]
    if segs: return path(os.path.splitext(segs[0]["file"])[0] + ".words.json")
    return os.path.join(path(A.words_dir), f"{ch['id']}.words.json")
breathers = [(b["at"], b["at"] + b["dur"]) for b in P.get("breathers") or []]
WIN = {}
for ch in CH:
    c0, c1 = ch["start"], ch["start"] + ch["dur"]; L = mapper(ch)
    wf = words_file(ch)
    words = json.load(open(wf)) if (L and os.path.exists(wf)) else []
    if L and not os.path.exists(wf): print(f"WARNING {ch['id']}: no word table at {os.path.relpath(wf, HERE)}; speaking/gap windows empty")
    spk = merge([(L(w["t"]), L(w["e"])) for w in words], 0.35)
    gaps = [(L(words[i]["e"]), L(words[i + 1]["t"])) for i in range(len(words) - 1) if words[i + 1]["t"] - words[i]["e"] >= 0.8]
    WIN[ch["id"]] = {"span": [(c0, c1)], "speak": spk, "gap": subtract(gaps, breathers), "breather": [b for b in breathers if c0 <= b[0] < c1]}

# ---- energy averages
def avg(series, spans, skip_silence):
    pw = [10 ** (m / 10) for (t, m) in series if any(a <= t < b for a, b in spans) and (not skip_silence or m > SILENT)]
    return (10 * math.log10(sum(pw) / len(pw)), len(pw)) if pw else (None, 0)
def pool(key, spans_by_ch):
    return [s for ch in spans_by_ch for s in WIN[ch][key]]
def fmt(x, w=6): return ("–" if x is None else f"{x:+.1f}" if isinstance(x, float) and w == "d" else f"{x:.1f}").rjust(6)

rows, verdict_all, dspeaks = [], [], {}
def measure(ids, label):
    spk = pool("speak", ids); gap = pool("gap", ids); br = pool("breather", ids); span = pool("span", ids)
    vo, _ = avg(stems["vo"], spk, True)
    ms, _ = avg(stems["music"], spk, False); mg, ng = avg(stems["music"], gap, False); mb, nb = avg(stems["music"], br, False)
    nat, nn = avg(stems["nat"], span, True)
    d_spk = vo - ms if vo is not None and ms is not None else None
    d_gap = vo - mg if vo is not None and mg is not None else None
    d_br = mb - vo if vo is not None and mb is not None else None
    d_nat = vo - nat if vo is not None and nat is not None and nn >= 5 else None   # >= 0.5 s of clip sound in the chapter
    fails = []
    if d_spk is not None and (d_spk < SPK[0] - 1 or d_spk > SPK[1] + 1): fails.append(f"speak {d_spk:+.1f} not in [{SPK[0]:.0f},{SPK[1]:.0f}]")
    if d_gap is not None and d_gap < A.gap: fails.append(f"gap {d_gap:+.1f} < {A.gap:.0f}")
    if d_br is not None and d_br > A.breather: fails.append(f"breather {d_br:+.1f} > {A.breather:.0f}")
    if d_nat is not None and (d_nat < NAT[0] - 1 or d_nat > NAT[1] + 1): fails.append(f"nat {d_nat:+.1f} not in [{NAT[0]:.0f},{NAT[1]:.0f}]")
    return dict(label=label, vo=vo, ms=ms, d_spk=d_spk, mg=mg, d_gap=d_gap, mb=mb, d_br=d_br, nat=nat if nn >= 5 else None, d_nat=d_nat, fails=fails)
res = [measure([ch["id"]], ch["id"]) for ch in CH] + [measure([ch["id"] for ch in CH], "film")]
hook = res[0]; others = [r["d_spk"] for r in res[1:-1] if r["d_spk"] is not None]
hook_note = ""
if hook["d_spk"] is not None and others:
    med = sorted(others)[len(others) // 2]; diff = hook["d_spk"] - med
    hook_note = f"hook check: ch00 d speak {hook['d_spk']:+.1f} vs median of the rest {med:+.1f} -> {diff:+.1f} dB ({'ok' if abs(diff) <= A.hook_same else 'FAIL'}, limit ±{A.hook_same:.0f})"
    if abs(diff) > A.hook_same: hook["fails"].append(f"hook {diff:+.1f} vs median")

def D(x): return "     –" if x is None else f"{x:+6.1f}"
def V(x): return "     –" if x is None else f"{x:6.1f}"
hdr = "| ch   | VO speak | music speak | d speak | music gaps | d gap | music brth | d brth |   nat  | d nat | verdict |"
sep = "|------|----------|-------------|---------|------------|-------|------------|--------|--------|-------|---------|"
lines = [f"# Levels (stems in {os.path.relpath(SD, HERE)}, plan {os.path.relpath(path(A.plan), HERE)})", "",
         f"targets: d speak [{SPK[0]:.0f},{SPK[1]:.0f}] (±1), d gap >= {A.gap:.0f}, d breather <= {A.breather:.0f}, d nat [{NAT[0]:.0f},{NAT[1]:.0f}] (±1), hook ±{A.hook_same:.0f}; dB, LUFS-M energy averages", "", hdr, sep]
for r in res:
    lines.append(f"| {r['label']:<4} | {V(r['vo'])}   | {V(r['ms'])}      | {D(r['d_spk'])}  | {V(r['mg'])}     | {D(r['d_gap'])}| {V(r['mb'])}     | {D(r['d_br'])} | {V(r['nat'])} | {D(r['d_nat'])}| {'ok' if not r['fails'] else '; '.join(r['fails'])} |")
if hook_note: lines += ["", hook_note]
n_fail = sum(1 for r in res[:-1] if r["fails"]) + (1 if hook["fails"] and any(f.startswith("hook") for f in hook["fails"]) else 0)
lines += ["", f"verdict: {'PASS' if not any(r['fails'] for r in res) else 'FAIL'} ({sum(1 for r in res[:-1] if r['fails'])} of {len(CH)} chapters outside the targets)"]
open(path(A.out), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
sys.exit(1 if any(r["fails"] for r in res) else 0)
