"""The mix, with the static gain staging that review settled on (dynamic loudnorm buried the punchline):
dialogue through the EDL -> censor bleeps -> the streamer's real reaction under each slow-mo hit -> one compressor ->
post-compressor lifts -> measured static gain to -16 LUFS + limiter; SFX; music cues at a static per-cue level, ducked by
the dialogue (sidechain); measured gain to -14 LUFS + limiter + tail fade.

plan["audio"]:
  seg_gain {seg: x}                    linear gain on a segment's source audio (e.g. a quiet punchline)
  lifts [{from, to, gain}]             post-compressor linear lifts on output-time windows (game voices under the mic)
  sfx [[name, time, vol], ...]         name = library id or a file in plan["assets"]["sfx"]
  music [{cue, from, to, fin, fout, offset, trim}]   cue = library id or file in plan["assets"]["music"]
  stem (-18)                           each cue's level before ducking (dialogue bus at -16)
  duck {threshold, ratio, attack, release}"""
import json, os, re, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "assets", "library.json")


def lufs(path, peak=True):
    r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", path, "-af", "ebur128" + (("=peak=true") if peak else ""), "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    summ = r[r.rindex("Summary:"):]
    I = float(re.search(r"I:\s+(-?[0-9.]+) LUFS", summ).group(1))
    P = float(re.search(r"Peak:\s+(-?[0-9.inf]+) dBFS", summ).group(1)) if peak else None
    return I, P


def resolve(plan, kind, name):
    """A library id or an edit-local file -> (path, measured lufs or None)."""
    local = plan.p.get("assets", {}).get(kind)
    if local:
        for ext in ("", ".mp3", ".wav"):
            p = plan.path_of(os.path.join(local, name + ext))
            if os.path.isfile(p): return p, None
    if os.path.isfile(LIB):
        repo = os.path.dirname(ROOT)   # library.json paths are relative to the repo root
        for e in json.load(open(LIB)):
            if e["id"] == name and e["kind"] == kind:
                return (e["file"] if os.path.isabs(e["file"]) else os.path.join(repo, e["file"])), e.get("lufs")
    raise FileNotFoundError(f"{kind} {name!r} not in the edit's assets or the library")


def build_mix(plan, bleep_spans, log=print):
    P = plan.p; A = P.get("audio", {}); F = plan.fps; S = plan.start; TOTAL = plan.total
    IN = plan.src_index(); fc, parts = [], []
    seg_gain = A.get("seg_gain", {})
    for i, s in enumerate(plan.segs):
        k = IN[s["src"]]; kind = s["_kind"]
        if kind == "cold":   # the cold open: its own audio for the 1x part, then silence under the rewind (the rewind SFX carries it)
            d1 = s["frames"] / F; d = s["_n"] / F
            fc.append(f"[{k}:a]atrim={s['in']}:{s['in'] + d1:.5f},asetpts=PTS-STARTPTS,aresample=48000,pan=mono|c0=c0,afade=t=in:d=0.01,afade=t=out:st={d1 - 0.12:.3f}:d=0.12,apad,atrim=end_sample={round(d * 48000)}[a{i}]")
        elif kind == "hold":
            fc.append(f"anullsrc=r=48000:cl=mono,atrim=end_sample={round(s['_n'] / F * 48000)}[a{i}]")
        elif kind == "hit":   # 1x up to the hit, then the game audio at 0.5x pitched down and low-passed (the reaction rides on top)
            n1 = s["_n1"] / F; n2 = s["slow_frames"] / 60
            fc.append(f"[{k}:a]atrim={s['in']}:{s['in'] + n1:.5f},asetpts=PTS-STARTPTS,aresample=48000,pan=mono|c0=c0,apad,atrim=end_sample={round(n1 * 48000)}[a{i}a]")
            fc.append(f"[{k}:a]atrim={s['hit']}:{s['hit'] + n2:.5f},asetpts=PTS-STARTPTS,aresample=48000,pan=mono|c0=c0,asetrate=24000,aresample=48000,"
                      f"lowpass=f=2200,volume=0.35,afade=t=out:st={2 * n2 - 0.35:.3f}:d=0.35,apad,atrim=end_sample={round(2 * n2 * 48000)}[a{i}b]")
            fc.append(f"[a{i}a][a{i}b]concat=n=2:v=0:a=1[a{i}]")
        else:
            d = s["_n"] / F
            fc.append(f"[{k}:a]atrim={s['in']}:{s['in'] + d:.5f},asetpts=PTS-STARTPTS,aresample=48000,pan=mono|c0=c0,"
                      f"afade=t=in:d=0.012,afade=t=out:st={d - 0.025:.3f}:d=0.025,volume={seg_gain.get(s['id'], 1)},apad,atrim=end_sample={round(d * 48000)}[a{i}]")
        parts.append(f"[a{i}]")
    mute = "*".join(f"not(between(t,{a},{b}))" for a, b in bleep_spans) or "1"
    fc.append("".join(parts) + f"concat=n={len(parts)}:v=0:a=1,volume='{mute}':eval=frame[drypre]")
    # the streamer's real reaction under each slow-mo hit, in sync with the cam band
    rx_labels = []
    for i, s in enumerate(plan.segs):
        if s["_kind"] != "hit": continue
        k = IN[s["src"]]; cuts = s.get("cam_cuts") or [[s["hit"], s["slow_frames"]]]; lab = []
        for q, (ci, nf) in enumerate(cuts):
            d = nf / F
            fc.append(f"[{k}:a]atrim={ci}:{ci + d + 0.01:.5f},asetpts=PTS-STARTPTS,aresample=48000,pan=mono|c0=c0,afade=t=in:d=0.025,afade=t=out:st={d - 0.03:.3f}:d=0.03,apad,atrim=end_sample={round(d * 48000)}[rx{i}_{q}]")
            lab.append(f"[rx{i}_{q}]")
        RXD = sum(nf for _, nf in cuts) / F; t0 = (s["_f0"] + s["_n1"]) / F
        fc.append(f"{''.join(lab)}concat=n={len(lab)}:v=0:a=1,afade=t=out:st={RXD - 0.12:.3f}:d=0.12,adelay={round(t0 * 1000)}[rx{i}]")
        rx_labels.append(f"[rx{i}]")
    lifts = "*".join(f"if(between(t,{plan.t(L['from']):.3f},{plan.t(L['to']):.3f}),{L['gain']},1)" for L in A.get("lifts", [])) or "1"
    comp = A.get("compressor", "acompressor=threshold=0.025:ratio=5:attack=6:release=180:makeup=2.5")
    fc.append(f"[drypre]{''.join(rx_labels)}amix=inputs={1 + len(rx_labels)}:normalize=0:duration=first,{comp},volume='{lifts}':eval=frame[dlgraw]")
    inputs = []
    for name in P["sources"]: inputs += ["-i", plan.src(name)]
    pre = plan.w("dlg_pre.wav")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[dlgraw]", "-c:a", "pcm_f32le", "-ar", "48000", pre], check=True)
    dI, dP = lufs(pre); log(f"mix: dialogue bus {dI} LUFS {dP} dBTP")
    # ---- dialogue + SFX + bleeps + ducked music ----
    fc = [f"[0:a]volume={-16 - dI:.2f}dB,alimiter=limit=0.6:attack=3:release=60:level=false,pan=stereo|c0=c0|c1=c0[dlg]"]
    inputs = ["-i", pre]; n = 1; mixin = ["[dlgm]"]
    for name, t, v in A.get("sfx", []):
        path, _ = resolve(plan, "sfx", name); at = max(0.0, plan.t(t))
        inputs += ["-i", path]
        fc.append(f"[{n}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,volume={v},adelay={int(at * 1000)}|{int(at * 1000)}[s{n}]"); mixin.append(f"[s{n}]"); n += 1
    for j, (a, b) in enumerate(bleep_spans):
        fc.append(f"sine=f=1000:sample_rate=48000:d={b - a:.3f},volume=1.2,afade=t=in:d=0.01,afade=t=out:st={b - a - 0.01:.3f}:d=0.01,"
                  f"pan=stereo|c0=c0|c1=c0,adelay={int(a * 1000)}|{int(a * 1000)}[b{j}]"); mixin.append(f"[b{j}]")
    MUS = A.get("music", []); STEM = A.get("stem", -18.0); m0 = n
    for cue in MUS:
        path, L = resolve(plan, "music", cue["cue"])
        if L is None: L, _ = lufs(path, peak=False)
        a0, a1 = plan.t(cue["from"]), plan.t(cue["to"]); d = a1 - a0
        g = STEM - L + cue.get("trim", 0); fin = max(cue.get("fin", 0.02), 0.01); fout = cue.get("fout", 0.06); off = cue.get("offset", 0.0)
        inputs += ["-i", path]
        fc.append(f"[{n}:a]atrim={off}:{off + d:.3f},asetpts=PTS-STARTPTS,aresample=48000,volume={g:.2f}dB,afade=t=in:d={fin},afade=t=out:st={d - fout:.3f}:d={fout},"
                  f"pan=stereo|c0=c0|c1=c1,adelay={int(a0 * 1000)}|{int(a0 * 1000)},apad[m{n}]"); n += 1
    fc.append("[dlg]asplit=3[dlgm][key][dlgs]")
    if MUS:
        D = A.get("duck", {})
        fc.append(f"{''.join(f'[m{q}]' for q in range(m0, n))}amix=inputs={len(MUS)}:normalize=0:duration=longest[mus]")
        fc.append(f"[mus][key]sidechaincompress=threshold={D.get('threshold', 0.05)}:ratio={D.get('ratio', 3)}:attack={D.get('attack', 15)}:release={D.get('release', 320)}:makeup=1,asplit=2[musd][muss]")
        mixin.append("[musd]")
    else:
        fc.append("[key]anullsink")
        fc.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{TOTAL:.4f}[muss]")
    fc.append("".join(mixin) + f"amix=inputs={len(mixin)}:normalize=0:duration=first,atrim=0:{TOTAL:.4f}[out]")
    mp = plan.w("mix_pre.wav")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[out]", "-c:a", "pcm_f32le", "-ar", "48000", mp,
                    "-map", "[dlgs]", "-c:a", "pcm_f32le", "-ar", "48000", plan.w("stem_dialogue.wav"),
                    "-map", "[muss]", "-c:a", "pcm_f32le", "-ar", "48000", plan.w("stem_music.wav")], check=True)   # stems for the music-level rule
    mI, mP = lufs(mp); log(f"mix: pre-master {mI} LUFS {mP} dBTP")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", mp, "-af",
                    f"volume={-14 - mI + 0.5:.2f}dB,alimiter=limit=0.82:attack=2:release=50:level=false,aresample=48000,apad,atrim=end_sample={round(TOTAL * 48000)},afade=t=out:st={TOTAL - 0.15:.3f}:d=0.15",
                    "-c:a", "pcm_s16le", "-ar", "48000", plan.w("mix.wav")], check=True)
    return plan.w("mix.wav")
