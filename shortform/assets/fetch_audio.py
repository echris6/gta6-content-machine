#!/usr/bin/env python3
"""Generate the Shorts audio library (17 music cues + 31 SFX) with ElevenLabs, then process and measure it.

The repo ships no audio: the music and SFX the builder uses are regenerated from the exact prompts in
build_library.py (SEED_* = the 15 sounds first made for the acceptance Short, GEN_* = the wider library).
ElevenLabs output is non-deterministic, so your takes will sound different from the originals; the build step
re-measures every file (loudness, true peak, hit time, onsets) and rewrites library.json to match your files.

usage:
  python3 shortform/assets/fetch_audio.py --list            # what would be generated (no key, no network)
  python3 shortform/assets/fetch_audio.py                   # generate missing files, then build library.json
  python3 shortform/assets/fetch_audio.py --only sad chase  # just these ids (then build)
  python3 shortform/assets/fetch_audio.py --force --only sad  # re-roll a take you don't like (old one -> raw/rejected/)
  python3 shortform/assets/fetch_audio.py --build-only      # re-process raws already on disk

Needs ELEVENLABS_API_KEY (.env), ffmpeg, numpy. Music needs a plan with /v1/music access (Starter works).
Writes shortform/assets/{raw/,music/*.mp3,sfx/*.wav,waves/*.png,library.json,gauntlet_report.json,audition.html};
the audio is gitignored. Open audition.html to listen."""
import argparse, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--list", action="store_true", help="print the catalogue and what is missing, then stop")
    ap.add_argument("--only", nargs="*", help="library ids to generate")
    ap.add_argument("--force", action="store_true", help="regenerate even if a raw file exists")
    ap.add_argument("--build-only", action="store_true", help="skip generation; process + measure what is on disk")
    a = ap.parse_args()
    import build_library as BL
    if a.list:
        missing = 0
        for i, (kind, d) in BL.GEN_ALL.items():
            have = os.path.exists(BL.raw_path(kind, d)); missing += not have
            length = f"{d['ms'] / 1000:.0f} s" if "ms" in d else (f"{d['dur']} s" if "dur" in d else "30 s")
            print(f"{'have   ' if have else 'MISSING'} {kind:5s} {i:16s} {length:>6s}  {d['description'][:70]}")
        print(f"\n{len(BL.GEN_ALL)} items, {missing} missing. Run without --list to generate them (ElevenLabs credits;"
              f" `python3 shortform/assets/build_library.py credits` shows your balance).")
        return
    if a.only:
        bad = [i for i in a.only if i not in BL.GEN_ALL]
        if bad: sys.exit(f"unknown ids: {bad}. See --list.")
    if not a.build_only:
        BL.cmd_gen(a.only, a.force)
    BL.cmd_build()


if __name__ == "__main__":
    main()
