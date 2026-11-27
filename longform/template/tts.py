#!/usr/bin/env python3
"""ElevenLabs text-to-speech with timestamps.
usage: python3 tts.py OUTNAME VOICE_ID MODEL 'settings-json' 'text'
  e.g. python3 tts.py audition/01 g14YnDYCsy3k7XLlcKlO eleven_multilingual_v2 '{"stability":0.5,"similarity_boost":0.8,"style":0.10,"use_speaker_boost":true,"speed":0.92}' 'Your paragraph.'
Writes assets/vo/OUTNAME.mp3, .align.json (character times) and .words.json ([{"w","t","e"}], word start/end seconds: the
sync reference for the edit list and the gates). OUTNAME may contain a sub-folder (r01/ch00).
The key comes from the repo's .env via lib.keys (ELEVENLABS_API_KEY) and is only sent in the xi-api-key header.
Cost: ElevenLabs bills characters; a 19-minute film is ~17k characters (~2.8k words); keep ~15 % for retakes."""
import json, base64, sys, os, urllib.request, urllib.error
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))   # films/<slug>/ -> repo root
sys.path.insert(0, ROOT); from lib.keys import key
name, vid, model, vs, text = sys.argv[1:6]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "vo")
os.makedirs(os.path.dirname(os.path.join(OUT, name)), exist_ok=True)
body = {"text": text, "model_id": model, "voice_settings": json.loads(vs)}
req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{vid}/with-timestamps?output_format=mp3_44100_128",
    data=json.dumps(body).encode(), headers={"xi-api-key": key("ELEVENLABS_API_KEY"), "Content-Type": "application/json"}, method="POST")
try:
    r = json.load(urllib.request.urlopen(req, timeout=180))
except urllib.error.HTTPError as e:
    print(name, "HTTP", e.code, e.read()[:200]); sys.exit(1)
open(f"{OUT}/{name}.mp3", "wb").write(base64.b64decode(r["audio_base64"]))
a = r.get("alignment") or r.get("normalized_alignment")
json.dump(a, open(f"{OUT}/{name}.align.json", "w"))
# words from characters
chars, st, en = a["characters"], a["character_start_times_seconds"], a["character_end_times_seconds"]
words, cur = [], None
for c, s, e in zip(chars, st, en):
    if c.isspace():
        if cur: words.append(cur); cur = None
    else:
        if cur is None: cur = {"w": "", "t": s, "e": e}
        cur["w"] += c; cur["e"] = e
if cur: words.append(cur)
json.dump(words, open(f"{OUT}/{name}.words.json", "w"), indent=0)
dur = words[-1]["e"] - words[0]["t"] if words else 0
print(name, f"ok {en[-1]:.2f}s {len(words)} words {len(words) / dur * 60 if dur else 0:.0f} wpm")
