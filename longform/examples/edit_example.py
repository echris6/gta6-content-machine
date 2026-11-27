"""The r14 edit list, chapter by chapter, keyed to the r14n voice (assets/vo/r14n/chNN.words.json). Same schema as edit.py:
shots (vo_t, shot_id, opts) run until the next shot event; splits are shot events too; graphics are (vo_from, vo_to, {type...}).
r14 opts on every footage slot (the reviewer's direction, BRIEF-r14.md): see (the VO words the picture shows), speed (0.6-1.0 retime),
still (zoom; the shot string is an image), nat (keep the clip's own sound; raw gameplay captures only), callback (deliberate reuse),
todo (a slot still on a library stand-in: the capture to source, as a search phrase). Rules: one clip one use (build/repeats.py),
ASL >= 4 s and holds >= 2 s (build/pace.py), every slot has `see` (build/shotlist.py).
r14 tally gfx keys (film.js): sides="rrrrrrrrrrpppg" colours each lit token by its half (r Red Dead oxblood, g GTA 5 green,
p rebuilt-for-Leonida pink); at=[t per token, s from the gfx start] lands the ten, the three and the one on their own words.
Build: EDIT=edit_r14 VO_DIR=assets/vo/r14n /usr/bin/python3 build/build.py --dry && build/repeats.py && build/pace.py && build/shotlist.py"""

G5, RDR, G6 = "g5", "rdr", "g6"
PILL = lambda *parts, game=None, x=192, y=912: {"type": "pill", "parts": list(parts), "game": game, "x": x, "y": y}
Q = lambda game, text, hl, outlet, by, date, x=192, y=560, width=1000, size=42: {"type": "quote", "game": game, "text": text, "hl": hl, "outlet": outlet, "by": by, "date": date, "x": x, "y": y, "width": width, "size": size}
LAB = lambda text, cls, x=192, y=880: {"type": "label", "text": text, "cls": cls, "x": x, "y": y, "stamp": True}

CH = {}

# ---------------------------------------------------------------- 00 the hook (~0:44 VO): the thesis first, the count by 0:11
CH["ch00"] = dict(
    card=None, vo_off=0.3, tail=2.5, cue=("cue_a_hook", 0.0),
    shots=[
        # "GTA Six is half Red Dead Two and half GTA Five: Red Dead's systems, inside GTA Five's world." -> the three games side by
        # side from frame 0 (RDR2 left, GTA V right, GTA VI centre), each walking/driving through its own world; GTA VI takes the frame on "world".
        (-0.30, {"split3": {"clips": {G5: ("gta5-gp-091", 0.0, {"see": "half GTA Five: Franklin advancing on a burning Los Santos compound"}),
                                      RDR: ("rdr2-gp1-013", 0.0, {"see": "half Red Dead Two: Arthur walking a Valentine street"}),
                                      G6: ("gta6-t2-008", 0.0, {"see": "GTA Six: Jason driving through Leonida"})},
                            "focus": {G5: 960, RDR: 960, G6: 960}, "exit": G6}}),
        # "Line the three games up and you can trace fourteen systems that made the trip." -> the board is the three games lined up; the tally lights on "fourteen"
        (8.67, {"lineage": {"mode": "years"}}),
        # "Take your car." -> Jason at the open pickup bed, LOADOUT prompt (GTA Tutorial Crib capture; GTA 6's trunk is a menu grid, so the bed is the literal picture)
        (14.11, "gta6-trunk-longarm-003", {"see": "take your car: Jason at his open pickup bed, the LOADOUT prompt on screen"}),
        # "Three different reviewers wrote the same line… in GTA Six, it's your horse." -> the couple carrying bags wipes to Arthur leading his horse on "horse"
        (18.50, {"split2": {"a": G6, "b": RDR, "clips": {G6: ("gta6-t2-013", 0.0, {"speed": 0.7, "see": "in GTA Six: Jason and Lucia leaving a store with shopping bags for the car"}),
                                                          RDR: ("rdr2-gp1-054", 0.0, {"see": "it's your horse: Arthur leading his horse"})},
                            "wipeAt": 22.15 - 18.50 - 0.25, "wipeDur": 0.6}}),
        # "That's no accident. Rockstar says it couldn't rework GTA Five's world underneath." -> GTA 5's police on a wet downtown street; Nelson's quote
        (23.34, "gta5-ps4ann-022", {"see": "couldn't rework GTA Five's world: a police car on a wet downtown street"}),
        # "So it rebuilt that world in Red Dead Two, and by twenty fifteen it was already planning to carry it into GTA." -> a Red Dead town street in a wanted gunfight
        (28.44, "rdr2-gp1-114", {"see": "rebuilt that world in Red Dead Two: a wanted gunfight on a frontier town street"}),
        # "Thirteen years after GTA Five, GTA Six is here." -> the highway toward the Vice City towers (slowed to the sentence)
        (36.24, "gta6-t2-011", {"speed": 0.8, "see": "GTA Six is here: highway traffic toward the Vice City towers"}),
        # "We'll start with the systems you'll notice in your first hour." + 2.5 s breather -> a raw first-hour walk up Ocean Drive, its own game sound (Sixth City capture)
        (41.00, "gta6-ocean-walk-019", {"nat": True, "see": "the systems you'll notice in your first hour: Jason walking Ocean Drive toward the Art Deco hotels, game sound up"}),
    ],
    gfx=[
        (10.60, 14.00, {"type": "tally", "of": 14, "lit": 14, "litAt": 11.06 - 10.60, "step": 0.09, "y": 880}),
        (15.67, 18.35, PILL("IGN", "Luke Reilly", "Nov 2026", game=G6, y=780)),        # the three pills clear before the split cuts in at 18.50
        (15.95, 18.35, PILL("TechRadar", "Rob Dwiar", "Nov 2026", game=G6, y=846)),
        (16.25, 18.35, PILL("Shacknews", "Bill Lavoy", "Nov 2026", game=G6, y=912)),
        (24.72, 28.30, {"type": "ntag", "n1": "Rob Nelson", "n2": "Co-studio head, Rockstar North", "x": 192, "y": 860}),
        (25.50, 28.30, Q(G5, "You couldn't tear it apart and get in there and rework the traffic system or the law system.", "couldn't tear it apart", "Edge", "Simon Parkin", "Oct 2026")),
        (32.08, 35.80, LAB("2015 · IN PRODUCTION", "a")),
    ],
)

# ===== group a (5 chapters)
# ---------------------------------------------------------------- 01 the horse becomes the car (~1:21 VO): what you carry rides in the car
CH["ch01"] = dict(
    card={"num": 1, "a": "THE HORSE", "b": "THE CAR"}, vo_off=3.1, tail=2.8, cue=("cue_b_drive", 0.0),
    shots=[
        # POINT "System one is what you carry. In GTA Six you only carry what fits on your body." -> Jason at his pickup's tailgate, the trunk opening (GTA MARINE capture)
        (0.00, "gta6-trunk-marine-001", {"see": "what you carry: Jason at his pickup's tailgate with the OPEN prompt, the trunk opening"}),
        # "The rest rides in your car, the way Arthur's rode on his horse." -> the car wipes to the horse on "Arthur's"
        (5.83, {"split2": {"a": G6, "b": RDR, "clips": {G6: ("gta6-outfit-car-001", 0.0, {"see": "rides in your car: Jason walking past his muscle car in the yard"}),
                                                         RDR: ("rdr2-t2-006", 0.0, {"speed": 0.85, "see": "the way Arthur's rode on his horse: Arthur riding down a muddy frontier street"})},
                           "wipeAt": 8.03 - 5.83 - 0.25, "wipeDur": 0.6}}),
        # "In Red Dead Two, Arthur could only carry what a cowboy could reasonably strap to his body."
        (9.89, "rdr2-t3-002", {"speed": 0.82, "see": "Arthur could only carry what a cowboy could reasonably strap to his body: the gang walking out, Arthur leading"}),
        # "A handgun or two, and a long gun across his back."
        (15.56, "rdr2-gp1-056", {"see": "A handgun or two: Arthur's hand drawing a revolver from the holster"}),
        # "The rest of his guns rode on his horse."
        (19.72, "rdr2-gp1-079", {"see": "The rest of his guns rode on his horse: Arthur at his horse's saddle"}),
        # "GTA Five never cared. You could produce a shotgun in front of anyone, and nobody would react unless you aimed it at them."
        (22.48, "gta5-gp-115", {"speed": 0.95, "see": "GTA Five never cared. You could produce a shotgun in front of anyone: a GTA 5 gunman walking in with his rifle up"}),
        (27.05, "gta5-gun-peds-005", {"off": 2.5, "see": "nobody would react unless you aimed it at them: Michael with an assault rifle out beside a man on his phone and a woman walking past; nobody reacts"}),
        # "Nelson says that was already showing its age."
        (30.16, "gta5-mft-028", {"see": "Nelson says that was already showing its age: Michael on the therapist's couch"}),
        # "GTA Six ends the bottomless pockets."
        (33.44, "gta6-launch-028", {"speed": 0.85, "see": "GTA Six ends the bottomless pockets: a GTA 6 gunman with one pistol in hand"}),
        # "You carry two concealed handguns and two long guns, and the long guns are visible, on your back or in your hands."
        (36.73, "gta6-rifle-back-001", {"off": 1.5, "see": "You carry two concealed handguns and two long guns: Jason crossing a yard with a rifle slung on his back, then the weapon wheel, two handgun slots and the long guns"}),
        (41.49, "gta6-dock-rifle-003", {"see": "the long guns are visible, on your back: Jason walking a Keys dock with a rifle slung across his back, a woman coming his way"}),
        # "Everything else you buy? Rockstar says it's always waiting in the back of your personal vehicle." -> the OPEN prompt on the trunk, the trunk opening (JustBOZ capture)
        (46.33, "gta6-trunk-boz-014", {"see": "Everything else you buy? always waiting in the back of your personal vehicle: the OPEN prompt on the trunk, then the open trunk at night"}),
        # "Your trunk keeps your rifles, your stash bags, and up to five outfits." -> the trunk items grid listing the stored outfits (GuideZone capture)
        (51.30, "gta6-outfit-car-007", {"see": "Your trunk keeps your rifles, your stash bags, and up to five outfits: the trunk items grid listing the stored outfits"}),
        # "TechRadar's reviewer even kept hunting kills back there, to sell later."
        (55.25, "gta6-deer-scope-041", {"off": 2.0, "see": "TechRadar's reviewer even kept hunting kills back there, to sell later: the OPEN prompt on the pickup's tailgate, Stow Whitetail Doe, the deer carcass heaved into the back"}),
        # "IGN, TechRadar and Shacknews all reached for the same comparison. Your car is your horse." -> the car wipes to the horse on "horse"
        (59.93, {"split2": {"a": G6, "b": RDR, "clips": {G6: ("gta6-outfit-boz-007", 0.0, {"see": "IGN, TechRadar and Shacknews all reached for the same comparison. Your car: Jason walking up to his yellow pickup"}),
                                                          RDR: ("rdr2-gp2-047", 0.0, {"see": "is your horse: a rider through the moonlit forest"})},
                            "wipeAt": 66.29 - 59.93 - 0.25, "wipeDur": 0.6}}),
        # "And people notice what you carry. Edge puts it simply: slung over your back is one thing. Carried in your hands is another." -> a raw walk past Ocean Drive pedestrians (Sixth City capture, the 002-015 take)
        (67.33, "gta6-gun-plaza-024", {"off": 0.3, "see": "people notice what you carry. Carried in your hands is another: Jason crossing a downtown plaza with a pistol in hand; the women ahead see it, back off and scatter"}),
        # TAKEAWAY "So the trunk is the saddlebag, and the street can see what's on your back." + "That's Red Dead's half." + breather
        (74.66, "gta6-trunk-shotgun-009", {"off": 2.73, "speed": 0.95, "see": "So the trunk is the saddlebag, and the street can see what's on your back: Jason pulls the shotgun out of his El Camino's open bed and slings it on his back on the street, LOADOUT / CLOSE prompts"}),
        (78.81, "gta6-dock-rifle-004", {"off": 1.0, "nat": True, "see": "and the street can see what's on your back. That's Red Dead's half: a woman walks up and squares up to Jason on the dock, his rifle slung on his back; the dock's own sound"}),
    ],
    gfx=[
        (3.00, 83.40, {"type": "prog", "num": 1}),
        (10.11, 15.40, PILL("GamesRadar+", "Connor Sheridan", "2018", game=RDR)),
        (30.16, 33.30, PILL("Edge", "Rob Nelson, Rockstar North", "Oct 2026", game=G5)),
        (33.44, 36.60, PILL("Shacknews · IGN reviews", "Nov 2026", game=G6)),
        (41.49, 46.20, Q(G6, "You can carry two long guns and they will be visible on your back and in your hand.", "visible on your back", "GamesRadar+", "Rob Nelson, quoted", "Sep 2026", y=520)),
        (48.33, 51.20, Q(G6, "All your weapons that you've purchased will always be available in the back of your personal vehicle.", "back of your personal vehicle", "IGN", "Rob Nelson, interview", "Oct 2026", y=520)),
        (53.72, 55.20, LAB("5 OUTFITS", "b", x=1300)),
        (55.25, 59.80, PILL("TechRadar", "Rob Dwiar", "Nov 2026", game=G6)),
        (59.93, 65.00, PILL("IGN", "Luke Reilly", "Nov 2026", game=G6, y=780)),
        (60.65, 65.00, PILL("TechRadar", "Rob Dwiar", "Nov 2026", game=G6, y=846)),
        (61.59, 65.00, PILL("Shacknews", "Bill Lavoy", "Nov 2026", game=G6, y=912)),
        (69.24, 74.50, PILL("Edge", "Simon Parkin", "Oct 2026", game=G6)),
    ],
)

# ---------------------------------------------------------------- 02 witnesses become the police report (~1:12 VO): a crime has to be seen
CH["ch02"] = dict(
    card={"num": 2, "a": "WITNESSES", "v": "BECOME", "b": "THE POLICE REPORT"}, vo_off=3.1, tail=2.8, cue=None,
    shots=[
        # POINT "System two is how the police find you."
        (0.00, "gta6-chase-night-009", {"off": 4.8, "see": "how the police find you: police cruisers ramming and boxing in the fleeing pickup under a night overpass"}),
        # "In GTA Six a crime has to be seen before anyone comes, and that rule came straight from Red Dead Two." -> bystanders outside a Vice City store (How to Everything capture)
        (4.74, "gta6-barber-witness-004", {"off": 0.3, "see": "a crime has to be seen before anyone comes: the barbershop owner who saw Jason on the phone to the police, 'Police? Yes, please come quick'"}),
        # "In GTA Five, once a crime crossed a line, the police just knew."
        (8.97, "gta5-gp-069", {"speed": 0.7, "see": "In GTA Five, once a crime crossed a line, the police just knew: GTA 5 police cars already on the pickup across the desert"}),
        # "IGN's review describes them making a magical beeline towards you."
        (13.44, "gta5-gtao-sabotage-009", {"speed": 0.9, "see": "IGN's review describes them making: a GTA 5 police cruiser's door, lights on"}),
        (16.00, "gta5-gtao-kortz-015", {"speed": 0.85, "see": "a magical beeline towards you: a supercar fleeing GTA 5 police out of the tunnel"}),
        # "Red Dead Two changed the rule. If you committed a crime, it was witnesses who reported it to the law."
        (18.33, "rdr2-gp1-061", {"see": "Red Dead Two changed the rule. it was witnesses who reported it to the law: the witness alert as Arthur pins a man down"}),
        # "GTA Six keeps that rule. Rockstar says a crime has to be witnessed, or set off an alarm, before the police hear about it."
        (24.12, "gta6-t2-014", {"speed": 0.9, "see": "GTA Six keeps that rule. a crime has to be witnessed before the police hear about it: a police car passing on the mural street, seen from the car"}),
        (28.84, "gta6-ps5feat-017", {"speed": 0.6, "see": "or set off an alarm: a liquor store holdup at the counter"}),
        # "But it adds something new: a description. What you were wearing."
        (31.99, "gta6-outfit-boz-001", {"see": "But it adds something new: a description. What you were wearing: Jason in his grey shirt walking a Keys lane"}),
        # "Whether a camera caught you. What weapon you were carrying." -> the store aisles under the ceiling cameras
        (36.65, "gta6-store-cams-007", {"see": "Whether a camera caught you. What weapon you were carrying: the store aisles under the ceiling cameras"}),
        # "According to Edge, those details sit as icons at the top of your screen: the police report you're trying to outrun." (the report object docks over it)
        (40.34, "gta6-chase-alley-021", {"off": 3.5, "see": "those details sit as icons at the top of your screen: the getaway car across Vice City streets, the wanted stars and the red report icons (person, outfit, face, car) top right"}),
        (45.06, "gta6-launch-021", {"speed": 0.65, "see": "the police report you're trying to outrun: a cruiser sliding onto Ocean Drive"}),
        # "TechRadar found that camera footage stored on site has to be destroyed, by you." -> the store's back security office
        (47.91, "gta6-store-cams-010", {"see": "camera footage stored on site has to be destroyed, by you: Jason in the store's back security office at the camera monitor"}),
        # "And just as a mask or a change of clothes could save you in Red Dead, GTA Six lets you shake the heat."
        (53.51, "rdr2-gp2-024", {"speed": 0.95, "see": "a mask or a change of clothes could save you in Red Dead: the masked gang storming the bank"}),
        # "GTA Six lets you shake the heat. Buy and wear a new outfit, and Nelson says the heat comes off." -> the wardrobe screen (GuideZone capture)
        (56.90, "gta6-outfit-car-003", {"see": "GTA Six lets you shake the heat. Buy and wear a new outfit, and the heat comes off: the wardrobe screen, picking a new outfit"}),
        # "The police also know you're a couple, so splitting up helps too."
        (62.75, "gta6-t2-018", {"speed": 0.9, "see": "The police also know you're a couple, so splitting up helps too: Lucia walking out through the gate alone"}),
        # TAKEAWAY "So you're not outrunning a radar anymore, you're outrunning a description." + "That's Red Dead's half, with a file on you." + breather
        (65.70, "gta6-chase-night-018", {"off": 0.3, "see": "you're not outrunning a radar anymore, you're outrunning a description: the wanted man escaping in a stolen police cruiser, stars and report icons top right"}),
        (69.27, "gta6-chase-night-028", {"off": 2.0, "nat": True, "see": "That's Red Dead's half, with a file on you: the stolen cruiser on the night highway as the police radio asks, 'Anyone got suspect vehicle in sight? ... No visual'"}),
    ],
    gfx=[
        (3.00, 74.90, {"type": "prog", "num": 2}),
        (14.73, 18.20, Q(G5, "magically make a beeline towards you", "beeline towards you", "IGN", "Luke Reilly, on GTA 5's police", "Nov 2026", y=600, width=820, size=44)),
        (21.56, 23.60, LAB("WITNESS", "a", x=1240, y=200)),
        (26.40, 28.70, PILL("IGN", "Rob Nelson, Rockstar North", "Oct 2026", game=G6)),
        (33.50, 47.30, {"type": "report", "icons": [{"kind": "outfit", "label": "OUTFIT", "at": 35.25 - 33.50}, {"kind": "camera", "label": "CAMERA", "at": 36.65 - 33.50}, {"kind": "weapon", "label": "WEAPON", "at": 38.36 - 33.50}], "dockAt": 42.87 - 33.50, "dockLabel": "THE POLICE REPORT", "y": 400}),
        (40.34, 47.30, PILL("Edge", "Simon Parkin", "Oct 2026", game=G6)),
        (47.91, 53.40, PILL("TechRadar", "Rob Dwiar", "Nov 2026", game=G6)),
        (59.35, 62.70, PILL("Edge", "Rob Nelson, Rockstar North", "Oct 2026", game=G6)),
    ],
)

# ---------------------------------------------------------------- 03 greet and antagonize (~1:19 VO): the button that came back from Red Dead 2
CH["ch03"] = dict(
    card={"num": 3, "a": "GREET", "v": "AND", "b": "ANTAGONIZE"}, vo_off=3.1, tail=2.8, cue=("cue_c_people", 0.0),
    shots=[
        # POINT "System three is how you talk to strangers."
        (0.00, "gta6-greet-lucia-001", {"off": 1.5, "see": "how you talk to strangers: Lucia walking up to a woman on a bus-stop bench, Greet / Taunt prompts on screen"}),
        # "In GTA Six you can greet or antagonize anyone you meet, and Rockstar says that button came back from Red Dead Two."
        (4.87, "gta6-greet-lucia-006", {"off": 3.0, "see": "you can greet or antagonize anyone you meet: Lucia provoking a woman at a crosswalk at dusk, Defuse / Provoke prompts on screen, the woman waving her arms back"}),
        # "For most of Rockstar's history, the left trigger did one thing: it aimed your gun."
        (11.64, "gta5-gp-048", {"speed": 0.85, "see": "the left trigger did one thing: GTA 5's sniper crosshair settling on a window"}),
        (15.44, "gta5-nextgen20-027", {"speed": 0.6, "see": "it aimed your gun: a shotgun levelled from a GTA 5 convertible"}),
        # "Nelson calls those old interactions very simple."
        (17.89, "gta5-gp-090", {"speed": 0.85, "see": "Nelson calls those old interactions very simple: Trevor and Maude at a table, GTA 5's old conversation"}),
        # "Red Dead Two changed that button. With your gun holstered, holding it let you greet a stranger, or antagonize them." (Petko capture)
        (21.60, "rdr2-greet-bayou-003", {"see": "Red Dead Two changed that button. With your gun holstered, holding it let you: the greet / antagonize menu as the rider trots up"}),
        (25.50, "rdr2-greet-bayou-006", {"see": "greet a stranger, or antagonize them: the ANTAGONIZE prompt as the rider rides up the trail"}),
        # "Bloomberg's Jason Schreier says it began as a prototype by Rockstar's head of animation, Mark Tennant, way back in twenty fourteen or twenty fifteen."
        (28.71, "rdr2-reveal-014", {"see": "it began as a prototype by Rockstar's head of animation: the Red Dead 2 reveal trailer's posse"}),
        (33.97, "rdr2-reveal-013", {"see": "Mark Tennant, way back in twenty fourteen or twenty fifteen: the reveal trailer's gunman before the fire"}),
        # "Stand too close to a group, and they'll notice you eavesdropping."
        (37.99, "gta6-picnic-group-002", {"off": 0.5, "see": "Stand too close to a group, and they'll notice you eavesdropping: Jason standing over a group at a picnic table; they look up at him"}),
        # "Follow someone too long, and they might get aggressive, or just try to get away."
        (40.65, "gta6-beach-women-002", {"off": 0.9, "see": "Follow someone too long, and they might get aggressive: two women on the beach get up and turn on Jason, 'You can't be here! Get out!'"}),
        # "In previous GTA games, Nelson says, you were a bit all-powerful."
        (44.87, "gta5-mft-065", {"speed": 0.95, "see": "In previous GTA games, you were a bit all-powerful: Franklin and a gunman firing into the dark"}),
        # "Apart from the police, everyone ran in terror."
        (49.12, "gta5-gp-113", {"speed": 0.9, "see": "everyone ran in terror: GTA 5 bystanders panicking in a store"}),
        # "This world is not like that. Some passers-by will decide to take you out themselves."
        (51.90, "gta6-gun-women-003", {"off": 5.5, "see": "Some passers-by will decide to take you out themselves: two women outside a Keys store draw pistols and aim them at the player"}),
        # "To build those people, Rockstar set up an entire team in Los Angeles just to write what they say."
        (56.79, "gta6-t2-005", {"speed": 0.93, "see": "an entire team in Los Angeles just to write what they say: an old-timer talking beside his pickup"}),
        # "And it art-directed every one of them: around six hundred thousand animations."
        (62.17, "gta6-t2-012", {"speed": 0.6, "see": "it art-directed every one of them: around six hundred thousand animations: a beach-gym regular pressing a barbell"}),
        # "According to the New York Times, that's double Red Dead Two, and more than ten times GTA Five." -> the three crowds side by side under the tiles
        (66.86, {"split3": {"clips": {G5: ("gta5-ps4ann-018", 0.0, {"speed": 0.72, "see": "more than ten times GTA Five: a GTA 5 gang gathered on a night street"}),
                                      RDR: ("rdr2-gp1-044", 0.0, {"speed": 0.8, "see": "double Red Dead Two: men seated around the fire in the camp haze"}),
                                      G6: ("gta6-t2-038", 0.0, {"see": "According to the New York Times: a Vice City man running past a burning motel"})},
                            "focus": {G5: 960, RDR: 960, G6: 960}, "exit": None}}),
        # TAKEAWAY "So the crowd is Red Dead's half: a street that answers back, with ten times the animation GTA Five had." + breather
        (72.39, "gta6-t2-035", {"see": "So the crowd is Red Dead's half: a street that answers back: a Vice City local squaring up to the man in front of him"}),
        (76.14, "gta6-greet-jason-004", {"off": 0.95, "nat": True, "see": "a street that answers back, with ten times the animation GTA Five had: the old man Jason taunted turns, walks up and argues back face to face, the street's own sound"}),
    ],
    gfx=[
        (3.00, 82.00, {"type": "prog", "num": 3}),
        (7.71, 11.50, Q(G6, "The NPC interaction system is one that is returning and evolved from Red Dead Redemption 2.", "returning and evolved from Red Dead Redemption 2", "IGN", "Rob Nelson, interview", "Oct 2026", y=540)),
        (17.89, 21.50, PILL("IGN", "Rob Nelson, Rockstar North", "Oct 2026", game=G5)),
        (24.17, 28.60, LAB("HOLD L2 · GREET / ANTAGONIZE", "a")),
        (28.71, 37.90, PILL("GamesRadar+, reporting Bloomberg's Jason Schreier", "Oct 2026", game=RDR)),
        (47.55, 51.80, Q(G5, "In previous GTA games, you were a bit all-powerful.", "a bit all-powerful", "Edge", "Rob Nelson, Rockstar North", "Oct 2026", y=620, width=900, size=44)),
        (56.79, 62.00, PILL("Edge", "Simon Parkin", "Oct 2026", game=G6)),
        (66.86, 72.30, {"type": "tiles", "y": 300, "gap": 190, "rows": [
            {"game": G5, "label": "55,000", "count": 1, "at": 70.99 - 66.86, "step": 0.1},
            {"game": RDR, "label": "≈300,000", "count": 5.5, "at": 68.72 - 66.86, "step": 0.08},
            {"game": G6, "label": "≈600,000", "count": 11, "at": 0.30, "step": 0.06}]}),
        (66.86, 72.30, PILL("The New York Times, via TechRadar", "animations per game", game=G6)),
    ],
)

# ---------------------------------------------------------------- 04 eagle eye becomes focus (~0:38 VO): two powers, one button
CH["ch04"] = dict(
    card={"num": 4, "a": "EAGLE EYE", "b": "FOCUS"}, vo_off=3.1, tail=2.8, cue=None,
    shots=[
        # POINT "System four is Focus, GTA Six's special way of seeing. Rockstar says it's Red Dead's" -> Focus engaged at the dock, a glow marking the object in the water (Games & Apps Tutorials capture)
        (0.00, "gta6-focus-dock-006", {"see": "System four is Focus, GTA Six's special way of seeing: Jason at the dock using Focus, a glow marking the object in the water"}),
        # "Red Dead's Eagle Eye and Dead Eye folded into one button."
        (6.19, "rdr2-gp1-102", {"speed": 0.9, "see": "Red Dead's Eagle Eye and Dead Eye folded into one button: Arthur meeting a photographer's tripod camera in the mountains"}),
        # "Red Dead Two gave Arthur two special ways of seeing."
        (10.92, "rdr2-gp2-086", {"speed": 0.95, "see": "Red Dead Two gave Arthur two special ways of seeing: first-person down Arthur's rifle in the sunlit forest"}),
        # "Eagle Eye, and Dead Eye." -> Dead Eye's sepia slow-motion (Mr.J capture)
        (15.24, "rdr2-dead-eye-003", {"see": "Eagle Eye, and Dead Eye: Arthur's Dead Eye, the sepia slow-motion"}),
        # "Nelson calls Focus very similar to Eagle Eye." -> the official gameplay video's Eagle Eye tracking
        (17.69, "rdr2-gp1-097", {"speed": 0.6, "see": "Nelson calls Focus very similar to Eagle Eye: Arthur crouched, tracking a trail at night in Eagle Eye"}),
        # "You use it to locate what you're looking for on the map, and certainly cops."
        (20.45, "gta6-focus-camp-004", {"off": 0.2, "see": "You use it to locate what you're looking for: Focus drains the camp to blue-grey and lights the enemies up red"}),
        # "IGN says its slow-motion side works like Red Dead's Dead Eye." -> Dead Eye through the night scope (Jatin Negi capture)
        (25.06, "gta6-shootout-6star-003", {"off": 3.85, "see": "its slow-motion side works like Red Dead's Dead Eye: Lucia triggers Focus aiming at the police helicopter, the screen drains purple-grey and time slows as she fires, the Focus bar draining"}),
        # "GamesRadar says it borrows from Eagle Eye, and from Max Payne's bullet time."
        (29.14, "gta6-ps5feat-004", {"see": "it borrows from Eagle Eye, and from Max Payne's bullet time: a street shootout with the police truck", "todo": "GTA 6 capture: Focus bullet time"}),
        # TAKEAWAY "So two Red Dead powers became one GTA button." -> the focus object (two coins, one button) over a quiet dock
        (33.28, "gta6-t2-025", {"speed": 0.6, "see": "So two Red Dead powers became one GTA button: a dock under the sunset"}),
        # "That's Red Dead's half." + breather
        (36.48, "gta6-launch-002", {"speed": 0.9, "see": "That's Red Dead's half: the Welcome to The Keys roadside sign", "todo": "GTA 6 capture: Focus releasing, with game sound for the breather"}),
    ],
    gfx=[
        (3.00, 41.00, {"type": "prog", "num": 4}),
        (1.18, 5.00, LAB("FOCUS", "b")),
        (16.41, 17.60, LAB("DEAD EYE", "a")),
        (17.69, 19.50, LAB("EAGLE EYE", "a")),
        (20.45, 24.90, Q(G6, "Focus is very similar to 'Eagle Eye' in Red Dead Redemption 2.", "very similar to 'Eagle Eye'", "IGN", "Rob Nelson, interview", "Oct 2026", y=560, width=960, size=44)),
        (25.06, 29.00, PILL("IGN", "Luke Reilly", "Nov 2026", game=G6)),
        (29.14, 33.10, PILL("GamesRadar+", "Josh West", "Nov 2026", game=G6)),
        (33.28, 36.40, {"type": "focus", "t1": 33.58 - 33.28, "t2": 33.96 - 33.28, "t3": 34.72 - 33.28, "t4": 35.16 - 33.28, "y": 380}),
    ],
)

# ---------------------------------------------------------------- 05 honor becomes the criminal profile (~1:11 VO): how the game judges you
CH["ch05"] = dict(
    card={"num": 5, "a": "HONOR", "b": "THE CRIMINAL PROFILE"}, vo_off=3.1, tail=2.8, cue=None,
    shots=[
        # POINT "System five is how the game judges you. GTA Six has no honor meter, but its Criminal Profile does the same job." -> the Jason & Lucia screen, then the Criminal Profile page (The Breakdown capture; window before the channel overlay)
        (0.00, "gta6-profile-bd-003", {"off": 2.6, "see": "how the game judges you. GTA Six has no honor meter, but its Criminal Profile: the pause menu's Jason and Lucia screen, then the Criminal Profile page"}),
        (5.06, "gta6-dock-rifle-006", {"off": 5.2, "see": "its Criminal Profile does the same job: a witness with her phone up, then the Criminal Profile notice: violent behaviour counts toward a psycho profile"}),
        # "Reviewers trace it straight to Red Dead Two."
        (7.57, "rdr2-gp2-050", {"see": "Reviewers trace it straight to Red Dead Two: Arthur by a wagon in a frontier town at sunset"}),
        # "Red Dead Two kept score. Its honor system tracked how you treated the strangers you met, and your reputation could walk into a town before you did."
        (10.86, "rdr2-greet-honor-003", {"off": 3.7, "see": "Its honor system tracked how you treated the strangers you met: Arthur greeting passers-by on a Saint Denis street, Greet / Antagonize prompts on screen"}),
        (14.31, "rdr2-gp1-064", {"speed": 0.95, "see": "your reputation could walk into a town before you did: Arthur riding down a muddy town street"}),
        # "It even changed Arthur's last words to John."
        (18.37, "rdr2-gp2-081", {"see": "It even changed Arthur's last words to John: Arthur reading a letter by the fence under the moon"}),
        # "High honor, and Arthur tells him to get out of there." / "Low honor: Don't be an idiot."
        (21.16, "rdr2-last-words-001", {"off": 3.4, "see": "High honor, and Arthur tells him to get out of there: the ending on the mountain, Arthur telling John 'Go... now'"}),
        (23.94, "rdr2-gp1-066", {"see": "Low honor: \"Don't be an idiot.\" Arthur facing a man in the misty peaks (mood: the game's own low-honor subtitles read differently, so the line is shown as Nelson's quote, not over the scene)"}),
        # "Rockstar calls its system the Criminal Profile, and Nelson says it's different from honor." -> the slider flips honor to profile over a quiet moment
        (26.99, "gta6-t2-052", {"speed": 0.65, "see": "Rockstar calls its system the Criminal Profile, and Nelson says it's different from honor: a couple embracing in a dim bedroom"}),
        # "There isn't a right or wrong way to play."
        (32.13, "gta6-launch-003", {"see": "There isn't a right or wrong way to play: Jason polishing a boat hull at the yard"}),
        # "But consistent actions change how the world reacts to you, and how the story plays out."
        (34.76, "gta6-trunk-boz-006", {"speed": 0.9, "see": "consistent actions change how the world reacts to you, and how the story plays out: the pause menu's map and progress tabs"}),
        # "Reviewers found it runs from Professional, if you keep things restrained and non-lethal, all the way to Irredeemable." -> the slider slides to Irredeemable on "all the way"
        (40.63, "gta6-t2-036", {"speed": 0.78, "see": "it runs from Professional, if you keep things restrained and non-lethal: a Vice City cop in the station's green room"}),
        (45.18, "gta6-profile-help-005", {"off": 5.84, "see": "all the way to Irredeemable: the Help page's Criminal Profile list, the highlight running Hardened, Violent, Psycho, Irredeemable"}),
        # "you're basically Trevor. There's no coming back from that."
        (49.75, "gta5-mft-076", {"speed": 0.6, "see": "you're basically Trevor. There's no coming back from that: shirtless Trevor in his trailer doorway"}),
        # "Kotaku says your profile changes how characters react to you, and how aggressive the police are when they chase you."
        (52.86, "gta6-chase-night-014", {"off": 6.68, "speed": 0.95, "see": "how aggressive the police are when they chase you: police cruisers boxing in Jason's pickup on the highway, cops firing from behind their doors"}),
        # "GamesRadar calls it a more nuanced version of Red Dead's honor system."
        (59.90, "gta6-t2-021", {"speed": 0.65, "see": "a more nuanced version of Red Dead's honor system: a quiet blue-lit moment in bed"}),
        # TAKEAWAY "So it's no longer good against evil, it's what kind of criminal you are." + "That's Red Dead's half, with the morality taken out." + breather
        (63.81, "gta6-profile-stats-001", {"off": 1.2, "see": "it's what kind of criminal you are: the pause menu turning to Jason Duval's page, Criminal Profile: Professional at the top"}),
        (67.70, "rdr2-gp2-032", {"speed": 0.8, "see": "That's Red Dead's half, with the morality taken out: Arthur, close, in a wallpapered room", "todo": "GTA 6 capture: the profile settling, with game sound for the breather"}),
    ],
    gfx=[
        (3.00, 73.40, {"type": "prog", "num": 5}),
        (21.16, 23.80, LAB("HIGH HONOR", "a")),
        (23.94, 26.80, LAB("LOW HONOR", "a")),
        (24.10, 26.85, Q(RDR, "But if you had low honor, he didn't say that. He said, 'Don't be an idiot.'", "Don't be an idiot", "IGN", "Rachel Weber", "Oct 2026", y=520, width=980)),   # Rob Nelson's recollection (FACTS C06), credited on screen
        (26.99, 32.00, {"type": "slider", "y": 560, "t1": "HONOR", "t2": "CRIMINAL PROFILE", "homeAt": 0.3, "flipAt": 28.51 - 26.99, "slideAt": 99}),
        (26.99, 32.00, PILL("IGN", "Rob Nelson, Rockstar North", "Oct 2026", game=G6)),
        (40.63, 47.00, {"type": "slider", "y": 560, "t1": "CRIMINAL PROFILE", "t2": "CRIMINAL PROFILE", "l1": "PROFESSIONAL", "r1": "IRREDEEMABLE", "homeAt": 99, "flipAt": 99, "slideAt": 45.18 - 40.63, "pink": True}),
        (40.63, 47.00, PILL("Shacknews · IGN · Kotaku reviews", "Nov 2026", game=G6)),
        (48.27, 52.80, Q(G5, "When you reach Irredeemable, you're basically Trevor. There's no coming back from that.", "basically Trevor", "Shacknews", "Bill Lavoy", "Nov 2026", y=540, width=980)),
        (52.86, 59.80, PILL("Kotaku", "Zack Zwiezen", "Nov 2026", game=G6)),
        (60.85, 63.70, Q(G6, "a more nuanced version of the Red Dead Redemption 2 honor system", "more nuanced", "GamesRadar+", "Josh West", "Nov 2026", y=600, width=960, size=44)),
    ],
)

# ===== group b (5 chapters)
# ---------------------------------------------------------------- 06 the frontier becomes leonida (system 6, ~1:00 VO)
CH["ch06"] = dict(
    card={"num": 6, "a": "THE FRONTIER", "b": "LEONIDA", "kick": "SYSTEM · THE WORLD ACTS ON YOU"}, vo_off=3.1, tail=2.8, cue=("cue_d_world", 0.0),
    shots=[
        # "System six is a world that comes at you." -> a car flips across the highway in front of Lucia's truck (Fias Plays capture, slowed so the flip lands on the sentence)
        (0.00, "gta6-roadside-crash-001", {"speed": 0.8, "see": "a world that comes at you: a car flips across the highway in front of Lucia's pickup"}),
        # "In GTA Six things happen to you whether you go looking or not, and Nelson says that started in" -> Lucia pulled over to strangers at a roadside breakdown
        (3.17, "gta6-roadside-crash-007", {"see": "things happen to you whether you go looking or not: Lucia pulled over on the hard shoulder, walking up to two men at a broken-down car"}),
        # "Red Dead Two. Red Dead Two's frontier came at you." -> gang men standing over a man by a burning building
        (8.18, "rdr2-launch-005", {"see": "Red Dead Two's frontier came at you: gang men standing over a man by a burning building"}),
        # "Arthur could be held up after making camp," -> a Murfree levels his revolver at Arthur in his own camp (AK Mysteries capture)
        (12.01, "rdr2-camp-holdup-003", {"off": 1.5, "see": "Arthur could be held up after making camp: a Murfree Brood man levelling a revolver at him by his tent"}),
        # "or robbed by a couple who'd just invited him to dinner." -> the Aberdeen siblings on their porch, inviting Arthur in for a hot meal
        (14.63, "rdr2-pig-farm-008", {"see": "robbed by a couple who'd just invited him to dinner: the Aberdeens on their porch, 'How you gonna turn down a hot meal and good company?'"}),
        # "Nelson says GTA Six continues something Rockstar started in Red Dead Two: you are not the only dangerous person in the world." -> a stranger eyeing Jason in a strip-mall lot
        (17.42, "gta6-atm-mugger-003", {"off": 2.1, "see": "you are not the only dangerous person in the world: a stranger in a teal shirt eyeing Jason across a strip-mall lot"}),
        # "Gangs will attack you. Things will happen to you. The world will act upon you." -> two men square up to Jason and one jumps him
        (25.10, "gta6-gang-attack-002", {"off": 3.5, "see": "gangs will attack you, the world will act upon you: two men squaring up to Jason in a parking lot, one jumping him"}),
        # "Game Informer's reviewer found Leonida alive with minor events, from traffic accidents" -> driving up on a smoking overturned car
        (30.61, "gta6-crash-encounter-003", {"see": "Leonida alive with minor events, from traffic accidents: Jason driving up on an overturned car smoking in the street"}),
        # "to shady individuals a little too interested in your walk to the ATM." -> Jason at the strip-mall ATM, a stranger calling to him across the lot
        (36.18, "gta6-atm-mugger-002", {"off": 0.35, "see": "shady individuals a little too interested in your walk to the ATM: a stranger calling to Jason as he leaves the ATM"}),
        # "And Kotaku's reviewer helped a bear escape from a truck," -> protestors at the Animal Services truck, the polar bear inside
        (40.27, "gta6-polar-bear-007", {"off": 1.4, "see": "helped a bear escape from a truck: protestors at a Leonida Animal Services truck, the polar bear inside"}),
        # "then saw a news article and a social media post about it later." -> a news article on Jason's phone
        (44.21, "gta6-phone-news-002", {"off": 3.0, "see": "then saw a news article and a social media post about it later: a news article open on Jason's phone"}),
        # "Bloomberg's Jason Schreier wrote that incidents like this," -> a crowd brawl under a junkyard shade
        (47.17, "gta6-extlook-097", {"speed": 0.85, "see": "incidents like this: a crowd brawl under a junkyard shade structure"}),
        # "elaborate depictions of a heightened reality, happen constantly in GTA Six." -> a woman on a mobility scooter pulls a gun on a man as Jason walks up
        (50.17, "gta6-scooter-gun-005", {"see": "elaborate depictions of a heightened reality: a woman on a mobility scooter pulling a gun on a man as Jason walks up"}),
        # "So Leonida isn't a backdrop," -> a street shootout among burning cars at dusk
        (55.18, "gta6-extlook-099", {"see": "Leonida isn't a backdrop: a street shootout among burning cars at dusk"}),
        # "it's a participant. That's Red Dead's half." + 2.8 s breather -> the aftermath on the highway, its own sound
        (57.41, "gta6-bear-activists-017", {"nat": True, "see": "it's a participant: Lucia on the highway after the bear got loose, game sound up"}),
    ],
    gfx=[
        (3.00, 62.40, {"type": "prog", "num": 6}),
        (12.73, 14.55, LAB("HELD UP AT CAMP", "a")),
        (14.63, 17.30, LAB("ROBBED AFTER DINNER", "a")),
        (17.90, 25.00, Q(G6, "You are not the only dangerous person in the world.", "not the only dangerous person", "IGN", "Rob Nelson, interview", "Oct 2026", y=600, width=900, size=44)),
        (30.75, 36.05, PILL("Game Informer", "Matt Miller", "Nov 2026", game=G6)),
        (34.98, 36.05, LAB("TRAFFIC ACCIDENT", "b", y=820)),
        (36.30, 40.15, LAB("SHADY INDIVIDUAL · THE ATM", "b", y=820)),
        (40.40, 44.10, PILL("Kotaku", "Zack Zwiezen", "Nov 2026", game=G6)),
        (41.97, 44.10, LAB("BEAR ESCAPES TRUCK", "b", y=820)),
        (44.21, 47.05, {**LAB("NEWS ARTICLE", "b", y=754), "stay": True}),
        (45.13, 47.05, LAB("SOCIAL POST", "b", y=688)),
        (50.30, 55.05, Q(G6, "elaborate depictions of a heightened reality … happen constantly", "happen constantly", "Bloomberg", "Jason Schreier", "Nov 2026", y=600, width=900, size=44)),
    ],
)

# ---------------------------------------------------------------- 07 the camp becomes the safehouse (system 7, ~0:45 VO)
CH["ch07"] = dict(
    card={"num": 7, "a": "THE CAMP", "b": "THE SAFEHOUSE"}, vo_off=3.1, tail=2.8, cue=None,
    shots=[
        # "System seven is home. GTA Six's safehouses are built like" -> the run-down stilt safehouse, Jason up on its roof (THE GTA UNC capture)
        (0.00, "gta6-house-fix-001", {"see": "home: GTA Six's safehouses: Jason on the roof of his run-down stilt safehouse, water and islands behind"}),
        # "Red Dead Two's camp, and Rockstar says so itself." -> the gang's camp under the rock overhang
        (4.54, "rdr2-launch-001", {"speed": 0.9, "see": "built like Red Dead Two's camp: the gang's camp under a rock overhang, light through the trees"}),
        # "Every GTA had safehouses." wipes to "Red Dead Two had a camp," on "Red" (10.64)
        (8.41, {"split2": {"a": G5, "b": RDR, "clips": {G5: ("gta5-gp-122", 0.0, {"see": "every GTA had safehouses: Franklin at his apartment window over Los Santos"}),
                                                         RDR: ("rdr2-gp1-046", 0.0, {"see": "Red Dead Two had a camp: the gang around the roaring campfire at night"})},
                           "wipeAt": 10.64 - 8.41 - 0.25, "wipeDur": 0.6}}),
        # "everything began and ended at camp." -> a man cooking over the campfire, Arthur in the foreground
        (13.36, "rdr2-t2-004", {"speed": 0.95, "see": "everything began and ended at camp: a man cooking over the campfire, Arthur sitting in the foreground"}),
        # "Rockstar says GTA Six's safehouses are probably" -> Jason walking into his safehouse kitchen (ntag Rob Nelson)
        (16.68, "gta6-house-fix-005", {"see": "GTA Six's safehouses: Jason nailing new shingles onto his safehouse roof"}),
        # "closer to the camps in Red Dead Two than to the safehouses in any GTA before." -> the three homes side by side, GTA VI takes the frame
        (20.05, {"split3": {"clips": {G5: ("gta5-official-013", 1.95, {"see": "the safehouses in any GTA before: Michael at Lester's house, then Trevor in his trailer"}),
                                      RDR: ("rdr2-gp1-036", 5.3, {"see": "closer to the camps in Red Dead Two: the gang gathered around the smoky campfire"}),
                                      G6: ("gta6-house-fix-027", 0.0, {"see": "GTA Six's safehouses: Jason in the bare living room of his safehouse, facing the wall he'll fix"})},
                            "focus": {G5: 960, RDR: 960, G6: 960}, "exit": G6}}),
        # "That's in how interactive they are, and in how much they feel like home." -> the garage workshop under the house
        (25.78, "gta6-house-fix-041", {"see": "how interactive they are: Jason in the garage workshop under his safehouse, shelves of tools"}),
        # "You can start fixing up your run-down house almost as soon as the opening missions let you go." -> rolling paint onto the living-room wall
        (29.97, "gta6-house-fix-031", {"see": "fixing up your run-down house: Jason rolling paint onto the living-room wall"}),
        # "TechRadar says GTA Six borrows Red Dead's moving base, and does it expertly." -> the gang's camp at night, a man standing behind the fire
        (34.53, "rdr2-t3-008", {"see": "borrows Red Dead's moving base: the gang's night camp, a man standing behind the campfire"}),
        # "So your house works like Arthur's camp, somewhere the game actually lives between missions." -> the restored stilt house at dusk, its own sound
        (39.36, "gta6-house-fix-042", {"nat": True, "see": "your house works like Arthur's camp: the restored stilt safehouse at dusk from the water, lights on"}),
        # "That's Red Dead's half." + 2.8 s breather -> Jason walking under the stilt house at dusk, game sound up
        (43.89, "gta6-house-fix-044", {"nat": True, "see": "that's Red Dead's half: Jason walking under the stilt house at dusk, stairs up to the porch"}),
    ],
    gfx=[
        (3.00, 48.10, {"type": "prog", "num": 7}),
        (16.90, 19.90, {"type": "ntag", "n1": "Rob Nelson", "n2": "Co-studio head, Rockstar North", "x": 192, "y": 860}),
        (20.30, 25.60, {"type": "quote", "game": G6, "text": "probably closer to the camps in RDR2 than they are to safehouses in any GTA game before", "hl": "closer to the camps in RDR2", "outlet": "IGN", "by": "Rob Nelson, interview", "date": "Oct 2026", "x": 192, "y": 760, "width": 1536, "size": 40}),
        (30.10, 34.40, PILL("Eurogamer", "guide", "Nov 2026", game=G6)),
        (34.70, 39.20, PILL("TechRadar", "Rob Dwiar", "Nov 2026", game=G6)),
    ],
)

# ---------------------------------------------------------------- 08 the turn (~0:38 VO): seven of seven are Red Dead's; part 2 is GTA 5's world
CH["ch08"] = dict(
    card=None, vo_off=2.2, tail=3.0, cue=None,
    shots=[
        # "That's seven systems, and all seven are Red Dead's." -> the lineage board, the 7/14 tally lighting oxblood on "seven" (from frame 0)
        (-2.20, {"lineage": {"mode": "tally"}}),
        # "Rockstar built GTA Six's world in Red Dead first." -> a rider overlooking a misty Red Dead valley
        (4.19, "rdr2-gp1-011", {"see": "built GTA Six's world in Red Dead first: Arthur on horseback overlooking the snowy mountain range"}),
        # "But GTA Six isn't Red Dead with cars." -> Vice City from the air: the causeway traffic, the bay and the towers (Extended Look)
        (8.28, "gta6-extlook-187", {"see": "GTA Six isn't Red Dead with cars: Vice City from the air, traffic on the causeway, the bay and the downtown towers"}),
        # "Kotaku's review says it merges Red Dead Two's slower pace and slice-of-life mechanics" -> the slow life: Jason painting his bedroom wall
        (11.69, "gta6-house-fix-035", {"see": "Red Dead Two's slower pace and slice-of-life mechanics: Jason painting his bedroom wall at home"}),
        # "with the urban sprawl and crime-movie feel of GTA Four and GTA Five." -> Michael drawing on a man at a Los Santos intersection at dusk
        (16.92, "gta5-gun-peds-011", {"see": "the urban sprawl and crime-movie feel of GTA Five: Michael walking up to strangers at a Los Santos intersection at dusk and drawing his gun"}),
        # "The next seven are where GTA Five's world shows through: the city," -> Franklin walking Grove Street
        (23.01, "gta5-gp-034", {"speed": 0.85, "see": "GTA Five's world shows through: the city: Franklin walking Grove Street past the gang mural"}),
        # "the cars, the phone, the heists. And by the end," -> the armored van crashing mid-heist
        (27.54, "gta5-gp-104", {"see": "the cars, the heists: debris flying as the armored van crashes in the heist"}),
        # "we'll answer the real question: which game is GTA Six actually the sequel to?" -> the board in question mode, GTA VI lit on "sequel"
        (32.11, {"lineage": {"mode": "question", "t0": 0.41}}),
        # 3.0 s breather -> Vice City from the air with the engine's own sound: the biplane over the marina and the downtown towers
        (38.14, "gta6-crop-duster-035", {"nat": True, "see": "breather after the question: Vice City from the air, a biplane over the marina and the downtown towers"}),
    ],
    gfx=[
        (-2.20, 4.10, {"type": "tally", "of": 14, "lit": 7, "sides": "rrrrrrrrrprppg", "litAt": 2.2 + 0.52 + 0.1, "step": 0.1, "y": 430, "title": "SEVEN SYSTEMS", "titleY": 230, "titleAt": 0.0}),
        (12.00, 16.80, {"type": "quote", "game": G6, "text": "It merges the slower pace and slice-of-life mechanics from Red Dead Redemption 2 with the urban sprawl and crime-movie feel of GTA IV and GTA V.", "hl": "slower pace and slice-of-life", "outlet": "Kotaku", "by": "Zack Zwiezen", "date": "Nov 2026", "x": 192, "y": 440, "width": 1100, "size": 40}),
        (23.20, 27.40, {"type": "label", "text": "PART 2 · GTA V FIGHTS BACK", "cls": "g", "x": 192, "y": 880, "stamp": True}),
        (32.11, 38.10, {"type": "title", "text": "WHICH PARENT?", "size": 150, "y": 230, "sub": "GTA V · 2013  →  RED DEAD 2 · 2018  →  GTA VI · 2026", "subY": 420, "subAt": 2.3, "ruleAt": 37.05 - 32.11, "ruleY": 510}),
    ],
)

# ---------------------------------------------------------------- 09 the deer becomes the alligator (system 8, ~1:12 VO)
CH["ch09"] = dict(
    card={"num": 8, "a": "THE DEER", "b": "THE ALLIGATOR"}, vo_off=3.1, tail=2.8, cue=("cue_b_drive", 0.0),
    shots=[
        # "System eight is the animals. GTA Six" -> an alligator out of the river on the sand, Jason backing off with his pistol
        (0.00, "gta6-gator-003", {"off": 4.0, "see": "the animals: an alligator out of the river on the sand, Jason backing away with his pistol drawn"}),
        # "hunts, fishes and studies its wildlife the way" -> a deer grazing in tall grass through Jason's binoculars (GuidingLight capture)
        (3.58, "gta6-buck-hunt-021", {"see": "GTA Six hunts and studies its wildlife: a deer grazing in tall grass through Jason's binoculars"}),
        # "Red Dead Two did, and Rockstar says that's where it came from." -> Arthur stalking deer through deep snow, rifle up
        (7.13, "rdr2-snow-deer-010", {"off": 1.0, "see": "the way Red Dead Two did: Arthur crouched in deep snow among the pines, aiming his rifle at a deer"}),
        # "In twenty eighteen, Rockstar said Red Dead Two had around" -> a wolf pack prowling a misty Red Dead forest
        (11.47, "rdr2-gp2-090", {"off": 3.6, "see": "Red Dead Two had around two hundred animal species: a wolf pack prowling a misty forest"}),
        # "two hundred animal species, each with its own AI." wipes to "Leonida has over a hundred and seventy" on "Leonida" (19.62)
        (15.80, {"split2": {"a": RDR, "b": G6, "clips": {RDR: ("rdr2-snow-deer-017", 1.5, {"see": "animal species, each with its own AI: a deer in Arthur's sights as he crouches in the snow"}),
                                                          G6: ("gta6-study-008", 0.0, {"see": "Leonida has over a hundred and seventy: a gull over a palm through Jason's binoculars, the study prompt up"})},
                            "wipeAt": 19.62 - 15.80 - 0.25, "wipeDur": 0.6}}),
        # "land, air and sea." -> Jason's fishing boat crossing the open bay (The Vice Dealers capture)
        (22.84, "gta6-boat-sea-001", {"see": "across land, air and sea: Jason at the wheel of his boat crossing the open bay"}),
        # "Game Informer reports that Rockstar built them on its Red Dead work." -> a marsh through the binoculars, a deer stepping out
        (26.58, "gta6-buck-hunt-019", {"speed": 0.75, "see": "Rockstar built them on its Red Dead work: Jason glassing a Lummox County marsh, a deer stepping out at the far edge"}),
        # "Studying animals is back too, brought over from Red Dead Two." -> the study prompt on a crow through the binoculars
        (30.71, "gta6-study-002", {"see": "studying animals is back too: the study prompt on a crow on a power line through Jason's binoculars"}),
        # "So are rare and legendary animals you can track." -> the animal compendium, rare entries still undiscovered
        (35.88, "gta6-buck-hunt-022", {"see": "rare and legendary animals you can track: the animal compendium, the legendary entries still undiscovered"}),
        # "And hunting shipped." -> Jason at the counter of the Kill-telligence Provisions hunting outfitter (Grind Til Arrested capture)
        (39.90, "gta6-deer-scope-003", {"off": 3.0, "see": "hunting shipped: Jason in the Kill-telligence Provisions hunting outfitter"}),
        # "Kotaku's reviewer hit the gym in the morning, then drove north to hunt." -> chase cam along the palm-lined causeway out of the city
        (43.02, "gta6-extlook-146", {"see": "Kotaku's reviewer drove north to hunt: a sedan on the palm-lined causeway highway out of the city"}),
        # "Creative Bloq watched a doe and a buck through Jason's rifle scope," -> the scope on the legendary buck
        (48.33, "gta6-buck-hunt-023", {"off": 0.8, "see": "a doe and a buck through Jason's rifle scope: the crosshair on a white-antlered buck in the grass"}),
        # "until the shot rang out." -> Jason on the rock fires; the buck down in the grass
        (53.62, "gta6-buck-hunt-024", {"off": 1.56, "see": "until the shot rang out: Jason fires from the rock, then stands over the fallen buck"}),
        # "Shacknews counted more than a hundred animals and fish to catch, hunt," -> Jason holding up his catch, the catch card on screen
        (56.06, "gta6-fish-pier-009", {"see": "animals and fish to catch: Jason holding up an Atlantic Spanish mackerel, the catch card on screen"}),
        # "or pet. Even fishing kept its rule:" -> Jason petting a dog, PET / SCOLD / STUDY prompts
        (61.03, "gta6-pet-dog-001", {"off": 6.3, "see": "or pet: Jason petting a dog, the PET / SCOLD / STUDY prompts on screen"}),
        # "it's about choosing the right bait." -> choosing a lure at the tackle-shop counter
        (63.35, "gta6-fish-lures-004", {"see": "even fishing kept its rule: choosing the right bait at the tackle-shop counter"}),
        # "So the moment you drive north out of Vice City," -> a night drive out of the city toward the Grassrivers
        (66.75, "gta6-grassrivers-drive-003", {"see": "the moment you drive north out of Vice City: a night drive on the highway out of the city toward the Grassrivers"}),
        # "you're playing Red Dead's half of the game." + 2.8 s breather -> Jason wading a Grassrivers swamp at golden hour, its own sound
        (69.42, "gta6-swamp-mud-001", {"nat": True, "off": 0.5, "see": "you're playing Red Dead's half of the game: Jason wading through a Grassrivers swamp at golden hour, game sound up"}),
    ],
    gfx=[
        (3.00, 74.70, {"type": "prog", "num": 8}),
        (11.60, 15.70, PILL("Game Informer", "Jill Grodt", "2018", game=RDR)),
        (16.25, 19.45, LAB("≈200 SPECIES", "a", y=800)),
        (19.95, 22.75, LAB("170+ SPECIES", "b", y=140)),
        (26.70, 30.60, PILL("Game Informer", "Marcus Stewart", "Sep 2026", game=G6)),
        (31.20, 35.80, Q(G6, "It's something we've brought over from Red Dead Redemption 2.", "brought over from Red Dead Redemption 2", "IGN", "Rob Nelson, interview", "Oct 2026")),
        (36.43, 39.80, LAB("RARE · DISCOVERABLE · LEGENDARY", "b")),
        (43.15, 48.20, PILL("Kotaku", "Zack Zwiezen", "Nov 2026", game=G6)),
        (48.45, 53.50, PILL("Creative Bloq", "Ian Dean", "Nov 2026", game=G6)),
        (56.20, 60.95, PILL("Shacknews", "Bill Lavoy", "Nov 2026", game=G6)),
        (63.45, 66.65, PILL("Game Informer 2018 · Eurogamer review", "Nov 2026", game=RDR)),
    ],
)

# ---------------------------------------------------------------- 10 the beard becomes the gym (system 9, ~1:05 VO)
CH["ch10"] = dict(
    card={"num": 9, "a": "THE BEARD", "b": "THE GYM"}, vo_off=3.1, tail=2.8, cue=None,
    shots=[
        # "System nine is your body. In GTA Six" -> Lucia and Jason training at the Zenith gym (GamingWithOva capture, clean span)
        (0.00, "gta6-zenith-gym-002", {"see": "your body: Lucia training at the Zenith gym"}),
        # "food and the gym change how Jason and Lucia look and perform, and that's" -> snacking at a Vice City food stand
        (3.20, "gta6-weight-snacks-008", {"see": "food and the gym change how Jason and Lucia look: snacking at a Vice City food stand"}),
        # "Red Dead's idea too. In Red Dead Two, Arthur's hair and beard grew, and if you forgot to" -> Arthur's chest-length beard (Brayden Slade capture)
        (7.89, "rdr2-barber-beard-001", {"speed": 0.95, "see": "in Red Dead Two, Arthur's hair and beard grew: Arthur with a chest-length beard walking into the barbershop"}),
        # "feed him, he lost weight." -> the statistics page: Weight, Underweight
        (14.73, "rdr2-weight-menu-003", {"off": 2.0, "see": "if you forgot to feed him, he lost weight: Arthur's statistics page, Weight: Underweight"}),
        # "Rockstar says food changes Jason and Lucia's weight, and" -> Jason and Lucia eating at the food stands
        (17.36, "gta6-weight-snacks-010", {"see": "food changes Jason and Lucia's weight: Jason and Lucia eating at the Vice City food stands"}),
        # "exercise visibly builds muscle." -> Lucia lifting (official PS5 feature)
        (21.57, "gta6-ps5feat-005", {"speed": 0.85, "see": "exercise visibly builds muscle: Lucia lifting weights"}),
        # "Reviewers found you can gain weight and get tired, and after a" -> ordering at the fried-chicken counter
        (24.29, "gta6-eat-chicken-002", {"see": "you can gain weight: Jason ordering at the fried-chicken counter under the menu boards"}),
        # "hard workout your character sweats and breathes hard." -> Jason deadlifting on his dock deck, sweating (7aKimoX capture)
        (27.59, "gta6-dock-workout-008", {"see": "after a hard workout your character sweats and breathes hard: Jason deadlifting on his dock deck"}),
        # "Eurogamer says cardio, strength training and diet set your body," -> training at the Zenith gym, rep counter up
        (30.78, "gta6-zenith-gym-004", {"see": "cardio, strength training and diet set your body: training at the Zenith gym, the rep counter up"}),
        # "and paying attention earns real buffs." -> the fitness app on Jason's phone
        (36.61, "gta6-phone-apps-010", {"off": 2.5, "speed": 0.85, "see": "paying attention earns real buffs: the fitness app open on Jason's phone"}),
        # "Kotaku points out that no GTA has let you change your body this much since" -> snacking to put on weight
        (40.01, "gta6-weight-snacks-006", {"see": "no GTA has let you change your body this much: Jason and Lucia snacking at the stands to put on weight"}),
        # "San Andreas, in two thousand and four." -> CJ in the Ganton gym (San Andreas, mobile port)
        (44.29, "gta5-sa-gym-002", {"see": "since San Andreas, in two thousand and four: CJ bench-pressing in the Ganton gym"}),
        # "But one Red Dead system didn't make it." -> Arthur standing up from the barber chair, beard cut
        (46.66, "rdr2-barber-beard-009", {"see": "one Red Dead system didn't make it: Arthur, beard cut, getting up from the barber chair"}),
        # "Jason's hair and beard don't grow, and the weight swings are milder than Arthur's." -> Jason at the bulb mirror
        (49.53, "gta6-extlook-074", {"see": "Jason's hair and beard don't grow: Jason in a black shirt by a Hollywood-bulb mirror"}),
        # "Within a day, players had maxed out both characters," wipes to "as big as Arthur at his heaviest" on "Arthur" (59.74)
        (54.28, {"split2": {"a": G6, "b": RDR, "clips": {G6: ("gta6-dock-workout-005", 0.0, {"see": "players had maxed out both characters: Jason bench-pressing on his dock"}),
                                                          RDR: ("rdr2-heavy-arthur-021", 0.0, {"see": "neither gets as big as Arthur at his heaviest: a close-up of an overweight Arthur's round face in the snow"})},
                            "wipeAt": 59.74 - 54.28 - 0.25, "wipeDur": 0.6}}),
        # "So the gym is Red Dead's half, with the beard cut." + 2.8 s breather -> a set finishing on the dock, its own sound (FrontStabGamer capture)
        (61.52, "gta6-bench-dock-005", {"nat": True, "see": "the gym is Red Dead's half: Jason finishing a set on his safehouse dock over the water, game sound up"}),
    ],
    gfx=[
        (3.00, 67.56, {"type": "prog", "num": 9}),
        (10.00, 14.60, PILL("Digital Trends", "Steven Petite", "2018", game=RDR)),
        (17.45, 21.45, Q(G6, "Food affects Jason and Lucia's weight, while exercising visibly builds and tones their muscles.", "visibly builds and tones", "Dazed", "Rockstar interview", "Sep 2026")),
        (24.40, 27.45, PILL("Kotaku · Game Informer reviews", "Nov 2026", game=G6)),
        (30.90, 36.45, PILL("Eurogamer", "Chris Tapsell", "Nov 2026", game=G6)),
        (40.15, 44.15, PILL("Kotaku", "Zack Zwiezen", "Aug 2026", game=G5)),
        (44.35, 46.55, LAB("SAN ANDREAS · 2004", "g", y=800)),
        (49.65, 54.15, Q(G6, "Unlike RDR2's Arthur Morgan, your hair and beard won't naturally grow over time.", "won't naturally grow", "GamesRadar+", "Josh West", "Nov 2026")),
        (57.62, 61.40, PILL("GamesRadar+", "Kaan Serin", "Nov 2026", game=G6)),
    ],
)

# ===== group c (6 chapters)
# ======================================================================================================================
# Group c: ch11-ch16, keyed to the r14n voice. Shot picks are new (never from edit.py); the graphics (pills, quote tickets,
# labs, the ch16 tally/lineage board) are carried over from edit.py and re-timed to the r14n words. Captures ingested
# for this group: gta6-heli-water (Hollywood Bites), gta6-storm-flight (Perkovic, audio music: never nat),
# gta6-phone-feed (NC GamingZone), gta6-hair-wind (GTA 6 Verse), gta6-radio-select (Games & Apps Tutorials),
# gta6-rain-drive (Kuma Panda), gta6-highway-traffic (JAYF), gta6-jetski-couple (XboxViewTV), gta6-lucia-water
# (GamingTV), gta6-airport-drive (GTA VI Insider), gta6-romance-lucia (MonkeyKingHero), gta6-ragdoll-parkour (Maoui
# Gaming), gta6-keys-scooter (The Macho Pixel Gaming), gta6-subway-shootout (Mike The Goon; first 184 s),
# gta6-extreme-weather (GTA6Videos; a re-upload labelled Official, swap for the original if found). Every id here is
# group c's alone: none is shared with edit_r14_a.py / edit_r14_b.py, and none comes from group a's sources. Slots still
# on a library stand-in carry `todo`.
# ======================================================================================================================

# ---------------------------------------------------------------- 11 three strangers become two partners (system 10: rebuilt)
CH["ch11"] = dict(
    card={"num": 10, "a": "THREE STRANGERS", "v": "BECOME", "b": "TWO PARTNERS"}, vo_off=3.1, tail=2.8, cue=("cue_c_people", 0.0),
    shots=[
        # POINT "System ten is who you play. GTA Six gives you two people in a relationship" -> the two of them on one jet ski, airborne (XboxViewTV capture)
        (0.00, "gta6-jetski-couple-002", {"off": 0.35, "speed": 0.65, "see": "who you play: two people in a relationship: Jason and Lucia on one jet ski, airborne together past the Vice City Beach towers"}),
        # "GTA Five's switching, with Red Dead's partner" -> the three leads wipe to Arthur and a camp member on "Red Dead's"
        (6.22, {"split2": {"a": G5, "b": RDR, "clips": {G5: ("gta5-gp-027", 0.0, {"speed": 0.6, "see": "GTA Five's switching: the three leads on a rooftop at sunset"}),
                                                        RDR: ("rdr2-gp1-053", 0.0, {"see": "with Red Dead's partner: Arthur talking to a gang member at camp"})},
                           "wipeAt": 8.58 - 6.22 - 0.25, "wipeDur": 0.6}}),
        # "GTA Five gave you three protagonists" -> the three at the heist board
        (10.36, "gta5-official-019", {"speed": 0.7, "see": "GTA Five gave you three protagonists: Michael, Franklin and Trevor at the heist board"}),
        # "switch between them at any time" -> the three walking together
        (14.67, "gta5-mft-085", {"speed": 0.7, "see": "switch between them at any time: Michael, Franklin and Trevor walking together"}),
        # "Red Dead Two gave you one man." -> Arthur alone in the golden field
        (17.29, "rdr2-t3-012", {"speed": 0.8, "see": "Red Dead Two gave you one man: Arthur's silhouette alone in a golden field"}),
        # "GTA Six gives you two, in a relationship." -> Lucia over Jason on the bed
        (20.72, "gta6-t1-043", {"speed": 0.8, "see": "GTA Six gives you two, in a relationship: Lucia leaning over Jason by the lamp"}),
        # "Rockstar says it worried that more characters would dilute your connection with each one." -> the pause menu's JASON | LUCIA screen, only two (MonkeyKingHero capture); Nelson's quote
        (25.11, "gta6-romance-lucia-007", {"off": 1.17, "speed": 0.6, "see": "dilute your connection with each one: the pause menu's two-character screen, JASON and LUCIA hand in hand, the bond reading Crazy in Love"}),
        # "Switching is GTA Five's idea, and it's back." -> the GTA 6 switch animation (capture pending)
        (30.07, "gta6-switch-004", {"see": "switching is GTA Five's idea, and it's back: the switch itself, the camera pulling up to a satellite view of Vice City and dropping onto the other character"}),
        # "It's free in the open world" -> a jeep cruising a two-lane bridge across the Keys under a big sky (Maoui Gaming capture)
        (34.06, "gta6-ragdoll-parkour-005", {"off": 0.1, "speed": 0.9, "see": "free in the open world: a white jeep cruising a two-lane bridge over open water under a big cloudy sky"}),
        # "but some missions lock you to one character, like GTA Five." -> a GTA 5 mission scene
        (37.08, "gta5-mft-104", {"speed": 0.9, "see": "some missions lock you to one character, like GTA Five: Trevor in a mission scene at the table"}),
        # "the other partner lives their own day." -> Lucia alone on her bed at night, scrolling her phone (MonkeyKingHero capture)
        (41.05, "gta6-romance-lucia-035", {"off": 3.08, "speed": 0.65, "see": "the other partner lives their own day: Lucia alone in her pink-lit bedroom, lying back on the bed scrolling her phone"}),
        # "The partnership itself is Red Dead's." -> Arthur with two gang members
        (45.59, "rdr2-gp1-015", {"speed": 0.8, "see": "the partnership itself is Red Dead's: the Van der Linde gang walking down a town street together"}),
        # "Your partner fights alongside you, follows your lead" -> a gunman firing as the jungle explodes
        (48.92, "gta6-ps5feat-008", {"speed": 0.8, "see": "your partner fights alongside you, follows your lead: a drive-by from the passenger seat of a convertible on a night street"}),
        # "and can drive the getaway while you shoot." -> the drive-by from the convertible
        (52.88, "gta6-drive-by-003", {"see": "can drive the getaway while you shoot: Lucia firing from the passenger seat while Jason drives the convertible down the highway"}),
        # "In Red Dead Two, you invited camp members along instead." -> the gang walking together through golden fog
        (55.51, "rdr2-gp1-016", {"speed": 0.6, "see": "you invited camp members along instead: Arthur with two gang members under the trees"}),
        # "And as honor did in Red Dead Two" -> Arthur's face by the window
        (60.30, "rdr2-gp2-046", {"speed": 0.9, "see": "as honor did in Red Dead Two: Arthur's face by a bright window"}),
        # "how you handle the relationship shapes the story. GTA Six has multiple endings." -> the two walking hand in hand, Hold Hands prompt on screen (MonkeyKingHero capture)
        (62.90, "gta6-romance-lucia-016", {"off": 1.0, "speed": 0.8, "see": "how you handle the relationship shapes the story: Jason and Lucia walking a Vice City street hand in hand, the Hold Hands prompt on screen"}),
        # "GTA Six has multiple endings." -> Lucia alone at the prison window; the stamp
        (66.99, "gta6-t1-004", {"speed": 0.6, "see": "GTA Six has multiple endings: Lucia silhouetted at the prison window in a jumpsuit"}),
        # "IGN puts it plainly: Red Dead Two has had nothing but positive effects on its sister series." -> the couple together (capture pending)
        (69.62, "gta6-ps5feat-002", {"speed": 0.6, "see": "IGN puts it plainly: Jason and Lucia from behind in the diner"}),
        # "Red Dead Two has had nothing but positive effects on its sister series." -> Arthur riding through town
        (72.13, "rdr2-gp2-058", {"speed": 0.65, "see": "Red Dead Two has had nothing but positive effects on its sister series: Arthur riding his black horse down a red-dirt town street"}),
        # TAKEAWAY "So one parent gave the switch" -> two GTA 5 leads in one frame; "and the other gave the partner" -> Arthur on his horse
        (77.30, {"split2": {"a": G5, "b": RDR, "clips": {G5: ("gta5-ps5ann-004", 0.0, {"speed": 0.6, "see": "one parent gave the switch: Franklin with Michael behind him in one frame"}),
                                                         RDR: ("rdr2-t2-002", 0.0, {"see": "the other gave the partner: a rider on his horse over the misty forest valley"})},
                            "wipeAt": 80.03 - 77.30 - 0.25, "wipeDur": 0.6}}),
        # "This one was rebuilt for Leonida." + breather -> the two of them in the car, own sound (capture pending)
        (82.29, "gta6-drive-by-005", {"speed": 0.85, "nat": True, "see": "this one was rebuilt for Leonida: Jason at the wheel with Lucia beside him in the open convertible, its own sound up"}),
    ],
    gfx=[
        (3.00, 86.00, {"type": "prog", "num": 10}),
        (10.36, 14.50, PILL("Game Informer", "Matt Bertz", "2012", game=G5)),
        (25.11, 29.90, Q(G6, "We worried about diluting the amount of player time with each and, therefore, player connection with those characters.", "diluting", "IGN", "Rob Nelson, interview", "Oct 2026", size=40)),
        (37.08, 40.90, PILL("GamesRadar+, translating Famitsu", "Aug 2026", game=G5)),
        (41.05, 45.50, PILL("Kotaku", "Zack Zwiezen", "Nov 2026", game=G6)),
        (48.92, 52.80, PILL("Shacknews", "Bill Lavoy", "Nov 2026", game=G6)),
        (55.51, 60.20, PILL("Game Informer", "2018", game=RDR)),
        (66.99, 69.50, LAB("MULTIPLE ENDINGS", "b")),
        (69.62, 77.20, Q(G6, "RDR2 has had nothing but positive effects on its sister series.", "nothing but positive effects", "IGN", "Luke Reilly", "Nov 2026")),
    ],
)

# ---------------------------------------------------------------- 12 arcade becomes weight (system 11: how it feels to move)
CH["ch12"] = dict(
    breather_lift=1.0, card={"num": 11, "a": "ARCADE", "b": "WEIGHT"}, vo_off=3.1, tail=2.8, cue=None,
    shots=[
        # POINT "System eleven is how it feels to move." -> Jason walking, close, between parked cars
        (0.00, "gta6-ocean-walk-001", {"speed": 0.95, "see": "how it feels to move: Jason walking a pink sidewalk past a storefront, palms and traffic beyond"}),
        # "Jason and Lucia carry Red Dead's weight, dialled back toward GTA." -> Arthur's heavy walk through the foggy camp
        (3.30, "rdr2-gp1-047", {"speed": 0.8, "see": "carry Red Dead's weight: Arthur's heavy walk through the foggy camp at dusk"}),
        # "The same IGN critic reviewed both games." -> Michael close, the GTA 5 side of the pair
        (8.48, "gta5-mft-012", {"speed": 0.7, "see": "the same IGN critic reviewed both games: Michael close in a dim room"}),
        # "In twenty eighteen, he wrote that Arthur felt a fraction heavier" -> Arthur walking across the rocky outcrop
        (11.99, "rdr2-gp1-065", {"speed": 0.8, "see": "Arthur felt a fraction heavier: Arthur walking across a rocky outcrop from above"}),
        # "than the GTA Five trio." -> the three leads
        (16.26, "gta5-gp-026", {"speed": 0.8, "see": "than the GTA Five trio: the three leads on a rooftop over the street"}),
        # "In twenty twenty-six, he says Jason and Lucia do too, similar to Arthur." -> Jason walking wipes to Arthur moving on "similar"
        (18.28, {"split2": {"a": G6, "b": RDR, "clips": {G6: ("gta6-launch-022", 0.0, {"speed": 0.95, "see": "Jason and Lucia do too: bare feet walking with a blinking ankle monitor"}),
                                                         RDR: ("rdr2-gp2-019", 0.0, {"see": "similar to Arthur: Arthur moving through a lantern-lit camp at night"})},
                            "wipeAt": 22.97 - 18.28 - 0.25, "wipeDur": 0.6}}),
        # "For Red Dead Two, Rockstar said it had really evolved its physics for the reactions of people" -> Arthur shoots a man outside the farmhouse
        (24.63, "rdr2-gp1-076", {"see": "evolved its physics for the reactions of people: Arthur shooting a man outside a farmhouse at night"}),
        # "and animals." -> the horse rears
        (29.00, "rdr2-gp1-086", {"see": "the reactions of people and animals: Arthur's horse rearing against the setting sun"}),
        # "In GTA Six, enemies go down differently depending on where you shoot them" -> Jason shoots a cop at the metro-station elevator; the cop staggers and drops (Mike The Goon capture)
        (31.38, "gta6-subway-shootout-027", {"off": 0.3, "speed": 0.8, "see": "enemies go down differently depending on where you shoot them: Jason fires on a cop by the metro-station elevator, the cop staggers, folds and drops"}),
        # "and with what, and heavy weapons remove limbs." -> Jason firing through the metro window at the cruisers below, the glass bursting (Mike The Goon capture; no dismemberment footage found)
        (36.32, "gta6-subway-shootout-024", {"off": 2.1, "speed": 0.75, "see": "where you shoot them and with what: Jason firing his pistol through the metro window at the police cruisers below, the glass bursting into cracks"}),
        # "Reviewers single out the cloth and the hair: fabric buckling" -> the camera circling Jason as a helicopter's downwash whips his hair and jacket (GTA 6 Verse capture)
        (41.07, "gta6-hair-wind-001", {"off": 3.0, "speed": 0.95, "see": "the cloth and the hair: fabric buckling: low angle on Jason, his long hair and open jacket whipping in a helicopter's downwash"}),
        # "ponytails swinging, hair getting wet." -> Lucia sprinting down a dock toward the lake, ponytail swinging (GamingTV capture)
        (46.02, "gta6-lucia-water-001", {"off": 0.3, "see": "ponytails swinging, hair getting wet: Lucia sprinting down a lake dock toward the water, her ponytail swinging behind her"}),
        # "But this is where GTA Five pushes back." -> a GTA 5 police chase on the mountain highway
        (49.48, "gta5-gp-072", {"see": "where GTA Five pushes back: a police chase on the mountain highway under a helicopter"}),
        # "Eurogamer calls GTA Six a retraction from the intentional clunk of Red Dead Two." -> Lucia sprinting quick and light along a marina walkway (GamingTV capture)
        (53.23, "gta6-lucia-water-010", {"off": 0.1, "see": "a retraction from the intentional clunk of Red Dead Two: Lucia sprinting quick and light along a waterfront walkway, the skyline across the bay"}),
        # "And there's no first-person mode at all, something both older games had." -> GTA 5's first-person driving
        (59.62, "gta5-ps5ann-009", {"speed": 0.9, "see": "no first-person mode at all: GTA Five's first-person view from inside the car on the highway"}),
        # TAKEAWAY "So the weight is Red Dead's half, with the clunk sanded off" -> Arthur on the Rhodes street
        (63.39, "rdr2-gp1-034", {"speed": 0.6, "see": "the weight is Red Dead's half, with the clunk sanded off: Arthur in his tan coat on the Rhodes street"}),
        # "and the first-person camera gone." + breather -> Jason jogging across the intersection in third person, game sound up (ragdoll capture pending)
        (67.47, "gta6-ragdoll-008", {"off": 2.0, "see": "the first-person camera gone: a crash on the bridge throws Jason over the rail onto the sand, the ragdoll settling in third person"}),
    ],
    gfx=[
        (3.00, 71.00, {"type": "prog", "num": 11}),
        (8.48, 11.90, PILL("IGN", "Luke Reilly", "2018", game=RDR)),
        (18.28, 24.50, Q(G6, "Jason and Lucia feel a little heavier than the GTA 5 trio in a pleasing way that grounds them more in the world.", "a little heavier", "IGN", "Luke Reilly", "Nov 2026", size=40)),
        (24.63, 28.90, PILL("VG247", "Phil Hooker, Rockstar North", "2018", game=RDR)),
        (31.38, 36.20, PILL("IGN", "Luke Reilly", "Nov 2026", game=G6)),
        (41.07, 45.90, PILL("IGN · Kotaku reviews", "Nov 2026", game=G6)),
        (53.23, 59.50, Q(G6, "A retraction from the intentional clunk of Red Dead Redemption 2.", "intentional clunk", "Eurogamer", "Chris Tapsell", "Nov 2026")),
        (60.05, 63.30, LAB("NO FIRST-PERSON MODE", "b", y=800)),
        (59.62, 63.30, PILL("GamesRadar+", "Josh West", "Nov 2026", game=G6)),
    ],
)

# ---------------------------------------------------------------- 13 presets become weather (system 12: rebuilt)
CH["ch13"] = dict(
    music_db=3.5, card={"num": 12, "a": "PRESETS", "b": "WEATHER"}, vo_off=3.1, tail=2.8, cue=None,
    shots=[
        # POINT "System twelve is the weather. GTA Five had a handful of presets." -> a storm front over the Vice City towers and bay
        (0.00, "gta6-thunderstorm-001", {"speed": 0.95, "see": "the weather: Jason walking through a flooded field after the storm, standing water under a grey sky"}),
        # "GTA Six has a weather system that's local and persistent" -> a pickup on a wet causeway, sun above, a band of rain haze over the water (Kuma Panda capture)
        (5.30, "gta6-rain-drive-005", {"off": 1.8, "see": "a weather system that's local and persistent: a pickup on a wet causeway, sun breaking through above while a band of rain haze hangs over the water"}),
        # "and it sits on Red Dead's water." -> the misty Red Dead lake
        (9.73, "rdr2-reveal-008", {"speed": 0.85, "see": "it sits on Red Dead's water: a misty lake with a canoe, framed by a tree"}),
        # "Rockstar says GTA Five's weather was a few presets: sunny" -> GTA 5's sunlit hills
        (12.33, "gta5-gp-007", {"speed": 0.75, "see": "GTA Five's weather was a few presets: sunny, a plane over the sunlit Los Santos hills"}),
        # "rainy, overcast." -> GTA 5's wet grey downtown street
        (17.49, "gta5-gtao-safehouse-032", {"see": "rainy, overcast: cars racing down a wet, grey downtown street at dusk"}),
        # "GTA Six's is much more granular." -> one purple storm parked over the Catalan Key highway, evening traffic underneath (GTA6Videos re-upload); the Edge quote
        (20.37, "gta6-extreme-weather-007", {"off": 1.5, "speed": 0.75, "see": "GTA Six's is much more granular: a single purple storm cell parked over the Catalan Key highway, evening traffic streaming beneath it"}),
        # "Wind moves the waves, islands shelter the water" -> (capture pending)
        (23.50, "gta6-t1-009", {"speed": 0.6, "see": "wind moves the waves, islands shelter the water: an airboat crossing the open swamp water"}),
        # "and storms buffet aircraft." -> the plane banking into the storm front
        (27.63, "gta6-thunderstorm-013", {"see": "storms buffet aircraft: a biplane under a thunderstorm as a lightning bolt strikes beside it"}),
        # "The new system is localized and persistent." -> (capture pending)
        (30.24, "gta6-thunderstorm-011", {"see": "the new system is localized and persistent: a biplane lifting off a wet runway under one storm cell, lightning on the horizon"}),
        # "You can see a storm pouring in the distance, and puddles stick around." -> (capture pending)
        (34.62, "gta6-thunderstorm-009", {"see": "a storm pouring in the distance, and puddles stick around: a red biplane on a rain-soaked runway, puddle reflections, the storm on the horizon"}),
        # "Creative Bloq's reviewer found planes handle differently in wind, rain and cloud." -> the plane under the dark cloud, into the cloud
        (39.67, "gta6-storm-flight-003", {"see": "planes handle differently in wind, rain and cloud: a light plane flying beneath a dark storm cloud over the towers, then into it"}),
        # "The water comes from Red Dead. In twenty eighteen, Rockstar touted water" -> riding along the river in the pine valley
        (45.72, "rdr2-gp1-085", {"speed": 0.9, "see": "the water comes from Red Dead: riding behind Arthur along a river in a pine valley"}),
        # "that disturbs naturally around animals" -> horses in the water at sunset
        (51.79, "rdr2-pc-010", {"speed": 0.6, "see": "water that disturbs naturally around animals: horses reflected in the water at sunset"}),
        # "characters and objects." -> wolves and a bear at the river
        (54.49, "rdr2-gp1-094", {"speed": 0.75, "see": "around animals, characters and objects: wolves and a bear at the river below the waterfall"}),
        # "In GTA Six, IGN noticed rings of ripples under a helicopter's downwash." -> the hover over the swamp water
        (57.29, "gta6-heli-water-003", {"see": "rings of ripples under a helicopter's downwash: a helicopter hovering low over still swamp water, ripples spreading"}),
        # TAKEAWAY "So this one is neither parent's: GTA Five's weather" -> GTA 5's rain on the docks
        (64.42, "gta5-ps4ann-014", {"see": "GTA Five's weather: a fuel tanker on the wet docks at night"}),
        # "rebuilt for Leonida, running over Red Dead's water." + breather -> the helicopter rising off the swamp water, its own sound (rain-on-water capture pending)
        (68.56, "gta6-rain-approach-006", {"nat": True, "see": "rebuilt for Leonida, running over Red Dead's water: a dark rain front rolling in over the sea beyond the beach, its own sound up"}),
    ],
    gfx=[
        (3.00, 74.00, {"type": "prog", "num": 12}),
        (12.33, 17.40, PILL("Edge", "Aaron Garbut, Rockstar", "Oct 2026", game=G5)),
        (20.37, 27.10, Q(G6, "This game is much more granular.", "much more granular", "Edge", "Aaron Garbut, Rockstar North", "Oct 2026", width=800, size=44)),
        (30.24, 34.50, PILL("Game Informer", "Owen Shepherd, Rockstar", "Sep 2026", game=G6)),
        (39.67, 45.60, PILL("Creative Bloq", "Ian Dean", "Nov 2026", game=G6)),
        (48.72, 51.70, PILL("VG247", "Rockstar interview", "2018", game=RDR)),
        (57.29, 64.30, PILL("IGN", "Luke Reilly", "Nov 2026", game=G6)),
    ],
)

# ---------------------------------------------------------------- 14 sixty becomes thirty (system 13: rebuilt)
CH["ch14"] = dict(
    card={"num": 13, "a": "SIXTY", "b": "THIRTY", "kick": "SYSTEM · FRAMES PER SECOND"}, vo_off=3.1, tail=2.8, cue=("cue_d_world", 0.0),
    shots=[
        # POINT "System thirteen is the frame rate. GTA Six runs at thirty frames per second" -> a reflective wet night street (capture pending)
        (0.00, "gta6-neon-drive-003", {"speed": 0.95, "see": "the frame rate, light and detail: a car driving Ocean Drive at night past the neon Art Deco hotels, their light reflecting on the road"}),
        # "like Red Dead Two, and spends the rest on light and detail." -> the rider beside the train at dusk
        (5.78, "rdr2-t3-029", {"speed": 0.8, "see": "like Red Dead Two, and spends the rest on light and detail: a rider galloping beside a train at dusk"}),
        # "GTA Six targets thirty frames per second on every console" -> steady gameplay at the swamp dock
        (10.51, "gta6-night-drive-2-003", {"see": "targets thirty frames per second on every console: a pickup driving a dark suburban road at night, steady under the streetlights"}),
        # "PS Five Pro included." -> the night aerial over Vice City
        (14.94, "gta6-t1-015", {"speed": 0.75, "see": "PS Five Pro included: an aerial over the Vice City skyline and bay at night"}),
        # "IGN notes that Red Dead Two was locked to thirty as well." -> the night-city aerials matched, GTA VI wipes to Saint Denis on "Red Dead"
        (17.93, {"split2": {"a": G6, "b": RDR, "clips": {G6: ("gta6-launch-030", 0.0, {"speed": 0.8, "see": "GTA Six at thirty: a man hanging from a helicopter over the night city"}),
                                                         RDR: ("rdr2-pc-014", 0.0, {"speed": 0.85, "see": "Red Dead Two was locked to thirty as well: an aerial over the Saint Denis plaza at night"})},
                            "wipeAt": 19.10 - 17.93 - 0.25, "wipeDur": 0.6}}),
        # "The base version uses ray-traced reflections and global illumination" -> (capture pending)
        (22.77, "gta6-neon-drive-001", {"see": "ray-traced reflections and global illumination: neon hotel light reflecting off the road under a car at night"}),
        # "and PS Five Pro adds ray-traced shadows." -> the lit bar interior
        (27.19, "gta6-t2-046", {"see": "PS Five Pro adds ray-traced shadows: a waterfront bar interior lit through the windows"}),
        # "Digital Foundry found that GTA Five Enhanced on PC uses a similar ray-tracing approach." -> GTA 5's car on a wet neon street
        (31.28, "gta5-gp-093", {"speed": 0.7, "see": "GTA Five Enhanced uses a similar ray-tracing approach: a car on a wet neon-lit street at night"}),
        # "The leap is in the assets, the characters and the materials." -> Jason and Lucia close in a sunlit kitchen: skin, braids, fabric (MonkeyKingHero capture)
        (37.47, "gta6-romance-lucia-043", {"off": 4.71, "speed": 0.8, "see": "the assets, the characters and the materials: Jason shirtless and Lucia in braids close together in a sunlit kitchen, skin, hair and fabric in the window light"}),
        # "John Linneman calls it the smoothest GTA game in history" -> steady fast driving (capture pending)
        (42.49, "gta6-neon-drive-006", {"speed": 0.85, "see": "the smoothest GTA game in history: a steady night drive down Ocean Drive past the lit hotels"}),
        # "Every previous entry ran worse on its original hardware." -> GTA 5's night traffic on the PS4 announce
        (50.11, "gta5-ps4ann-013", {"speed": 0.65, "see": "every previous entry ran worse on its original hardware: GTA Five's night traffic headlights"}),
        # "TechRadar says Rockstar built on everything that made Red Dead Two" -> a helicopter crossing the bayou toward the skyline
        (53.90, "gta5-gp-097", {"see": "Rockstar built on everything that made Red Dead Two and GTA Five technically excellent: a parachute descending over a Los Santos desert town"}),
        # "Red Dead Two and GTA Five technically excellent." -> Red Dead's golden-hour plains
        (57.82, "rdr2-gp1-009", {"see": "everything that made Red Dead Two and GTA Five technically excellent: golden-hour plains under scattered clouds"}),
        # TAKEAWAY "So the tech isn't either parent's." -> the highway into Vice City at sunset
        (61.72, "gta6-t1-002", {"speed": 0.8, "see": "the tech isn't either parent's: an aerial over the packed highway into Vice City at sunset"}),
        # "It was rebuilt for Leonida, on Red Dead's frame rate." + breather -> night street reflections, own sound (capture pending)
        (64.32, "gta6-night-drive-024", {"speed": 0.95, "nat": True, "see": "rebuilt for Leonida, on Red Dead's frame rate: a pickup driving lit Vice City streets at night, light on the road and traffic ahead, engine sound up"}),
    ],
    gfx=[
        (3.00, 69.00, {"type": "prog", "num": 13}),
        (11.92, 14.85, LAB("30 FPS · EVERY CONSOLE", "b", y=800)),
        (10.51, 14.85, PILL("Rockstar Newswire, via Game Informer", "Nov 2026", game=G6)),
        (17.93, 22.70, PILL("IGN", "Luke Reilly", "Nov 2026", game=RDR)),
        (22.77, 27.10, PILL("Kotaku · Marc Chambers, Rockstar", "Nov 2026", game=G6)),
        (31.28, 37.40, PILL("Digital Foundry, via Notebookcheck", "Sep 2026", game=G5)),
        (42.49, 50.00, Q(G6, "The smoothest GTA game in history, at least at launch.", "smoothest GTA game in history", "Digital Foundry", "John Linneman, via GamesRadar+", "Nov 2026")),
        (53.90, 57.70, PILL("TechRadar", "Rob Dwiar", "Nov 2026", game=G6)),
    ],
)

# ---------------------------------------------------------------- 15 Los Santos becomes Vice City (system 14: GTA 5's half)
CH["ch15"] = dict(
    music_db=-1.0, card={"num": 14, "a": "LOS SANTOS", "b": "VICE CITY"}, vo_off=3.1, tail=2.8, cue=None,
    shots=[
        # POINT "System fourteen is the world itself." -> Vice City from the air
        (0.00, "gta6-switch-003", {"see": "the world itself: Lucia skydiving over the Vice City skyline and its islands"}),
        # "Vice City, the heists, the phone, the radio, the driving: this is GTA Five's half." -> a Vice City drive (capture pending)
        (3.50, "gta6-switch-002", {"speed": 0.9, "see": "Vice City, the heists, the phone, the radio, the driving: a red convertible driving a Vice City street at night"}),
        # "this is GTA Five's half." -> the Los Santos skyline from the hills
        (8.88, "gta5-ps5out-002", {"speed": 0.65, "see": "this is GTA Five's half: the hazy Los Santos skyline from the Vinewood hills"}),
        # "Vice City first starred in its own game in two thousand and two." -> the Art Deco hotels of Ocean Drive; VICE CITY 2002 stamp
        (11.66, "gta6-ocean-walk-011", {"see": "Vice City first starred in two thousand and two: Jason walking a Vice City sidewalk past a red convertible and a cafe awning"}),
        # "GTA Six brings it back, dramatically expanded." -> past the city: Jason's scooter onto the long Keys bridge, the old bridge alongside (The Macho Pixel Gaming capture)
        (15.94, "gta6-keys-scooter-006", {"off": 5.6, "speed": 0.9, "see": "GTA Six brings it back, dramatically expanded: Jason riding a scooter out onto the long Keys bridge, open water and the old bridge alongside"}),
        # "Rockstar's own line: the darkest side" -> the neon night
        (20.29, "gta6-t1-012", {"speed": 0.75, "see": "the darkest side: a woman standing through a car sunroof in the neon night city"}),
        # "of the sunniest place in America." -> the crowded beach by day
        (23.45, "gta6-launch-023", {"speed": 0.6, "see": "the sunniest place in America: a biplane trailing pink smoke over the crowded beach"}),
        # "Edge reports the map is roughly twice the size" -> the Keys bridges from the air
        (25.49, "gta6-t1-018", {"speed": 0.6, "see": "the map is roughly twice the size: the Keys bridges over turquoise ocean from the air"}),
        # "of GTA Five's." -> GTA 5's island from very high
        (28.30, "gta5-gp-011", {"speed": 0.65, "see": "twice the size of GTA Five's: a very high aerial of the mountainous island coastline"}),
        # "nearly as large as GTA Four, GTA Five and Red Dead Two combined." -> the three worlds side by side
        (31.76, {"split3": {"clips": {G5: ("gta5-ps5ann-027", 0.0, {"see": "GTA Five: the skyline from a penthouse at dusk"}),
                                      RDR: ("rdr2-reveal-005", 0.0, {"see": "Red Dead Two: a misty pine forest with god rays"}),
                                      G6: ("gta6-thunderstorm-023", 0.0, {"speed": 0.85, "see": "combined: a biplane banking over the Leonida sprawl at golden hour"})},
                            "focus": {G5: 960, RDR: 960, G6: 960}}}),
        # "Heists are GTA Five's, and they're back" -> the heist corkboard
        (39.52, "gta5-gp-107", {"see": "heists are GTA Five's: the crew dossiers pinned on the heist corkboard"}),
        # "petty theft up to bank jobs." -> Jason holding up the metro passengers, Rob / Threaten prompts on screen (Mike The Goon capture)
        (43.89, "gta6-subway-shootout-020", {"off": 1.85, "speed": 0.9, "see": "from petty theft up to bank jobs: Jason pulls his pistol on the metro passengers, who cower in their seats, the Threaten prompt on screen"}),
        # "The phone is still the hub, now with an Instagram-style app and texts from your partner." -> Jason scrolling the social feed
        (46.93, "gta6-phone-feed-001", {"see": "the phone is still the hub, now with an Instagram-style app: Jason scrolling the social feed on his phone"}),
        # "Shacknews counted more than twenty radio stations" -> the in-car station selector scrolling through the logos (Games & Apps Tutorials capture)
        (51.83, "gta6-radio-select-003", {"off": 3.0, "see": "more than twenty radio stations: the in-car radio selector scrolling past Gloriana Blues Radio, La Ola, Stockyard FM and The Wipe"}),
        # "plus podcasts you can hear outside the car." -> Jason on foot
        (55.51, "gta6-t2-003", {"speed": 0.6, "see": "podcasts you can hear outside the car: an old man in a Hawaiian shirt walking past his pickup"}),
        # "And the driving. Kotaku says the streets are narrower, with far more cars" -> dense traffic (capture pending)
        (58.04, "gta6-t1-034", {"speed": 0.6, "see": "and the driving: Jason's hands on the pickup's steering wheel"}),
        # "the streets are narrower, with far more cars" -> a white SUV slipping into a crowded junction between a flatbed and cars (JAYF capture)
        (60.52, "gta6-highway-traffic-031", {"off": 2.8, "see": "the streets are narrower, with far more cars: a white SUV squeezing between a flatbed truck and cars into a crowded junction under an overpass"}),
        # "just driving is more exciting than it's ever been in the franchise." -> a motorbike threading downtown traffic under the overpasses (Maoui Gaming capture)
        (63.85, "gta6-ragdoll-parkour-001", {"off": 2.5, "speed": 0.95, "see": "just driving is more exciting than it's ever been: a motorbike threading between cars and pickups under the downtown overpasses"}),
        # TAKEAWAY "So everything you do in Leonida happens in GTA Five's world." -> Jason on a Vice City corner
        (68.46, "gta6-t2-007", {"speed": 0.6, "see": "everything you do in Leonida: the porch view over a yard with pickups and a boat"}),
        # "That's GTA Five's half, and it's the whole map." + breather -> a sedan on an elevated Vice City highway into the low sun (GTA VI Insider capture; its audio may carry the car radio, so no nat)
        (72.65, "gta6-airport-drive-009", {"off": 4.0, "see": "that's GTA Five's half, and it's the whole map: chase cam on a white sedan cruising an elevated Vice City highway into the low sun, overpasses and sign gantries ahead"}),
    ],
    gfx=[
        (3.00, 77.00, {"type": "prog", "num": 14}),
        (11.66, 15.80, LAB("VICE CITY · 2002", "b")),
        (15.94, 20.20, PILL("Game Informer", "Charles Harte", "Jan 2026", game=G6)),
        (20.29, 25.40, Q(G6, "Vice City, USA. The darkest side of the sunniest place in America.", "darkest side of the sunniest place", "Rockstar Games", "rockstargames.com/VI", "2026")),
        (25.49, 28.25, PILL("Edge", "Simon Parkin", "Oct 2026", game=G6)),
        (39.52, 43.80, LAB("HEISTS", "g", y=800)),
        (39.52, 43.80, PILL("Game Informer 2012 · Game Informer review", "Nov 2026", game=G5)),
        (46.93, 51.70, PILL("Kotaku · Shacknews reviews", "Nov 2026", game=G6)),
        (51.83, 55.40, PILL("Shacknews", "Bill Lavoy", "Nov 2026", game=G6)),
        (59.53, 68.30, Q(G6, "The act of just driving a car is so much more exciting than it's ever been in the franchise.", "more exciting than it's ever been", "Kotaku", "Zack Zwiezen", "Nov 2026", y=300, size=40)),
    ],
)

# ---------------------------------------------------------------- 16 the verdict
CH["ch16"] = dict(
    card=None, vo_off=2.2, tail=5.0, cue=None,
    shots=[
        # "Fourteen systems. Ten are Red Dead's. Three were rebuilt for Leonida. And one is GTA Five's: the world you do all of it in." -> the tally board
        (-2.20, {"lineage": {"mode": "tally"}}),
        # "So which game is GTA Six the sequel to? The reviewers split." -> a held look over Vice City at sunset, the question left open (kenny HD gaming capture)
        (12.00, "gta6-gym-event-002", {"off": 0.3, "speed": 0.95, "see": "which game is GTA Six the sequel to: Vice City's hotels and a half-built tower held against a golden sunset sky"}),
        # "GamesRadar's Josh West calls it a true sequel to Red Dead Two." -> Arthur riding toward the posse at sunset; the quote
        (17.20, "rdr2-gp1-087", {"speed": 0.9, "see": "a true sequel to Red Dead Two: Arthur riding toward the posse at sunset"}),
        # "VICE calls it Red Dead Two's writing and character work" -> Arthur's face in the dark
        (22.38, "rdr2-t3-028", {"speed": 0.85, "see": "Red Dead Two's writing and character work: Arthur Morgan's face in the dark"}),
        # "set in the chaos of GTA's world." -> a police car and a mobility scooter on a Vice City street
        (26.48, "gta6-ps5feat-013", {"speed": 0.75, "see": "set in the chaos of GTA's world: a police car and a mobility-scooter rider on a Vice City street"}),
        # "The numbers don't settle it either." -> Jason walking the caged prison yard; the Metacritic pill
        (29.93, "gta6-t2-017", {"speed": 0.7, "see": "the numbers don't settle it: Jason walking through the caged prison yard"}),
        # "Red Dead Two and GTA Five both scored ninety-seven on Metacritic." -> Red Dead wipes to GTA 5 on "GTA Five"; the two 97 stamps
        (33.06, {"split2": {"a": RDR, "b": G5, "clips": {RDR: ("rdr2-gp1-021", 0.0, {"speed": 0.7, "see": "Red Dead Two scored ninety-seven: a rider silhouetted into the setting sun"}),
                                                         G5: ("gta5-mft-069", 0.0, {"see": "GTA Five scored ninety-seven: a foggy night street under police lights"})},
                            "wipeAt": 34.11 - 33.06 - 0.25, "wipeDur": 0.6}}),
        # "GTA Six holds a ninety-nine." -> neon club lights; the 99 stamp
        (38.95, "gta6-outnow-002", {"speed": 0.7, "see": "GTA Six holds a ninety-nine: neon club lights, a blurred figure"}),
        # "So here's the answer. It's both. And it outgrows both. GamesRadar again..." -> the question board: BOTH.
        (42.20, {"lineage": {"mode": "question", "tot": 29.42}}),
        # "Thirteen years ago, Rockstar got stuck." -> GTA 5's highway at sunset
        (56.57, "gta5-nextgen20-036", {"see": "thirteen years ago, Rockstar got stuck: a car cruising the Los Santos highway past power pylons at sunset"}),
        # "It built a cowboy game to get unstuck." -> riders galloping into the low sun
        (61.37, "rdr2-t3-005", {"speed": 0.9, "see": "it built a cowboy game to get unstuck: riders galloping past the camera into the low sun"}),
        # "And then it brought everything home." -> the hook's GTA VI hero shot returns (callback, listed in BRIEF-r14 §5)
        (64.64, "gta6-t2-008", {"callback": True, "see": "and then it brought everything home: Jason driving through Leonida, the hook's shot returning"}),
        # the board returns, lit, for the last breath
        (68.62, {"lineage": {"mode": "question", "t0": 26.42, "tot": 29.42}}),
    ],
    gfx=[
        # the fourteen tokens scale in under "Fourteen systems"; ten go oxblood on "Ten", three go pink on "Three", one goes green on "one"
        (-2.20, 11.80, {"type": "tally", "of": 14, "lit": 14, "sides": "rrrrrrrrrprppg",
                        "at": [2.0 + 2.2 + i * 0.09 for i in range(9)] + [3.79 + 2.2] + [2.0 + 2.2 + 9 * 0.09] + [3.79 + 2.2 + 0.09, 3.79 + 2.2 + 0.18] + [6.82 + 2.2],
                        "y": 430, "title": "FOURTEEN SYSTEMS", "titleY": 230, "titleAt": 0.0}),
        (17.20, 22.00, Q(RDR, "GTA 6 is a true sequel to RDR2.", "true sequel to RDR2", "GamesRadar+", "Josh West", "Nov 2026", width=900, size=44)),
        (22.38, 29.60, Q(G6, "A mix of Red Dead Redemption 2's masterful writing and character work, but set in the chaos of Grand Theft Auto's world.", "set in the chaos of Grand Theft Auto's world", "VICE", "Brent Koepp", "Nov 2026", size=40)),
        (29.93, 33.00, PILL("Metacritic", "as of Nov 21, 2026", game=G6)),
        (33.06, 42.00, LAB("RED DEAD 2 · 97", "a", y=800)),
        (34.11, 42.00, LAB("GTA V · 97", "g", x=640, y=800)),
        (38.95, 42.00, LAB("GTA VI · 99", "b", x=1020, y=800)),
        (42.20, 71.62, {"type": "title", "text": "BOTH.", "size": 170, "y": 200, "sub": "AND IT OUTGROWS BOTH", "subY": 420, "subAt": 45.55 - 42.20, "ruleAt": 47.14 - 42.20, "ruleY": 500}),
        (47.73, 56.00, Q(G6, "A better overall experience than GTA 5, and more entertaining than Red Dead Redemption 2.", "better overall experience", "GamesRadar+", "Josh West", "Nov 2026", y=640, width=1100, size=40)),
    ],
)
