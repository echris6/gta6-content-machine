"""Splice replace-components into the composite, wave by wave; then finish (full-frame treatments), overlays and the mix."""
import subprocess
from .video import Band


def count_frames(path):
    return int(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries", "stream=nb_read_frames",
                               "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip())


def splice(plan, composite, jobs, renders, out):
    """Replace each job's frame range in the composite with its render (keeping the live cam band where asked)."""
    jobs = sorted(jobs, key=lambda j: j["f0"]); seam = plan.p["layout"]["seam"]
    inputs = ["-i", composite]; fc = []; segs = []; cur = 0
    nsplit = 2 * len(jobs) + 1
    fc.append(f"[0:v]split={nsplit}" + "".join(f"[c{q}]" for q in range(nsplit)))
    q = 0
    for i, j in enumerate(jobs):
        r = renders[j["name"]]; n = count_frames(r)
        assert n == j["n"], f"{j['name']}: render has {n} frames, expected {j['n']}"
        inputs += ["-i", r]
        fc.append(f"[c{q}]trim=start_frame={cur}:end_frame={j['f0']},setpts=PTS-STARTPTS[p{i}]"); q += 1
        if j.get("keep_cam"):
            fc.append(f"[{i + 1}:v]setpts=PTS-STARTPTS,format=yuv420p[r{i}0];[c{q}]trim=start_frame={j['f0']}:end_frame={j['f0'] + n},setpts=PTS-STARTPTS,crop=1080:{seam + 6}:0:0[cb{i}];[r{i}0][cb{i}]overlay=0:0[r{i}]")
        else:
            fc.append(f"[{i + 1}:v]setpts=PTS-STARTPTS,format=yuv420p[r{i}];[c{q}]nullsink")
        q += 1
        segs += [f"[p{i}]", f"[r{i}]"]; cur = j["f0"] + n
    fc.append(f"[c{q}]trim=start_frame={cur},setpts=PTS-STARTPTS[tail]"); segs.append("[tail]")
    fc.append("".join(segs) + f"concat=n={len(segs)}:v=1:a=0,fps={plan.fps},format=yuv420p[v]")
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[v]",
                    "-c:v", "libx264", "-crf", "10", "-preset", "veryfast", out], check=True)
    return out


def finish(plan, composite, overlays, mix, out):
    """Full-frame treatments (plan["finish"], absolute times), overlays (hook, captions), the mix -> the deliverable."""
    full = Band(1080, 1920, "full", plan.work, plan.fps)
    for d in plan.p.get("finish", []):
        d = dict(d)
        for k in ("at", "from", "to"):
            if k in d: d[k] = round(plan.t(d[k]), 4)
        full.add(d)
    inputs = ["-i", composite]; fc = [f"[0:v]setpts=N/{plan.fps}/TB{full.chain()}[v0]"]; last = "v0"   # exact frame grid (webm ms timestamps round up)
    for i, o in enumerate(overlays):
        inputs += ["-c:v", "libvpx-vp9", "-i", o["file"]]
        ts = o.get("trim_start", 0); at = o.get("at", 0)
        fc.append(f"[{i + 1}:v]trim=start={ts},setpts=N/{plan.fps}/TB+{at}/TB[o{i}];[{last}][o{i}]overlay=eof_action=pass[v{i + 1}]"); last = f"v{i + 1}"
    fc.append(f"[{last}]format=yuv420p[v]")
    inputs += ["-i", mix]
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", f"{len(overlays) + 1}:a",
                    "-c:v", "libx264", "-crf", "16", "-preset", "slow", "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(plan.fps),
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{plan.total:.4f}", "-movflags", "+faststart", out], check=True)
    return out
