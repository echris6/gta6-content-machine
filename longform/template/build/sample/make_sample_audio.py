#!/usr/bin/env python3
"""Make stand-in audio for the sample so mix.py --stems and levels.py run offline: a 'voice' per chapter (band-limited noise
bursts on the word table's word spans, so the VO stem has speech-shaped gaps) and a music cue (a soft chord pad).
usage: python3 build/sample/make_sample_audio.py   -> build/sample/ch00.mp3, ch01.mp3, assets/music/cue_hook.mp3
None of this is real audio; delete it when you voice the film (assets/music/*.mp3 is gitignored)."""
import json, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); FILM = os.path.dirname(os.path.dirname(HERE))
def ff(args): subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-v", "error", "-y"] + args, check=True)
for ch in ("ch00", "ch01"):
    w = json.load(open(os.path.join(HERE, f"{ch}.words.json"))); L = w[-1]["e"] + 0.25
    on = "+".join(f"between(t,{x['t']:.3f},{x['e']:.3f})" for x in w)
    ff(["-f", "lavfi", "-i", f"anoisesrc=color=pink:amplitude=0.5:seed=11:d={L:.3f}", "-af",
        f"bandpass=f=900:width_type=o:w=2,volume='if({on},1,0.0)':eval=frame,aformat=channel_layouts=mono,aresample=44100",
        "-c:a", "libmp3lame", "-q:a", "4", os.path.join(HERE, f"{ch}.mp3")])
    print("wrote", f"build/sample/{ch}.mp3", f"{L:.2f} s")
os.makedirs(os.path.join(FILM, "assets/music"), exist_ok=True)
ff(["-f", "lavfi", "-i", "aevalsrc='0.2*sin(2*PI*220*t)+0.15*sin(2*PI*277.2*t)+0.12*sin(2*PI*329.6*t)':s=44100:d=60", "-af", "lowpass=f=1500,afade=t=in:d=0.5",
    "-c:a", "libmp3lame", "-q:a", "4", os.path.join(FILM, "assets/music/cue_hook.mp3")])
print("wrote assets/music/cue_hook.mp3 (60 s)")
