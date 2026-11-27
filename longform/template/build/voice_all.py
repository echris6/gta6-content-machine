#!/usr/bin/env python3
"""Voice every chapter of a chapters JSON (build/script2json.py output) with tts.py, in file order (hook first, so a quota
shortfall lands at the end), skipping chapters already voiced.
usage: python3 build/voice_all.py assets/vo/chapters.json r01 '{"stability":0.5,"similarity_boost":0.8,"style":0.10,"use_speaker_boost":true,"speed":0.92}'
       -> assets/vo/r01/chNN.{mp3,align.json,words.json}
env VOICE_ID (default: the voice the example films used, an ElevenLabs voice-library voice; use any voice id your account
can reach), MODEL (default eleven_multilingual_v2). Prints words, seconds and wpm per chapter from the returned word table,
and the running character total (your ElevenLabs quota is counted in characters)."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
chapters, sub, settings = sys.argv[1], sys.argv[2], sys.argv[3]
VOICE = os.environ.get("VOICE_ID", "g14YnDYCsy3k7XLlcKlO"); MODEL = os.environ.get("MODEL", "eleven_multilingual_v2")
os.makedirs(os.path.join(HERE, "assets/vo", sub), exist_ok=True)
chars = 0
for c in json.load(open(os.path.join(HERE, chapters) if not os.path.isabs(chapters) else chapters)):
    name = f"{sub}/{c['id']}"; wj = os.path.join(HERE, "assets/vo", name + ".words.json")
    if not os.path.exists(wj):
        r = subprocess.run([sys.executable, os.path.join(HERE, "tts.py"), name, VOICE, MODEL, settings, c["text"]], capture_output=True, text=True)
        if r.returncode or not os.path.exists(wj):
            print(c["id"], "FAILED", (r.stdout + r.stderr)[-300:], flush=True); sys.exit(1)
        chars += len(c["text"])
    w = json.load(open(wj)); dur = w[-1]["e"] - w[0]["t"]
    print(f"{c['id']} {len(w):4d} words {dur:6.1f} s {len(w)/dur*60:5.0f} wpm   (+{len(c['text'])} chars, run total {chars})", flush=True)
print("done")
