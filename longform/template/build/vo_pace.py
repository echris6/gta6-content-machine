#!/usr/bin/env python3
"""Even out the delivered pace of a voiced chapter set: per chapter, a pitch-preserving tempo change (ffmpeg atempo) toward a
target wpm, clamped so nothing is stretched or squeezed more than the --max ratio; the word table is scaled to match.
usage: vo_pace.py SRC_SUBDIR DST_SUBDIR [--target 150] [--max 0.10]   e.g. vo_pace.py r01 r01n
Raw files stay in SRC_SUBDIR; DST_SUBDIR gets chNN.mp3 + chNN.words.json (+ .align.json copied with scaled times)."""
import json, glob, os, subprocess, sys, shutil
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src, dst = sys.argv[1], sys.argv[2]
a = dict(zip(sys.argv[3::2], sys.argv[4::2])); target = float(a.get("--target", 150)); mx = float(a.get("--max", 0.10))
S, D = os.path.join(HERE, "assets/vo", src), os.path.join(HERE, "assets/vo", dst); os.makedirs(D, exist_ok=True)
for wj in sorted(glob.glob(os.path.join(S, "ch*.words.json"))):
    ch = os.path.basename(wj)[:-11]; w = json.load(open(wj)); dur = w[-1]["e"] - w[0]["t"]; wpm = len(w) / dur * 60
    tempo = max(1 - mx, min(1 + mx, wpm / target))          # atempo > 1 speeds up; new time = old / tempo
    subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-y", "-i", os.path.join(S, ch + ".mp3"), "-af", f"atempo={tempo:.4f}",
                    "-c:a", "libmp3lame", "-q:a", "2", os.path.join(D, ch + ".mp3")], check=True, capture_output=True)
    json.dump([{"w": x["w"], "t": x["t"] / tempo, "e": x["e"] / tempo} for x in w], open(os.path.join(D, ch + ".words.json"), "w"), indent=0)
    al = os.path.join(S, ch + ".align.json")
    if os.path.exists(al):
        A = json.load(open(al))
        for k in ("character_start_times_seconds", "character_end_times_seconds"):
            if k in A: A[k] = [t / tempo for t in A[k]]
        json.dump(A, open(os.path.join(D, ch + ".align.json"), "w"))
    print(f"{ch}: {wpm:5.0f} wpm -> atempo {tempo:.3f} -> {wpm / tempo:5.0f} wpm, {dur:.1f} s -> {dur / tempo:.1f} s", flush=True)
