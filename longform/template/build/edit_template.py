"""STARTER edit list (copy to build/edit.py at stage 7 and replace every chapter). It is the sample list: two short chapters keyed to the synthetic word tables in build/sample/ and the synthetic footage index in
footage/example/. It exists so `build.py --dry` and the gates run offline on a fresh clone:

  cd films/<slug>   (or longform/template)
  FOOTAGE_LIB=footage/example EDIT=build/sample/edit_sample.py VO_DIR=build/sample PLAN_OUT=build/plan_sample.json python3 build/build.py --dry
  python3 build/repeats.py --plan build/plan_sample.json
  python3 build/pace.py --plan build/plan_sample.json
  python3 build/shotlist.py --plan build/plan_sample.json --out build/shotlist_sample.md

The schema is documented line by line in longform/examples/edit_example.py (the real 19-minute film's list)."""

G5, RDR, G6 = "g5", "rdr", "g6"
PILL = lambda *parts, game=None, x=192, y=912: {"type": "pill", "parts": list(parts), "game": game, "x": x, "y": y}
Q = lambda game, text, hl, outlet, by, date, x=192, y=560, width=1000, size=42: {"type": "quote", "game": game, "text": text, "hl": hl, "outlet": outlet, "by": by, "date": date, "x": x, "y": y, "width": width, "size": size}
LAB = lambda text, cls, x=192, y=880: {"type": "label", "text": text, "cls": cls, "x": x, "y": y, "stamp": True}

CH = {}

# ---- 00 the hook: thesis first ("Everyone says Vice City is Miami."), proofs, no card
CH["ch00"] = dict(
    card=None, vo_off=0.3, tail=2.0, cue=("cue_hook", 0.0),
    shots=[
        # "Everyone says Vice City is Miami." -> the game city, the other city wipes in on "Miami" (1.32 s in the word table)
        (-0.30, {"split2": {"a": G6, "b": G5, "clips": {G6: ("gta6-demo-001", 0.0, {"see": "Vice City: the skyline at night from the air"}),
                                                        G5: ("gta5-demo-004", 0.0, {"see": "is Miami: a real-looking skyline from the hills"})},
                            "wipeAt": 1.32 + 0.30 - 0.25, "wipeDur": 0.6}}),
        # "So I checked it, street by street, with the official footage." -> the sidewalk at street level (a player's raw capture)
        (2.61, "gta6-cap-003", {"see": "street by street: a sidewalk cafe on the strip, people talking"}),
        # "This strip is Ocean Drive."
        (6.95, "gta6-demo-002", {"see": "This strip is Ocean Drive: the neon Art Deco strip with sports cars"}),
        # "These bridges are the Overseas Highway."
        (9.10, "gta6-demo-003", {"speed": 0.9, "see": "These bridges are the Overseas Highway: the Keys bridges over turquoise water"}),
        # "And this swamp is the Everglades." + tail
        (11.84, "gta6-demo-004", {"speed": 0.8, "see": "this swamp is the Everglades: an airboat crossing the golden swamp"}),
    ],
    gfx=[
        (6.95, 8.90, LAB("OCEAN DRIVE", "a")),
        (2.61, 6.40, PILL("official footage", "Rockstar Games", game=G6)),
    ],
)

# ---- 01 a segment: POINT first, breakdown, TAKEAWAY with its side tag, chapter card
CH["ch01"] = dict(
    card={"num": 1, "a": "THE STRIP", "b": "OCEAN DRIVE"}, vo_off=3.1, tail=2.8, cue=None,
    shots=[
        # POINT "Segment one is the beach." -> the sand (shows through the card's window from 1.5 s)
        (0.00, "gta6-cap-002", {"see": "the beach: Jason on the sand by the lifeguard tower"}),
        # "Vice City's beach runs along a strip of Art Deco hotels."
        (2.17, "gta6-demo-005", {"see": "Vice City's beach runs along a strip: the beach crowd at noon"}),
        # "The real Ocean Drive does the same, a block from the sand." -> a license-free photo with a slow push
        (6.42, "build/sample/still_example.jpg", {"still": 1.08, "see": "The real Ocean Drive, a block from the sand: (placeholder still)"}),
        # "Rockstar's trailer shows that neon strip at night."
        (10.90, "gta6-cap-004", {"see": "that neon strip at night: the strip at night from the sidewalk"}),
        # TAKEAWAY "So the strip is real, and that's Florida's half." + breather with the capture's own game sound
        (14.37, "gta6-cap-001", {"nat": True, "see": "So the strip is real: Jason walking Ocean Drive toward the Art Deco hotels, game sound up"}),
    ],
    gfx=[
        (3.00, 17.50, {"type": "prog", "num": 1}),          # dropped automatically when the card is the ported one (its drum is the chip)
        (2.17, 5.90, PILL("Example outlet", "A. Writer", "Nov 2026", game=G6)),
        (10.90, 13.90, Q(G6, "An example quote, in the source's exact words.", "exact words", "Example outlet", "A. Writer", "Nov 2026")),
    ],
)
