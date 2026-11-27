#!/usr/bin/env python3
"""Short-edit audio library: music cues by mood + SFX, pre-processed and pre-measured
so the automated mixer never generates or measures anything during an edit.
Every file is generated with ElevenLabs from the prompts below (none is shipped in the repo).
The usual entry point is fetch_audio.py, which runs `gen` then `build`.

  python3 shortform/assets/build_library.py credits          # ElevenLabs credits used / limit / remaining
  python3 shortform/assets/build_library.py gen [--only id ...] [--force]   # generate missing raws (<= 4 concurrent)
  python3 shortform/assets/build_library.py build            # raws -> processed files, measurements,
                                                             # gauntlet, waves/*.png, library.json, audition.html

Layout (all under shortform/assets/):
  raw/seed/{music,sfx}/  the 15 "seed" sounds (first made for the acceptance Short, speed-scooter), regenerated from their prompts
  raw/{music,sfx}/       untouched ElevenLabs downloads (raw/rejected/ = replaced takes)
  music/*.mp3            processed music: -18 LUFS integrated, true peak <= -1 dBTP, 192k CBR
  sfx/*.wav              processed SFX: lead silence <= 20 ms, peak-normalised to -1 dBTP, 24-bit
  waves/*.png            waveform (red line = hit_s, faint lines = onsets)
  library.json           the list the mixer reads; gauntlet_report.json = every check per file

Measurements (all on the processed file, decoded by ffmpeg):
  duration_s    decoded sample count / 44100
  lufs          ebur128 integrated loudness;  true_peak_db = max(ebur128 peak=true, 8x FFT-oversampled peak)
  hit_s         music: the clear drop if there is one (onset jump >= 9 dB, the 3 s after it >= 6 dB louder
                       than the 3 s before and within 6 dB of the cue's loudest 3 s), else the strongest onset inside the loudest 3 s short-term
                       (ebur128 S) window;
                sfx:   the sample peak inside the earliest 50 ms RMS window (hop 5 ms) within 1.5 dB of the
                       loudest one, i.e. the attack of the loudest part (a flat sustain reports its attack)
  onsets_s      music: starts of 50 ms windows whose RMS jumps >= ONSET_JUMP_DB over the
                previous 50 ms (hop 10 ms, within 20 dB of the loudest window, >= 120 ms apart)
  silent gaps   ffmpeg silencedetect noise=-50dB d=1 (music; must be none)
  lead silence  first sample above -50 dBFS (sfx; must be <= 20 ms)

The ElevenLabs key is read with lib.keys (repo .env or the environment) at call time and only ever sent in the
xi-api-key header. It is never printed, logged or written anywhere.
"""
import argparse, concurrent.futures as cf, html, json, math, os, re, shutil, subprocess, sys, time
import urllib.error, urllib.request
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))   # the repo root (shortform/assets -> ..)
REL = os.path.relpath(HERE, ROOT)
sys.path.insert(0, ROOT)
RAW = os.path.join(HERE, "raw")
SR = 44100

MUSIC_LUFS = -18.0
MUSIC_TP_CEIL = -1.0          # hard gate
MUSIC_TP_AIM = -1.3           # what the processor aims under, leaving room for mp3 overshoot
SFX_TP = -1.0                 # peak-normalise target (aim a hair under so 16-bit rounding can't cross it)
SILENCE_DB = -50.0
ONSET_JUMP_DB = 4.0
MUSIC_MODEL = "music_v2_5"
SFX_MODEL = "eleven_text_to_sound_v2"
MAX_CONCURRENCY = 4           # ElevenLabs Starter plan

# --------------------------------------------------------------------------------------------
# Catalogue. tags[0] is the primary mood / category (the audition page groups by it).
# --------------------------------------------------------------------------------------------
SEED_MUSIC = [
    dict(id="busted", seed=True, ms=10000, prompt='dramatic slow motion orchestral swell, deep low brass, dark choir and timpani roll, tragic and epic, cinematic, no drums groove, instrumental only',
         tags=["drama", "busted", "caught", "reveal", "swell", "arrest", "fail"],
         description="Dramatic orchestral swell for the 'BUSTED' moment: rises ~11 dB over the first 2-3 s and peaks around hit_s; used under the arrest slam and as a cold-open tease."),
    dict(id="chase", seed=True, ms=12000, prompt='Intense comedic police chase music, driving drums, urgent staccato strings and brass stabs, building tension like an action trailer, 140 bpm, instrumental',
         tags=["chase", "action", "police", "pursuit", "urgent", "fast"],
         description="Driving chase cue for police pursuits and getaways; cut hard on the takedown."),
    dict(id="sad", seed=True, ms=10000, prompt='Sad emotional solo violin, slow melancholic meme sad violin melody, instrumental only',
         tags=["sad", "guilt", "regret", "violin", "slow", "aftermath"],
         description="Sad violin cue for guilt / regret beats after something goes wrong."),
    dict(id="sneaky", seed=True, ms=10000, prompt='Playful sneaky comedic heist music, plucky pizzicato strings and bassoon, tiptoeing mischievous cartoon vibe, light percussion, 118 bpm, instrumental',
         tags=["sneaky", "stealth", "theft", "pizzicato", "tiptoe", "mischief"],
         description="Tiptoeing pizzicato cue for sneaking around and stealing; stops dead on a cut."),
]

SEED_SFX = [
    dict(id="boom", seed=True, dur=2.0, pi=0.6, prompt='deep cinematic trailer boom impact with sub bass and a long dark tail',
         tags=["impact", "boom", "cold-open", "cinematic", "low", "hit"],
         description="Low cinematic boom; cold-open hit."),
    dict(id="ding", seed=True, dur=0.6, pi=0.6, prompt='Single bright arcade star collect chime, metallic sparkle hit, short, no music',
         tags=["ui", "ding", "bell", "text-pop", "positive", "punchline"],
         description="Bright bell ding for text pops and punchline beats."),
    dict(id="impact", seed=True, dur=2.2, pi=0.6, prompt='Huge deep cinematic boom impact with a heavy metal slam and a dark reverb tail',
         tags=["impact", "slam", "heavy", "cinematic", "hit", "reveal"],
         description="Heavy cinematic impact for a slam / reveal (the BUSTED hit)."),
    dict(id="rewind", seed=True, dur=0.8, pi=0.6, prompt='fast VHS tape rewind, a quick rising mechanical reverse whir and scrub, ends with a soft click, no music',
         tags=["transition", "rewind", "tape", "flashback", "cold-open"],
         description="Tape rewind for jumping back after a cold open."),
    dict(id="scratch", seed=True, dur=0.9, pi=0.6, prompt='Vinyl record scratch stop, short comedic freeze frame, clean, no music',
         tags=["transition", "record-scratch", "stop", "punchline", "comedy"],
         description="Record scratch that kills the music before a punchline."),
    dict(id="siren", seed=True, dur=0.7, pi=0.6, prompt='Short police siren whoop burst, single chirp, close',
         tags=["danger", "siren", "police", "alert", "cops"],
         description="Short police siren burst ahead of the cops' line."),
    dict(id="slowmo", seed=True, dur=1.6, pi=0.6, prompt='Slow motion time warp, deep whoosh pitching down into a low rumble, cinematic',
         tags=["transition", "slow-motion", "pitch-down", "dramatic", "whoosh"],
         description="Slow-motion drop into a slowed replay of the key moment."),
    dict(id="thud", seed=True, dur=0.8, pi=0.6, prompt='Heavy body fall thud on asphalt, short punchy impact, close',
         tags=["impact", "thud", "fall", "body", "low"],
         description="Dull thud for a fall or someone getting yanked down."),
    dict(id="tick", seed=True, dur=1.2, pi=0.6, prompt='Fast mechanical clock ticking accelerating into a short whoosh riser, time skip transition, no music',
         tags=["ui", "tick", "clock", "freeze-frame", "tension"],
         description="Clock ticking under a freeze frame."),
    dict(id="whoosh", seed=True, dur=0.8, pi=0.6, prompt='Fast clean cinematic whoosh swipe for a title appearing, short and punchy, no music',
         tags=["transition", "whoosh", "swoosh", "cut", "text-in"],
         description="Standard transition whoosh for cuts and text entrances."),
    dict(id="zap", seed=True, dur=1.0, pi=0.6, prompt='Electric taser zap crackle burst, sharp electrical buzz, short',
         tags=["danger", "zap", "taser", "electric", "shock"],
         description="Electric zap for a taser hit or shock."),
]

GEN_MUSIC = [  # priority order (drop from the bottom if credits are short)
    dict(id="tension", tags=["tension", "suspense", "build", "anticipation", "dark", "countdown"],
         description="Dark pulsing suspense bed (ticking pulse, low strings) in ~9.6 s cycles that each swell into a big "
                     "hit at ~0, 9.6, 19.2 and 30 s; each cycle is a short build-and-hit, not one 30 s crescendo.",
         prompt="Dark cinematic suspense cue that builds tension continuously from start to finish. Starts immediately "
                "with a ticking clock-like hi-hat pulse and pulsing low staccato strings at 100 BPM over a deep rising "
                "synth drone and sub-bass hits. New layers enter every few seconds: driving cello ostinato, taiko hits, "
                "rising string swells, getting louder and more urgent, ending on one huge sustained hit. Instrumental, "
                "no silence, no breaks."),
    dict(id="hype", tags=["hype", "triumph", "win", "victory", "celebration", "energetic"],
         description="Full-energy victory anthem: trap drums, big 808s, brass fanfare stabs, soaring synth lead. Flat energy from the first beat to the end, no intro or breakdown.",
         prompt="Triumphant hype victory anthem at 140 BPM. Starts at full energy right away: hard-hitting trap drums "
                "with booming 808 bass, bright brass fanfare stabs, a soaring synth lead and big claps. Celebratory, "
                "confident winning-moment energy for a gaming highlight. Instrumental, no intro, no breaks or silence."),
    dict(id="goofy", tags=["comedic", "goofy", "silly", "cartoon", "fail", "playful"],
         description="Bouncy cartoon-mischief cue: tuba, pizzicato, bassoon, xylophone, slide-whistle accents. Steady bouncy groove the whole way.",
         prompt="Playful comedic goofy cue at 118 BPM, cartoon mischief. Bouncy tuba bassline, plucky pizzicato strings, "
                "bassoon and clarinet melody, xylophone runs, wood block and slide whistle accents, quirky and silly. "
                "Starts immediately and keeps a steady bouncy groove with no pauses. Instrumental."),
    dict(id="phonk", tags=["phonk", "aggressive", "drift", "hype", "cowbell", "dark"],
         description="Aggressive drift phonk: distorted 808s, repeating cowbell melody, punchy drums, gritty and dark. Steady from the first beat; fades out over the last ~3 s.",
         prompt="Aggressive drift phonk instrumental at 150 BPM. Heavily distorted booming 808 bass, a repeating cowbell "
                "melody, punchy distorted kick and snare, fast hi-hats, dark gritty Memphis-style atmosphere, high-energy "
                "and menacing. Starts immediately on the beat, no intro, no breaks."),
    dict(id="drill", tags=["drill", "menacing", "street", "dark", "808-slides", "confident"],
         description="Dark drill-style beat: sliding 808 glides, skippy hi-hats, eerie minor-key piano and strings. Steady from the first beat to the end.",
         prompt="Dark UK drill style instrumental beat at 142 BPM with a half-time feel. Sliding 808 bass glides, skippy "
                "syncopated hi-hats with triplet rolls, hard snares, a sparse eerie minor-key piano and dark string "
                "melody, tense and menacing street atmosphere. Starts immediately with drums, no breaks."),
    dict(id="epic_reveal", shape="reveal", tags=["epic", "reveal", "orchestral", "trailer", "hit", "drop"],
         description="Soft tense string tremolo swelling for ~8 s, then the full orchestra enters at hit_s (~8.4 s, a "
                     "+12 dB step) with a heroic theme that keeps building to the end. The reveal is a swell-in, not a "
                     "single percussive boom: layer boom / impact / bass_drop on hit_s for a harder hit.",
         prompt="Cinematic orchestral trailer reveal with a clear build and drop. It opens with soft tense string tremolo "
                "and a rising crescendo with a snare roll that grows louder for about six seconds, then explodes into one "
                "enormous orchestral impact: a huge boom with taiko drums, low brass and a cymbal crash. After the impact "
                "a powerful heroic theme with full orchestra, driving percussion and soaring horns plays at full volume "
                "until the end. Instrumental."),
    dict(id="epic_build", tags=["epic", "build", "orchestral", "trailer", "heroic", "driving"],
         description="Driving orchestral build (first take of the reveal prompt): steady ~128 BPM percussion pulse with "
                     "strings and brass from the start, crescendos from about -23 to -17 LUFS short-term over the first "
                     "~10 s then holds; no single impact hit.",
         prompt="Epic orchestral trailer reveal. 0:00 to 0:06: a fast build of rising strings, a snare roll and swelling "
                "brass, getting louder. At 0:06: one massive orchestral impact hit with taiko drums and full brass. "
                "0:06 to the end: a powerful heroic theme with driving percussion and soaring horns. Grand, cinematic "
                "and awe-inspiring. Instrumental, no silence."),
    dict(id="heist", tags=["heist", "stealth", "sneaky", "groovy", "spy", "smooth"],
         description="Cool spy-groove heist cue (alternative to 'sneaky'): muted funk bass, brushed drums, tremolo guitar. Dead-steady level for the full 30 s; an easy bed under dialogue.",
         prompt="Cool stealthy heist groove at 96 BPM. Muted funky electric bass line, tight brushed drums, finger snaps, "
                "tremolo surf guitar and staccato muted trumpet, sly and confident like a smooth robbery in progress. "
                "Sneaky but groovy, steady throughout with no pauses. Instrumental."),
    dict(id="emotional", tags=["emotional", "reveal", "heartfelt", "wholesome", "uplifting", "piano"],
         description="Sparse tender piano over strings for the first ~20 s (quiet, phrases breathe: -23 to -39 LUFS short-term), then a big full-string climax lands at hit_s (~20 s) and holds to the end.",
         prompt="Emotional heartfelt reveal cue at 72 BPM. 0:00 to 0:10: a tender piano melody over warm sustained "
                "strings. 0:10 to 0:20: it swells as cello and soft percussion join. 0:20 to the end: a big uplifting, "
                "bittersweet climax with full strings. Moving, sincere, a goosebumps moment. Instrumental, continuous, "
                "no silence."),
    dict(id="horror", tags=["horror", "creepy", "dread", "eerie", "jumpscare", "dark"],
         description="Unsettling horror bed in ~6 s cycles, each opening on a deep hit (~0, 6, 12, 18, 24 s) that decays into dissonant drones, music box and metallic scrapes; good for jump-scare beats.",
         prompt="Creepy horror cue, unsettling and continuous. Low droning dissonant strings, an eerie detuned music box "
                "melody, scraping metallic textures and distant deep thumps like a slow heartbeat, with growing dread. "
                "Constant sound throughout, no silence or gaps. Instrumental."),
    dict(id="lofi", tags=["chill", "lofi", "relaxed", "cozy", "background", "calm"],
         description="Laid-back lofi hip hop: dusty drums, jazzy electric piano, soft bass, vinyl crackle. Softer intro until ~11 s, fuller beat from hit_s (~11.2 s), fades out over the last ~5 s.",
         prompt="Chill lofi hip hop beat at 80 BPM. Dusty laid-back boom bap drums, warm mellow electric piano with jazzy "
                "seventh chords, soft round bass, gentle vinyl crackle and tape warmth. Relaxed, cozy and easygoing. "
                "Starts immediately with a steady groove. Instrumental."),
    dict(id="chase_2", tags=["chase", "action", "pursuit", "adrenaline", "fast", "drum-and-bass"],
         description="Alternative chase cue: relentless drum and bass breakbeat, distorted bass, urgent strings and brass. Flat full energy from the first beat.",
         prompt="High-speed chase action cue at 174 BPM. Relentless drum and bass breakbeat, driving distorted bass, "
                "urgent staccato string ostinato and brass stabs, police-chase adrenaline with constant forward momentum. "
                "Starts at full speed immediately, no breaks. Instrumental."),
    dict(id="sad_2", tags=["sad", "melancholy", "regret", "piano", "cello", "slow"],
         description="Alternative sad cue: lonely piano with a mournful cello in ~7 s phrases that each decay almost to nothing (-35 to -42 LUFS short-term) before the next; last phrase fades out. Use one phrase, or loop a phrase under dialogue.",
         prompt="Sad melancholic cue at 68 BPM. A slow, lonely solo piano melody in a minor key with a mournful cello line "
                "and a soft ambient pad, quiet heartbreak and regret, gentle and intimate. Starts immediately, "
                "continuous, no silence. Instrumental."),
]

GEN_SFX = [  # (duration_seconds, prompt_influence)
    dict(id="riser_1s", dur=1.0, pi=0.8, shape="rise", tags=["transition", "riser", "build", "short", "swell"],
         description="1 s rising noise/synth sweep that ends at its peak.",
         prompt="Fast one-second riser, a white noise and synth sweep rising in pitch and volume, quiet at the start and "
                "loudest at the very end, building straight into a hard cut"),
    dict(id="riser_2s", dur=2.0, pi=0.8, shape="rise", tags=["transition", "riser", "build", "tension", "swell"],
         description="2 s cinematic riser that builds to a peak.",
         prompt="Cinematic riser that starts silent and slowly crescendos over two seconds, a rising noise and synth sweep "
                "climbing in pitch, getting louder and louder until it cuts off at its loudest point at the very end"),
    dict(id="reverse_cymbal", dur=2.0, pi=0.7, shape="rise", tags=["transition", "reverse-cymbal", "build", "swell", "pre-hit"],
         description="Reversed crash cymbal swelling into a sudden stop; lands just before a hit.",
         prompt="Reverse cymbal swell, a crash cymbal played backwards, swelling louder and stopping suddenly"),
    dict(id="tape_stop", dur=1.2, pi=0.6, tags=["transition", "tape-stop", "power-down", "stop", "fail"],
         description="Music slowing and pitching down to a halt (power-down / tape stop).",
         prompt="Tape stop effect, a music track slowing down and pitching down to a complete stop, turntable power down"),
    dict(id="bass_drop", dur=2.5, pi=0.6, tags=["impact", "bass-drop", "sub", "drop", "reveal"],
         description="Deep sub-bass drop with a long pitch-down tail.",
         prompt="Deep sub bass drop, a massive booming 808 hit with a long pitch-down rumble tail, cinematic"),
    dict(id="punch_hit", dur=0.8, pi=0.6, tags=["impact", "punch", "fight", "hit", "body"],
         description="Hard punchy fight hit.",
         prompt="Hard punch impact, a fist hitting a face, punchy cinematic fight hit"),
    dict(id="body_fall", dur=1.2, pi=0.5, tags=["impact", "body-fall", "fall", "thud", "knockdown"],
         description="Body dropping onto the ground: heavy thud with clothing rustle.",
         prompt="A body falling onto the ground, heavy thud with clothes rustle"),
    dict(id="car_crash", dur=2.5, pi=0.5, tags=["vehicle", "car-crash", "crash", "collision", "metal"],
         description="Car collision: short metal crunch with glass (body ~0.5 s), then a quiet debris tail.",
         prompt="Car crash, a vehicle collision with loud metal crunching and glass shattering"),
    dict(id="tire_screech", dur=2.0, pi=0.5, tags=["vehicle", "tire-screech", "brake", "drift", "skid"],
         description="Tyres screeching on asphalt under hard braking.",
         prompt="Car tires screeching loudly on asphalt, hard braking skid"),
    dict(id="explosion", dur=3.0, pi=0.5, tags=["impact", "explosion", "blast", "boom", "destruction"],
         description="Big explosion: blast, deep boom, debris.",
         prompt="Big explosion, a powerful blast with a deep boom and falling debris, cinematic"),
    dict(id="glass_break", dur=1.5, pi=0.5, tags=["impact", "glass-break", "shatter", "window", "crash"],
         description="Window glass breaking and shards falling.",
         prompt="A glass window breaking and shattering, shards falling to the floor"),
    dict(id="ka_ching", dur=1.0, pi=0.6, tags=["money", "ka-ching", "cash-register", "profit", "win"],
         description="Cash register ka-ching.",
         prompt="Cash register ka-ching, a bright bell ding with the cash drawer opening"),
    dict(id="coin", dur=0.5, pi=0.6, tags=["money", "coin", "pickup", "arcade", "reward"],
         description="Bright arcade coin pickup chime.",
         prompt="Video game coin pickup, a bright short arcade chime"),
    dict(id="notification_pop", dur=0.5, pi=0.6, tags=["ui", "notification", "pop", "text-pop", "message"],
         description="Short bubbly notification pop for text/caption pop-ins.",
         prompt="Phone notification pop, a short bubbly user interface pop sound"),
    dict(id="camera_shutter", dur=0.5, pi=0.6, tags=["ui", "camera-shutter", "snapshot", "freeze-frame", "photo"],
         description="Camera shutter click for freeze frames / snapshots.",
         prompt="Camera shutter click, a DSLR taking a single photo"),
    dict(id="error_buzz", dur=0.8, pi=0.6, tags=["ui", "error", "buzzer", "wrong", "fail"],
         description="Harsh wrong-answer buzzer for fails.",
         prompt="Wrong answer error buzzer, a harsh short game show buzz"),
    dict(id="heartbeat", dur=2.5, pi=0.5, tags=["tension", "heartbeat", "suspense", "pulse", "nervous"],
         description="Deep tense heartbeats.",
         prompt="Heartbeat, deep tense thumping heart beats, close and loud"),
    dict(id="swoosh_short", dur=0.5, pi=0.6, tags=["transition", "swoosh", "whoosh", "fast", "cut"],
         description="Very short fast swoosh for quick cuts and text slides.",
         prompt="A quick short swoosh, fast air whoosh for a transition"),
    dict(id="swoosh_long", dur=1.5, pi=0.6, tags=["transition", "swoosh", "whoosh", "sweep", "slow"],
         description="Long sweeping whoosh for slower transitions / camera moves.",
         prompt="A long sweeping whoosh transition, air rushing past"),
    dict(id="click", dur=0.5, pi=0.6, tags=["ui", "click", "mouse", "select", "tap"],
         description="Single crisp mouse/UI click.",
         prompt="A single mouse click, a crisp short user interface click"),
]

GEN_ALL = ({d["id"]: ("music", d) for d in SEED_MUSIC + GEN_MUSIC} | {d["id"]: ("sfx", d) for d in SEED_SFX + GEN_SFX})


def raw_path(kind, d):
    return os.path.join(RAW, "seed", kind, d["id"] + ".mp3") if d.get("seed") else os.path.join(RAW, kind, d["id"] + ".mp3")

# --------------------------------------------------------------------------------------------
# ElevenLabs
# --------------------------------------------------------------------------------------------
def _key():
    from lib.keys import key
    return key("ELEVENLABS_API_KEY")


def el_request(method, path, body=None, timeout=400):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request("https://api.elevenlabs.io" + path, data=data, method=method)
    req.add_header("xi-api-key", _key())
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read()
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read()


def credits():
    st, _, b = el_request("GET", "/v1/user/subscription", timeout=60)
    if st != 200:
        raise RuntimeError(f"subscription HTTP {st}: {b[:200]!r}")
    s = json.loads(b)
    used, lim = s.get("character_count") or 0, s.get("character_limit") or 0
    return dict(tier=s.get("tier"), used=used, limit=lim, remaining=lim - used)


def gen_one(kind, d, log_path):
    out = raw_path(kind, d); os.makedirs(os.path.dirname(out), exist_ok=True)
    if kind == "music":
        path = "/v1/music?output_format=mp3_44100_128"
        body = dict(prompt=d["prompt"], music_length_ms=d.get("ms", 30000), force_instrumental=True)
        if not d.get("seed"): body["model_id"] = MUSIC_MODEL       # the seeds were made with the API's default model
    else:
        path = "/v1/sound-generation?output_format=mp3_44100_128"
        body = dict(text=d["prompt"], duration_seconds=d["dur"], prompt_influence=d["pi"])
        if not d.get("seed"): body["model_id"] = SFX_MODEL
    rec = dict(id=d["id"], kind=kind, body=body, ts=time.strftime("%Y-%m-%dT%H:%M:%S"))
    for attempt in range(5):
        t0 = time.time()
        st, hd, data = el_request("POST", path, body)
        rec.update(status=st, secs=round(time.time() - t0, 1), attempt=attempt + 1,
                   headers={k: v for k, v in hd.items() if re.search(r"cost|char|request-id|song|credit", k)})
        if st == 200 and len(data) > 1000 and (data[:3] == b"ID3" or data[0] == 0xFF):
            if os.path.exists(out):
                rej = os.path.join(RAW, "rejected"); os.makedirs(rej, exist_ok=True)
                n = len([f for f in os.listdir(rej) if f.startswith(d["id"] + ".")]) + 1
                shutil.move(out, os.path.join(rej, f"{d['id']}.{n}.mp3"))
            with open(out, "wb") as f:
                f.write(data)
            rec.update(bytes=len(data), file=os.path.relpath(out, ROOT))
            break
        rec["error"] = data[:600].decode("utf-8", "replace")
        if st in (429, 500, 502, 503, 504):
            time.sleep(8 * (attempt + 1))
            continue
        break
    with open(log_path, "a") as f:
        f.write(json.dumps(rec) + "\n")
    return rec


def cmd_gen(only, force):
    os.makedirs(os.path.join(RAW, "music"), exist_ok=True); os.makedirs(os.path.join(RAW, "sfx"), exist_ok=True)
    ids = only or list(GEN_ALL)
    todo = []
    for i in ids:
        kind, d = GEN_ALL[i]
        if force or not os.path.exists(raw_path(kind, d)):
            todo.append((kind, d))
    if not todo:
        print("nothing to generate"); return
    before = credits()
    print(f"credits before: used {before['used']} / {before['limit']} (remaining {before['remaining']}); generating {len(todo)}")
    log = os.path.join(RAW, "gen_log.jsonl")
    with cf.ThreadPoolExecutor(max_workers=MAX_CONCURRENCY) as ex:
        futs = {ex.submit(gen_one, k, d, log): d["id"] for k, d in todo}
        for fu in cf.as_completed(futs):
            r = fu.result()
            print(f"  {r['id']:16s} HTTP {r['status']}  {r.get('secs')}s  {r.get('bytes', 0)} B  {r.get('error', '')[:200]}")
    time.sleep(3)
    after = credits()
    print(f"credits after:  used {after['used']} / {after['limit']} (remaining {after['remaining']}); this run cost {after['used'] - before['used']}")

# --------------------------------------------------------------------------------------------
# Audio helpers
# --------------------------------------------------------------------------------------------
def decode(path):
    out = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-f", "f32le", "-acodec", "pcm_f32le",
                          "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(out, dtype="<f4").reshape(-1, 2).astype(np.float64)


def ff_pipe(x, af):
    """Run float audio through an ffmpeg filter chain; returns float audio at SR."""
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                        "-af", af, "-f", "f32le", "-acodec", "pcm_f32le", "-ar", str(SR), "-ac", "2", "-"],
                       input=x.astype("<f4").tobytes(), capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype="<f4").reshape(-1, 2).astype(np.float64)


def encode(x, out):
    if out.endswith(".mp3"):
        codec = ["-c:a", "libmp3lame", "-b:a", "192k"]
    else:
        codec = ["-c:a", "pcm_s24le"]
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    *codec, "-map_metadata", "-1", out], input=x.astype("<f4").tobytes(), check=True)


def fft_tp(x, os_=8, blk=1 << 16, ctx=1024):
    """True peak (dBTP) by 8x band-limited (FFT) oversampling (4x under-reads bright noisy SFX by up to 0.06 dB), block-wise; samples outside the file count as 0."""
    n, peak = len(x), 0.0
    for s0 in range(0, n, blk):
        a, b = max(0, s0 - ctx), min(n, s0 + blk + ctx)
        seg = np.vstack([np.zeros((ctx, 2)), x[a:b], np.zeros((ctx, 2))])
        N = len(seg)
        X = np.fft.rfft(seg, axis=0)
        Y = np.zeros((N * os_ // 2 + 1, 2), dtype=complex); Y[:len(X)] = X
        y = np.fft.irfft(Y, n=N * os_, axis=0) * os_
        c0 = (ctx + s0 - a) * os_
        peak = max(peak, float(np.abs(y[c0:c0 + (min(s0 + blk, n) - s0) * os_]).max()))
    return db(peak)


def loud_tp(src):
    """(integrated LUFS, true peak dBTP) via ebur128 peak=true, true peak = max(ebur128, FFT 8x); src = path or float array."""
    af = "ebur128=peak=true:metadata=1,ametadata=mode=print"
    if isinstance(src, str):
        r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", src, "-af", af, "-f", "null", "-"],
                           capture_output=True, text=True)
    else:
        r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                            "-af", af, "-f", "null", "-"], input=src.astype("<f4").tobytes(), capture_output=True)
        r = type("R", (), {"stderr": r.stderr.decode()})
    I = [float(v) for v in re.findall(r"lavfi\.r128\.I=(-?[0-9.]+)", r.stderr)]
    T = [float(v) for v in re.findall(r"lavfi\.r128\.true_peak=(-?[0-9.]+)", r.stderr)]
    x = decode(src) if isinstance(src, str) else src
    return I[-1], max(20 * math.log10(max(T[-1], 1e-9)), fft_tp(x))


def db(v):
    return 20 * math.log10(max(v, 1e-12))


def fade(x, n_in, n_out):
    y = x.copy()
    if n_in > 0:
        y[:n_in] *= np.linspace(0, 1, n_in)[:, None]
    if n_out > 0:
        y[-n_out:] *= np.linspace(1, 0, n_out)[:, None]
    return y


def lead_start(a, thr_db, run_s=0.02):
    """Index where sound really starts: past every quiet run (all channels below thr_db) of >= run_s that begins
    within run_s of the current start, so an isolated click before a silence doesn't count as the start."""
    quiet = a < 10 ** (thr_db / 20)
    edges = np.flatnonzero(np.diff(np.concatenate([[0], quiet.astype(np.int8), [0]])))
    start, need = 0, int(run_s * SR)
    for r0, r1 in edges.reshape(-1, 2):
        if r0 > start + need:
            break
        if r1 - r0 >= need or r0 <= start:
            start = r1
    return min(start, len(a))


def trim(y, lead_db, tail_db, pre_s, tail_keep_s, fade_out_s, min_len_s=0.0):
    """Trim leading audio below lead_db (dBFS) to pre_s of pre-roll and trailing audio below tail_db."""
    a = np.max(np.abs(y), axis=1)
    on = lead_start(a, lead_db)
    off = np.nonzero(a >= 10 ** (tail_db / 20))[0]
    s = max(0, on - int(pre_s * SR))
    e = min(len(y), (off[-1] if len(off) else len(y)) + int(tail_keep_s * SR))
    e = max(e, min(len(y), s + int(min_len_s * SR)))
    z = y[s:e]
    return fade(z, int(0.002 * SR) if s > 0 else 0, int(fade_out_s * SR) if e < len(y) else 0), s / SR, (len(y) - e) / SR


def plateaus(x, top=0.97, min_w=6, ratio=2.5):
    """Baked-in clipping / brick-wall limiting: crests (per channel and polarity) reaching >= top * file peak whose
    width within 0.1 % of the crest is >= min_w samples while the width within 2 % is < ratio times that.
    A natural (sine-like) crest gives a 2 % / 0.1 % width ratio of ~4.5 at any frequency; a plateau gives ~1-2."""
    found, pk = [], float(np.abs(x).max())
    for c in range(x.shape[1]):
        for sgn in (1, -1):
            v = sgn * x[:, c]
            cand = np.flatnonzero(v >= top * pk)
            if not len(cand):
                continue
            for g in np.split(cand, np.flatnonzero(np.diff(cand) > 1) + 1):
                i = int(g[0] + np.argmax(v[g])); m = v[i]
                def width(tol):
                    lo = hi = i
                    while lo > 0 and v[lo - 1] >= m * (1 - tol): lo -= 1
                    while hi < len(v) - 1 and v[hi + 1] >= m * (1 - tol): hi += 1
                    return hi - lo + 1
                w1, w2 = width(1e-3), width(2e-2)
                if w1 >= min_w and w2 / w1 < ratio:
                    found.append((i, c, sgn, w1, w2))
    return found


def declip(x, max_iter=12):
    """Rebuild flat-topped crests: fit a cubic to the waveform either side of each plateau and lift the plateau
    samples up to it (never lowers a sample). Repeats until plateaus() finds nothing. Returns (audio, crests fixed)."""
    y, fixed = x.copy(), 0
    for _ in range(max_iter):
        P = plateaus(y)
        if not P:
            break
        for i, c, sgn, w1, w2 in P:
            v = sgn * y[:, c]; m = v[i]
            lo = hi = i
            while lo > 0 and v[lo - 1] >= m * 0.995: lo -= 1
            while hi < len(v) - 1 and v[hi + 1] >= m * 0.995: hi += 1
            K = int(min(48, max(8, hi - lo + 1)))
            if lo - K < 0 or hi + K >= len(v):
                continue
            t = np.r_[np.arange(lo - K, lo), np.arange(hi + 1, hi + 1 + K)]
            f = np.polyval(np.polyfit(t - lo, v[t], 3), np.arange(lo, hi + 1) - lo)
            v[lo:hi + 1] = np.maximum(v[lo:hi + 1], f)
            y[:, c] = sgn * v; fixed += 1
    return y, fixed


def tp_limit(x, ceil_db):
    """True-peak-ish limiter: 4x oversampled alimiter with latency compensation."""
    lim = 10 ** (ceil_db / 20)
    y = ff_pipe(x, f"aresample={SR * 4},alimiter=limit={lim:.5f}:attack=1:release=60:level=0:latency=1,aresample={SR}")
    if len(y) < len(x):
        y = np.vstack([y, np.zeros((len(x) - len(y), 2))])
    return y[:len(x)]

# --------------------------------------------------------------------------------------------
# Processing
# --------------------------------------------------------------------------------------------
def process_music(raw, out):
    x, n_fix = declip(decode(raw))
    I0, TP0 = loud_tp(x)
    g = MUSIC_LUFS - I0
    y, lead, tail = trim(x * 10 ** (g / 20), -60, SILENCE_DB, 0.005, 0.25, 0.25)
    y = y / 10 ** (g / 20)                     # back to source scale; gain applied in the loop
    ceil = MUSIC_TP_AIM
    limited = TP0 + g > MUSIC_TP_AIM
    for it in range(6):
        z = y * 10 ** (g / 20)
        if limited:
            z = tp_limit(z, ceil)
        encode(z, out)
        I, TP = loud_tp(out)
        if abs(I - MUSIC_LUFS) <= 0.1 and TP <= MUSIC_TP_CEIL - 0.05:
            break
        g += MUSIC_LUFS - I
        if TP > MUSIC_TP_CEIL - 0.05 or TP0 + g > MUSIC_TP_AIM:
            if limited and TP > MUSIC_TP_CEIL - 0.05:
                ceil -= TP - (MUSIC_TP_CEIL - 0.05) + 0.1
            limited = True
    return dict(src_lufs=round(I0, 2), src_true_peak_db=round(TP0, 2), gain_db=round(g, 2),
                limiter_gr_db=round(max(0.0, TP0 + g - ceil), 2) if limited else 0.0, declipped_crests=n_fix,
                trimmed_lead_s=round(lead, 3), trimmed_tail_s=round(tail, 3), passes=it + 1)


def process_sfx(raw, out):
    x, n_fix = declip(decode(raw))
    I0, TP0 = loud_tp(x)
    target = SFX_TP - 0.03
    g = target - TP0
    y, lead, tail = trim(x * 10 ** (g / 20), SILENCE_DB - 0.5, -60, 0.004, 0.02, 0.015, min_len_s=0.5)
    extra_lead = 0.0
    for it in range(6):
        encode(y, out)
        I, TP = loud_tp(out)
        on = lead_start(np.max(np.abs(decode(out)), axis=1), SILENCE_DB)
        if on > int(0.015 * SR):            # swells that hover around the threshold: cut again on the real output
            cut = on - int(0.004 * SR)
            y = fade(y[cut:], int(0.002 * SR), 0)
            extra_lead += cut / SR
            continue
        if -1.2 <= TP <= SFX_TP:
            break
        y = y * 10 ** ((target - TP) / 20)
    return dict(src_lufs=round(I0, 2), src_true_peak_db=round(TP0, 2), gain_db=round(g, 2), declipped_crests=n_fix,
                trimmed_lead_s=round(lead + extra_lead, 3), trimmed_tail_s=round(tail, 3), passes=it + 1)

# --------------------------------------------------------------------------------------------
# Measurement
# --------------------------------------------------------------------------------------------
def measure(path, kind, shape=None):
    sd = 1.0 if kind == "music" else 0.02
    r = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", path, "-af",
                        f"ebur128=peak=true:metadata=1,ametadata=mode=print,astats=metadata=0,silencedetect=noise={SILENCE_DB}dB:d={sd}",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    I = float(re.findall(r"lavfi\.r128\.I=(-?[0-9.]+)", r)[-1])
    TPlin = float(re.findall(r"lavfi\.r128\.true_peak=(-?[0-9.]+)", r)[-1])
    LRA = float(re.findall(r"lavfi\.r128\.LRA=(-?[0-9.]+)", r)[-1])
    S = [float(v) for v in re.findall(r"lavfi\.r128\.S=(-?[0-9.]+)", r)]
    M = [float(v) for v in re.findall(r"lavfi\.r128\.M=(-?[0-9.]+)", r)]
    overall = r[r.rindex("Overall"):]
    peak_db = float(re.search(r"Peak level dB: (-?[0-9.inf]+)", overall).group(1))
    flat = float(re.search(r"Flat factor: (-?[0-9.]+)", overall).group(1))
    nans = float(re.search(r"Number of NaNs: ([0-9.]+)", overall).group(1))
    infs = float(re.search(r"Number of Infs: ([0-9.]+)", overall).group(1))
    starts = [float(v) for v in re.findall(r"silence_start: (-?[0-9.e+-]+)", r)]
    ends = [float(v) for v in re.findall(r"silence_end: (-?[0-9.e+-]+)", r)]
    probe = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                                 capture_output=True, text=True).stdout.strip())
    x = decode(path)
    dur = len(x) / SR
    gaps = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else dur
        gaps.append([round(max(0.0, s), 3), round(e, 3)])
    mono = x.mean(axis=1)
    a = np.max(np.abs(x), axis=1)
    lead_ms = 1000 * lead_start(a, SILENCE_DB) / SR
    tp_fft = fft_tp(x)
    flat_tops = [[round(i / SR, 3), w1, w2] for i, c, sg, w1, w2 in plateaus(x)]
    m = dict(duration_s=round(dur, 3), probe_duration_s=round(probe, 3), lufs=round(I, 2),
             true_peak_db=round(max(db(TPlin), tp_fft), 2), true_peak_ebur128_db=round(db(TPlin), 2),
             true_peak_fft_db=round(tp_fft, 2), sample_peak_db=round(peak_db, 2), lra=round(LRA, 1),
             flat_factor=flat, flat_tops=flat_tops, nans=nans, infs=infs, silences=gaps, lead_silence_ms=round(lead_ms, 1),
             max_momentary_lufs=round(max(M), 1) if M else None)
    if kind == "music":
        win, hop = int(0.05 * SR), int(0.01 * SR)
        n = (len(mono) - win) // hop + 1
        c = np.concatenate([[0.0], np.cumsum(mono ** 2)])
        L = 10 * np.log10((c[np.arange(n) * hop + win] - c[np.arange(n) * hop]) / win + 1e-12)
        k = win // hop
        jump = np.full(n, -99.0); jump[k:] = L[k:] - L[:-k]
        floor = L.max() - 20
        cand = [i for i in range(k, n) if jump[i] >= ONSET_JUMP_DB and L[i] >= floor
                and jump[i] == jump[max(0, i - 5):i + 6].max()]
        cand.sort(key=lambda i: -jump[i])
        picked = []
        for i in cand:
            if all(abs(i - j) * hop >= 0.12 * SR for j in picked):
                picked.append(i)
        picked.sort()
        on_t = [round(i * hop / SR, 3) for i in picked]
        on_j = [round(float(jump[i]), 1) for i in picked]
        iS = int(np.argmax(S)) if S else 0
        s_end = min(dur, (iS + 1) * 0.1); s_start = max(0.0, s_end - 3.0)
        inwin = [(j, t) for t, j in zip(on_t, on_j) if s_start <= t <= s_end]
        if inwin:
            hit = max(inwin)[1]
        else:
            lo, hi = int(s_start * SR / hop), max(int(s_start * SR / hop) + 1, min(n, int(s_end * SR / hop)))
            hit = round((lo + int(np.argmax(L[lo:hi]))) * hop / SR, 3)
        rms = lambda a0, a1: 10 * math.log10(float(np.mean(mono[int(a0 * SR):int(a1 * SR)] ** 2)) + 1e-12)
        loud3 = max(rms(t0, min(dur, t0 + 3)) for t0 in np.arange(0, max(0.1, dur - 3), 0.25))
        drops = [(round(rms(t + 0.1, min(dur, t + 3)) - rms(max(0, t - 3), t - 0.1), 1), t, j)
                 for t, j in zip(on_t, on_j)
                 if 1.0 <= t <= dur - 1.0 and rms(t + 0.1, min(dur, t + 3)) >= loud3 - 6]   # lands at full level
        if drops:
            st, t, j = max(drops)
            m.update(drop_s=t, drop_step_db=st, drop_jump_db=j)
            if (st >= 6 and j >= 9) or (shape == "reveal" and st >= 8):   # a clear build -> drop is the main hit
                hit = t
        Sv = np.array([v for v in S if v > -70]); t3 = max(1, len(Sv) // 3)
        m.update(build_db=round(float(Sv[-t3:].mean() - Sv[:t3].mean()), 1) if len(Sv) >= 3 else 0.0,
                 short_term_per_s=[round(v, 1) for v in S[9::10]])
        m.update(hit_s=round(hit, 3), onsets_s=on_t, onsets_db=on_j, max_short_term_lufs=round(max(S), 1),
                 loudest_3s_window_s=[round(s_start, 1), round(s_end, 1)])
    else:
        win, hop = int(0.05 * SR), int(0.005 * SR)
        if len(mono) <= win:
            i0 = 0
        else:
            n = (len(mono) - win) // hop + 1
            c = np.concatenate([[0.0], np.cumsum(mono ** 2)])
            Lw = 10 * np.log10((c[np.arange(n) * hop + win] - c[np.arange(n) * hop]) / win + 1e-12)
            i0 = int(np.flatnonzero(Lw >= Lw.max() - 1.5)[0]) * hop   # onset of the loudest part (sustains -> the attack)
        seg = a[i0:i0 + win]
        q = max(1, len(mono) // 4)
        lvl = lambda v: 10 * math.log10(float(np.mean(v ** 2)) + 1e-12)
        m.update(hit_s=round((i0 + int(np.argmax(seg))) / SR, 3), rise_db=round(lvl(mono[-q:]) - lvl(mono[:q]), 1))
    return m

# --------------------------------------------------------------------------------------------
# Gauntlet
# --------------------------------------------------------------------------------------------
def gauntlet(kind, item, m, extra):
    checks = []
    def chk(name, ok, detail):
        checks.append(dict(check=name, ok=bool(ok), detail=detail))
    chk("no_clipping", m["true_peak_db"] <= -1.0 + 1e-6 and m["sample_peak_db"] <= -1.0 and m["flat_factor"] == 0
        and not m["flat_tops"] and m["nans"] == 0 and m["infs"] == 0,
        f"TP {m['true_peak_db']} dBTP, sample peak {m['sample_peak_db']} dBFS, astats flat factor {m['flat_factor']}, "
        f"flat-topped crests {m['flat_tops'][:3]}")
    chk("decoded_matches_container", abs(m["duration_s"] - m["probe_duration_s"]) <= 0.06,
        f"decoded {m['duration_s']} s vs ffprobe {m['probe_duration_s']} s")
    if kind == "music":
        chk("loudness_target", abs(m["lufs"] - MUSIC_LUFS) <= 1.0, f"{m['lufs']} LUFS (target {MUSIC_LUFS} +/-1)")
        chk("no_silent_gaps", not m["silences"], f"silences >1 s below {SILENCE_DB} dBFS: {m['silences']}")
        lo, hi = (5.0, 40.0) if item.get("source") == "seed:speed-scooter" else (25.0, 35.0)
        chk("duration_sensible", lo <= m["duration_s"] <= hi, f"{m['duration_s']} s (allowed {lo}-{hi})")
        if item.get("shape") == "reveal":
            chk("has_reveal", m.get("drop_step_db", 0) >= 8 and 3 <= m.get("drop_s", 0) <= 15 and m["hit_s"] == m.get("drop_s"),
                f"reveal at {m.get('drop_s')} s: +{m.get('drop_step_db')} dB (3 s after vs before, lands at full level), "
                f"onset jump {m.get('drop_jump_db')} dB")
        chk("limiter_light", extra.get("limiter_gr_db", 0) <= 6.0, f"limiter gain reduction {extra.get('limiter_gr_db', 0)} dB")
    else:
        chk("starts_within_20ms", m["lead_silence_ms"] <= 20.0 and not any(s[0] <= 0.001 and s[1] > 0.02 for s in m["silences"]),
            f"first sample above {SILENCE_DB} dBFS at {m['lead_silence_ms']} ms")
        chk("peak_normalised", -1.2 <= m["true_peak_db"] <= -1.0 + 1e-6, f"TP {m['true_peak_db']} dBTP (target -1)")
        want = item.get("dur")
        if want:
            ok = 0.4 * want <= m["duration_s"] <= want + 0.1 and m["duration_s"] >= 0.3
            chk("duration_sensible", ok, f"{m['duration_s']} s (requested {want} s)")
        else:
            chk("duration_sensible", 0.3 <= m["duration_s"] <= 6.0, f"{m['duration_s']} s (allowed 0.3-6)")
        chk("hit_inside_file", 0 <= m["hit_s"] < m["duration_s"], f"hit {m['hit_s']} s")
        if item.get("shape") == "rise":
            chk("rises_to_end", m["rise_db"] >= 6.0 and m["hit_s"] >= 0.7 * m["duration_s"],
                f"last quarter {m['rise_db']:+} dB vs first quarter, loudest point at {m['hit_s']} of {m['duration_s']} s")
        chk("audible_body", m["max_momentary_lufs"] is not None and m["max_momentary_lufs"] > -40,
            f"max momentary {m['max_momentary_lufs']} LUFS")
    return checks

# --------------------------------------------------------------------------------------------
# Waveforms + audition page
# --------------------------------------------------------------------------------------------
W, H = 720, 120


def waveform(path, png, dur, hit, onsets, scale="lin"):
    draws = []
    for t in onsets or []:
        draws.append(f"drawbox=x={int(t / dur * W)}:y=0:w=1:h={H}:color=0xffffff@0.22:t=fill")
    draws.append(f"drawbox=x={max(0, int(hit / dur * W) - 1)}:y=0:w=2:h={H}:color=0xff4d4d@1:t=fill")
    fc = (f"[0:a]aformat=channel_layouts=mono,showwavespic=s={W}x{H}:colors=0x7dd3fc:scale={scale}[w];"
          f"color=c=0x0f1216:s={W}x{H}[bg];[bg][w]overlay=format=auto," + ",".join(draws))
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", path, "-filter_complex", fc, "-frames:v", "1", png],
                   check=True)


def audition(lib):
    css = """body{font:14px/1.45 -apple-system,Inter,Segoe UI,Helvetica,Arial,sans-serif;margin:0;background:#0b0d10;color:#e6e9ee}
main{max-width:1100px;margin:0 auto;padding:16px}h1{font-size:20px;margin:8px 0 4px}h2{font-size:17px;margin:28px 0 6px;border-bottom:1px solid #2a3038;padding-bottom:4px}
h3{font-size:13px;text-transform:uppercase;letter-spacing:.06em;color:#9aa4b2;margin:18px 0 6px}.note{color:#9aa4b2;font-size:13px}
.row{display:grid;grid-template-columns:minmax(0,1fr);gap:6px;background:#141820;border:1px solid #232a33;border-radius:8px;padding:10px 12px;margin:8px 0}
.top{display:flex;flex-wrap:wrap;gap:8px;align-items:baseline}.id{font-weight:600;font-size:15px}.src{font-size:11px;padding:1px 6px;border-radius:9px;background:#24303d;color:#9cc7ff}
.tags span{display:inline-block;font-size:11px;background:#1f2630;color:#c8d0da;border-radius:4px;padding:1px 6px;margin:0 4px 2px 0}
.meas{font:12px ui-monospace,SFMono-Regular,Menlo,monospace;color:#b7c0cc}.desc{color:#c8d0da}
img{width:100%;max-width:720px;height:auto;border-radius:4px;display:block}audio{width:100%;max-width:720px}
button{font-size:12px;font-family:inherit;background:#24303d;color:#e6e9ee;border:1px solid #33404f;border-radius:5px;padding:3px 9px;cursor:pointer}
details{font-size:12px;color:#9aa4b2}"""
    out = ["<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>",
           "<title>Short-edit audio library</title><style>", css, "</style></head><body><main>",
           "<h1>Short-edit audio library</h1>",
           f"<p class=note>{sum(1 for e in lib if e['kind'] == 'music')} music cues (-18 LUFS integrated, true peak &le; -1 dBTP) and "
           f"{sum(1 for e in lib if e['kind'] == 'sfx')} SFX (lead silence &le; 20 ms, peak-normalised to -1 dBTP). "
           "Waveforms: red line = <code>hit_s</code>, faint lines = onsets; music drawn on a square-root scale, SFX linear. "
           "&ldquo;Play from hit&rdquo; starts 1.5 s (music) / 0 s (SFX) before the hit.</p>"]
    for kind, title in (("music", "Music"), ("sfx", "Sound effects")):
        out.append(f"<h2>{title}</h2>")
        groups = {}
        for e in lib:
            if e["kind"] == kind:
                groups.setdefault(e["tags"][0], []).append(e)
        for g in sorted(groups):
            out.append(f"<h3>{html.escape(g)}</h3>")
            for e in groups[g]:
                f = os.path.relpath(os.path.join(ROOT, e["file"]), HERE)
                pre = 1.5 if kind == "music" else 0.0
                meas = (f"{e['duration_s']:.2f} s &middot; {e['lufs']:.1f} LUFS &middot; TP {e['true_peak_db']:.2f} dBTP"
                        f" &middot; hit {e['hit_s']:.3f} s")
                if kind == "music":
                    meas += f" &middot; {len(e['onsets_s'])} onsets"
                out.append(
                    f"<div class=row id='{e['id']}'><div class=top><span class=id>{e['id']}</span><span class=src>{e['source']}</span>"
                    f"<span class=meas>{meas}</span></div>"
                    f"<div class=desc>{html.escape(e['description'])}</div>"
                    f"<div class=tags>{''.join(f'<span>{html.escape(t)}</span>' for t in e['tags'])}</div>"
                    f"<img src='waves/{e['id']}.png' alt='waveform of {e['id']}' loading=lazy>"
                    f"<audio controls preload=none src='{html.escape(f)}'></audio>"
                    f"<div><button data-t='{max(0.0, e['hit_s'] - pre):.3f}'>Play from hit</button></div>"
                    + (f"<details><summary>prompt</summary>{html.escape(e['prompt'])}</details>" if e.get("prompt") else "")
                    + "</div>")
    out.append("""</main><script>
document.querySelectorAll('button[data-t]').forEach(b=>b.addEventListener('click',()=>{
 document.querySelectorAll('audio').forEach(a=>a.pause());
 const a=b.closest('.row').querySelector('audio'); a.preload='auto';
 const go=()=>{a.currentTime=parseFloat(b.dataset.t);a.play();};
 if(a.readyState>=1) go(); else {a.addEventListener('loadedmetadata',go,{once:true}); a.load();}
}));
document.addEventListener('play',e=>{document.querySelectorAll('audio').forEach(a=>{if(a!==e.target)a.pause();});},true);
</script></body></html>""")
    with open(os.path.join(HERE, "audition.html"), "w") as f:
        f.write("\n".join(out))

# --------------------------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------------------------
def entries():
    """(kind, item, raw path) for everything we have a source for."""
    res = []
    for kind, items in (("music", SEED_MUSIC + GEN_MUSIC), ("sfx", SEED_SFX + GEN_SFX)):
        for d in items:
            p = raw_path(kind, d)
            if os.path.exists(p):
                res.append((kind, dict(d, source="seed:speed-scooter" if d.get("seed") else "elevenlabs"), p))
    return res


def build_one(kind, item, raw):
    ext = ".mp3" if kind == "music" else ".wav"
    out = os.path.join(HERE, kind, item["id"] + ext)
    extra = (process_music if kind == "music" else process_sfx)(raw, out)
    m = measure(out, kind, item.get("shape"))
    checks = gauntlet(kind, item, m, extra)
    waveform(out, os.path.join(HERE, "waves", item["id"] + ".png"), m["duration_s"], m["hit_s"], m.get("onsets_s"),
             "sqrt" if kind == "music" else "lin")
    e = dict(id=item["id"], kind=kind, file=os.path.relpath(out, ROOT), tags=item["tags"], description=item["description"])
    if item.get("prompt"):
        e["prompt"] = item["prompt"]
    e.update(duration_s=m["duration_s"], lufs=m["lufs"], true_peak_db=m["true_peak_db"], hit_s=m["hit_s"])
    if kind == "music":
        e.update(onsets_s=m["onsets_s"], onsets_db=m["onsets_db"])
    else:
        e.update(lead_silence_ms=m["lead_silence_ms"])
    e.update(source=item["source"])
    rep = dict(id=item["id"], kind=kind, raw=os.path.relpath(raw, ROOT), passed=all(c["ok"] for c in checks),
               checks=checks, processing=extra, measurements=m)
    return e, rep


def cmd_build():
    for d in ("music", "sfx", "waves"):
        os.makedirs(os.path.join(HERE, d), exist_ok=True)
    todo = entries()
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(lambda t: build_one(*t), todo))
    order = {i: n for n, i in enumerate([d["id"] for d in SEED_MUSIC + GEN_MUSIC + SEED_SFX + GEN_SFX])}
    results.sort(key=lambda r: order[r[0]["id"]])
    lib = [e for e, r in results if r["passed"]]
    reports = [r for _, r in results]
    keep = {e["file"] for e in lib}
    ids = {e["id"] for e in lib}
    for f in os.listdir(os.path.join(HERE, "waves")):
        if f[:-4] not in ids:
            os.remove(os.path.join(HERE, "waves", f))
    for kind in ("music", "sfx"):       # failed files are not left lying around as if they were library files
        for f in os.listdir(os.path.join(HERE, kind)):
            if os.path.join(REL, kind, f) not in keep:
                os.remove(os.path.join(HERE, kind, f))
    with open(os.path.join(HERE, "library.json"), "w") as f:
        json.dump(lib, f, indent=1)
    with open(os.path.join(HERE, "gauntlet_report.json"), "w") as f:
        json.dump(reports, f, indent=1)
    audition(lib)
    for r in reports:
        m = r["measurements"]
        bad = [c for c in r["checks"] if not c["ok"]]
        print(f"{'PASS' if r['passed'] else 'FAIL'} {r['kind']:5s} {r['id']:16s} {m['duration_s']:7.3f}s  I {m['lufs']:6.2f}  "
              f"TP {m['true_peak_db']:6.2f}  hit {m['hit_s']:7.3f}  "
              + (f"onsets {len(m['onsets_s']):3d}  GR {r['processing'].get('limiter_gr_db', 0):4.1f}" if r["kind"] == "music"
                 else f"lead {m['lead_silence_ms']:5.1f}ms")
              + ("" if not bad else "   <- " + "; ".join(f"{c['check']}: {c['detail']}" for c in bad)))
    print(f"{len(lib)}/{len(reports)} passed -> {os.path.join(REL, 'library.json')}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["credits", "gen", "build"])
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if a.cmd == "credits":
        print(json.dumps(credits()))
    elif a.cmd == "gen":
        cmd_gen(a.only, a.force)
    else:
        cmd_build()
