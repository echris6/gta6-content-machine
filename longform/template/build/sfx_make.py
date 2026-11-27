#!/usr/bin/env python3
"""Synthesise the film's SFX set with ffmpeg (no downloads, no licences, no keys) into assets/sfx/*.wav, 48 kHz stereo.
build.py places these names on the timeline (chapter cards, splits, pills, stamps, quotes, ported objects); mix.py low-passes
them at 2.5 kHz and sets them about level with the music bed (--sfx-db -26).

usage: python3 build/sfx_make.py [--force]

The rule they follow (the director's ear, twice): no bright instant-attack hits (a lock clunk read as a gunshot), every hit
muffled and low, swooshes as filtered noise with a soft attack. If you prefer generated SFX, ElevenLabs' sound-generation
endpoint works too; keep the same file names and the same character."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(HERE, "assets", "sfx"); os.makedirs(OUT, exist_ok=True)
SR = 48000
# name: (duration s, lavfi source, filter chain)
SFX = {
    "whoosh":       (0.8,  "anoisesrc=color=pink:amplitude=0.6:seed=3", "lowpass=f=1800,highpass=f=120,afade=t=in:d=0.35:curve=qsin,afade=t=out:st=0.35:d=0.45:curve=qsin"),
    "swoosh_short": (0.48, "anoisesrc=color=pink:amplitude=0.6:seed=5", "lowpass=f=2400,highpass=f=200,afade=t=in:d=0.18:curve=qsin,afade=t=out:st=0.18:d=0.30:curve=qsin"),
    "air_swoosh":   (0.7,  "anoisesrc=color=white:amplitude=0.3:seed=7", "highpass=f=400,lowpass=f=3000,afade=t=in:d=0.30:curve=qsin,afade=t=out:st=0.30:d=0.40:curve=qsin"),
    "tick":         (0.15, "aevalsrc='0.5*sin(2*PI*1100*t)*exp(-38*t)':s=48000", "lowpass=f=2500,afade=t=in:d=0.004"),
    "tick_one":     (0.16, "aevalsrc='0.5*sin(2*PI*850*t)*exp(-30*t)':s=48000", "lowpass=f=2200,afade=t=in:d=0.004"),
    "lock_soft":    (1.0,  "aevalsrc='0.7*sin(2*PI*85*t)*exp(-6*t)+0.15*sin(2*PI*170*t)*exp(-12*t)':s=48000", "lowpass=f=900,afade=t=in:d=0.006"),
    "title_thud":   (0.6,  "aevalsrc='0.8*sin(2*PI*58*t)*exp(-5*t)':s=48000", "lowpass=f=600,afade=t=in:d=0.008,afade=t=out:st=0.4:d=0.2"),
}
for name, (d, src, chain) in SFX.items():
    out = os.path.join(OUT, name + ".wav")
    if os.path.exists(out) and "--force" not in sys.argv: print("exists", name); continue
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-y", "-f", "lavfi", "-i", src, "-t", f"{d}", "-af", f"{chain},aformat=channel_layouts=stereo,aresample={SR}",
                        "-c:a", "pcm_s16le", out], capture_output=True, text=True)
    if r.returncode: sys.exit(f"{name}: {r.stderr[-400:]}")
    print("wrote", os.path.relpath(out, HERE))
