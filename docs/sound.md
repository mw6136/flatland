# Flatland: Sound and Music Plan

The film's score, effects, and mix, specified so that one agent can synthesize every music cue
and every effect in `Python` (`numpy` and `soundfile` only, no samples, no downloads, no licenses),
and so that the scene authors can place every cue. It implements § 11 and § 12 of
`docs/directors_brief.md`; where this plan and the brief differ, the brief wins.

Every technique named here was prototyped before it was written down (scripts in a scratch
folder, `work/sound/`, not in this repository). The numbers
quoted as "measured" come from those prototypes, run with `ManimGX 0.1.1`, `numpy 2.5`, and
`soundfile 0.14` in the project venv. The melodies, chord voicings, and arpeggios in § 4 were
parsed and checked bar by bar by a script, so they can be copied into code as they are.

Contents: 0 decisions · 1 principles · 2 files, names, and levels · 3 cue sheet · 4 themes and
cue scores · 5 synthesis engine · 6 sound effects · 7 the mix · 8 API for scene authors ·
9 acceptance checks · 10 open points.

---

## 0. Decisions at a glance

1. **The texture follows the dimensions.** Pointland is one held tone; Lineland is one chanted
   note over its own drone; Flatland has two voices in front (a melody and a bass), chords only
   broken, and no held harmony larger than a dyad; the Color years add a third, held voice (the
   third of the chord is the "color" of harmony); Spaceland opens to full, wide, held chords of
   four to nine voices with rising arpeggios, the first full harmony of the film.
2. **One key, one family of themes.** Everything grows from the Flatland theme in D minor
   (3/4, a music box over a plucked waltz). Its variations stay on D: F major for the home,
   D Dorian for the Circles, D Lydian and Mixolydian for color, D major for Spaceland, a D
   drone for Lineland, D5 for Pointland. The Pointland tone is the theme's last note, held.
3. **Beds sit 17 to 18 LU under the voice** while it speaks, rise about 6 dB in paragraph
   pauses and fully in longer silences, and section cards carry a 6-second phrase 6 dB under
   the title read.
4. **`ManimGX`'s `Sound.duck()` is not used for beds.** Measured in 0.1.1, a 9 dB duck pumps the
   music back up by 6.9 dB in every 0.45-second pause between lines. Instead, a mixin on the
   scene base class renders each bed when the scene ends (`tear_down`), with a ducking
   envelope that holds through short pauses (§ 7.2), and adds it to the film with a negative
   `time_offset` (verified to land sample-exact).
5. **Seamless loops by construction.** Loops are rendered on a circle (tails folded onto the
   start, reverb and dynamics applied circularly); the prototype loop is bit-identical to the
   middle period of a linear three-period render.
6. **Files**: 47 music cues in `music/` and 55 effect files in `sfx/` under the project root,
   48 kHz, stereo, 24-bit FLAC, normalized to −20 LUFS, true peak ≤ −1 dBTP, with a JSON
   manifest each. The score is rebuilt from code by `tools/render_score.py`.
7. **The finished film** measures −16 LUFS integrated (±0.5), true peak ≤ −1.0 dBTP. The master
   is a fixed gain (about +3.7 dB, measured) and a true-peak limiter at −1.5 dBTP, applied by
   the join step to the float soundtracks, not by `ManimGX`.
8. **Silences are cues.** Thirteen moments land on deliberate silence or a hard cut (marked in
   bold in § 3.3); they are written into the cue sheet like any other cue.

---

## 1. Principles

### 1.1 The dimensions grow, in the music too

| World | Sections | Texture | Instruments | Room |
| --- | --- | --- | --- | --- |
| Prologue (3D void) | front matter | an open chord without a third, collapsing to a dyad | pads, choir, then the music box | space, then parlor |
| Flatland, monochrome | § 1 to § 7, § 11, § 12, § 21, § 22 | two voices: melody + bass; held sounds are dyads (open fifths in public, thirds and sixths at home); triads only broken | music box, celesta, plucked strings, soft pads | parlor (dry, small) |
| Flatland in color | § 8 to § 10 | three voices: held close triads, bright timbres, rhythm, and drums | bright plucks, music box in octaves, celesta, triad pads, thumps, and snares | parlor, brighter |
| The drain | end of § 10 | thirds leave, the tape slows, the filter closes: an open fifth, then one D | the color cue, processed | hall |
| Lineland | § 13, § 14 | one chanted note (A3) over a D drone; the Marriage Chorus is the single four-voice chord | choir voice, organ-like drone, chirps | line (long, dark) |
| The Stranger | § 15 to § 17 | Flatland material thinned out; a cold, high glass cluster; a low tone from nowhere | pads, glass sines, music box fragments | space (a hint) |
| Spaceland | § 18, § 19 | full, wide, held chords (4 to 9 voices); rising 12-note arpeggios; the theme in D major and augmented | pads, choir, harp, celesta, low bell | space (large) |
| The fourth dimension | § 19, § 20 end, dedication | an endless Shepard ascent on D major pentatonic | Shepard celesta, Shepard drone | space |
| Pointland | § 20 | one held tone, D5, dry | sine | none |
| Council, prison | § 10, § 18, § 22 | tolling low bell, low choir dyads; a lonely plucked line | bell, choir, plucked string | hall; cell |

The rule is audible but never explained. It makes Spaceland's first chord, on "I looked, and,
behold, a new world!" (s18.005), the largest musical event of the film, as the brief asks
("the first full harmony"). Two exceptions are deliberate foreshadowings: the short "Space
motif" sting (`st_higher`) whenever the text hints at a third dimension, and the Marriage
Chorus of Lineland (a just-intonation D major chord sung across twenty thousand leagues).

### 1.2 Under the voice

The narration is the film. Music never competes with it.

- Under speech, beds play 17 to 18 LU below the voice (measured 17.5 LU in a simulated mix,
  § 7.1). They rise smoothly in paragraph pauses (about 6 dB in a 1.2-second pause) and fully
  in pauses of 2.5 seconds or more; they stay down through the 0.45-second pauses between lines.
- Melody belongs to the cards, the title sequences, the set pieces with little narration, and
  the pauses. Beds are low in information: slow dyads, sparse plucks, a fragment of the theme
  every 30 to 60 seconds.
- No vocal-like sound sits in the voice's range during speech except the Lineland chant (ducked
  10 dB and kept on a single pitch) and the crowd ambiences (ducked, low-passed, and never
  intelligible).

### 1.3 Effects: sparse, soft, abstract

Effects mark what the text names (the Peace-cry, the tap of feeling, the rain, the King's
chirrup, the Sphere's voice from nowhere, a bell, a door) and nothing else. Violence is abstract
in sound as in picture: lines snap like glass, crowds become rumble, nothing is gory. Women
never speak in the book; the film gives them no chatter, only the Peace-cry the law imposes.

### 1.4 Everything synthesized and deterministic

All audio is computed with `numpy` from fixed seeds (the seed of a cue is
`zlib.crc32(name.encode())`), so the score renders bit-identically on the same machine. No
sample, sound font, or downloaded impulse response is used.

---

## 2. Files, names, and levels

### 2.1 Where things live

| Path (under the project root) | What |
| --- | --- |
| `flatland/music.py` | runtime API for scenes: the music cue table, `music.cue()`, `ScoreMixin` (§ 8) |
| `flatland/sfx.py` | runtime API for scenes: the effect table, `sfx.effect()`, parametric effects (§ 8) |
| `flatland/synth/` | the synthesis engine: `notation.py`, `dsp.py`, `instruments.py`, `reverb.py`, `dynamics.py`, `score.py` (music cue builders), `effects.py` (effect builders) |
| `tools/render_score.py` | renders all cues (or named ones) into `music/` and `sfx/`, writes the manifests, runs the checks of § 9 |
| `tools/master.py` | the film master (§ 7.4) |
| `tools/check_mix.py` | loudness and balance report per scene and for the film (§ 7.5) |
| `music/<name>.flac`, `music/manifest.json` | the score |
| `sfx/<name>.flac`, `sfx/manifest.json` | the effects |
| `film/out/carry/<Scene>.json` | bed positions handed from one part to the next (§ 7.3), written by the final renders (`renders/`); drafts write `drafts/carry/` |

The project root is 180 characters long and Windows long paths are disabled, so names stay
short: `<root>/music/<name>.flac` with names of at most 16 characters is at most 208 characters.

### 2.2 File format and normalization

- FLAC, 48,000 Hz (`ManimGX`'s rate: no resampling at load), 2 channels, 24-bit PCM.
  `ManimGX 0.1.1` decodes such a file exactly (measured: maximum difference 0.0 against `soundfile`).
- A loop file holds exactly one period, `L = round(seconds × 48000)` samples, and plays
  seamlessly when tiled (by `Sound.loop()` or by the mixin).
- Normalization: loops to −20.0 LUFS integrated (measured over two periods, so the gating sees
  the seam); one-shots of 3 seconds or more to −20.0 LUFS integrated; shorter one-shots to a
  maximum momentary loudness (400 ms window, 100 ms hop) of −20.0 LUFS. True peak ≤ −1.0 dBTP
  everywhere (the limiter of § 5.7, circular for loops).
- The play level of a cue is set at playback by its table `level` (dB added to the file), so a
  file never needs re-rendering to rebalance the mix.

### 2.3 Music cues

`level` is the gain applied to the −20 LUFS file, so the cue's open level is `−20 + level`
LUFS before the master (add about 3.7 dB for the finished film). `depth` is the dip while
someone speaks (§ 7.2). `hit` is the moment in the file that is aligned to a word or picture.

**Beds** (loops; played with `self.bed()`, ducked):

| Name | Key, meter, tempo | Period | Level | Depth | Room | Used in |
| --- | --- | --- | --- | --- | --- | --- |
| `bed_plane` | D minor, 3/4, ♩ = 72 | 32 bars, 80.000 s | −9 | 9 | parlor | § 1, 2, 3, 5, 6, contents |
| `bed_home` | F major, 3/4, ♩ = 66 | 32 bars, 87.273 s | −9 | 9 | parlor | § 2, 3, 11, 12, 13, 15, 20, 21 |
| `bed_women` | D minor, 3/4, ♩ = 60 | 24 bars, 72.000 s | −10 | 9 | parlor | § 4, § 12B |
| `bed_iso` | D minor with G♯, 3/4, ♩ = 96 | 32 bars, 60.000 s | −11 | 9 | parlor | § 3, § 5B, § 10A |
| `bed_circles` | D Dorian, 3/4, ♩ = 54 | 24 bars, 80.000 s | −9 | 9 | hall | § 3, 9B, 10A, 11, 12 |
| `bed_irreg` | D Phrygian, 7/8 (2+2+3), ♪ = 168 | 40 bars, 100.000 s | −10 | 9 | parlor | § 6B, § 7 |
| `bed_color` | D Lydian, 3/4, ♩ = 80 | 32 bars, 72.000 s | −10 | 10 | parlor | § 8, § 9 |
| `bed_sedition` | D Mixolydian, 6/8, ♩. = 100 | 48 bars, 57.600 s | −11 | 10 | parlor | § 9, § 10A |
| `bed_gray` | D open fifth, free | 48.000 s | −10 | 8 | hall | § 10B end |
| `bed_line` | D drone, chant on A3, 2/4, ♩ = 72 | 32 bars, 53.333 s | −11 | 10 | line | § 13, § 14 |
| `bed_presence` | D, free | 64.000 s | −9 | 8 | space | § 15, 16, 17 |
| `bed_space` | D major, 6/4, ♩ = 60 | 16 bars, 96.000 s | −8 | 9 | space | § 18, § 19 |
| `bed_council` | D Phrygian, free (4 s grid) | 64.000 s | −9 | 8 | hall | § 10, § 18B, § 22B |
| `bed_rise` | D major pentatonic, Shepard, ♩ = 60 | 40.000 s | −10 | 9 | space | front matter, § 19, § 20 |
| `bed_rise2` | the same, ♩ = 120 | 40.000 s | −9 | 8 | space | § 19C |
| `bed_point` | one tone, D5 | 30.000 s | −12 | 6 | none (dry) | § 20 |
| `bed_prison` | D minor, 3/4, ♩ = 48 | 16 bars, 60.000 s | −8 | 8 | cell | § 22B |
| `bed_cloud` | D minor, 3/4, ♩ = 56 | 24 bars, 77.143 s | −9 | 9 | parlor (wet) | § 22A |
| `swirl` | no key, gliding voices | 20.000 s | −9 | 6 | space (RT 5 s) | § 18A |
| `fall` | descending Shepard, D pentatonic | 10.000 s | −8 | 6 | line | § 19C |

Periods are exact values (bars × beats a bar × 60/tempo); the table rounds them. A loop file
holds `round(period × 48000)` samples (4,189,091 for `bed_home`).

**Features** (one-shots that run under narration; played with `self.bed()`, ducked):

| Name | Length | Level | Depth | Hit | Used in |
| --- | --- | --- | --- | --- | --- |
| `titles` | 70 s | −2 | 3 | 22.0 s (the theme enters) | prologue |
| `review` | 40 s | −8 | 8 | 0 | § 8, the military review |
| `drain` | 40 s | −11 | 8 | 0 | § 10B, color abolished |
| `chorus` | 31 s | −9 | 8 | 12.5 s (the four-voice chord) | § 13B |
| `courtship` | 25 s | −9 | 8 | 18.0 s (exact harmony) | § 13B |
| `newworld` | 26 s | −6 | 6 | 0.5 s (bell and bloom) | § 18A |
| `finale` | 45 s | −4 | 6 | 0 | § 22B, the last shot |
| `credits` | 180 s | 0 | 0 | 0 | end credits |

**Stings and cards** (one-shots, not ducked; played with `self.sting()`):

| Name | Length | Level | Hit | Used in |
| --- | --- | --- | --- | --- |
| `card_flat` | 9.0 s | −6 | 0 | § 1 to § 7, § 11, § 12 |
| `card_color` | 9.0 s | −6 | 0 | § 8, § 9, § 10 |
| `card_line` | 8.0 s | −6 | 0 | § 13, § 14 |
| `card_stranger` | 9.5 s | −6 | 0 | § 15, § 16, § 17 |
| `card_space` | 9.0 s | −5 | 0 | § 18, § 19 |
| `card_point` | 8.0 s | −8 | 0 | § 20 |
| `card_late` | 10.0 s | −6 | 0 | § 21, § 22 |
| `part_one` | 14.0 s | −5 | 0 | Part I card |
| `part_two` | 18.0 s | −5 | 0 | Part II card |
| `st_title` | 6.0 s | −4 | 0.75 s | the FLATLAND title |
| `st_higher` | 5.0 s | −10 | 0 | hints of the third dimension |
| `st_color` | 6.0 s | −8 | 0.4 s | § 8, color discovered |
| `st_hue` | 3.0 s | −12 | 0 | § 10B, the one touch of color left |
| `st_death` | 7.0 s | −2 | 1.5 s | § 10B, "Come death" |
| `st_sentence` | 8.0 s | −6 | 0 | § 18B, § 22B, perpetual imprisonment |
| `st_millennium` | 9.0 s | −8 | 0 | § 15, midnight |
| `st_paradise` | 8.0 s | −8 | 3.0 s | § 19A, "the Paradise" |
| `st_lost` | 4.0 s | −10 | 0 | § 22A, the Cube he cannot see |
| `st_dream` | 12.0 s | −8 | 0 | § 13A, falling into the dream |

### 2.4 Effects

The effect table, its levels, and the recipes are in § 6. Names are unique across music and
effects, because `self.bed()` and `self.sting()` look a name up in both tables.

---

## 3. The music cue sheet

### 3.1 Part map

The line files do not define their parts yet (`"parts": []`). The map below proposes them,
cut at paragraph boundaries where the music changes anyway; durations are estimated from the
measured narrator rate (164 words a minute at `speed=0.95`, `bm_george`) plus each line's pause.
If the parts move, the cues below still hold, because they are keyed to line ids, not to parts.

| Scene | Lines | ≈ min | Card | Music, in order |
| --- | --- | --- | --- | --- |
| S00 | s00.000–040 | 3.0 | (titles) | `titles`, `st_title`, `bed_rise`, `bed_plane`, `part_one` |
| S01 | s01.000–030 | 5.1 | `card_flat` | `bed_plane`, `st_higher` |
| S02 | s02.000–026 | 5.4 | `card_flat` | `bed_plane`, `bed_home`, `st_higher` |
| S03 | s03.000–039 | 8.1 | `card_flat` | `bed_plane`, `bed_iso`, `bed_home`, `bed_circles`, silence |
| S04A | s04.000–037 | 6.8 | `card_flat` | `bed_women` |
| S04B | s04.038–067 | 5.6 | | `bed_women` (carried) |
| S05A | s05.000–034 | 5.8 | `card_flat` | `st_higher`, `bed_plane` |
| S05B | s05.035–063 | 5.7 | | `bed_plane`, `bed_iso`, silence, `bed_plane` |
| S06A | s06.000–025 | 4.8 | `card_flat` | `bed_plane` |
| S06B | s06.026–057 | 6.6 | | `bed_plane`, `bed_irreg`, silence |
| S07 | s07.000–046 | 8.1 | `card_flat` | `bed_irreg`, silence |
| S08 | s08.000–037 | 6.4 | `card_color` | `bed_plane`, `st_color`, `bed_color`, `review` |
| S09A | s09.000–017 | 3.9 | `card_color` | `bed_color`, `bed_sedition` |
| S09B | s09.018–041 | 4.6 | | `bed_sedition`, `bed_color`, `bed_circles` |
| S10A | s10.000–022 | 4.5 | `card_color` | `bed_sedition`, `bed_iso`, silence, `bed_circles`, `bed_council` |
| S10B | s10.023–058 | 5.1 | | `bed_council`, `st_death`, `drain`, `bed_gray`, `st_hue` |
| S11 | s11.000–034 | 6.6 | `card_flat` | `st_higher`, `bed_circles`, silence, `bed_home`, silence |
| S12A | s12.000–023 | 4.9 | `card_flat` | `bed_circles`, `bed_home`, `bed_circles` |
| S12B | s12.024–057 | 6.2 | | `bed_women`, silence |
| P2 | s12b.000–002 | 0.6 | (part card) | `part_two` |
| S13A | s13.000–035 | 5.2 | `card_line` | `bed_home`, `st_dream`, `bed_line` |
| S13B | s13.036–075 | 5.5 | | `bed_line`, `chorus`, `courtship` |
| S14A | s14.000–045 | 6.4 | `card_line` | `bed_line` |
| S14B | s14.046–100 | 6.5 | | `bed_line`, hard cut at the bell |
| S15 | s15.000–052 | 8.6 | `card_stranger` | `bed_home`, `st_higher`, sudden silence, `bed_presence`, `st_millennium` |
| S16A | s16.000–041 | 5.0 | `card_stranger` | `bed_presence`, `st_higher` |
| S16B | s16.042–080 | 5.1 | | `bed_presence`, `st_higher` |
| S16C | s16.081–142 | 5.5 | | `bed_presence`, hard cut on "perish" |
| S17 | s17.000–061 | 6.3 | `card_stranger` | `bed_presence`, cut on "done" |
| S18A | s18.000–052 | 6.7 | `card_space` | `swirl`, `newworld`, `bed_space` |
| S18B | s18.053–080 | 4.5 | | `bed_space`, `bed_council`, `st_sentence` |
| S19A | s19.000–030 | 4.6 | `card_space` | `bed_space`, `st_paradise` |
| S19B | s19.031–069 | 5.5 | | `bed_space`, `bed_rise` |
| S19C | s19.070–112 | 4.9 | | `bed_rise`, `bed_rise2`, `fall`, silence |
| S20 | s20.000–049 | 7.5 | `card_point` | `bed_home`, silence, `bed_point`, `bed_rise` |
| S21 | s21.000–044 | 6.5 | `card_late` | `bed_home`, silences |
| S22A | s22.000–025 | 5.0 | `card_late` | `bed_cloud`, `st_lost` |
| S22B | s22.026–053 | 5.0 | | `bed_council`, silence, `st_sentence`, `bed_prison`, `finale` |
| END | none | 3.0 | | `credits` |

That is 39 scenes and about 3¾ hours with the title sequences, cards, and credits.

### 3.2 Conventions in the cue sheet

- "**card** X with sNN.000" means `self.sting(X)` immediately before the section title line;
  the narrator reads the title over the phrase.
- "**bed** X from sNN.nnn" means `self.bed(X)` immediately before that line; a bed fades in over
  its default 3 seconds while ducked. "→ Y at sNN.nnn" is a crossfade to Y (3 s unless stated).
- A bed still playing at the end of a scene fades out over the last 2 seconds (the final pause
  covers it), unless it is **carried** into the next part of the same section (§ 7.3).
- "on 'words'" means aligned to those words of the line. For an effect shorter than about 1 s,
  use the words as a `say()` span with the sound as its animation. For anything longer, call
  `self.sting(name, at=self.word_time("words"))` (or `hit_at=` for cues whose hit is not at
  their start) after the line: a sound inside `say()` keeps the line playing until the sound
  ends, which would push the next line back by the sting's length.
- "gain −6 (ramp 3)" means `self.bed_gain(layer, -6, ramp=3)`; "gain 0" restores it.
- "Effect `tap`" means `sfx.tap()`, which cycles through the variants `tap1` to `tap4`;
  "ambience X" plays effect loop X on the layer "ambience" with `self.bed()`.
- Rises in paragraph pauses are automatic (§ 7.2) and not repeated below.

### 3.3 Scene by scene

**S00, the prologue** (title page, dedication, contents, Part I card; ≈ 3.0 min).
- t = 0: bed `titles` (ducked 3 dB under the card lines). Its first 22 seconds are the 3D void: an
  open chord without a third while the sheet of paper hangs in the dark and turns to lie flat;
  the chord narrows to a dyad as the paper settles. The theme enters at 22.0 s (the cue's hit):
  start line s00.000 ("FLATLAND") there.
- Sting `st_title` with its hit on the moment the title word foreshortens to a glowing line.
- Lines s00.000–013 (half-title, title page, imprint) under `titles`.
- Bed → `bed_rise` (gain −2, depth 6, crossfade 4) from s00.014 ("To"): the dedication's ascent.
  Effect `fold_up` on "THREE Dimensions" (s00.021), `fold_down` on "ONLY Two" (s00.023);
  gain +3 (ramp 3) from s00.026 ("FOUR FIVE OR EVEN SIX"); gain −6 (ramp 4) from s00.030
  ("MODESTY") through s00.032 (the pull-back that makes the solids small).
- Bed → `bed_plane` (gain −3) from s00.033 ("CONTENTS").
- Sting `part_one` with s00.038 ("PART I") and bed stop (fade 2); s00.040 (the epigraph) closes
  over the phrase's last bars; the 3-second section pause holds the single A3 the phrase ends
  on (the plane seen edge-on).

**S01, § 1 Of the Nature of Flatland** (≈ 5.1 min).
- Card `card_flat` with s01.000. Bed `bed_plane` from s01.001.
- Sting `st_higher` on "higher views" (s01.007): the first glimpse of the third dimension, a
  whisper (−30 LUFS).
- No effects. The 3D penny and the sailors' coast stay under `bed_plane`.

**S02, § 2 Of the climate and houses** (≈ 5.4 min).
- Card `card_flat` with s02.000. Bed `bed_plane` from s02.001.
- Ambience `rain` from s02.005 ("the rain ... from the North"; fade 4), stopped after s02.008
  (fade 4).
- s02.009 (standing for hours on a desolate plain): gain −8 (ramp 2) on "desolate plain";
  ambience `rain_far` on "rain" in the same line (fade 3), stopped after s02.010 (fade 3);
  gain 0 (ramp 4) after s02.010.
- Sting `st_higher` on "Three Dimensions" (s02.016): light introduced from above.
- Bed → `bed_home` from s02.018 (the pentagonal house of the book's figure).
- Effect `tap` (pitch 0.8) where a traveler runs onto the corner of a square house (s02.021).

**S03, § 3 Concerning the Inhabitants** (≈ 8.1 min).
- Card `card_flat` with s03.000. Bed `bed_plane` from s03.001 (sizes, women, the ladder of
  classes, the Law of Nature).
- → `bed_iso` at s03.013 (the rule fails for the Isosceles; their slow rise).
- → `bed_home` at s03.021 (the birth of a True Equilateral, "rejoicing in the country for many
  furlongs round"). Effect `stamp` on "Regular" if the seal is shown (s03.022). Effect
  `door_soft` at the end of s03.023 (the child taken from his proud yet sorrowing parents).
- → `bed_circles` at s03.030 ("How admirable is this Law of Compensation!").
- Effect `snap` (gain −4) on "one another's angles" (s03.038).
- **Silence**: bed stop (fade 2) before s03.039, so "they have all ended thus" lands on nothing.

**S04A, § 4 Concerning the Women, part 1** (≈ 6.8 min).
- Card `card_flat` with s04.000. Bed `bed_women` from s04.001, carried into S04B.
- Ambience `peacecry` (pan +0.3) from s04.021 (Law 2, the Peace-cry), stopped 6 s after the
  line ends (fade 3).
- Effect `tick` four times, 0.6 s apart, from "ticking" in s04.035 ("like the ticking of a
  pendulum"); pan the four ticks −0.3, +0.3, −0.3, +0.3.
- Law 3 (s04.022) and the collisions get no sound: text only, as the notes require.

**S04B, § 4, part 2** (≈ 5.6 min).
- Bed `bed_women` carried from S04A.
- Ambience `peacecry` (gain −2, pan −0.2) from s04.059 (the Working Man's house) to the end of
  s04.061 (fade 4): "only the hum of the Peace-cry".
- Gain −4 (ramp 6) from s04.064 ("truly deplorable"): the bed thins to the end.

**S05A, § 5 Of our methods of recognizing one another, part 1** (≈ 5.8 min).
- Card `card_flat` with s05.000. Sting `st_higher` on "shade as well as light" (s05.001): the
  reader's gifts in 3D.
- Bed `bed_plane` from s05.002, after the tableau sinks into the plane; carried into S05B.
- Effect `tap` (variants 1 to 3) once for each introduction formula (s05.016, s05.017, s05.019),
  where the strangers touch corners; at most six taps in the part.

**S05B, § 5, part 2** (≈ 5.7 min).
- Bed `bed_plane` carried.
- Effect `snap` (gain −4) on "through the diagonal" (s05.037); `door_soft` on "imprisonment"
  (s05.038).
- → `bed_iso` at s05.049 (the Alphabet of angles; the Specimens).
- Effect `page` twice, 0.7 s apart, on "every month" (s05.054): the calendar page turns.
- **Silence**: bed stop (fade 1.5) before s05.059; "expense is the truest economy" lands on
  nothing, then hold 2.0 s of silence before s05.060.
- Bed `bed_plane` (fade 3) from s05.060 to the end.

**S06A, § 6 Of Recognition by Sight, part 1** (≈ 4.8 min).
- Card `card_flat` with s06.000. Bed `bed_plane` from s06.001, carried.
- Ambience `fog` from s06.006 (the Fog paragraph), carried; it is barely audible air (−44 LUFS).

**S06B, § 6, part 2** (≈ 6.6 min).
- Bed `bed_plane` and ambience `fog` carried.
- `murmur` on layer "ambience2" (depth 5) from s06.030 (the ball-room) to the end of s06.038
  (fade 3), with music gain −3 meanwhile. Stop `fog` after s06.038.
- → `bed_irreg` at s06.049 (the failures of the Leaving Examination).
- **Silence**: bed stop (fade 1.5) before s06.056 ("extinguished by a painless death"); the
  section ends cold, with no music under s06.057.

**S07, § 7 Of Irregular Figures** (≈ 8.1 min).
- Card `card_flat` with s07.000. Bed `bed_irreg` from s07.001.
- Effect `door` (gain −6) on "sticking fast in your house door" (s07.018), comic and soft.
- Effect `snap` twice (gain −6) during the panic (s07.022).
- Gain −6 (ramp 3) from s07.026 ("The Irregular," they say) to the end of s07.030 ("embittered
  and perverted"): the reformers' plea is heard almost unaccompanied. Gain 0 (ramp 2) at s07.031.
- **Silence**: bed stop (fade 2) before s07.046 ("painlessly and mercifully consumed"); cut to
  black on the section pause.

**S08, § 8 Of the Ancient Practice of Painting** (≈ 6.4 min).
- Card `card_color` with s08.000 (the color theme heard before color is seen).
- Bed `bed_plane` (gain −2) from s08.001: the dull, gray present.
- Sting `st_color` with its hit on "simpler colors" (s08.008); bed → `bed_color` (crossfade 2)
  at the same moment.
- Feature `review` from s08.030 (the military review), with `then="bed_color"`. Its cadence
  (the last 4 bars, from 33.6 s into the file) belongs under s08.034 (the Circle exchanging
  bâton and crown for the artist's pencil). If the picture is built around that gesture, place
  the feature instead with `at=self.word_time("pencil") − 33.6` once s08.034 has been said.
- Gain −6 (ramp 6) from s08.037 ("whatever rhythm remains"): color fades to rhythm.

**S09A, § 9 Of the Universal Color Bill, part 1** (≈ 3.9 min).
- Card `card_color` with s09.000. Bed `bed_color` (gain −2) from s09.001 (the arts decaying).
- → `bed_sedition` at s09.005 (Soldiers and Artisans assert their equality); carried.

**S09B, § 9, part 2** (≈ 4.6 min).
- Bed `bed_sedition` carried. → `bed_color` at s09.019 ("Imagine a woman duly decorated"):
  the demonstration needs a transparent bed.
- → `bed_circles` at s09.034 (the second object: the Circles' colorless homes, the nursery).

**S10A, § 10 Of the Suppression of the Chromatic Sedition, part 1** (≈ 4.5 min).
- Card `card_color` with s10.000. Bed `bed_sedition` from s10.001 (three years of anarchy).
- → `bed_iso` at s10.002 (the army of Polygons annihilated).
- Gain −8 (ramp 2) from s10.003 to the end of s10.006 (conjugal fury: restraint).
- **Silence**: bed stop (fade 2) at s10.010 (the impostor); no music and no effect through
  s10.014 (the maiden's fate).
- Bed `bed_circles` (fade 4) from s10.015 (the Women turn against the Bill).
- s10.019 (the Assembly): → `bed_council`; ambience `crowd` (depth 6) from the start of the
  line; effect `clamor` on "hissed and hooted". Effect `applause` on "uproar" (s10.021).
  Carry `bed_council` and `crowd` into S10B.

**S10B, § 10, part 2** (≈ 5.1 min).
- Bed `bed_council` and ambience `crowd` carried (the speech lasting nearly a day).
- Ambience gain +4 (ramp 1) on "murmur of assent" (s10.031), gain 0 (ramp 3) after the line.
- Sting `st_death` with its hit on the end of "death" (s10.034, "he cried 'Come death.'");
  music bed stop (fade 0.3) at the hit.
- Ambience `carnage` on layer "ambience2" (fade 2) from s10.035; effect `clamor` on
  "treachery" (s10.041). At the end of s10.044 ("the triumph of Order"): stop `carnage` and
  `crowd` (fade 3) and play effect `shatter`, the last fragments.
- s10.045 to s10.050 (the purge): bed `bed_council` (gain −4, fade 4).
- Feature `drain` from s10.051 ("henceforth the use of Color was abolished"), crossfade 2 from
  `bed_council`, with `then="bed_gray"`: the color drains out of the music as it drains out of
  the picture (40 s).
- Sting `st_hue` where a single sparing touch of color appears in a University diagram
  (s10.055 or s10.056).

**S11, § 11 Concerning our Priests** (≈ 6.6 min).
- Card `card_flat` with s11.000. Sting `st_higher` on "mysteries of Space" (s11.001): the camera
  starts to tilt out of the plane and snaps back.
- Bed `bed_circles` from s11.002.
- Effect `latch` (gain −2) once per door in the closed catalogue (s11.003–s11.006), at most six.
- **Silence**: bed stop (fade 2) before s11.028; "Scarcely one out of ten survives" (s11.029)
  plays over the cemetery in silence.
- Bed `bed_home` (gain −3, fade 2) from s11.033 (the glad procession); bed stop (fade 1) on
  "dissimilar issue" (s11.034). The section ends in silence.

**S12A, § 12 Of the Doctrine of our Priests, part 1** (≈ 4.9 min).
- Card `card_flat` with s12.000. Bed `bed_circles` from s12.001 ("Attend to your Configuration").
- → `bed_home` at s12.016 (the Hexagonal Grandson's sweetmeat defense); → `bed_circles` at
  s12.020 (the reversed Commandment). Carried.

**S12B, § 12, part 2, the end of Part I** (≈ 6.2 min).
- Bed `bed_circles` carried, → `bed_women` at s12.024 (the weak point: Women).
- **Silence**: bed stop (fade 2) before s12.057, so the appeal "on the simple ground of the
  enfeebling of the Male intellect" lands on nothing. Then the section pause and 2 s of black.

**P2, the Part II title** (≈ 0.6 min).
- 2.0 s of black and silence (the blank verso), then sting `part_two`. Line s12b.000 ("PART II")
  at 2.0 s into the phrase, s12b.001 ("OTHER WORLDS") after it, s12b.002 (the epigraph) over the
  three "worlds": a point (one tone), a line (drone and chant), a plane (plucked dyad), then a
  dark fourth (the low tone, unresolved). End 1 s after the phrase's tail.

**S13A, § 13 How I had a Vision of Lineland, part 1** (≈ 5.2 min).
- Card `card_line` with s13.000 (s13.001–002, "PART II / OTHER LANDS", follow over its tail).
- Bed `bed_home` (gain −3) from s13.003: the night, the unsolved problem.
- Sting `st_dream` with s13.005 ("In the night I had a dream."); bed stop (fade 3) at the same
  moment.
- Bed `bed_line` (fade 4) from s13.006. Ambience `chirps` from s13.008; start and stop it with
  the Linelanders' motion (they chirp while moving and are silent when they stop): `bed_stop
  ("ambience", fade=0.3)` when they halt, `bed("chirps")` (fade 0.3) when they move again.
  Carry `bed_line`.

**S13B, § 13, part 2** (≈ 5.5 min).
- Bed `bed_line` carried.
- Feature `chorus` (crossfade 2 from `bed_line`, `then="bed_line"`) with its hit (the four-voice
  chord at 12.5 s) on "sends forth" (s13.056).
- Effect `chirrup` (gain +2) on "Bass-voiced Monstrosity!" (s13.062): the King's fury.
- Feature `courtship` (crossfade 3) with its hit (the final lock at 18.0 s) on "exact harmony"
  (s13.074). The locked chord holds and fades through the section pause.

**S14A, § 14 How I vainly tried to explain the nature of Flatland, part 1** (≈ 6.4 min).
- Card `card_line` with s14.000. Bed `bed_line` from s14.001, carried.
- Effect `chirrup` on "He chirruped" (s14.012).
- Ambience `chirps` (gain +6) from s14.032 ("Hark, only hark!") to the end of s14.033 (fade 3):
  the King's ecstasy, the Square's "lilliputian grasshoppers".

**S14B, § 14, part 2** (≈ 6.5 min).
- Bed `bed_line` carried.
- Effect `fold_up` (gain −4) on "move my body out of Lineland" (s14.076).
- Ambience `warcry` (fade 10) from s14.099 ("a multitudinous war-cry"), then ambience gain +6
  (ramp 15): it swells through s14.100 and never ends by itself. Music gain +6 (ramp 4) at the
  same time.
- **Hard cut**: `self.silence(fade=0.05, at=self.word_time("breakfast-bell"))` and effect `bell`
  at the same instant (s14.100). The bell rings in an empty morning; the section pause follows.

**S15, § 15 Concerning a Stranger from Spaceland** (≈ 8.6 min).
- Card `card_stranger` with s15.000.
- Ambience `rain_far` and bed `bed_home` (gain −2) from s15.003 ("The pattering of the rain had
  long ago announced nightfall"; both fade 4).
- Sting `st_higher` on "a Something else" (s15.021): the 3³ question, withheld.
- Effect `glass_turn` on "turned the glass Northward" (s15.025); `sand` on layer "ambience2"
  after it.
- **Sudden silence**: `self.silence(fade=0.5)` on "The boy is a fool" (end of s15.025): every bed
  drops away. Effect `presence` on "chilling breath" (s15.026).
- `unseen` on its own layer "unseen" (depth 0) from the start of s15.034 to its end (fade in
  0.5, out 1.5): the voice from nowhere.
- Effect `arrive` and bed `bed_presence` (fade 4) on "a Figure" (s15.036), to the end.
- Effect `feel` (1.5 s, gain −2) on "feel and be felt" (s15.045): no angles, a smooth contact.
- Sting `st_millennium` with its hit at the end of s15.051 ("The last sands had fallen.");
  s15.052 ("The second Millennium had begun") over the bell's decay.

**S16A, § 16 How the Stranger vainly endeavored to reveal ..., part 1** (≈ 5.0 min).
- Card `card_stranger` with s16.000.
- Effect `glide` (receding: `sfx.glide(away=True)`) on "retreating footsteps" (s16.001). Bed
  `bed_presence` from s16.001, carried.
- Effect `feel` (3 s) over "beginning from his eye and returning to it again" (s16.007–008).
- Sting `st_higher` on "up above and down below" (s16.030, the Sphere's line).

**S16B, § 16, part 2** (≈ 5.1 min).
- Bed `bed_presence` carried.
- Sting `st_higher` on "but a Solid" (s16.058): the stack of circles becomes a sphere.
- Effect `depart` (or `sfx.section()` driven by the animation's height, § 8.2) over "he
  diminished and finally vanished" (s16.070).
- `unseen` on its layer from s16.073 ("Am I quite gone?") to the end of s16.075.
- Effect `arrive` on "reappeared" (s16.080).

**S16C, § 16, part 3** (≈ 5.5 min).
- Bed `bed_presence` carried from S16B.
- Counting pings: `ping2` on "Two." (s16.089), `ping4` on "Four sides" (s16.096), `ping8` on
  "Eight." (s16.119), `ping6` on "Six." (s16.135).
- **Hard cut**: `self.silence(fade=0.1, at=self.word_time("perish", edge="end"))` (s16.141).
  Effect `whoosh` on "precipitated" (s16.142); the section ends in silence.

**S17, § 17 How the Sphere, having in vain tried words, resorted to deeds** (≈ 6.3 min).
- Card `card_stranger` with s17.000.
- Effect `tap` (gain +4, pitch 0.7) on "violent collision" (s17.002); effect `depart` over
  "slipping from my contact" (s17.003).
- Bed `bed_presence` from s17.004.
- Effect `depart` on "descend" (s17.016) and `arrive` on "ascend" (s17.018), small (gain −6).
- Effect `arrive` and `tap` (the tablet lands) on "the tablet appeared upon the floor" (s17.022).
- Effect `pain` on "shooting pain" (s17.036); `unseen` on its layer for 2 s from "demoniacal
  laugh" (the laugh from within).
- Ambience `murmur` (gain −4) from "cries for aid" (s17.043) and effect `glide`
  (approaching) twice before s17.053 ("Back! back!"): the household comes.
- s17.061 ("Once, twice, thrice! 'Tis done!"): `pulse1` on "Once", `pulse2` on "twice",
  `pulse3` on "thrice", `lift` on "done"; `self.silence(fade=1.0)` at "done". Cut to black.

**S18A, § 18 How I came to Spaceland, part 1** (≈ 6.7 min).
- Card `card_space` with s18.000.
- Bed `swirl` (fade 2) from s18.001 ("An unspeakable horror seized me").
- Feature `newworld` with its hit on "behold" (s18.005), crossfading `swirl` out over 2 s, with
  `then="bed_space"` (overlap 6): the first full harmony of the film.
- Effect `lift` (gain −6) on "rising through space" (s18.029). Carry `bed_space`.

**S18B, § 18, part 2** (≈ 4.5 min).
- Bed `bed_space` carried, → `bed_council` (crossfade 4) at s18.055 ("Here we descend").
- Ambience `murmur` (gain −2, depth 6) from s18.056 to the start of s18.069 (the Council hall).
- Effect `arrive` at the start of s18.069 ("I come ... to proclaim"). Effect `scuffle` on
  "rushed" (s18.071); effect `depart` on "he's going" (s18.072).
- Sting `st_sentence` on "perpetual imprisonment" (s18.080).

**S19A, § 19 How, though the Sphere showed me other mysteries ..., part 1** (≈ 4.6 min).
- Card `card_space` with s19.000.
- Effect `door_soft` (gain −4) on "led away to imprisonment" (s19.001).
- Bed `bed_space` from s19.002. Effect `lift` (gain −6) on "ascended" (s19.005).
- Effect `tap` six times (pitch 1.00 to 1.25 in equal steps) as the square cards are laid one
  on another (s19.008–010).
- Sting `st_paradise` with its hit on "Paradise" (s19.023); music gain +3 (ramp 3), then −6
  (ramp 3) from s19.024 ("my miserable Fall"). Carried.

**S19B, § 19, part 2** (≈ 5.5 min).
- Bed `bed_space` carried; gain −4 (ramp 2) on "There is no such land" (s19.056).
- → `bed_rise` (crossfade 4, gain 0) at s19.058: the argument from Analogy.
- Pings: `ping2` (s19.064), `ping4` (s19.065), `ping8` (s19.066), `ping16` on "16" (s19.068).
  Carried.

**S19C, § 19, part 3** (≈ 4.9 min).
- Bed `bed_rise` carried. Gain −5 (ramp 1.5) across the Sphere's evasive answers (from s19.079,
  "after a pause", and s19.089, "moodily"), gain 0 after each.
- → `bed_rise2` (crossfade 3) at s19.094 (Thoughtland), gain +4 (ramp 8): the ascent in words.
- On "crash outside" (s19.107): bed `fall` (replacing `bed_rise2` with a 0.1 s crossfade), the
  endless descent under "Down! down! down!"; effect `crash`; effect `boom` on "crash inside me".
- **Silence** on "Then a darkness." (s19.111): `self.silence(fade=0.3)` at the start of the line.
- Effect `thunder` on "thunder-peal" (s19.112); effect `sfx.peacecry(6.0, approach=True)` on
  "Peace-Cry of my approaching Wife".

**S20, § 20 How the Sphere encouraged me in a Vision** (≈ 7.5 min).
- Card `card_point` with s20.000.
- Bed `bed_home` (gain −3) from s20.001 (the trap-door story, the Wife, the chamber).
- Bed stop (fade 4) during s20.010 ("Upward yet not Northward ... I fell into a sound refreshing
  sleep").
- **Silence** through s20.011–013 (the dream, the black vacuum, the approach to the Point).
- Ambience `buzz` (fade 2) on "humming noise" (s20.014); bed `bed_point` (fade 3) after s20.014.
- Effect `point_flare` and music gain +4 (ramp 1) on "It fills all Space" (s20.028), gain 0
  (ramp 3) after the line. Effect `point_flare` on "beamed more brightly" (s20.037).
- Bed stop (fade 4) and ambience stop (fade 3) at the end of s20.046 (leaving the God of
  Pointland).
- Bed `bed_rise` (fade 4) from s20.047 ("as we floated gently back to Flatland") to the end.

**S21, § 21 How I tried to teach the theory of Three Dimensions to my Grandson** (≈ 6.5 min).
- Card `card_late` with s21.000. Bed `bed_home` from s21.001.
- Ambience `murmur` (gain −2) from s21.005 ("many voices ... commanding silence").
- Effect `herald` (the crier's bell) on "a louder voice" (s21.006); music bed stop (fade 1.5)
  there; ambience stop after s21.008; bed `bed_home` (fade 3) again from s21.009.
- Effect `lock` on "secured the door" (s21.025).
- Effect `herald` on "O yes!" (s21.030) with music bed stop (fade 0.5); silence while the boy
  weeps and recants (s21.032–038).
- Effect `glide` three times (gain +2) over "shaking the Square about" (s21.042).
- Effect `lock` and `door_soft` on "unlocked the door and ran out" (s21.043). s21.044 in silence.

**S22A, § 22 How I then tried to diffuse the Theory ..., part 1** (≈ 5.0 min).
- Card `card_late` with s22.000. Bed `bed_cloud` from s22.001.
- Sting `st_lost` on "but failed" (s22.012): the Space motif without its last note.
- Ambience `murmur` (gain −2) from s22.021 (the Local Speculative Society) to the end of s22.025;
  music gain −3 meanwhile.
- Bed stop (fade 2) at the end of s22.025.

**S22B, § 22, part 2, the end** (≈ 5.0 min).
- Effect `door` on "arrested" (s22.026). Bed `bed_council` (fade 3) from s22.027.
- **Silence**: bed stop (fade 2) before s22.036 ("I must commit myself to the Truth").
- Sting `st_sentence` on "perpetual imprisonment" (s22.038); effect `door` after the line.
- Bed `bed_prison` (fade 4) from s22.040 ("Seven years have elapsed"); gain +3 (ramp 4) on
  "That is the hope of my brighter moments" (s22.048), gain −3 (ramp 4) from s22.049.
- Feature `finale` from the start of s22.053 (crossfade 4 from `bed_prison`): the dyad widens as
  the camera rises into the void, collapses into the Lineland drone as the plane becomes a line,
  and leaves the single D5 of Pointland as the line becomes a point. "THE END OF FLATLAND"
  shows while the tone sounds. The scene lasts until the cue's end plus 1 s.

**END, the credits** (≈ 3.0 min).
- Feature `credits` from t = 0.5 s; the scene ends 2 s after the file's end. A suite of the
  worlds: the Flatland theme, its Spaceland transformation, the Color tune, the Lineland chant,
  the theme's last phrase ending in D major, and the held D5 fading out.

---

## 4. Themes and cue scores

### 4.1 Notation (how to type it)

- **Pitch** in scientific pitch notation, A4 = 440 Hz, C4 = middle C, equal temperament
  (`f = 440 · 2^((m − 69)/12)` with MIDI number `m`). Sharps `#`, flats `b`: `C#5`, `Bb1`.
  Lineland's chorus uses just intonation; its frequencies are given.
- **Durations** in quarter-note beats: `w` 4, `h` 2, `q` 1, `e` ½, `s` ¼; a dot multiplies by
  1.5 (`h.` = 3); a trailing `3` multiplies by ⅔ (triplets); `+` adds (`w+h` = 6). A trailing
  `~` ties the note to the next note of the same pitch (one longer note).
- **Tokens**: `A4:q` a note, `r:q` a rest, `[D3 A3]:h.` a chord. `|` is a bar line: the parser
  ignores it but checks that every bar sums to the meter (3 in 3/4, 2 in 2/4, 6 in 6/4, 3 in
  6/8 written in quarter beats, 3.5 in 7/8).
- **Tempo** is given in quarter notes a minute (♩) unless stated; a beat at ♩ = 72 lasts
  60/72 s. Onsets are placed at `round(beat × 60/♩ × 48000)` samples, so loop periods need not
  be whole numbers of samples per beat.
- A prototype parser and bar checker, a scratch script not kept in this repository, passes every
  string below.

### 4.2 The Flatland theme (D minor, 3/4, ♩ = 84, 16 bars = 34.29 s)

The theme of the film, heard whole in `titles` and `credits` and in fragments in the beds and
cards: a plucked music-box line over a quiet waltz. It opens with a rising
fourth and a step to the minor third (5–1–2–♭3), sighs on the B♭–A half step, half-cadences on
A, answers, moves to the relative major in its second strain, and closes with a deceptive turn
(C7 to D minor) before the final cadence.

Melody (music box, pan +0.25):

```
A4:q D5:q E5:q | F5:h E5:e D5:e | C5:q A4:q Bb4:q | A4:h. |
A4:q D5:q E5:q | F5:h G5:e A5:e | G5:q E5:q C#5:q | D5:h. |
C5:q F5:q A5:q | G5:h F5:e E5:e | F5:q D5:q Bb4:q | C5:h. |
A4:q D5:q E5:q | F5:q E5:q D5:q | E5:h C#5:q | D5:h.
```

Harmony, one chord a bar. The waltz is plucked: the bass on beat 1, the dyad on beats 2 and 3.
The held harmony never exceeds a dyad (the bar's dyad, held very softly by a pad); the triads
of the harmony exist only as the broken notes of melody, bass, and plucks.

| Bar | Chord | Bass (beat 1) | Dyad (beats 2, 3) | Bar | Chord | Bass | Dyad |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Dm | D2 | F3 A3 | 9 | F | F2 | A3 C4 |
| 2 | B♭ | Bb1 | D3 F3 | 10 | C/E | E2 | G3 C4 |
| 3 | F/A | A1 | C3 F3 | 11 | B♭ | Bb1 | F3 Bb3 |
| 4 | A | A1 | C#3 E3 | 12 | C7 | C2 | E3 Bb3 |
| 5 | Dm | D2 | F3 A3 | 13 | Dm | D2 | F3 A3 |
| 6 | B♭ | Bb1 | D3 F3 | 14 | Gm/B♭ | Bb1 | G3 D4 |
| 7 | A7 | A1 | C#3 G3 | 15 | A7 | A1 | C#3 G3 |
| 8 | Dm | D2 | F3 A3 | 16 | Dm | D2 | F3 A3 |

Arrangement as prototyped (relative levels before normalization): music box 0 dB (t60 2.8 s at
D5, scaled by (587.33/f)^0.3; onsets humanized by a seeded ±6 ms); bass pluck −6 dB (t60 3.5 s,
brightness 0.35); dyad plucks −13 dB (t60 1.4 s, brightness 0.45, pluck position 0.22, pans
−0.35 and −0.15, 6 ms late); a pad on the bar's dyad held through the bar −24 dB (attack
0.8 s, release 1.5 s, low-pass breathing 400–1100 Hz with a 20 s period). Room parlor, wet 0.22.
Measured: −20.0 LUFS after normalization with true peak −6.5 dBTP (no limiting needed),
short-term range −42 to −18.7 LUFS, spectral centroid 670 Hz, L/R correlation 0.86.

### 4.3 Flatland variations

**`bed_plane`** (D minor, 3/4, ♩ = 72, 32 bars, 80.000 s): the default bed of monochrome
Flatland. Built and measured as a seamless loop in the prototype.

- Pad, open-fifth dyads, 4 bars each: `[D3 A3] [Bb2 F3] [F3 C4] [A2 E3]`, twice. Attack 2.5 s,
  release 3.0 s, low-pass breathing 350–900 Hz with a 40 s period (two breaths a loop);
  −18 dB re the music box.
- Bass pluck every 2 bars on the dyad's root a register lower (`D2 Bb1 F2 A1`), t60 4 s,
  brightness 0.3, −8 dB.
- Theme head on the music box in bars 9 to 12 and 25 to 28 (0 dB, pan +0.3):
  `A4:q D5:q E5:q | F5:h E5:e D5:e | C5:q A4:q Bb4:q | A4:h.`
- Celesta, sparse, outside the theme bars: one note from `D5 F5 G5 A5 C6 D6` every 5 to 9
  beats (seeded choice), t60 2.2 s, pans uniform in ±0.6, −10 dB.
- Room parlor, wet 0.25. Gentle compression (§ 5.7), then −20 LUFS.

**`bed_home`** (F major, 3/4, ♩ = 66, 32 bars, 87.273 s): the Square's house, warm and close.
Bars 1 to 16 carry the home tune on the celesta (0 dB, pan +0.2); bars 17 to 32 keep only the
accompaniment, with the head (bars 1 and 2 of the tune) echoed once on the music box at bar 25
(−6 dB).

```
C5:q F5:q G5:q | A5:h G5:e F5:e | E5:q C5:q D5:q | C5:h. |
C5:q F5:q G5:q | A5:h Bb5:e C6:e | Bb5:q G5:q E5:q | F5:h. |
A4:q D5:q F5:q | F5:h E5:e D5:e | D5:q Bb4:q C5:q | C5:h. |
C5:q F5:q G5:q | A5:q G5:q F5:q | G5:h E5:q | F5:h.
```

Harmony (bass on beat 1 as a soft pluck, −8 dB; the dyad held as a warm pad, mostly thirds
and sixths, −16 dB; bars 17 to 32 repeat bars 1 to 16):

| Bar | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Chord | F | F/A | C | C7 | F | B♭ | C7 | F | Dm | B♭ | Gm7 | C | F | B♭ | C7 | F |
| Bass | F2 | A2 | C2 | C2 | F2 | Bb1 | C2 | F2 | D2 | Bb1 | G2 | C2 | F2 | Bb1 | C2 | F2 |
| Dyad | F3 A3 | F3 C4 | E3 G3 | E3 Bb3 | F3 A3 | D3 F3 | E3 Bb3 | F3 A3 | F3 A3 | D3 F3 | F3 Bb3 | E3 G3 | F3 A3 | D3 F3 | E3 Bb3 | F3 A3 |

Plucks: on beats 2 and 3, one note each, alternating the dyad's lower and upper note
(brightness 0.35, t60 1.2 s, −14 dB). Room parlor, wet 0.25.

**`bed_women`** (D minor, 3/4, ♩ = 60, 24 bars, 72.000 s): confinement. A celesta line held
inside a minor third (A4 to C5) that never turns round, a pendulum tick-tock in hemiola (two
ticks a bar against three beats), and the Peace-cry hum as a drone.

Celesta (0 dB, pan 0):

```
A4:q Bb4:q A4:q | C5:h Bb4:q | A4:h. | r:h. | A4:q Bb4:q C5:q | Bb4:h A4:q | A4:h. | r:h. |
A4:q G#4:q A4:q | Bb4:h A4:q | A4:h. | r:h. | Bb4:q A4:q G#4:q | A4:h r:q | A4:h. | r:h. |
r:h. | r:h. | A4:h. | Bb4:h. | A4:h. | r:h. | r:h. | r:h.
```

- Pendulum: a muted pluck every dotted quarter (beats 0 and 1.5 of each bar), alternating
  "tick" (A4, pan −0.35) and "tock" (E4, pan +0.35); t60 0.09 s, brightness 0.25, −12 dB.
- Hum: choir with vowel `m` on the dyad `[D3 A3]`, held through the loop (continuous generator,
  § 5.8), 4 voices a note, vibrato 6 cents, −14 dB.
- Bass pluck D2 on bars 1, 5, 9, 13, 17, 21 (t60 4 s, brightness 0.25, −10 dB).
- Room parlor, wet 0.22.

**`bed_iso`** (D minor with G♯, 3/4, ♩ = 96, 32 bars, 60.000 s): the Isosceles, soldiers and
workmen. Low, staccato, martial; the tritone G♯ is their wedge.

- Ostinato (plucks, brightness 0.6, t60 0.25 s, 0 dB), bars 1 to 28 (seven times):
  `D2:e D2:e r:q A1:q | D2:e D2:e F2:q G#2:q | A2:q r:q A1:q | D2:q r:h`
- Bars 29 to 32: `D2:e D2:e r:q A1:q | D2:e D2:e F2:q G#2:q | A2:e A2:e G#2:e A2:e Bb2:q | A2:h.`
- March on a muted music box (t60 0.6 s, −4 dB, pan +0.3), bars 9 to 16 and 25 to 32:
  `A4:q A4:e A4:e D5:q | C#5:h A4:q | Bb4:q A4:q G#4:q | A4:h. | D5:q D5:e D5:e F5:q | E5:h C#5:q | D5:q Bb4:q G#4:q | A4:h.`
- Drum: a thump on beat 1 of every bar (pluck at 55 Hz, brightness 0.05, t60 0.18 s, plus a
  2 ms noise click; −6 dB); a brush on beat 3 (noise 1 to 5 kHz, 60 ms decay; −16 dB).
- Room parlor, wet 0.18 (drier).

**`bed_circles`** (D Dorian, 3/4, ♩ = 54, 24 bars, 80.000 s): the Priests. A slow chorale of
open fifths with a celesta figure that turns in a circle and never arrives.

- Choir, vowel `u`, 4 voices a note, 4 bars each (attack 2 s, release 3 s, overlapping):
  `[D3 A3] [C3 G3] [Bb2 F3] [A2 E3] [D3 A3] [G2 D3]` (0 dB).
- Circle figure (celesta, −8 dB, pan sweeping −0.4 to +0.4 over each bar) in bars 5 to 8,
  13 to 16, and 21 to 24, one bar repeated over each dyad:
  - over `[C3 G3]`: `C5:e E5:e G5:e B5:e G5:e E5:e`
  - over `[A2 E3]`: `A4:e C5:e E5:e G5:e E5:e C5:e`
  - over `[G2 D3]`: `G4:e B4:e D5:e F5:e D5:e B4:e`
  - (for other uses: over `[D3 A3]` `D5:e F5:e A5:e C6:e A5:e F5:e`; over `[Bb2 F3]`
    `Bb4:e D5:e F5:e A5:e F5:e D5:e`)
- Low bell, prime D2, on bar 1 and bar 13 (−6 dB).
- Room hall, wet 0.35.

**`bed_irreg`** (D Phrygian, 7/8 grouped 2+2+3, ♪ = 168, 40 bars, 100.000 s): the Irregulars.
The theme limps: an irregular meter, a wrong note (E♭), every pluck slightly out of tune, and
a pad fifth that beats.

- Pad `[D3 A3]` held through the loop with the A3 flattened by 22 cents (it beats against the
  D3's third harmonic at about 3.5 Hz); −16 dB.
- Bass (plucks, each note detuned by a seeded uniform ±12 cents), every bar:
  `D2:q A1:q D2:q.` (−6 dB).
- Music box (each note detuned ±18 cents, 0 dB), bars 1 to 4 and 21 to 24:
  `A4:e D5:q E5:e F5:q. | E5:e Eb5:e D5:e C5:q A4:q | Bb4:q A4:e G4:q A4:q | A4:h r:q.`
- Celesta, sparse (one note every 2 to 4 bars from `D5 Eb5 F5 A5`, ±18 cents, −12 dB).
- Room parlor, wet 0.25.

### 4.4 Color: the dawn, the Sedition, and the drain

**`bed_color`** (D Lydian, 3/4, ♩ = 80, 32 bars, 72.000 s): color discovered. Three held
voices for the first time, bright plucks, the theme in Lydian major.

- Pad, close triads, bright (low-pass 1.2 to 3.5 kHz breathing, 36 s period), 4 bars each:
  `[D4 F#4 A4] [E4 G#4 B4] [D4 F#4 B4] [C#4 E4 A4] [D4 F#4 A4] [E4 G#4 B4] [D4 G4 B4] [C#4 E4 A4]`
  (−14 dB). Bass pluck on beat 1 of each bar, by group: `D2 D2 B1 A1 D2 D2 G1 A1`
  (brightness 0.7, −8 dB). The `[E4 G#4 B4]` groups sound over a D bass: the Lydian II.
- Music box melody, bars 1 to 8 and bars 17 to 24 an octave higher (0 dB, pan +0.25):
  `A4:q D5:q E5:q | F#5:h E5:e D5:e | C#5:q A4:q B4:q | A4:h. | A4:q D5:q E5:q | F#5:h G#5:e A5:e | G#5:q E5:q C#5:q | D5:h.`
- Bars 9 to 16 and 25 to 32: bright plucked arpeggio of the current triad in eighths, up and
  down (`D4:e F#4:e A4:e D5:e A4:e F#4:e` over D), brightness 0.8, t60 0.6 s, −10 dB, pans ±0.4.
- Room parlor, wet 0.25.

**`bed_sedition`** (D Mixolydian, 6/8, ♩. = 100 = ♩ 150, 48 bars, 57.600 s): bright and
rhythmic, the agitation.

- Progression, one chord a bar, 16-bar cycle played three times:
  `D D C C G G A A | D D C C G/B G/B A A`
- Bass (plucks, brightness 0.5, t60 0.6 s, 0 dB re drums): per bar root then fifth in dotted
  quarters: D `D2 A1`; C `C2 G1`; G `G1 D2`; G/B `B1 D2`; A `A1 E2`.
- Triads (plucks, brightness 0.8, t60 0.4 s, close voicing: D `D4 F#4 A4`, C `C4 E4 G4`,
  G and G/B `B3 D4 G4`, A `C#4 E4 A4`), rhythm per bar `r:e T:e T:e r:e T:e T:e`, −10 dB,
  render the thirds on their own stem (needed by `drain`).
- Drum: thump on beat 1 of each bar; snare (noise 1.5 to 6 kHz, 70 ms decay) on the second
  dotted quarter (beat 1.5); rim tick (muted pluck E6, t60 0.05 s) on the last eighth; −6, −12,
  −18 dB.
- Melody A (music box, bars 1 to 8):
  `A4:e D5:e E5:e F#5:q E5:e | D5:q. A4:q. | G4:e C5:e D5:e E5:q D5:e | C5:q. G4:q. | B4:e D5:e E5:e F#5:e G5:e A5:e | B5:q A5:e G5:q F#5:e | E5:e C#5:e A4:e E5:q C#5:e | A4:q. r:q.`
- Melody B (bars 9 to 16):
  `A5:e F#5:e D5:e A4:q D5:e | F#5:q. E5:q. | E5:e C5:e G4:e E5:q C5:e | D5:q. C5:q. | B4:e D5:e G5:e B5:q A5:e | G5:q. F#5:q. | E5:e A5:e G5:e E5:q C#5:e | D5:q. r:q.`
- Bars 17 to 32: no melody; a celesta counter on the off-beat eighths (positions 2 and 5 of the
  bar) playing the chord's third in octave 5 (−12 dB).
- Bars 33 to 48: melodies A and B an octave higher on the music box, doubled at the written
  octave by the celesta (−6 dB).
- Room parlor, wet 0.2.

**`review`** (feature, 40 s; 6/8, ♩. = 100, a bar is 1.2 s): the military review of § 8.
- Bars 1 to 4: a crescendo of rapid snare ticks (sixteenths, noise 2 to 7 kHz, 25 ms decay)
  over a pedal D2 pluck every bar.
- Bars 5 to 20: melody A then B of `bed_sedition` on the music box doubled an octave higher by
  the celesta, full triads, bass, and drums.
- Bar 13, beat 1 (the Isosceles face about): a music-box glissando `D4` to `D7` on the D major
  scale (22 notes in 0.6 s) and a bright triad bloom `[D4 F#4 A4 D5]` (the color ripple).
- Bars 21 to 28: melody A an octave higher, drums doubled.
- Bars 29 to 32, the cadence (the illustrious Circle lays down bâton and crown):
  `D5:q. A4:q. | D5:q. r:q. | [D4 F#4 A4 D5]:q. r:q. | r:q. r:q.` with a low bell D2 on the
  final chord. File: 38.4 s plus a 1.6 s tail.

**`drain`** (feature, 40 s): the color drains out. Built from `bed_sedition` bars 1 to 16
rendered as three stems: roots and fifths with drums, thirds with the celesta counter, and the
music box. Times in seconds from the file start:
1. 0 to 8: the full texture.
2. 6 to 12: the thirds stem fades out (cosine); the drums stop at 8.0.
3. 8 to 14: the melody stem fades out.
4. 12 to 24: tape slow-down of what remains, speed falling linearly from 1.00 to 0.80 (the
   pitch sinks about 3.9 semitones): read positions are the cumulative sum of the speed,
   interpolated linearly in the source.
5. 10 to 24: a low-pass closing from 9 kHz to 500 Hz (STFT filter, 4th-order magnitude).
6. 20 to 26: the drone of `bed_gray` (`D2` and `A2`) fades in; 33 to 38 the A2 fades out,
   leaving D2; 36 to 40 everything fades out.
Measured in the prototype: spectral centroid 3.1 kHz at the start, 0.6 kHz at 18 to 22 s, level
6 dB lower. The scene starts `bed_gray` from the feature's end (`then="bed_gray"`, overlap 4 s).

**`bed_gray`** (48.000 s): after color. Drone `[D2 A2]` (the A2 copy beating at 0.25 Hz),
low-passed at 500 Hz; a low pluck D2 every 8 s (t60 5 s, brightness 0.2, −10 dB). Room hall,
wet 0.35.

### 4.5 Lineland

**`bed_line`** (2/4, ♩ = 72, 32 bars, 53.333 s): one note over its own drone.

- Drone: `D2` and `A2`, organ-like (§ 5.3), the A2 detuned upward so that it beats at 0.4 Hz;
  brightness swelling with a period of 26.667 s (two swells a loop). 0 dB.
- Chant: choir, vowels rotating `a o u o` note by note, 3 voices, vibrato 6 cents, attack
  0.05 s, release 0.25 s, on A3 (−6 dB, pan 0):
  - bars 1 to 8 and 9 to 16:
    `A3:e A3:e A3:q | A3:h | A3:e A3:e A3:e A3:e | A3:h | A3:q A3:q | A3:h | A3:q Bb3:q | A3:h`
  - bars 17 to 24: `r:h | r:h | r:h | r:h | A3:h~ | A3:h | r:h | r:h`
  - bars 25 to 32:
    `A3:e A3:e A3:q | A3:h | A3:e A3:e A3:e A3:e | A3:h | A3:q A3:q | A3:h | A3:q G3:q | A3:h`
- Room line (RT60 4.0 s, dark), wet 0.45.

**`chorus`** (feature, 31 s): the Marriage Chorus.
- Pulses 1 to 50 at t = 0.25 (k − 1) s (240 a minute): each a dry low thump (pluck at D2,
  brightness 0.1, t60 0.15 s) plus six tiny chirps within 60 ms at random pans (−12 dB);
  every tenth pulse +3 dB (the count).
- Pulse 51 at t = 12.5 s (the hit): the Four in One, choir vowel `a`, 4 voices a part, in just
  intonation: bass D3 = 146.832 Hz (pan −0.6), tenor A3 = 220.248 Hz (3/2 of D3, pan −0.2),
  contralto F♯4 = 367.081 Hz (5/4 of D4 = 293.665 Hz, pan +0.2), soprano D5 = 587.330 Hz
  (pan +0.6); attack 0.3 s, hold 3.2 s, release 0.5 s. No vibrato: exact harmony does not beat.
- Pulses 52 to 101 at t = 16.5 + 0.25 (k − 52) s; the last at 28.75 s. Room line, wet 0.4.

**`courtship`** (feature, 25 s): discord yielding to harmony, week by week. Seven chord bursts
of the same four just voices: six of 1.6 s (attack 0.2, release 0.4) at t = 0, 3, 6, 9, 12, 15 s,
and the last at t = 18.0 s (the hit; attack 0.3, hold 4.5, release 1.5). Detuning of tenor,
contralto, and soprano from just, in cents, burst by burst: (+38, −45, +22), then halved each week
(+19, −22.5, +11), (+9.5, −11.25, +5.5), (+4.75, −5.6, +2.75), (+2.4, −2.8, +1.4),
(+1.2, −1.4, +0.7), and (0, 0, 0) at the lock. Each burst 1 dB louder than the one before. The
audible beating slows and stops. Room line, wet 0.4.

### 4.6 The Stranger

**`bed_presence`** (64.000 s, no meter): something from outside the plane is in the room.
- Glass cluster: sines at D6, E6, A6 (1174.66, 1318.51, 1760.0 Hz, quantized to whole cycles a
  loop), each with amplitude `0.5 + 0.5 sin(2π t/P + φ)` for P = 16, 21.333, 32 s; pans −0.5,
  +0.2, +0.6; −24 dB re the low tone.
- Low tone: D2 sine with A2 at −6 dB, amplitude swelling between 0.6 and 1.0 with a 32 s period
  (0 dB).
- Scattered music-box notes from the theme (`A4 D5 E5 F5 C5 Bb4`, seeded) at t = 6.0, 21.5,
  37.0, 51.5 s, pans alternating ±0.7, room wet 0.6, −12 dB.
- The Space motif at t = 44.0 s: celesta `D4:e A4:e E5:e A5:e` at ♩ = 84, wet 0.5, −10 dB.
- Room space (RT60 3.6 s).

**`st_higher`** (5 s), the Space motif: a rising open arpeggio on harp and celesta at ♩ = 120,
`D3:e A3:e E4:e F#4:e A4:e D5:e` (1.5 s), then the wide chord `[D2 A2 F#3 E4 A4 D5]` on pads
(attack 0.6 s, hold 1.5 s, release 2 s). The F♯ makes it the first major third heard in Part I.
Room space, wet 0.4. It is played at −30 LUFS: a whisper.

### 4.7 Spaceland

**`bed_space`** (D major, 6/4, ♩ = 60, 16 bars, 96.000 s): the first full harmony.

Chords, one per 6/4 bar, bars 9 to 16 repeating bars 1 to 8. Pads play every note; the choir
(vowel `a`) doubles the notes of octaves 3 and 4; the harp pluck sounds the lowest note on beat 1.

| Bar | Chord | Voicing |
| --- | --- | --- |
| 1 | D(add9) | D2 A2 E3 F#3 A3 D4 E4 F#4 A4 |
| 2 | A/C♯ | C#2 A2 E3 B3 C#4 E4 A4 |
| 3 | Bm7 | B1 F#2 D3 A3 B3 D4 F#4 |
| 4 | Gmaj7 | G1 D2 B2 F#3 A3 B3 D4 F#4 |
| 5 | D/F♯ | F#1 D2 A2 D3 F#3 A3 D4 E4 |
| 6 | Em7 | E2 B2 D3 G3 B3 D4 E4 G4 |
| 7 | Gm6/B♭ | Bb1 G2 D3 E3 G3 Bb3 D4 E4 |
| 8 | A7sus4, beats 1–4 | A1 E2 D3 G3 A3 D4 E4 |
| 8 | A7, beats 5–6 | A1 E2 C#3 G3 A3 C#4 E4 G4 |

The bass descends D–C♯–B–G–F♯–E–B♭–A; the borrowed G minor of bar 7 (B♭ in the bass) is
Flatland remembered.

Melody, the theme in D major and in augmentation (celesta in bars 1 to 8; choir doubled an
octave lower with the celesta in bars 9 to 16):

```
A4:h D5:h E5:h | F#5:w E5:q D5:q | C#5:h A4:h B4:h | A4:w+h |
A4:h D5:h E5:h | F#5:w G5:q A5:q | G5:h E5:h D5:h | E5:w C#5:h
```

Rising arpeggio in every bar: 12 eighth notes (the whole 6/4 bar), harp (pluck brightness 0.7,
t60 3.0 s) with the celesta doubling the top six. The rule: start at the lowest note of the
bass's pitch class at or above G2, then take the chord's pitch classes upward until 12 notes.
The rule gives:

| Bar | Arpeggio |
| --- | --- |
| 1 | D3 E3 F#3 A3 D4 E4 F#4 A4 D5 E5 F#5 A5 |
| 2 | C#3 E3 A3 B3 C#4 E4 A4 B4 C#5 E5 A5 B5 |
| 3 | B2 D3 F#3 A3 B3 D4 F#4 A4 B4 D5 F#5 A5 |
| 4 | G2 A2 B2 D3 F#3 G3 A3 B3 D4 F#4 G4 A4 |
| 5 | F#3 A3 D4 E4 F#4 A4 D5 E5 F#5 A5 D6 E6 |
| 6 | E3 G3 B3 D4 E4 G4 B4 D5 E5 G5 B5 D6 |
| 7 | Bb2 D3 E3 G3 Bb3 D4 E4 G4 Bb4 D5 E5 G5 |
| 8 | A2 C#3 E3 G3 A3 C#4 E4 G4 A4 C#5 E5 G5 (A7) |

Levels: pads 0 dB (attack 2 s, release 3 s, low-pass breathing 700–2600 Hz, 24 s period),
choir −6 dB, harp arpeggio −8 dB, celesta melody −4 dB, low bell D2 on bars 1 and 9 (−10 dB).
*As built* (both cue builders read it the same way): these are layer levels, so the N voices of
a chord share the layer's level, each at −10 log10(N) dB; read per voice, nine 0 dB pad voices
bury the arpeggio (−21 LU) and the melody (−14 LU). `newworld`, `st_paradise`, `card_space`, and
the credits' Spaceland chords use the same balance.
Room space (RT60 3.6 s), wet 0.4.

**`swirl`** (20.000 s loop): "a dizzy, sickening sensation of sight that was not like seeing".
Six choir voices (vowel `u`, no vibrato, 2 voices each) whose pitches glide on periodic paths,
`p_i(t) = base_i + 2.5 sin(2π k_i t/20 + φ_i) + 0.8 sin(2π m_i t/20 + ψ_i)` semitones, with
bases D3, A3, E4, A4, D5, E5, `k = 1, 2, 3, 1, 2, 3`, and `m = 5, 7, 4, 6, 9, 8`; each voice
pans `0.8 sin(2π t/10 + 2πi/6)`. A whistle sine near 2.5 kHz glides ±1 semitone with a 20 s
period (−28 dB). Room space with RT60 5.0 s, wet 0.6.

**`newworld`** (feature, 26 s): "behold, a new world!"
- t = 0.5 s (the hit): low bell D2; every voice of chord 1 (D add9) on pads (attack 2.0 s) and
  choir `[D3 A3 D4 F#4 A4]` (attack 2.5 s).
- t = 0.5 to 3.5 s: the rising arpeggio of bar 1 in eighths at ♩ = 120 on harp and celesta.
- t = 4.0 s: the celesta melody, bars 1 and 2 of `bed_space` at ♩ = 60 (12 s).
- t = 16 s: everything holds and falls to −6 dB by 20 s; tail to 26 s. The scene starts
  `bed_space` from the feature (`then`, overlap 6 s).

**`st_paradise`** (8 s): chord 1 on pads and choir swelling over 3.0 s (the hit at the peak),
held 2 s, released over 3 s.

**`bed_rise`** (40.000 s loop, ♩ = 60) and **`bed_rise2`** (the same at ♩ = 120): higher and
higher, forever.
- An arpeggio of Shepard notes on the D major pentatonic scale `D E F# A B`, eighth notes (2 a
  second; 4 a second in `bed_rise2`), so the five-note cycle lasts 2.5 s (1.25 s) and the loop
  holds 16 (32) cycles. Each note is a celesta-like strike whose partials are the octaves of its
  pitch class from 30 Hz up to 9 kHz, weighted by a Gaussian in log frequency centered at
  440 Hz with σ = 1.1 octaves, each partial decaying with t60 = 1.8 s × (440/f)^0.25. Pans step
  from −0.5 to +0.5 across the five notes.
- A static Shepard drone on D (gain 0.10) and A (gain 0.06): octave-spaced sines weighted by a
  Gaussian centered at 330 Hz (σ = 1.0 octave), amplitude breathing ±30 % with a 10 s period.
- Room space, wet 0.4. Because the octave weights are fixed while the pitch classes climb, the
  ear hears an endless ascent; the loop is seamless by construction (measured).

**`fall`** (loop, 10.000 s): the endless descent, "Down! down! down!", stopped by the scene at
"Then a darkness."
- A descending Shepard-Risset glissando: octave-spaced sines whose frequencies fall one octave
  every 5 s (`f_k(t) = f_0 · 2^(k − t/5)`), weighted by a Gaussian in log frequency centered at
  330 Hz (σ = 1.0 octave), so after 10 s every component stands where the one two octaves above
  it started. Give each component the start phase that continues the phase of the component it
  replaces at the seam; components outside the Gaussian window are inaudible, so the recursion
  can start there.
- A descending Shepard arpeggio on D major pentatonic (`B A F# E D`, downward) at 8 notes a
  second (a five-note cycle in 0.625 s, 16 cycles a loop), panning right to left.
- Room line, wet 0.5. The crash and the boom that start the fall are effects (§ 6).

**`card_space`** (9 s): chord 1 blooming (attack 1 s) with the low bell D2 at 0 and the bar-1
arpeggio at ♩ = 120 (3 s), held, released by 9 s.

### 4.8 Pointland

**`bed_point`** (30.000 s loop): one held tone, the theme's last note.
- f = 17620/30 = 587.3333 Hz (D5 quantized so that the loop holds exactly 17,620 cycles).
- Partials: fundamental 0 dB, 2f at −34 dB, 3f at −40 dB.
- Amplitude breathing ±6 % (±0.5 dB) with a 15 s period. No vibrato, no reverb, no stereo
  difference: the Point has no extent.
- Measured: the sample step across the seam equals the step inside the loop.

**`card_point`** (8 s): the same tone fading in over 1 s, held 4 s, out over 2 s; one music-box
D5 at 0.5 s (dry).

**`point_flare`** is an effect (§ 6): the tone's partials 2 to 5 swell for 2.5 s.

### 4.9 Council, prison, and the end

**`bed_council`** (D Phrygian, 64.000 s, on a 4-second grid): the Hall of the States.
- Low bell strikes: t = 0 prime D2 (0 dB); t = 16 prime A2 (−6 dB); t = 32 prime D2 (−2 dB);
  t = 48 prime A2 (−8 dB).
- Choir `u`, 4 voices a note, dyads of 16 s (attack 3 s, release 4 s):
  `[D3 A3]` 0–16, `[Eb3 Bb3]` 16–32, `[D3 A3]` 32–48, `[C3 G3]` 48–64 (−8 dB).
- Sub: sine D1 (36.71 Hz, quantized) with D2 at −12 dB, amplitude breathing with a 32 s period
  (−14 dB).
- Room hall (RT60 3.0 s), wet 0.35.

**`st_sentence`** (8 s): one strike of the low bell D2 and a sine D1 swelling (attack 1 s,
decay 5 s), room hall, darker (high band RT 1.0 s).

**`bed_prison`** (D minor, 3/4, ♩ = 48, 16 bars, 60.000 s): a sparse solo line in a cell.
Plucked string (brightness 0.3, t60 3.5 s, pluck position 0.2), 0 dB, pan −0.1:

```
A3:q D4:q E4:q | F4:h. | r:h. | r:h. | E4:q D4:q C4:q | A3:h. | r:h. | r:h. |
Bb3:q A3:q G3:q | A3:h. | r:h. | r:h. | D4:h E4:q | F4:h E4:q | D4:h. | r:h.
```

A faint drone, sine D2 with D3 at −10 dB, held (−26 dB). Room cell (RT60 0.9 s, strong early
reflections), wet 0.3.

**`bed_cloud`** (D minor, 3/4, ♩ = 56, 24 bars, 77.143 s): life under a cloud.
- Pad, open fifths, 6 bars each, dark (low-pass 300 to 800 Hz, 38.6 s period):
  `[D3 A3] [Bb2 F3] [G2 D3] [A2 E3]` (0 dB).
- Bass pluck on the first bar of each dyad: `D2 Bb1 G1 A1` (t60 5 s, −8 dB).
- Music box, distant (wet 0.6, low-passed at 3 kHz, −10 dB): bars 4 and 5
  `A4:q D5:q E5:q | F5:h r:q`, and bars 16 and 17 `A4:q D5:q E5:q | r:h.` (the head left
  unresolved).
- Room parlor, wet 0.35.

**`st_lost`** (4 s): celesta `D4:e A4:e E5:e r:e r:q` at ♩ = 84 (the Space motif without its last
note) over a faint wide pad that fades before it resolves.

**`card_late`** (10 s): plucked string (as `bed_prison`) `A3:q D4:q E4:q | F4:h. | D4:h.` at
♩ = 72 over a faint D2 sine; room cell.

**`finale`** (feature, 45 s): the last shot, the dimensions in reverse.
1. 0 to 4 s: the last note of `bed_prison` (A3) rings.
2. 2 to 16 s: a pad dyad `[D3 A3]` fades in (3 s) and its voices glide outward over 8 s
   (cosine) into the void chord `[D2 A2 E3 A3 D4 E4]`, with choir `u` on the upper three;
   room space.
3. 16 to 26 s: the chord collapses into the Lineland drone `[D2 A2]` (crossfade 4 s) and one
   chanted A3 (2 s from 18 s); room line.
4. 26 to 36 s: the drone fades out (26 to 30 s) and the D5 tone of `bed_point` fades in (2 s);
   dry.
5. 36 to 45 s: the tone fades to silence (cosine, 9 s).

### 4.10 Titles, parts, and credits

**`titles`** (feature, 70 s):
1. 0 to 14 s, the void: the chord `[D2 A2 E3 A3 D4 E4]` (no third: neither minor nor major) on
   pads fading in over 6 s, low-pass opening from 400 to 1200 Hz over 14 s, choir `u` on
   `A3 D4 E4`; room space.
2. 14 to 22 s, the collapse while the paper lies flat: the voices glide (cosine, 8 s) to the
   dyad `[D3 A3]`: D2 to D3, A2 to A3, E3 to D3, A3 stays, D4 to A3, E4 to A3; the choir thins to
   A3.
3. 22.0 s (the hit): the Flatland theme, 16 bars at ♩ = 84 (34.29 s), arranged as in § 4.2, over
   the held dyad (which follows the theme's dyads from bar 1).
4. 56.3 s: the final D (bass pluck D2, music box D5, held dyad); tail to 70 s; room parlor.

**`st_title`** (6 s): a music-box glissando on D natural minor,
`D4:s E4:s F4:s G4:s A4:s Bb4:s C5:s D5:s E5:s F5:s G5:s A5:s Bb5:s C6:s D6:s` at 0.05 s a note
(0.75 s), the low bell D2 at 0.75 s (the hit), a shimmer (noise 6 to 12 kHz through three
resonances at 7.1, 8.9, and 11.2 kHz, t60 3 s), and a `[D3 A3]` pad bloom (attack 1 s, hold 3 s,
release 2 s).

**`part_one`** (14 s): the music box plays
`A4:q D5:q E5:q | F5:h E5:e D5:e | C5:q A4:q Bb4:q | A4:h.` at ♩ = 72 (10 s) over pad dyads
`[D3 A3]` (bars 1 and 2), `[F3 C4]` (bar 3), `[A2 E3]` (bar 4); from 10 to 14 s the dyad
collapses to the single A3 (the E3 fades): the broad and wide world seen edge-on as a line.

**`part_two`** (18 s): the act break.
1. 0 to 6 s: the theme head on the music box, `A4:q D5:q E5:q | F5:h E5:e D5:e` at ♩ = 84,
   ending unresolved on the D5 eighth.
2. 6 to 8 s: a point (the D5 tone of `bed_point`, 1.5 s, dry).
3. 8 to 10 s: a line (the `[D2 A2]` drone swelling, a chanted A3).
4. 10 to 12 s: a plane (plucked dyad `[D3 A3]` and a music-box D5).
5. 12 to 18 s: a dark fourth frame: the low tone of `bed_presence` (D2 sine) swelling and a
   faint glass cluster, unresolved, fading out.

**`credits`** (feature, about 180 s), a suite with 2-second crossfades:
1. 0:00 to 0:38, the Flatland theme (§ 4.2) on the music box with the plucked waltz.
2. 0:36 to 1:28, Spaceland: bars 1 to 8 of `bed_space` with its melody (48 s), then a 4 s bloom.
3. 1:28 to 1:48, Color: melody A of `bed_sedition` twice (19.2 s), bright.
4. 1:48 to 2:15, Lineland: drone and chant, bars 1 to 16 of `bed_line` (26.7 s).
5. 2:15 to 2:50, the theme's second strain (bars 9 to 16, 17.1 s) on the music box alone with
   the plucks; the last bar in D major (the final dyad `F#3 A3` over D2; music box D5).
6. 2:50 to 3:00 and on: the final D5 passes into the Pointland tone and fades over 10 s.

### 4.11 Section cards

Each card is a one-shot of 8 to 10 s heard while the narrator reads the section's title. It is
6 dB under the title read and is never ducked.

| Card | Score | Instruments | Room |
| --- | --- | --- | --- |
| `card_flat` | `A4:q D5:q E5:q \| F5:h E5:e D5:e \| D5:h.` at ♩ = 84 (6.43 s) | music box; pluck D2 on beat 1 of bar 1; dyad plucks `F3 A3` on beats 2, 3 of bars 1 and 2; pad `[D3 A3]` in over 1.5 s, out from 7 s | parlor |
| `card_color` | `A4:q D5:q E5:q \| F#5:h E5:e D5:e \| D5:h.` at ♩ = 84 | music box with celesta an octave below; bright plucked `D4 F#4 A4` broken in eighths on beats 2 and 3; bright triad pad `[D4 F#4 A4]` | parlor |
| `card_line` | drone `[D2 A2]` 0 to 6.5 s (in over 1.5 s); chant `A3:e A3:e A3:q \| A3:h` at ♩ = 72 from 1.0 s | drone, choir | line |
| `card_stranger` | `A4:q D5:q E5:q \| F5:h E5:e D5:e \| D4:e A4:e E5:e A5:e r:q` at ♩ = 84 | music box for bars 1 and 2, celesta for the rising fourth bar; then the glass cluster (3 s) and the low tone, unresolved | space |
| `card_space` | § 4.7 | pads, choir, harp, celesta, low bell | space |
| `card_point` | § 4.8 | sine, music box | none |
| `card_late` | § 4.9 | plucked string, sine drone | cell |

---

## 5. The synthesis engine

### 5.1 Code layout and conventions

- `flatland/synth/notation.py`: `midi(name)`, `hz(midi)`, `beats(code)`, `parse(text, meter)`
  returning `[(start_beat, length_beats, [midi, ...], tie)]` and raising on a bar that does not
  sum to the meter.
- `flatland/synth/dsp.py`: `place(buf, mono, at, pan, gain)` (constant-power pan:
  `L = cos θ`, `R = sin θ`, `θ = (pan + 1)π/4`), envelopes, FFT and STFT filters, `wrap_loop`,
  `circular(fn, x, context)`, noise sources.
- `flatland/synth/instruments.py`: the instruments of § 5.2.
- `flatland/synth/reverb.py`: `synth_ir(room)`, `convolve(x, ir, circular)`, the room table.
- `flatland/synth/dynamics.py`: `lufs`, `momentary`, `short_term`, `true_peak`, `compress`,
  `limit`, `normalize`.
- `flatland/synth/score.py`: one builder function per music cue, `build_<name>() -> Render`;
  `flatland/synth/effects.py`: one per effect.
- Sample rate 48,000 Hz. Compute in float64, write float32 data as 24-bit FLAC
  (`soundfile.write(path, x, 48000, subtype="PCM_24")`).
- Seeds: `np.random.default_rng(zlib.crc32(name.encode()) + k)` for the k-th random stream of a
  cue. Never use the global generators.
- A `Render` holds the cue's stems (dict of name to stereo arrays), its kind (`loop` or
  `oneshot`), its period in samples for loops, its room sends, and its hit.

### 5.2 Instruments as algorithms

All instruments return mono float64 arrays normalized to a peak of 1; levels are set when the
notes are placed.

**Plucked string, Karplus-Strong** (`pluck(f0, dur, t60, bright, pos, seed)`), prototyped and
exactly in tune (measured error 0.00 cents from A1 to D6):
- Loop: `y[n] = x[n] + g · Σ_k c[k] · y[n − N − k]`, where `c = damp ⊛ lag` (6 taps).
  `damp = [a, 1 − 2a, a]` with `a = 0.25 (1 − bright) + 0.02` (delay 1 sample, linear phase);
  `lag` is the 4-tap Lagrange fractional delay of D samples, `lag_k = Π_{j≠k} (D − j)/(k − j)`.
  With period `P = 48000/f0`: `N = floor(P − 2)`, `D = P − N − 1` (between 1 and 2), so the
  total loop delay is exactly P.
- Decay: `g = 10^(−3/(t60 · f0)) / |C(e^{jω0})|` with `ω0 = 2π f0/48000`, so the fundamental
  falls 60 dB in t60; higher partials decay faster through `damp`.
- Excitation: N samples of seeded uniform noise, minus itself delayed by `round(pos · N)`
  (the plucking point), low-passed by `1/sqrt(1 + (f/fc)^2)` with `fc = 1500 + 6000 · bright`,
  mean removed.
- Vectorized by blocks of N samples (each block depends only on earlier blocks): measured 25 to
  180 ms for a 2-second note.
- Presets: harp (bright 0.55, pos 0.18, t60 `3.0 · (220/f0)^0.35`), bass (0.3, t60 4.0),
  muted (0.2, t60 0.09 to 0.25), bright (0.8, t60 0.4 to 0.6), mellow (0.3, pos 0.2, t60 3.5).

**Music box** (`music_box(f0, dur, t60, seed)`): additive, the modes of a clamped-free steel
tine.
- Partials at ratios 1, 6.267, 17.55 of f0 with amplitudes 1, 0.35, 0.12 and t60 of
  `t60 · (1, 0.16, 0.05)`; random start phases; attack 0.8 ms.
- A second tine 3 cents sharp at amplitude 0.5 (t60 × 0.9): the slight beating of a real comb.
- A click: 1.5 ms of Hann-windowed noise, differentiated, at 0.15.
- t60 = 2.8 s at D5, scaled by `(587.33/f0)^0.3`. Partials above 0.45 × 48 kHz are dropped.

**Celesta** (`celesta(f0, dur, t60)`): additive, struck bars with resonators. Ratios 1, 2, 3, 4,
5.404; amplitudes 1, 0.15, 0.05, 0.08, 0.10; t60 factors 1, 0.5, 0.33, 0.25, 0.08; attack 3 ms;
t60 = 2.2 s at D5, scaled by `(587.33/f0)^0.3`.

**Low bell** (`bell(f0, dur)`, f0 = the strike note, the "prime"): additive church-bell
partials, ratios 0.5 (hum), 1 (prime), 1.189 (minor-third tierce), 1.5 (quint), 2 (nominal),
2.514, 3.011, 4.166; amplitudes 0.55, 0.45, 0.50, 0.25, 0.40, 0.18, 0.15, 0.10; t60 11, 7, 6,
3.5, 4, 2.2, 1.8, 1.2 s at a D2 prime, scaled by `(73.42/f0)^0.5`. Each partial is doubled at
±0.12 Hz for the warble. Strike: 6 ms of noise band-passed around 2.5 kHz (Gaussian, σ 900 Hz) at
0.4. The tierce gives the minor color the Council needs.

**Handbell** (`handbell(f0, strikes)`): ratios 1, 2.01, 2.76, 4.07, 5.40; amplitudes 1, 0.5,
0.45, 0.25, 0.2; t60 1.6, 1.0, 0.8, 0.5, 0.35 s.

**Pad, detuned oscillators with a slow filter** (`pad(f0, dur, attack, release,
detune=(−8, 0, +6))`):
- Three band-limited sawtooth oscillators read from a 4096-sample wavetable
  (`Σ_k sin(k φ)/k` for `k f0 < min(9 kHz, 0.45 × 48 kHz)`), at f0 detuned by −8, 0, and +6
  cents, with seeded start phases; phase accumulation with linear interpolation. Measured
  aliasing: energy above 6 kHz −53 dB after the filter. Cache one table per pitch.
- Envelope: cosine attack, decay to 0.9, cosine release (§ 5.3).
- The filter acts on the summed pad bus: an STFT (frame 4096, hop 1024, square-root Hann
  analysis and synthesis) whose magnitude is `1/sqrt(1 + (f/fc)^4)` (12 dB an octave) with
  `fc(t) = lo · (hi/lo)^((1 − cos(2π t/P))/2)`. For a loop, P divides the loop period and the
  filter runs circularly. Measured: 0.4 s for a 10-second dyad, 0.23 s for its filter.

**Choir vowel pad** (`choir(f0, dur, vowel, voices=4, attack, release, vib_cents)`): additive.
- Each voice: vibrato at a rate drawn from 5.0 to 5.8 Hz (quantized to whole cycles a loop),
  depth rising from 0 to `vib_cents` over 0.8 s; drift ±4 cents at 0.1 to 0.25 Hz; a static
  detune drawn from ±6 cents. The phase is `Φ = 2π cumsum(f(t))/48000`; harmonic k is
  `sin(k Φ)`.
- Harmonic amplitudes: `k^−0.7 · Σ_j g_j / (1 + ((k f0 − F_j)/(B_j/2))^2)` for `k f0` up to
  4 kHz, with the formants:

  | Vowel | F1, B1, g1 | F2, B2, g2 | F3, B3, g3 |
  | --- | --- | --- | --- |
  | `u` | 300, 60, 1.0 | 870, 90, 0.35 | 2240, 120, 0.08 |
  | `o` | 570, 70, 1.0 | 840, 80, 0.45 | 2410, 120, 0.10 |
  | `a` | 730, 80, 1.0 | 1090, 90, 0.50 | 2440, 120, 0.20 |
  | `m` (hum) | 280, 50, 1.0 | 1200, 150, 0.04 | 2300, 200, 0.02 |

- Measured: 0.8 s for an 8-second note of 4 voices.

**Drone** (`drone(f0, dur, beat_hz, period)`): harmonics `k = 1 … floor(3 kHz/f0)` with amplitude
`k^−1.2 · 0.9^(k−1) · b(t)^(k−1)`, `b(t) = 0.6 + 0.4 sin(2π t/period)`, plus, for every
harmonic k, a second partial at `k · f0 + beat_hz` with 0.6 of its amplitude, so the whole tone
beats slowly at `beat_hz`. Compute the harmonics by the
Chebyshev recurrence `sin((k+1)θ) = 2 cos θ sin(kθ) − sin((k−1)θ)` and the brightness powers by
running products, not by array exponentiation (the prototype's power-per-partial version took
3.9 s for 10 s).

**Shepard note** (`shepard(pitch_class_hz, dur, center, sigma, t60)`): partials at the octaves of
the pitch class from 30 Hz to 9 kHz, weights `exp(−½ (log2(f/center)/sigma)^2)`, decaying
strikes or sustained sines. Used by `bed_rise`, `bed_rise2`, `fall`.

**Sine tones** for Pointland and the glass cluster: exact frequencies, quantized for loops
(§ 5.8).

**Noise**: white `rng.standard_normal`; band-limited by an FFT mask
`1/sqrt(1 + (lo/f)^4) · 1/sqrt(1 + (f/hi)^4)` with an optional tilt `(f/1000)^(slope/6.02)`.

### 5.3 Envelopes

- ADSR with cosine segments: rise `½ − ½ cos(π t/a)`, decay to the sustain level the same way,
  release `½ + ½ cos(π (t − hold)/r)`.
- Struck and plucked instruments decay by their own physics (exponential t60) and get only a
  0.8 to 3 ms attack ramp.
- Every sound that starts or stops inside a file has a ramp of at least 2 ms: no clicks.

### 5.4 Filters

- Static filters: one big FFT (`n_fft` = next power of two), multiply by the response, inverse.
  For the K-weighting of the meter, the response of the BS.1770 biquads is evaluated on the FFT
  grid (`H(e^{jω})`).
- Time-varying filters: the STFT of § 5.2. Apply circularly to loops (pad with the end before
  the start and the start after the end, keep the middle).
- Never use per-sample `Python` loops over audio; loops over 10 ms or 1 ms control hops are fine.

### 5.5 The stereo reverb

A convolution with a synthetic stereo impulse response, one per room, built once and cached:
1. For each channel, independent seeded white noise of the IR's length.
2. Split into nine octave bands (62.5 Hz to 16 kHz) with raised-cosine masks on a log-frequency
   axis that sum to one.
3. Multiply each band by `exp(−6.9078 t / RT60_band)`, RT60 interpolated in log frequency
   between the room's low (125 Hz), mid (1 kHz), and high (8 kHz) values; sum the bands.
4. Prepend the predelay; ramp the first 20 ms in; add sparse early reflections (taps between 4
   and 60 ms, gains 0.2 to 0.6 decaying with a 50 ms constant, signs random, the right channel's
   tap up to 3 ms later than the left's).
5. Normalize the IR to unit energy per channel. Wet signals are added as `dry + wet × (x ⊛ IR)`.

| Room | RT60 low / mid / high | Predelay | Early taps | Typical wet |
| --- | --- | --- | --- | --- |
| parlor | 1.9 / 1.6 / 0.8 s | 18 ms | 10 | 0.18 to 0.28 |
| hall | 3.4 / 3.0 / 1.6 s | 30 ms | 12 | 0.35 |
| space | 4.0 / 3.6 / 2.2 s | 40 ms | 14 | 0.40 |
| line | 4.5 / 4.0 / 1.4 s | 50 ms | 6 | 0.45 |
| cell | 1.1 / 0.9 / 0.5 s | 6 ms | 8 (3 to 25 ms, gains 0.4 to 0.7) | 0.30 |
| street (effects) | 1.2 / 1.0 / 0.5 s | 12 ms | 10 | 0.20 |
| none | | | | 0 |

For a loop, convolve circularly: the result is what endless playback produces. Measured: the
circular reverb equals the steady state of a linear convolution of three periods to 1.7 × 10⁻¹⁶.
Compute it as one linear convolution of the loop with the IR (FFT size the next power of two at
or above L + M − 1, M the IR length) whose tail is then folded onto the start, as in § 5.8 step
3; that works for any L and is faster than tiling the loop (the tiled prototype took 8 s for an
80-second loop).

### 5.6 Loudness meter

- Integrated loudness per ITU-R BS.1770-4: K-weighting (the two biquads at 48 kHz: shelf
  `b = [1.53512485958697, −2.69169618940638, 1.19839281085285]`,
  `a = [1, −1.69065929318241, 0.73248077421585]`; high-pass `b = [1, −2, 1]`,
  `a = [1, −1.99004745483398, 0.99007225036621]`); mean square over 400 ms blocks every 100 ms
  (prefix sums); block loudness `−0.691 + 10 log10(Σ_channels z)`; absolute gate −70 LUFS;
  relative gate 10 LU under the absolute-gated mean.
- Momentary (400 ms) and short-term (3 s) loudness from the same blocks.
- True peak: 4× oversampling by FFT zero padding in segments of 32,768 samples with 64 samples of
  overlap; the maximum magnitude in dBTP.
- Measured against `ffmpeg`'s `ebur128` on a stereo file: −16.03 against −16.0 LUFS; true peak
  −1.00 against −1.0 dBTP. A mono file measures 3.01 dB lower in `ffmpeg` than the same audio
  placed on both channels; the film is stereo, and `ManimGX` adds a mono voice to both channels at
  full level, so the voice counts as dual mono.

### 5.7 Dynamics

- **Bus compressor** (music cues only, before normalization; gentle): RMS detector over 50 ms on
  a 10 ms grid, threshold −26 dBFS, ratio 1.5:1, soft knee 6 dB, attack 30 ms, release 300 ms
  (one-pole smoothing on the grid in a short `Python` loop), gain interpolated to samples.
  Circular for loops.
- **True-peak limiter** (every file, and the film master): per-sample true peak from the 4×
  oversampled signal; required gain `need = min(1, ceiling/peak)`; `g1` = minimum of `need` over
  the next 5 ms (sliding minimum by doubling); `g2` = mean of `g1` over the last 5 ms, so
  `g2 ≤ need` everywhere and nothing overshoots; a one-pole release of 80 ms on a 1 ms grid,
  never above `g2`. Offline, with the whole signal available, so no signal delay is needed.
  Measured: true peak −0.06 dBTP before, −1.00 after (`ffmpeg` agrees).
- **Normalization** to the targets of § 2.2, then the limiter at −1.0 dBTP, then a final
  measurement that must pass § 9.

### 5.8 Rendering a cue, and seamless loops

1. Parse the cue's parts into note events (§ 4).
2. Render each bus dry (one stereo buffer per stem): for a loop, into a buffer of length
   `L + tail` (tail = the longest release or decay in the cue plus 1 s); for a one-shot, into its
   length plus tail.
3. **Loops: fold the tail.** `out[:T] += out[L:L+T]` (repeat while anything remains) and keep
   `out[:L]`. The notes near the end then ring on into the start, as they do in endless playback.
   Measured: the folded loop equals the middle period of a linear render of three periods
   exactly (maximum difference 0).
4. **Continuous generators** that span the loop (drones, held pads, hum, sub tones, glass sines,
   LFOs, vibratos, beating offsets) must be periodic in L: quantize every frequency to whole
   cycles per loop, `f ← round(f · L_sec)/L_sec` (at a 53.3-second loop the largest change is
   0.2 cents at D2), and give every modulation a period that divides L_sec.
5. Per-bus filters (STFT) circularly for loops.
6. Room sends: sum the buses' sends per room, convolve (circularly for loops), add to the dry
   sum.
7. Bus compressor (circular), normalization (loops measured over two periods), limiter
   (circular), final measurements.
8. Write the FLAC and the manifest entry: name, kind, samples, seconds, LUFS, max momentary
   LUFS, true peak, hit, SHA-256 of the file.
9. Noise ambiences that are not built from events (rain beds, murmur): render `L + 2 s` and
   crossfade the last 2 s into the first 2 s with equal-power curves (`sin`, `cos`), which keeps
   the level of uncorrelated noise constant across the seam.

### 5.9 Verified by the prototypes

| What | Measured |
| --- | --- |
| Karplus-Strong tuning, A1 to D6 | 0.00 cents error; 25 to 180 ms a 2-s note |
| Meter against `ffmpeg` `ebur128` (stereo) | −16.03 vs −16.0 LUFS |
| True-peak limiter | −0.06 → −1.00 dBTP (`ffmpeg`: −1.0) |
| Flatland theme, 34.3 s + tail | −20.00 LUFS, −6.5 dBTP, centroid 670 Hz; synthesis 14.7 s, reverb 1.7 s |
| `bed_plane` loop, 80 s | folded loop identical to a linear steady state; circular reverb error 1.7 × 10⁻¹⁶; synthesis 19 s |
| 24-bit FLAC through `ManimGX 0.1.1` | decoded exactly (max difference 0.0) |
| `Sound.duck(9)` vs the hold envelope (§ 7.2) | pumps to −2.1 dB in 0.45 s gaps vs no pump |
| A 3 s sound in a `say()` span over a 1 s line | the line's play lasted 3.32 s (so long cues go through `sting(at=...)`) |
| A sound added in `tear_down` with a negative offset | starts exactly at the intended scene time |
| Voice + bed simulation (§ 7.1) | voice −19.75 LUFS, bed under lines 17.5 LU lower |
| Drain processing | centroid 3.1 → 0.6 kHz, −6 dB |
| Pointland loop | 17,620 cycles in 30 s, continuous seam |
| 9 effects + 3 effect loops | 67 s (crowd murmur dominates) |

### 5.10 Time to render the whole score

Unique audio: about 31 minutes of music (20 beds totaling 20 min, 8 features and 19 stings
totaling 10.5 min) and about 6.5 minutes of effects. At the prototype's speeds (synthesis 0.25 to
0.45 × real time, plus 0.1 × real time for reverb, dynamics, and checks), that is about 20 minutes
in one process on this laptop (14 logical CPUs). The engine must meet a budget of **10 minutes
in one process** and **3 minutes with a pool of 8 workers** (`ProcessPoolExecutor`, one cue per
task; results do not depend on scheduling because each cue seeds itself). The ways to get there:
float32 inside instruments, a cache of wavetables and of repeated identical notes (a plucked
dyad note repeats hundreds of times), formant gains computed once per syllable rather than per
sample in the crowd effects, power-of-two or 5-smooth FFT sizes everywhere.
`tools/render_score.py` prints the time of each cue and the total. *Not yet verified*: the
budget was never timed on an idle machine with every builder present (the builders ran beside the
narration synthesis at full CPU). Time a full run with 8 workers and once with `--workers 1` on a
quiet machine; mind memory (a long cue's pipeline peaks at 1.0 to 1.7 GB, so 8 workers may need
8 to 10 GB). `score.render` clears the instruments' note caches before each cue.

---

## 6. Sound effects

Files in `sfx/`, normalized as in § 2.2. `level` is the play gain (dB) on the −20 LUFS file;
for one-shots the result is their maximum momentary loudness, for ambiences their level when no
one speaks. `depth` applies when an effect plays as an ambience bed. All effects use the room
"street" (wet 0.2) unless stated.

### 6.1 Ambience loops

| Name | Period | Level | Depth | Recipe |
| --- | --- | --- | --- | --- |
| `rain` | 30 s | −14 | 4 | A bed of band-limited noise 300 Hz to 7 kHz, tilt −3 dB an octave, independent per channel (0.35 of its RMS); plus Poisson droplets at 60 a second: each a sine at 1.8 to 5.2 kHz whose frequency starts 30 % high and settles (`f(1 + 0.3 e^{−t/τ})`), decaying with τ = 4 to 12 ms, amplitude 0.2 to 1.0, pan ±0.8. Loop by equal-power crossfade (§ 5.8, step 9). |
| `rain_far` | 30 s | −16 | 4 | `rain` low-passed at 2.5 kHz, droplets 25 a second, 6 dB quieter droplets. |
| `murmur` | 40 s | −16 | 5 | Fourteen pseudo-voices. Each: a harmonic series on f0 from 95 to 220 Hz with intonation ±25 cents at 0.15 to 0.4 Hz; syllables of 0.12 to 0.25 s (Hann envelopes) separated by 20 to 80 ms, with a 12 % chance of a 0.4 to 1.2 s pause; each syllable takes one of six vowels (formants (730, 1090, 2440), (570, 840, 2410), (300, 870, 2240), (530, 1840, 2480), (270, 2290, 3010), (660, 1720, 2410) Hz, gains 1, 0.5, 0.15, bandwidth 70 Hz), harmonics weighted `k^−0.5`. Pans ±0.9, distance gains 0.3 to 1.0; low-passed at 2.5 kHz (overheard, never intelligible); room parlor wet 0.2. |
| `crowd` | 60 s | −12 | 6 | The murmur recipe with 60 voices, louder syllables, f0 from 110 to 260 Hz, low-passed at 2 kHz; room hall wet 0.4: the Assembly of 120,000. |
| `chirps` | 20 s | −16 | 4 | 14 chirps a second (see `chirp` below) with start frequencies 2.4 to 3.6 kHz, end frequencies 3.8 to 5.6 kHz, lengths 30 to 80 ms, trills 35 to 60 Hz, amplitudes 0.2 to 1.0, pans uniform over ±1 (the line spans the frame). Room line wet 0.2. |
| `fog` | 30 s | −24 | 0 | Air: band-limited noise 150 to 1200 Hz, tilt −3 dB an octave, independent per channel, amplitude modulated ±25 % with a 10 s period. |
| `sand` | 10 s | −20 | 0 | Sand running in the half-hour glass: Poisson grains at 800 a second, each 1 ms of noise band-passed 3 to 8 kHz, random amplitude; pan ±0.1. |
| `buzz` | 10 s | −22 | 0 | The Point's blue-bottle hum, far off: a harmonic series (29 harmonics, `k^−0.8`) on 170 Hz whose pitch jitters (±3 % at 0.7 Hz, ±1.5 % at 3.1 Hz), amplitude swelling ±30 % at 0.23 Hz (quantize to the period), low-passed at 1.8 kHz (4th order). Dry. |
| `peacecry` | 12 s | −14 | 3 | One Woman's hum, soft and dark (measured centroid 241 Hz). f0 = 2797/12 = 233.083 Hz (B♭3, whole cycles in the loop); vibrato 6 cents at 5.0 Hz ramping in over 1 s; the sway: pitch ±8 cents and loudness ±12 % at 0.5 Hz (her back swaying from side to side). Harmonics 1 to 19, amplitude `k^−0.6 · (1/(1 + ((k f0 − 260)/90)^2) + 0.12/(1 + ((k f0 − 2300)/300)^2))`, times a nasal notch `1 − 0.85/(1 + ((k f0 − 1000)/250)^2)`; breath noise 200 Hz to 3 kHz at 0.004. Pan from the call. |
| `unseen` | 12 s | −10 | 0 | The low tone when the Sphere speaks from nowhere: A1 (55 Hz) with 110 Hz at 0.45 and 165 Hz at 0.12, amplitude ±15 % at 0.25 Hz, swelling in and out with the clip's fades. Centered. It sits under his voice (depth 0) and is felt more than heard. |
| `carnage` | 30 s | −10 | 6 | The massacre, abstract: a rumble (noise 30 to 200 Hz, swelling and ebbing with a 10 s period); `snap` grains at 4 a second (pitches ±15 %, pans ±0.8, amplitudes 0.2 to 1.0); muffled cries (the murmur recipe with f0 300 to 500 Hz, fast syllables, low-passed at 1.2 kHz) at −10 dB; room hall wet 0.45. The scene ends it with `shatter`. |
| `warcry` | 20 s | −8 | 0 | Lineland's war-cry at full strength: the chirps recipe at 200 chirps a second with pitches an octave lower (1.2 to 2.8 kHz), merged with a roar (the `crowd` recipe with f0 150 to 300 Hz and loud syllables); room line wet 0.3. The scene builds the crescendo with a 10 s fade-in and a gain ramp, and cuts it at the bell. |

### 6.2 One-shots

| Name | Length | Level | Recipe |
| --- | --- | --- | --- |
| `tap1` … `tap4` | 0.35 s | −10 | The tap of feeling: decaying modes at 1850 Hz (τ 20 ms, 1.0), 2930 Hz (12 ms, 0.6), 4170 Hz (8 ms, 0.35), and a soft thump at 210 Hz (30 ms, 0.8), each mode ±2 % in frequency per variant (seeds 1 to 4); attack 0.8 ms. `sfx.tap(pitch=)` scales all modes. |
| `feel` | 3.0 s | −14 | Smooth contact gliding round a perimeter: noise 1.2 to 4 kHz with a ripple at 8 Hz (±30 %), fade in 0.3 s, out 0.6 s. No corners: a Circle. For a polygon, add a `tap` at each corner. |
| `snap` | 0.5 s | −12 | A line snapping, like glass: a 3 ms crack of noise 2 to 10 kHz; modes at 3.1, 4.7, 6.2 kHz (τ 40, 60, 80 ms); a thud at 120 Hz (30 ms). |
| `shatter` | 1.8 s | −12 | Twenty `snap` grains in 0.6 s, thinning out, pitches ±15 %, pans ±0.7. |
| `clamor` | 8 s | −8 | Hissing and hooting: 40 hiss sources (noise 2 to 9 kHz bursts of 0.3 to 1.2 s) and 30 hoots (breathy tones gliding 400 to 250 Hz in 0.3 to 0.6 s), with the `crowd` loop under them; fade in 1 s, full from 2 to 6 s, out by 8 s; room hall. |
| `applause` | 6 s | −10 | Poisson clicks at 300 a second (bursts of 2 to 5 ms, noise 0.8 to 6 kHz, random gains, pans ±0.9); envelope up over 0.8 s, sustained 3 s, decaying 2 s; room hall wet 0.35. |
| `chirrup` | 0.5 s | −8 | The King of Lineland's chirrup, his two voices at once: a bass chirp gliding 380 to 520 Hz in 0.22 s with a 28 Hz trill, mostly left (L 1.0, R 0.35), and a tenor chirp gliding 760 to 1040 Hz in 0.20 s with a 31 Hz trill, 12 ms later, mostly right. |
| `bell` | 3 s | −6 | The breakfast-bell: `handbell` on E6 (1318.5 Hz), four strikes 0.35 s apart. |
| `herald` | 3 s | −8 | The town crier's bell: `handbell` on A5 (880 Hz), three strikes 0.5 s apart, pitch swinging ±10 cents (the bell in motion). |
| `glass_turn` | 1.2 s | −12 | A wooden knock (modes 320 and 530 Hz, τ 40 ms) and a 0.6 s burst of `sand`. |
| `presence` | 3.5 s | −12 | A chilling breath: noise 2.5 to 8 kHz rising over 0.8 s and falling over 2.7 s, a 55 Hz sine swelling at −12 dB, a faint 2.6 kHz sine at −24 dB. |
| `arrive` | 2.5 s | −12 | The Sphere's section appearing and growing: `sfx.section()` with the height going from the radius to 0 (§ 8.2). |
| `depart` | 2.5 s | −12 | The reverse: the section shrinking to a point and vanishing. |
| `pulse1`, `pulse2`, `pulse3` | 1.2 s | −6 | "Once, twice, thrice": a sub thump (50 Hz, decay 0.3 s) and a shimmering swell (choir `u` and sines) on D4, A4, and D5 respectively. |
| `lift` | 3.0 s | −8 | Out of the plane: noise whose band-pass center glides from 300 Hz to 6 kHz (STFT filter) under a rising Shepard glissando, swelling then fading. |
| `fold_up`, `fold_down` | 2.0 s | −14 | A dimension gained or lost: three sines a fifth apart gliding an octave up (or down) with a soft whoosh. |
| `whoosh` | 1.2 s | −14 | A soft air sweep: noise 400 Hz to 4 kHz, band center 500 to 2500 Hz, envelope `sin²`. |
| `door` | 1.6 s | −8 | A heavy door: a wooden thunk (modes 90, 141, 228, 410 Hz; τ 180, 120, 70, 40 ms), a 15 ms noise burst 80 Hz to 2 kHz, and a latch 90 ms later (2140 and 3310 Hz, τ 50 ms); room cell. |
| `door_soft` | 2.0 s | −14 | `door` low-passed at 1 kHz with room hall wet 0.5: a door far away. |
| `lock` | 0.6 s | −12 | A key: two metallic clicks (2.8 and 3.6 kHz modes, τ 15 ms) 0.18 s apart and a low clunk (160 Hz, 25 ms). |
| `latch` | 0.3 s | −16 | One light click (a door in a montage). |
| `crash` | 2.5 s | −4 | The crash outside: noise 100 Hz to 8 kHz decaying with τ 0.25 s, a low boom (50 Hz falling to 40 Hz, τ 0.8 s), ten debris snaps over 1 s. |
| `boom` | 3.0 s | −6 | The crash inside: sines at 35 and 70 Hz (τ 0.5 s) and dull noise 60 to 400 Hz. |
| `thunder` | 7.0 s | −4 | The thunder-peal: a crack (noise 400 Hz to 6 kHz, τ 80 ms) and a rolling rumble (noise 25 to 400 Hz, tilt −3 dB an octave) under an envelope `e^{−t/1.8} (0.6 + 0.4 abs(sin(2π 0.9 t + φ)))` with a 50 ms onset. |
| `glide` | 1.0 s | −16 | A Flatlander gliding (they have no feet): a soft brush of noise 300 Hz to 2.5 kHz, swelling and fading. `sfx.glide(away=True)` pans and low-passes it as it recedes; `approach=True` the reverse. |
| `stamp` | 0.4 s | −12 | An official seal: a thump (160 and 260 Hz, τ 25 ms) and a paper slap (noise 1 to 6 kHz, 8 ms). |
| `tick` | 0.15 s | −14 | A wooden tick (modes 1.2 and 2.9 kHz, τ 6 ms). |
| `scuffle` | 1.2 s | −10 | Eight quick taps and two glides: six policemen closing in. |
| `ping1`, `ping2`, `ping4`, `ping6`, `ping8`, `ping16` | 2.0 s | −14 | Counting: a celesta strike on D5, A5, D6, F#6, A6, and D7 for the counts 1, 2, 4, 6, 8, 16; room space wet 0.3. |
| `page` | 0.8 s | −14 | A page turning: noise 1 to 8 kHz with a 25 Hz flutter under a swelling envelope. |
| `pain` | 1.5 s | −10 | The shooting pain: a sine gliding from 3 kHz to 1.2 kHz in 0.3 s with an 80 Hz flutter and a noise burst, leaving a dull 110 Hz ache that fades over 1 s. |
| `point_flare` | 2.5 s | −10 | The Point beaming brighter: partials 2 to 5 of 587.333 Hz swelling in 0.8 s and fading in 1.7 s, with a soft shimmer (noise 6 to 10 kHz at −30 dB). Dry. |

*As built*, where the effects differ from the recipes above (each builder's docstring in
`flatland/synth/effects.py` has the reason):

- `tick`: the upper mode at amplitude 1.5 and phase 0.90 rad, attack 3 ms (as written, the recipe
  could not reach −20 LUFS under −1 dBTP).
- `thunder`: the rumble's 25 Hz edge is 4th order (2nd order left energy under 20 Hz at −39 dB).
- `arrive` and `depart`: 2.1 s of growing (or shrinking) plus 0.4 s of release (or swell).
- `stamp`: the paper slap at peak 0.9, 6 dB under the thump (K-weighted).
- "Louder syllables" (`crowd`, the `warcry` roar) is read as vocal effort: harmonics weighted
  k^−0.35 and k^−0.25 against the murmur's k^−0.5, with per-syllable accents. A formant peak is
  1/(1 + ((k f0 − F)/70)²): "bandwidth 70 Hz" read as the half-width.
- Relative levels inside an effect are loudness differences (BS.1770); stochastic loops are
  rotated so the loop starts at a typical level; noise beds of loops are filtered circularly.

### 6.3 Parametric effects (computed at scene time)

These are generated by `flatland/sfx.py` from `flatland.synth` in under 100 ms each, so that they
can follow the animation.

- **`sfx.section(height, duration, radius=1.0)`**: the Sphere crossing the plane. `height` is a
  function of time (seconds from the sound's start) or an array sampled at 100 Hz, in the same
  units as `radius`. The section radius is `r = sqrt(max(0, R² − h²))/R`; the sound is three
  partials (1, 2.01, 3.03 times a frequency gliding from 520 Hz at r = 0 to 1040 Hz at r = 1)
  weighted `r^1.5`, plus a shimmer (noise 3 to 9 kHz) at `0.05 r`. Drive it from the same
  `ValueTracker` as the circle (`r = √(R² − h²)` with R = 6.5 inches in scene units, per the
  notes on § 16).
- **`sfx.chirp(x, voice="man", seed=0)`**: one Linelander's chirp panned by its position on the
  line, `pan = clip(x / 7.11, −1, 1)` (the frame is 14.22 units wide). A chirp is a sine gliding
  upward (`f_lo + (f_hi − f_lo)(t/T)^0.7`) under a trill (amplitude modulation at 35 to 60 Hz)
  and a `sin^1.5` envelope; "man" 2.6 to 4.2 kHz in 60 ms, "woman" 3.4 to 5.2 kHz in 40 ms,
  "king" uses `chirrup`.
- **`sfx.peacecry(duration, pitch="Bb3", sway_hz=0.5, pan=0.0, approach=False)`**: the hum of
  § 6.1 at any length and pitch; `approach=True` raises it 12 dB and opens a low-pass from 600 Hz
  to 3 kHz over its length (the Wife coming nearer).
- **`sfx.tap(pitch=1.0, variant=None)`**, **`sfx.glide(away=False, approach=False)`**.

---

## 7. The mix

### 7.1 Levels

All levels before the master. After the master add about 3.7 dB (§ 7.4).

| Element | Level |
| --- | --- |
| Voice (every `Kokoro` line is leveled to −20 dBFS RMS over voiced frames; mono, added to both channels) | −19.75 LUFS integrated in the stereo mix (measured); true peak up to −0.3 dBTP |
| Music beds, open (no one speaking) | −29 LUFS (level −9); −28 to −32 by cue |
| Music beds under speech | −38 LUFS (open − depth 9); measured 17.5 LU under the voice inside lines |
| Section cards | −26 LUFS, 6 dB under the title read |
| Part cards | −25 LUFS |
| Title sequence | −22 LUFS alone, −25 under the card lines |
| Credits | −20 LUFS |
| Stings | `st_death` −22; `st_title` −24; `st_higher` and `st_lost` −30; the others −26 to −28 |
| Ambiences | −34 to −36 open, 3 to 6 dB lower under speech; `fog` −44, `buzz` −42 |
| Effects | taps −30 (momentary); doors and bells −26 to −28; thunder and crash −24 |

In the simulation (14 narrator lines from the casting reel with pauses of 0.45, 0.45, and 1.2 s,
over `bed_plane` at level −9 and depth 9), the music alone measured −37.8 LUFS integrated and the
sum −19.73 LUFS: the score adds 0.02 LU to the film's loudness.

### 7.2 Ducking

`ManimGX 0.1.1`'s `Sound.duck(dB)` eases the music down 0.15 s before each speech clip and back up
over 0.5 s after it. With the film's 0.45-second pauses between lines, the music never stays
down. Measured with `duck(9)`: in every 0.45 s pause the bed climbs back to −2.1 dB of its open
level, a pump of 6.9 dB between every pair of lines. So beds are ducked by the mixin instead, with
an envelope that holds:

- For each speech clip i (from `self.film.clips`, `clip.sound.speaks` true) with start `a_i` and
  end `b_i = a_i + duration`, a window `w_i(t)` that is 0 before `a_i − lead`, rises as
  `½ − ½ cos(π (t − a_i + lead)/lead)` to 1 at `a_i`, stays 1 until `b_i + hold`, and falls as
  `½ + ½ cos(π (t − b_i − hold)/release)` to 0.
- The bed's gain in dB is `level + automation(t) − max_i(depth_i · w_i(t))`, where `depth_i` is
  the cue's depth, or at most 3 dB for a title or card line (kind `title` or `card`, and every
  line of `s00_front` and `s12b_part2_title`).
- Defaults: lead 0.35 s, hold 0.15 s, release 1.4 s, computed on a 10 ms grid and interpolated
  to samples.
- Measured on the same speech: 0.45 s gaps stay down (no pump), 1.2 s paragraph pauses rise to
  −3.1 dB (a swell of about 6 dB), 3 s pauses reach the open level.

Ambience beds use the same envelope with their own (smaller) depth. Effects that accompany a
voice by design (`unseen`) have depth 0. Stings and cards are never ducked: their levels are
designed to sit under the voice.

### 7.3 Scene edges and part joins

- A section's first part starts with its card; its first bed starts after the title line and
  fades in over 3 s.
- A bed still playing at the end of a scene fades out over the last 2.0 s, which the section's
  final 3-second pause covers.
- **Carry** (parts B and C of a section): `self.bed(name, carry=True)` continues the bed from
  the exact sample where the previous part left it, so the join is seamless in the joined film.
  At `tear_down`, a part whose bed has `carry=True` does not fade it and writes
  `film/out/carry/<Scene>.json` (`{"layers": {"music": {"name": "bed_women", "pos": 41.2375,
  "gain": 0.0}}, ...}`, the position in the loop at the scene's last sample). The next part reads
  the file of the part before it in the section's part list (`flatland.lines.load(section).parts`);
  if the file is missing, names another cue, or is older than the start of that part's last render
  (the `started` field of `renders/<scene file stem>-<Scene>.json`; the carry is written before the
  video exists, so its time cannot be compared with the video's), the bed fades in over 2 s instead.
  A carried bed continues from scene time 0 whatever `at` says. The final film is rendered in
  order, so every carry is exact there; `tools/render_film.py` records the carry each part was
  rendered with and renders the next part again when it changes.
- To keep the level continuous across a carried join, the last line of a non-final part gets a
  pause of 2.0 s instead of 1.2 s (the bed reaches its open level), and every part B or C begins
  with at least 1.0 s of picture before its first line.

### 7.4 The master and the loudness targets

The master is made in the join step from the scenes' float soundtracks (`film.soundtrack()`),
never from the per-scene AAC tracks:

1. The render driver writes the concatenated soundtrack as a **32-bit float** WAV
   (`soundfile.write(..., subtype="FLOAT")`). It must not clip to ±1 or convert to 16 bit at
   this stage (the example driver in `docs/api/sound_render.md` § 6.5 does both; change it).
2. `tools/master.py` measures the integrated loudness I of the whole pre-master (`ffmpeg`'s
   `ebur128` streams it with little memory), sets the gain `G = −16.0 − I` (expected about
   +3.7 dB), applies G and the true-peak limiter of § 5.7 with a ceiling of −1.5 dBTP in chunks
   of 60 s with 1 s of overlap on either side, and writes a 24-bit WAV.
3. It measures the result again; if I is outside −16.0 ± 0.3 LUFS it corrects G once and
   repeats step 2.
4. The final mux encodes AAC-LC at 320 kbps (`-c:a aac -b:a 320k`); the margin from −1.5 to
   −1.0 dBTP absorbs the encoder's overshoot.

No master compressor: in the simulation a 1.5:1 bus compressor cost 1.9 LU of loudness and
changed the voice's character, while the limiter alone acted on 1.0 % of the samples with at
most 2.2 dB of gain reduction.

Targets for the finished film: integrated −16.0 LUFS (±0.5), true peak ≤ −1.0 dBTP, loudness
range reported (expected 4 to 8 LU), maximum short-term loudness ≤ −10 LUFS (the thunder and the
war-cry are the loudest moments).

### 7.5 How to check

- **Per file** (`tools/render_score.py`, § 9): format, length, loudness, true peak, seams.
- **Per scene** (`tools/check_mix.py <Scene>`): from the scene's `Film`, the full mix
  (`film.soundtrack()`) and two stems made with `ManimGX`'s own mixer,
  `manimgx.audio.sound.mix([c for c in film.clips if c.sound.speaks], duration)` and the same
  for the other clips (internal API of 0.1.1, stable for this project). It reports the
  integrated loudness of each stem and of the mix, the true peak, the maximum momentary and
  short-term loudness, and the music-to-voice ratio inside lines (the median over 400 ms blocks
  inside speech clips, trimmed by 0.3 s at each end). Pass: ratio ≥ 15 LU everywhere except in
  card lines; mix true peak ≤ 0 dBTP before the master; voice stem −19.75 ± 1 LUFS.
- **The film**: `ffmpeg -i Flatland.mp4 -af ebur128=peak=true -f null -` must show
  `I: −16.0 ± 0.5 LUFS` and `Peak: ≤ −1.0 dBFS` (true peak), and the stem report must hold for
  every scene.

---

## 8. API for scene authors

### 8.1 `flatland/music.py`

```python
from flatland import music

music.CUES                    # dict[str, Cue]: every music cue of § 2.3
music.path(name) -> Path      # <root>/music/<name>.flac; FileNotFoundError says to run tools/render_score.py
music.cue(name, *, gain=0.0, fade_in=None, fade_out=None, loop=None, duck=None) -> m.Sound
music.hit(name) -> float      # seconds from the file's start to its hit
```

```python
@dataclass(frozen=True)
class Cue:
    kind: str          # "loop", "feature" (one-shot, ducked like a bed) or "sting" (one-shot, not ducked)
    level: float       # dB added to the -20 LUFS file
    depth: float = 0.0 # dB the cue dips while someone speaks
    hit: float = 0.0   # seconds from the start of the file to the aligned moment
    fade: float = 3.0  # default fade-in when it starts as a bed
    folder: str = "music"
```

`music.cue(name)` returns a plain `m.Sound` at the cue's level (plus `gain`). A loop is looped
endlessly (`loop=None`; add it with `add_sound` and stop its clip) or for `loop` seconds;
`fade_in` defaults to the cue's fade for loops and features and to 0 for stings; `duck` applies
`ManimGX`'s own `Sound.duck(dB)`. Use it for tests, for one-shots inside `say()` spans and in
`play()`; use `ScoreMixin.bed()` for anything that plays under narration.

### 8.2 `flatland/sfx.py`

```python
from flatland import sfx

sfx.EFFECTS                   # dict[str, Cue] for the effects of § 6 (folder "sfx")
sfx.effect(name, *, gain=0.0, pan=None, speed=None) -> m.Sound   # at its table level
sfx.tap(pitch=1.0, variant=None) -> m.Sound
sfx.glide(*, away=False, approach=False) -> m.Sound
sfx.chirp(x, *, voice="man", seed=0) -> m.Sound
sfx.peacecry(duration, *, pitch="Bb3", sway_hz=0.5, pan=0.0, approach=False) -> m.Sound
sfx.section(height, duration, *, radius=1.0, gain=0.0) -> m.Sound
```

Every function returns an `m.Sound` (stereo, 48 kHz) that can be placed three ways: as the
animation of a `say()` span (it starts on those words), inside `self.play(...)`, or with
`self.add_sound(sound, time_offset=...)`.

### 8.3 `ScoreMixin`, on the scene base class

`flatland/music.py` defines a mixin that the film's base class includes:
`class FlatlandScene(ScoreMixin, m.Scene)`. Everything it places is recorded during
`construct` and rendered in `tear_down`, when every speech clip is known; then each bed is added
with `self.add_sound(m.Sound(samples, rate=48000), time_offset=start - self.time)`. A negative
offset is safe as long as the absolute start is at or after 0 (verified in 0.1.1: a sound added in
`tear_down` at offset −3.75 s from the scene's end starts at the intended 0.25 s, to the sample).

```python
class ScoreMixin:
    LEAD, HOLD, RELEASE = 0.35, 0.15, 1.4    # ducking envelope (§ 7.2)
    TITLE_DEPTH, END_FADE, XFADE = 3.0, 2.0, 3.0

    def say(self, script, *animations, voice=None):         # records (start time, Speech)
    def word_time(self, phrase, *, edge="start", line=-1) -> float

    def bed(self, name, *, layer=None, gain=0.0, depth=None, fade=None, at=None, pan=None,
            offset=0.0, hit_at=None, carry=False, then=None, overlap=None) -> None
    def bed_gain(self, layer, decibels, *, ramp=2.0, at=None) -> None
    def bed_stop(self, layer="music", *, fade=2.5, at=None) -> None
    def silence(self, *, fade=1.5, at=None) -> None
    def sting(self, name, *, at=None, hit_at=None, gain=0.0, pan=None) -> None
    def record_line(self, start, speech) -> None              # for a scene that builds its own play
```

*As built*: `FLATLAND_MISSING=silent` (environment variable) makes a missing cue file play as
silence with a warning, for drafting before the score exists; the default raises. `sting("tap")`
cycles `tap1` to `tap4`. A sting or feature running past the scene's end is cut there with a 50 ms
fade and a warning if more than 0.1 s is lost.

Semantics:
- **Times.** `at` is an absolute scene time (default: now, `self.time`). `hit_at` places a cue
  so that its hit falls at that time (start = `hit_at − cue.hit`); a start in the past is fine if
  it is at or after 0. Calls may therefore be made after the line they refer to, out of time
  order: the mixin sorts every recorded event by its time at `tear_down`.
- **Words.** `word_time(phrase)` returns the absolute time of the phrase's first word (or the
  end of its last word with `edge="end"`) in the line said last (`line=-1`) or earlier; words
  are matched case-insensitively without punctuation, as `ManimGX 0.1.1` splits words at white
  space.
- **Layers.** One cue plays per layer; starting a cue on a busy layer crossfades (`XFADE`, or
  `fade`). Defaults: music cues on `"music"`, effect loops on `"ambience"`. Any other name makes
  a new layer (`"ambience2"`, `"unseen"`).
- **`bed()`** plays a loop (endlessly, from `offset` seconds into the file) or a feature (once).
  `gain` adds to the cue's level; `depth` overrides its depth; `pan` (−1 to 1) balances the
  stereo file with `ManimGX`'s law (left × min(1, 1 − pan), right × min(1, 1 + pan)). `then`
  names a bed to start when a feature ends, overlapping by `overlap` (default 3 s). `carry` is
  § 7.3.
- **`bed_gain()`** adds an automation point: the layer's gain moves to `decibels` (relative to
  its level) over `ramp` seconds, cosine.
- **`bed_stop()`** fades a layer out over `fade` seconds from `at`; `silence()` stops every
  layer.
- **`sting()`** places a one-shot (sting, card, or effect) at its level, not ducked.
- **End of scene.** Layers still playing fade out over `END_FADE` unless carried; features whose
  file runs past the scene's end are cut with a 50 ms fade, and `tear_down` prints a warning, as
  `ManimGX` does for cut sounds.
- **Implementation of a bed** at `tear_down`: tile the file from its offset over the segment
  (loops) or take it once (features); multiply by `10^(gain_dB(t)/20)` (level, automation, and the
  ducking envelope of § 7.2 on a 10 ms grid); apply cosine fades at the start and stop; add as a
  float32 stereo `m.Sound`. Speech clips are read from `self.film.clips`; title lines are
  recognized by their text against the line files.

### 8.4 Examples

```python
import manimgx as m
from flatland import cast, music, sfx
from flatland.lines import cue, load
from flatland.scene import FlatlandScene          # FlatlandScene(ScoreMixin, m.Scene)

S04 = load("s04")

class S04A(FlatlandScene):
    def construct(self) -> None:
        title, *lines = S04.part("S04A")
        self.sting("card_flat")                                   # the section card
        self.say(title.text, voice=cast.voice(title.speaker))
        self.wait(title.pause)
        self.bed("bed_women", carry=True)                         # fades in 3 s, ducked, carried to S04B
        for line in lines:
            if line.id == "s04.021":                              # Law 2: the Peace-cry
                self.bed("peacecry", layer="ambience", gain=0, at=self.time)
                self.say(cue(line.text, "Peace-cry"), self.peace_cry_ripple(),
                         voice=cast.voice(line.speaker))
                self.bed_stop("ambience", fade=3, at=self.time + 6.0)
            elif line.id == "s04.035":                            # the pendulum
                self.say(line.text, voice=cast.voice(line.speaker))
                t = self.word_time("ticking")
                for k, p in enumerate((-0.3, 0.3, -0.3, 0.3)):    # four ticks, 0.6 s apart
                    self.sting("tick", at=t + 0.6 * k, pan=p)
            else:
                self.say(line.text, voice=cast.voice(line.speaker))
            self.wait(line.pause)
```

```python
# a sting aligned to a word after the line is said (§ 10, "Come death")
self.say(cue(line.text, "Come death"), pantocyclus_raises, voice=cast.voice(line.speaker))
self.sting("st_death", hit_at=self.word_time("death", edge="end"))
self.bed_stop("music", fade=0.3, at=self.word_time("death", edge="end"))

# the Sphere's section following the animation (§ 16)
h = m.ValueTracker(R)
circle.add_updater(lambda c: c.set_radius(max(1e-3, (R**2 - h.get_value()**2) ** 0.5)))
self.play(h.animate.set_value(0), sfx.section(lambda t: R * (1 - t / 2.5), 2.5, radius=R), run_time=2.5)

# a hard cut on a word, and the bell in the silence (§ 14)
t = self.word_time("breakfast-bell")
self.silence(fade=0.05, at=t)
self.sting("bell", at=t)
```

### 8.5 Rules for scene authors

1. Place music only through the mixin (`bed`, `sting`, `silence`) or `sfx` sounds; never with
   `Sound.duck()` under narration. Put a sound inside `say()` only if it is shorter than about
   1 s: a longer one keeps the line playing until it ends and delays the next line.
2. Follow the cue sheet's line ids; if a line id moved, keep the cue on the same words.
3. Give every part B or C at least 1.0 s of picture before its first line, and the last line
   of a non-final part a 2.0 s pause (§ 7.3).
4. Wait out a sting or feature you want heard in full before the scene ends; `tear_down` warns
   about cut cues.
5. Never pass a time before 0 (`at`, `hit_at`); `tear_down` raises if a start is negative.
6. Keep effects sparse: no more than the cue sheet lists, unless the director asks.
7. Render with `tools/check_mix.py <Scene>` before handing a scene over.

---

## 9. Acceptance checks for the synthesis agent

`tools/render_score.py` runs these after rendering and exits 1 on any failure.

| Check | Pass |
| --- | --- |
| Format | 48,000 Hz, 2 channels, FLAC PCM_24 |
| Names | every cue of § 2.3 and § 6 present, nothing else; names unique across folders |
| Length | loops exactly `round(period × 48000)` samples; one-shots within ±0.05 s of the table |
| Loudness | loops −20.0 ± 0.3 LUFS over two periods; one-shots ≥ 3 s −20.0 ± 0.3 LUFS; shorter one-shots maximum momentary −20.0 ± 0.5 LUFS |
| True peak | ≤ −1.0 dBTP (4× oversampled) |
| Sanity | no NaN or inf; DC offset below 10⁻⁴; energy below 20 Hz at least 40 dB under the total; above 20 kHz at least 60 dB under the total (no aliasing) |
| Seams | for every loop, the sample-to-sample difference across the seam is at most the 99.99th percentile of the differences inside the loop, and the RMS of the last and first 50 ms differ by less than 3 dB unless the score puts an onset at time 0 (the manifest's `onset_at_zero`, which `--check-only` reads); each loop builder can also render "linear" (three periods without folding), and the folded loop must equal its middle period within 10⁻⁶ |
| Pitch | a probe of the plucked string, the music box, and the celesta at A2, A4, D5 within ±2 cents |
| Determinism | two renders of the same cue are bit-identical |
| Budget | total render time printed; ≤ 10 min in one process |
| Manifest | `music/manifest.json` and `sfx/manifest.json` list name, kind, samples, seconds, LUFS, maximum momentary LUFS, true peak, hit, onset at zero, SHA-256 |

---

## 10. Open points

1. **Parts.** The line files have empty part lists; § 3.1 proposes 38 parts plus the credits.
   Whoever fixes the parts should adopt these or move the cues with their line ids.
2. **Character lines in quotation marks** are still assigned to the narrator in several sections
   (the Voice in § 15, the Point in § 20, the King in § 13). The cue sheet does not depend on it,
   but the `unseen` ambience in § 15 and § 16 assumes the Sphere's unseen lines; if the Point's
   lines get the `point` voice, `bed_point` keeps playing under them at depth 6.
3. **Pauses at part joins** (2.0 s instead of 1.2 s, § 7.3) change about seventeen paragraph
   pauses; the line files or the scene base class should apply them.
4. **The render driver** must write a float WAV for the master (§ 7.4).
5. **`ManimGX` internals used**: `self.film.clips`, `Clip.start`, `Sound.speaks`,
   `Speech.duration`, and `manimgx.audio.sound.mix` (for the stem check only). They exist in
   0.1.1, the version the film is pinned to; a later `ManimGX` may rename them.
6. **For the director** (December 26, 2026, from the builders): confirm the cue builders'
   readings of ambiguous text (the credits' second strain played twice, `part_one`'s glide, the
   credits' bridge and drone lead; '0 dB re drums'; 'N ms decay' as a time constant; the counter
   positions; review's doubled drums and D–G–D cadence; the drain's fader ride; the five stings
   § 4 gives no recipe), whether the theme heads (`bed_plane` about 10 LU over its pads,
   `bed_irreg`'s phrase about 7 LU) are too present (then −4 to −6 dB in § 4.3), that `bed_iso`
   is staccato by design, and listen to `sfx/` (carnage, clamor, warcry, stamp, pulse1–3, the crowd
   and murmur textures), which were judged by measurements only.
7. **Engine improvements left open** (outputs would change, so the score must be rendered and
   checked again): stop the limiter loop at 0.15 LU instead of 0.05 (or one limiting pass and a
   gain correction), compute the limiter's gain once instead of re-running `peaks_4x` near the
   ceiling (15 to 27 s of CPU on a 60 s peaky loop), and use the polyphase-FIR true peak of
   `tools/master.py` in `dynamics.py` (the 64-sample overlap reads up to 0.5 dB high on bright
   signals, so the cue limiter cuts more than it needs). `card_late` could take `cues_b`'s mellow
   pluck to match `bed_prison`. For the final score, pass `--determinism` with the file count.
