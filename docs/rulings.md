# Director's rulings on the script review

December 26, 2026. These answer the questions the script writers, reviewers, and the continuity pass left
for the director (the `unresolved` lists of the script workflow, `docs/continuity.md` § 11, and the
scripts' own flags). They stand with bible Appendix C; where a ruling amends the bible or
`docs/sound.md`, the ruling wins. Scene authors follow the scripts, read through these rulings.

## Sound

1. **Women in public.** The sway is the visible Peace-cry. A Woman in public sways
   (`Woman.swaying`) in every section, but the `peacecry` hum is heard only where `docs/sound.md`
   places it (§ 4 and § 19). The bible's "always the hum" is amended accordingly. Scripts that
   kept Women out of public places for this reason may stay as they are.
2. **Built-in contact sounds.** Feeling, shattering, and transfixing are silent unless the cue sheet
   places a tap or a snap (`sound=False` by default).
3. **The unseen Sphere in § 17.** Lay the `unseen` low tone at depth 0 under s17.006 to s17.016 and
   s17.031 to s17.035, as § 15 and § 16 do, so his voice from nowhere sounds the same throughout.
4. **S17's small effects.** `arrive` on "descend" (s17.016) and `depart` on "ascend" (s17.019), by
   `docs/sound.md` § 6.2's own definitions. Confirmed.
5. **The Point's hum in § 20.** Start `buzz` quietly on "checked our flight", so it is already
   sounding when the narration names the humming noise (the book's order), and let it grow there.
6. **Confirmed as the scripts place them.**
   - `st_hue` on "the sparing use of Color" in s10.053b.
   - `review` from "pencil" in § 8.
   - The chirps during s14.044's flashback.
   - The card phrase, played by `part_open()`.
   - The credits crawl, timed to the 180 s `credits` cue.

## Picture

7. **Cuts inside a sentence.** Two exceptions to bible § 8.2 are confirmed, and there are no others.
   - The hard cut on "breakfast-bell" in s14.100: the dream breaks.
   - The cut after the colon between s14.012a and s14.012b, at a change of speaker and place.
8. **Fog.** In § 16 the strip turns from `FOG_STANDARD` to `FOG_CLEAR` on "the absence of Fog". In
   § 1 the first strip uses `FOG_STREET`. Confirmed.
9. **The Square's house.** The plan's door widths stand. The rule every script now keeps stands
   too: adults change rooms only by a cut, and the Wife is never shown inside the Women's passage.
   The drawing must still be right. The passage's north wall opens where each strip apartment's
   mouth meets it (a gap the width of the mouth), so a plan view never shows a Woman walled in.
   Library pass 2 makes the gap; no script moves through it.
10. **Perimeters in § 7 (s07.006).** No yardstick with a 3 ft tick. Unroll each perimeter into a
    bar, and span the bars' range with one bracket labeled *about 3 ft* (`STONE`, italic, note
    size). R = 0.50 and 11 in to the unit stand.
11. **§ 7's jam.** The 1.0 u Men's door of "your house" in s07 is a local exception, stated in the
    script. Confirmed.
12. **Where the Square sleeps.** He sleeps in his chamber, the bedroom, and § 21 wakes there, as
    the book has it (continuity fix 8). Bible § 6.3 now reads "§ 21 wakes in his chamber, the
    bedroom".
13. **§ 20** is two parts, `S20A` and `S20B`, both `FlatScene`s. Its voices are `point` and
    `sphere`.
14. **§ 12's second part is `S12C`.** `S12B` is the Part II title page. In `docs/sound.md`:
    - "S12B, § 12, part 2" is `S12C`;
    - "P2" is `S12B`;
    - § 3, § 7, § 15, and § 20 are now two parts each.
    The cues are keyed to line ids and hold.
15. **Drop heads.** The running heads of § 1 (FLATLAND / PART I / THIS WORLD) and § 13 (PART II /
    OTHER LANDS) stay unspoken; the cards show them. The publisher's and printer's imprints are
    read, as the review restored them.
16. **§ 3's footnote** is read at its anchor, after s03.018. Confirmed.
17. **The imagined figures.** The "monstrous Irregular Isosceles" of § 16 is a dashed imagined
    figure that dissolves. Every imagined, feared, or counterfactual figure is
    `x.hypothetical()`.
18. **Schools.** The pupils of § 5 and § 9 are one mixed class: mostly small Equilaterals, with a
    few Squares and Pentagons.
19. **Also confirmed.**
    - The § 5 triptych without the shrinking compound word.
    - § 11's Causes as a ring of districts in diagram space.
    - The book's p. 32 hexagon drawn regular.
    - "showing" for "shewing" in a plate caption; the narration keeps the book's "shew".

## Voices and text

20. **Pantocyclus** is said PAN-to-sy-clus, as in pantograph. s12.001b, "Attend to your
    Configuration.", keeps the `pantocyclus` voice: it is the voice of his doctrine in a street
    Circle's mouth.
21. **Spelling.** The narration and captions keep the owner's American spelling. These spellings
    are now in `flatland/text.py`:
    - "worshiped" and "movable";
    - "burned in upon my brain" (s19.030);
    - "marvelous" and "neighborhood".
    Archaic forms that are not British spellings stay ("shew", "amongst").
22. **Split sentences.** Where a line was split inside a sentence, with no punctuation and no
    change of speaker, its pause is 0.15 s, so the sentence runs on: s10.009a, s10.032a, and
    s10.049a.
23. **Pronunciation fixes** take effect without manual deletion. `film/voice/spoken.jsonl`
    records what each clip was spoken from, and `tools/clean_voice.py` (run by the voicing daemon
    before every sweep) moves aside the clips whose line now reads differently.
23a. **Speaking rates.** All 1,515 lines were voiced and audited on December 26 (no truncation, no
    clipping, peaks at most 0.97). Three voices were too fast to follow, and were slowed and
    voiced again in `flatland/cast.py`:
    - the King, from 0.98 to 0.90 (median 3.2 words a second);
    - the Wife, from 1.0 to 0.88 (3.9 words a second);
    - the policemen (`isosceles`), from 1.08 to 1.0.
    For comparison, the narrator's median is 2.6 words a second.
23b. **Reverberant voices do not hold the scene.** The Sphere, his unseen voice, the Point,
    Pantocyclus, the herald, and the crowd carry a synthetic room. Its tail, 1.6 to 3.3 s, is part
    of each clip, so the line held the scene until it died away: about 2 s of dead air after every
    Sphere line, 6.2 min in all.
    - A line holds the scene only until its last word ends plus 0.35 s (or to its animations'
      end, if later). The rest of the clip plays on under the pause and the next line.
    - The library splits the speech (`Sound.trim`): the head is played, and the tail is added as
      a plain `Sound` at the head's end, so the tail makes no caption and does not trigger
      ducking.
    - Clips whose tail is shorter than 0.35 s are unchanged.
    This is built in library pass 2, in `FlatMixin._speak` and everywhere else a line is spoken.

## Library (for library pass 2)

24. Rename the character id `counsellors` to `counselors`, keeping the old key as an alias.
25. `Figure.speak()` and `Figure.face(figure)` read the figure's eye and the target when the
    animation begins, not when the call is written (s21 LR25, continuity request 5).
26. In 3D, "width w at C" in the scripts means the visible frame width w, as the built `zoom(width)`
    gives it.
27. The open requests in `docs/library_requests.md` are built in library pass 2, in the merged form
    the continuity pass gave them.
28. **The sight strip's curve.** `SightStrip(curve=True)` keeps the backing the library built
    (about 390 px at 1080p, the curve above the strip). The diagram sections that use it are framed
    for it. The plain strip keeps bible § 4.1's 130 px. Bible § 4.1 now states both heights.
29. **Long section cards.** On a title of three lines (`lib_card_section_long.png`, § 19) the
    lower rule sits on the last line's descenders. Give the rules the same clearance from the
    title on both sides, measured from the ink, not the baseline.
30. **The style frames** in `review/lib_*.png` are approved as the film's look, as built: the
    glow (three leaves), figures, house plan, town, street, fog, strips, cards, title page,
    dedication, contents, official texts, credits, Lineland, Pointland, and Spaceland.
