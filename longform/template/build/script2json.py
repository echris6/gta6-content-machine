#!/usr/bin/env python3
"""SCRIPT.md -> assets/vo/chapters.json for the TTS, plus a lint.

usage: python3 build/script2json.py SCRIPT.md assets/vo/chapters.json [--wpm 150]

Each `## NN · Title (~m:ss)[ · system N][ · side: X]` section becomes {"id": "chNN", "title", "text", "system", "side",
"point", "breakdown", "takeaway", "words"}. The text is the TTS text: fact ids `[A01]` stripped, the **POINT.** / **TAKEAWAY.**
markers stripped, ⏸ lines dropped, digits and game names spelled for the voice ("GTA Six", "twenty eighteen"; extend SPELL
for your film, longest first).
Lint (printed, never fatal): sentences over 22 words, digits left in the TTS text, a system chapter without a point or a takeaway,
words per chapter and the estimated runtime at --wpm. The skill `longform-video-direction` runs this before any voice call."""
import json, re, sys
src, out = sys.argv[1], sys.argv[2]
wpm = float(sys.argv[sys.argv.index("--wpm") + 1]) if "--wpm" in sys.argv else 150.0

SPELL = [  # longest first
    ("Red Dead Redemption 2", "Red Dead Redemption Two"), ("Red Dead 2", "Red Dead Two"),
    ("GTA 6's", "GTA Six's"), ("GTA 5's", "GTA Five's"), ("GTA 4's", "GTA Four's"),
    ("GTA 6", "GTA Six"), ("GTA 5", "GTA Five"), ("GTA 4", "GTA Four"), ("GTA IV", "GTA Four"),
    ("PS5 Pro", "PS Five Pro"), ("PS5", "PS Five"),
    ("2026", "twenty twenty-six"), ("2018", "twenty eighteen"), ("2015", "twenty fifteen"), ("2014", "twenty fourteen"),
    ("2013", "twenty thirteen"), ("2004", "two thousand and four"), ("2002", "two thousand and two"),
]
def tts(s):
    s = re.sub(r"\s*\[[A-Z]\d{2}(?:,\s*[A-Z]\d{2})*\]", "", s)          # fact ids
    s = s.replace("**POINT.** ", "").replace("**TAKEAWAY.** ", "")
    for a, b in SPELL: s = s.replace(a, b)
    return re.sub(r"[ \t]+", " ", s).strip()

secs = re.split(r"^## ", open(src).read(), flags=re.M)[1:]
chapters, lint, total_words = [], [], 0
for sec in secs:
    head, _, body = sec.partition("\n")
    m = re.match(r"(\d\d) · (.+?)(?: \(~[\d:]+\))?(?: · system (\d+))?(?: · side: (.+))?$", head.strip())
    if not m: lint.append(f"heading not parsed: {head!r}"); continue
    nn, title, system, side = m.groups()
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip() and not p.strip().startswith("⏸") and not p.strip().startswith("---")]
    point = next((p for p in paras if p.startswith("**POINT.**")), None)
    take = next((p for p in paras if p.startswith("**TAKEAWAY.**")), None)
    text = "\n\n".join(tts(p) for p in paras)
    words = len(text.split()); total_words += words
    rec = {"id": f"ch{nn}", "title": title, "text": text, "words": words}
    if system:
        rec["system"] = int(system); rec["side"] = side
        rec["point"] = tts(point) if point else None
        rec["takeaway"] = tts(take) if take else None
        rec["breakdown"] = "\n\n".join(tts(p) for p in paras if p not in (point, take))
        if not point: lint.append(f"ch{nn}: no POINT paragraph")
        if not take: lint.append(f"ch{nn}: no TAKEAWAY paragraph")
        if not side: lint.append(f"ch{nn}: no side tag in the heading")
        if point and paras[0] is not point: lint.append(f"ch{nn}: POINT is not the first paragraph")
        if take and paras[-1] is not take: lint.append(f"ch{nn}: TAKEAWAY is not the last paragraph")
    for sent in re.split(r"(?<=[.!?])\s+", text.replace("\n\n", " ")):
        n = len(sent.split())
        if n > 22: lint.append(f"ch{nn}: {n}-word sentence: {sent[:90]}…")
    for d in re.findall(r"\d+", text): lint.append(f"ch{nn}: digit left in TTS text: {d}")
    chapters.append(rec)
json.dump(chapters, open(out, "w"), ensure_ascii=False, indent=1)
print(f"wrote {out}: {len(chapters)} chapters, {total_words} words, {sum(len(c['text']) for c in chapters)} characters, "
      f"≈ {total_words / wpm * 60:.0f} s of VO at {wpm:.0f} wpm")
for c in chapters: print(f"  {c['id']} {c['words']:4d} w  ≈{c['words'] / wpm * 60:5.1f} s  {'side: ' + c['side'] if c.get('side') else ''}")
print(f"lint: {len(lint)} notes"); [print("  -", l) for l in lint]
