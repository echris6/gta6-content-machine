"""Ground truth on the cut clips: scene-detect every footage file referenced by the chapter compositions and flag any cut
inside a file's first/last 0.25 s (an orphan head or tail that the render will show as a flash frame).
usage: python3 build/clipcheck.py [scene_threshold 0.2]   (after a full build.py, before rendering)"""
import re, subprocess, sys, os, glob
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
files = sorted({m for f in glob.glob(os.path.join(HERE, "compositions/ch*.html")) for m in re.findall(r'src="assets/footage/([^"]+)"', open(f).read())})
thr = float(sys.argv[1]) if len(sys.argv) > 1 else 0.2
def scan(name):
    p = os.path.join(HERE, "assets/footage", name)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", p, "-an", "-vf", f"select='gt(scene,{thr})',metadata=print:key=lavfi.scene_score", "-vsync", "vfr", "-f", "null", "-"], capture_output=True, text=True)
    sc = [(float(t), float(v)) for t, v in re.findall(r"pts_time:([0-9.]+)\s*\n.*?lavfi\.scene_score=([0-9.]+)", r.stderr)]
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout)
    bad = [(t, v) for t, v in sc if t < 0.25 or t > d - 0.3]
    return name, d, bad
n = 0
with ThreadPoolExecutor(8) as ex:
    for name, d, bad in ex.map(scan, files):
        if bad: n += 1; print(f"{name} ({d:.2f} s): " + ", ".join(f"cut at {t:.2f} (score {v:.2f})" for t, v in bad), flush=True)
print(f"{len(files)} clips, {n} with an orphan head/tail")
