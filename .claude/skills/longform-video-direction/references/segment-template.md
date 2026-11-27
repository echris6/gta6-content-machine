# Segment template: point → breakdown → takeaway

Every segment of a narrated long-form video follows this shape. the reviewer on r13: "each segment starts with the point and then gets broken down until there's some sort of takeaway or conclusion at each of the 14 segments."

```markdown
## NN · <X becomes Y> · segment N / <total> · side: <A's half | B's half | rebuilt> · target 60–90 s

POINT (sentence 1, ≤ 20 words)
"<Segment N> is <the thing>. In <the new game> <what it does>, and <which parent it comes from>." [fact id]
  SEE: the thing itself, one shot, held 4–6 s, cut on the word that names it.

BREAKDOWN (3–6 facts, wording as in the facts file's "Say" list, order: origin → now → what changed)
- <fact> [id] · SEE: <what is on screen> · SOURCE: <library id | query | capture | still> · SOUND: <muted | clip>
- <fact> [id] · SEE: … · SOURCE: …
- <fact> [id] · SEE: … · SOURCE: …

TAKEAWAY (last sentence, ≤ 20 words)
"So <what it means for the player>: that's <A>'s half." | "…: that's <B>'s half." | "…: rebuilt for <the new world>."
  SEE: hold 4–6 s on the segment's best clip, then the breather (2–4 s, clip sound where the clip has it).

No bridge sentence. The next chapter card does the turn.
```

## Rules of thumb

- The point names the subject before any attribution. "System three is how you talk to strangers" first; "Nelson says" comes in the breakdown.
- The breakdown keeps the sourced wording. Structure changes; facts do not.
- The takeaway is for the viewer ("the moment you drive north out of the city, you're playing Red Dead's half"), not a summary of the facts.
- One side tag per segment, chosen honestly. If a system is genuinely mixed, say "rebuilt" and count it that way at the verdict.
- 0.4 s of air after the point and before the takeaway in the VO (a sentence break the TTS will respect: a full stop and a new paragraph).
- Cut the old bridge sentences ("And in a city that crowded… You've used it before."). The card turns the page; the VO does not have to.

## Worked example (GTA6 x RDR2, system 8)

> **POINT.** System eight is the animals. GTA 6 hunts, fishes and studies its wildlife the way Red Dead 2 did, and Rockstar says that's where it came from. [J03]
>
> In 2018, Rockstar said Red Dead 2 had around two hundred animal species, each with its own AI. [J01] Leonida has over a hundred and seventy, across land, air and sea. Game Informer reports that Rockstar built them on its Red Dead work. [J02] Studying animals is back too. [J03] So are rare and legendary animals you can track. [J04] And hunting shipped. Kotaku's reviewer hit the gym in the morning, then drove north to hunt. Creative Bloq watched a doe and a buck through Jason's rifle scope, until the shot rang out. [J05] Shacknews counted more than a hundred animals and fish to catch, hunt, or pet. [J06] Even fishing kept its rule: it's about choosing the right bait. [J07]
>
> **TAKEAWAY.** So the moment you drive north out of Vice City, you're playing Red Dead's half of the game. [J05]

SEE for the point: a GTA 6 gameplay capture of Jason aiming at a deer (the library has none; sourced). SEE for "fishing": a fishing capture, not a lake. Nothing in this segment plays on a mood shot.
