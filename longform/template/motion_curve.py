"""Measure the film's motion energy: median screen motion (px per frame at 1920 wide) per 0.25 s, the speed step at each cut,
and stalls/spikes. Rule: every cut's speed step <= 2x, no stalls (a pacing note that only the director heard: "not smooth").
usage: python3 motion_curve.py renders/rNN.mp4 [cut times...]    (no cut times: detected with ffmpeg's scene score > 0.3)
needs: pip install numpy opencv-python. Run it on the hook or a short span (it decodes every frame)."""
import re, sys, subprocess, numpy as np, cv2

SRC = sys.argv[1]
CUTS = [float(x) for x in sys.argv[2:]]
if not CUTS:
    _r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", SRC, "-an", "-vf", "select='gt(scene,0.3)',showinfo", "-f", "null", "-"], capture_output=True, text=True)
    CUTS = [float(m) for m in re.findall(r"pts_time:\s*([0-9.]+)", _r.stderr)]
W, H = 480, 270
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", SRC, "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                     capture_output=True, check=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W)
dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
mag = np.array([np.median(np.linalg.norm(dis.calc(fr[i], fr[i + 1], None), axis=2)) * 4 for i in range(len(fr) - 1)])
print("t      px/frame (median screen motion; frame i -> i+1)")
for s in np.arange(0, len(mag) / 30, 0.25):
    a, b = int(round(s * 30)), min(int(round((s + 0.25) * 30)), len(mag))
    seg = mag[a:b]
    print(f"{s:5.2f}  {seg.mean():7.2f}   {'#' * int(min(60, seg.mean() * 2))}")
print("\ncut steps (median of 3 frames before vs 3 after, skipping the cut frame itself):")
for c in CUTS:
    k = int(round(c * 30))
    pre, post = np.median(mag[k - 4:k - 1]), np.median(mag[k + 1:k + 4])
    r = max(pre, post) / max(min(pre, post), 1e-3)
    print(f"  {c:6.2f}: before {pre:6.2f}  after {post:6.2f}  ratio {r:4.1f}  {'OK' if r <= 2.0 else 'STEP'}")
print("\nstalls (< 1.5 px/frame for 6+ frames, outside the last 3.5 s):")
low = mag < 1.5; run = 0
for i, v in enumerate(low):
    run = run + 1 if v else 0
    if run == 6 and i / 30 < len(mag) / 30 - 3.5: print(f"  from {(i - 5) / 30:.2f}")
