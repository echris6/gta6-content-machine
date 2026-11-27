#!/usr/bin/env python3
"""Transcribe an audio/video file with ElevenLabs Scribe and print the words with times (checks a VO take against the
script, or gives a fresh transcript of a render). Writes <file>.scribe.json next to the input.
usage: python3 scribe_check.py assets/vo/r01/ch00.mp3
Key from the repo .env via lib.keys (ELEVENLABS_API_KEY), sent only in the xi-api-key header (through curl, so no pip deps).
Cost: Scribe is billed per audio minute on your ElevenLabs plan; the quota can run out mid-project (it did once)."""
import json, os, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, ROOT); from lib.keys import key
f = sys.argv[1]
r = subprocess.run(["curl", "-s", "-X", "POST", "https://api.elevenlabs.io/v1/speech-to-text", "-H", f"xi-api-key: {key('ELEVENLABS_API_KEY')}",
                    "-F", "model_id=scribe_v1", "-F", "timestamps_granularity=word", "-F", f"file=@{f}"], capture_output=True, text=True, timeout=600)
js = json.loads(r.stdout or "{}")
if "words" not in js: sys.exit(f"scribe failed: {str(js.get('detail', js))[:300]}")
ws = [w for w in js.get("words", []) if w.get("type") == "word"]
json.dump(ws, open(f.rsplit(".", 1)[0] + ".scribe.json", "w"))
print(os.path.basename(f), "|", js.get("text"))
print("   ", " ".join(f"{w['text']}@{w['start']:.2f}" for w in ws))
