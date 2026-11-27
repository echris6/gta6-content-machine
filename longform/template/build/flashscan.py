"""Flash-frame scan of a render: lists every pair of scene cuts closer than 4 frames (an orphan shot) and every black interval.
Usage: flashscan.py FILE [offset_seconds]   (offset shifts the printed times, e.g. a chapter's start in the film)."""
import re, subprocess, sys
f = sys.argv[1]; off = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", f, "-an", "-vf", "select='gt(scene,0.25)',showinfo", "-vsync", "vfr", "-f", "null", "-"], capture_output=True, text=True)
cuts = [float(m) for m in re.findall(r"pts_time:\s*([0-9.]+)", r.stderr)]
r2 = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", f, "-an", "-vf", "blackdetect=d=0.06:pix_th=0.10:pic_th=0.97", "-f", "null", "-"], capture_output=True, text=True)
black = re.findall(r"black_start:([0-9.]+) black_end:([0-9.]+)", r2.stderr)
bad = [(a, b) for a, b in zip(cuts, cuts[1:]) if b - a < 0.125]
print(f"{f}: {len(cuts)} cuts, {len(bad)} orphan shots (<4 frames), {len(black)} black intervals")
for a, b in bad: print(f"  orphan {a + off:8.2f} -> {b + off:8.2f}  ({round((b - a) * 30)} frames)")
for a, b in black: print(f"  black  {float(a) + off:8.2f} -> {float(b) + off:8.2f}")
