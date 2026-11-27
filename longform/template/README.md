# Film project (film in code)

Copied to `films/<slug>/` by `longform/new_film.py`. The whole edit is data: an edit list keyed to voice-over word times → `build/build.py` → HyperFrames chapter compositions + `build/plan.json` → gates → per-chapter renders → one ffmpeg mix → master → gauntlet. Stage-by-stage commands: `longform/README.md`.

| File | Role |
|---|---|
| `BRIEF.md` (draft from the idea), `templates/{BRIEF,FACTS,SCRIPT}.md`, `CRITIC.md`, `IDEA.json` | direction, facts, script, critic brief |
| `tts.py`, `scribe_check.py`, `music_gen.py` | ElevenLabs voice (word timestamps), transcript check, music cues (keys via `lib/keys.py`) |
| `build/script2json.py`, `voice_all.py`, `vo_pace.py`, `sentences.py` | script → TTS text + lint; voice every chapter; even out wpm; print sentence times |
| `build/edit_template.py`, `build/sample/` | starter edit list; synthetic words + still for an offline dry run |
| `build/build.py` | cut footage (crop, 1080p, 30 fps, scene-snapped, retime, stills as push-ins), write compositions + `plan.json`; `--dry` = maths only |
| `build/repeats.py`, `pace.py`, `shotlist.py`, `plantime.py` | gates R3, R2, R4 (+ the credits list) |
| `build/scenes.py`, `clipcheck.py`, `flashscan.py` | cut snapping, orphan-frame checks |
| `build/proj.py`, `render_all.sh`, `assemble.py`, `round.py`, `motion_curve.py` | per-chapter render projects, render, concat + mux + master + evidence, motion energy |
| `build/mix.py`, `levels.py`, `sfx_make.py` | four-bus mix with stems, level gate R5, synthesised SFX |
| `build/merge_groups.py`, `build/RELIST-BRIEF.md` | parallel chapter-group agents |
| `assets/kit/film.{js,css}` | DOM objects: chip, pill, ntag, quote, label, prog, card, split2, split3, tiles, focus, slider, report, tally, title |
| `compositions/{card,focus,lineage,report,slider,tiles}.html` | gauntlet-passed Three.js objects mounted over chapters (`PORTED` in build.py) |

Offline check: `FOOTAGE_LIB=footage/example EDIT=build/sample/edit_sample.py VO_DIR=build/sample PLAN_OUT=build/plan_sample.json python3 build/build.py --dry`, then `repeats.py` (with the same FOOTAGE_LIB), `pace.py`, `shotlist.py` with `--plan build/plan_sample.json`. Rendering needs Node + `npx hyperframes@0.9.72` and the Oswald font (OFL). The kit's game colours and the `GAMES` map in `film.js` (g5/rdr/g6) are the GTA films'; change them for another comparison.
