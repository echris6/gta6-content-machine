"""Scene cuts + black intervals for every footage source (cached build/scenes.json). Used by build.cut() to snap each cut
away from any source cut inside its head/tail (the library's in/out points sit 2-4 frames loose) and out of fades to black.
usage: python3 build/scenes.py [--force]   (run once after the library changes; only new source files are scanned)"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plantime import library_index, ROOT
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "scenes.json")
shots = library_index()
files = sorted({s["src"]["file"] for s in shots})
cache = json.load(open(OUT)) if os.path.exists(OUT) else {}
def scan(f):
    p = os.path.join(ROOT, f)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", p, "-an", "-vf",
                        "select='gt(scene,0.08)',metadata=print:key=lavfi.scene_score", "-vsync", "vfr", "-f", "null", "-"], capture_output=True, text=True)
    scores = [[round(float(t), 3), round(float(v), 3)] for t, v in re.findall(r"pts_time:([0-9.]+)\s*\n.*?lavfi\.scene_score=([0-9.]+)", r.stderr)]
    cuts = [t for t, v in scores if v >= 0.3]
    r2 = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", p, "-an", "-vf", "blackdetect=d=0.06:pix_th=0.10:pic_th=0.97",
                         "-f", "null", "-"], capture_output=True, text=True)
    black = [[float(a), float(b)] for a, b in re.findall(r"black_start:([0-9.]+) black_end:([0-9.]+)", r2.stderr)]
    print(f"{f}: {len(cuts)} cuts, {len(black)} black", flush=True)
    return f, {"cuts": cuts, "scores": scores, "black": black}
todo = [f for f in files if f not in cache or "scores" not in cache[f] or "--force" in sys.argv]
with ThreadPoolExecutor(6) as ex:
    for f, d in ex.map(scan, todo): cache[f] = d; json.dump(cache, open(OUT, "w"))
json.dump(cache, open(OUT, "w")); print("done", len(cache))
