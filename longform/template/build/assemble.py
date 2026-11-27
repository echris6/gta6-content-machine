"""Concatenate the chapter renders, mux the ffmpeg mix, then master + evidence pack via round.py.
usage: python3 build/assemble.py NN   -> renders/rNN.mp4 and rounds/rNN/ (film.mp4 mastered to -14 LUFS)"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(HERE)
NN = sys.argv[1]; P = json.load(open("build/plan.json"))
lst = "build/concat.txt"; open(lst, "w").write("".join(f"file '{HERE}/renders/{c['id']}.mp4'\n" for c in P["chapters"]))
for c in P["chapters"]:
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"renders/{c['id']}.mp4"], capture_output=True, text=True).stdout)
    if abs(d - c["dur"]) > 0.08: print(f"WARNING {c['id']} render {d:.2f} s vs plan {c['dur']:.2f} s")
subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "renders/_video.mp4"], check=True, capture_output=True)
subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-y", "-i", "renders/_video.mp4", "-i", "build/mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", f"renders/r{NN}.mp4"], check=True, capture_output=True)
print("muxed renders/r%s.mp4" % NN)
r = subprocess.run([sys.executable, "round.py", NN, f"renders/r{NN}.mp4"], text=True, capture_output=True); print(r.stdout[-2500:], r.stderr[-1500:])
