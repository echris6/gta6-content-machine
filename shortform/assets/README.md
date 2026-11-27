# shortform/assets/

The Shorts audio library: 17 music cues by mood and 31 SFX, processed and measured so the mixer never generates or measures anything during an edit. **No audio is shipped**; generate it once:

```
python3 shortform/assets/fetch_audio.py --list      # catalogue + what is missing (no key)
python3 shortform/assets/fetch_audio.py             # ElevenLabs /v1/music + /v1/sound-generation, then process + measure
python3 shortform/assets/build_library.py credits   # your ElevenLabs credit balance
```
Processing: music −18 LUFS integrated, true peak ≤ −1 dBTP, 192k mp3; SFX lead silence ≤ 20 ms, peak −1 dBTP, 24-bit wav. Each file passes a check list (`gauntlet_report.json`); failures are left out of `library.json`. `audition.html` lists everything with waveforms (red line = `hit_s`) and players. Max 4 concurrent requests (ElevenLabs Starter). Takes are non-deterministic: re-roll one with `--force --only <id>` (the old take moves to `raw/rejected/`).
The shipped `library.json` describes the original takes (schema in `shortform/README.md`); it is rewritten by the build.
