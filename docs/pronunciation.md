# Pronunciation

How the film's voices read every word of the book, what was checked before the narration is
synthesized, and what was changed in `flatland/voices.py` (December 25, 2026).

The voices are `Kokoro` (`kokoro-onnx`) through `flatland/voices.py`. `spoken()` turns a caption into
the text the voice reads (its `_SPOKEN` rules, then the whole-word, case-sensitive `LEXICON`), and
`Kokoro` phonemizes that text with `espeak-ng` (`Kokoro.tokenizer.phonemize(text, lang)`, with stress
marks, filtered to the model's vocabulary). The narrator and most characters use `en-gb`; the King,
the Point, the Grandson, Pantocyclus, the President, the Isosceles, the critic, and the crowd use
`en-us` (`flatland/cast.py`). `spoken()` does not know the language, so every respelling below was
checked in both. Respellings change only the audio; the captions keep the book's text.

## 1. Method

1. All 24 line files were passed through `spoken()` and cut into words. The 5088 distinct forms
   (4605 ignoring case) were phonemized one by one, as `Kokoro` does, in `en-gb` and `en-us`. They were
   collected from the first draft of the lines; the script writers' later splits change no words, and
   the imprint and Contents have since moved to `unspoken` (at 21:50, 1513 lines speak 31,907 words in
   5066 distinct forms, all among those checked except "traveler", newly americanized and correct).
2. `espeak-ng`'s phoneme trace (`espeak_SetPhonemeTrace`) showed that 4459 of the 5088 forms are spelled
   by its letter-to-sound rules, not found in its dictionary, so the review was not limited to rare
   words. Of the 4231 forms without capitals or digits, every polysyllable (3252) was reviewed for
   stress and vowels and the 979 monosyllables were scanned for archaic and ambiguous forms; the 857
   forms with capitals or digits were reviewed one by one in both languages.
3. `espeak` reads some words differently inside a sentence, so every line with a heteronym, a word in
   capitals, a letter label, a digit, or an abbreviation was also phonemized whole, in the speaker's
   language, and so was every line now given to an `en-us` voice (129 lines).
   Words whose primary stress differs between `en-gb` and `en-us` were listed; they are all genuine
   variants (adult, baton, cannot, details, dictate).
4. Each fix was confirmed with the phonemizer in both languages, alone and in its sentence. Finally
   `spoken()` before and after the change was compared over all lines (139 lines now read
   differently, and only in the intended words), and `tools/check_lines.py all` still prints OK for
   every section.

## 2. What changed

### 2.1 Rules added to `spoken()`

| Written | Now read | Before (en-gb) | After (en-gb) |
| --- | --- | --- | --- |
| `Mr. So-and-so` | Mister So-and-so | `mˈɪstə. sˌəʊandsˈəʊ` (a full stop mid-phrase) | `mˈɪstə sˌəʊandsˈəʊ` |
| `St. Vitus’s Dance` | Saint Vitus's Dance | `sənt. vˈɪtəsɪz` | `sˈeɪnt vˈaɪtəsɪz` (with the lexicon) |
| `Sept. 1884, p. 1255` | September eighteen eighty-four, page twelve fifty-five | `sˈɛpt. … pˈiː. wˈɒn θˈaʊzənd tˈuːhˈʌndɹɪdən fˈɪfti fˈaɪv` | `sɛptˈɛmbəɹ … pˈeɪdʒ twˈɛlv fˈɪftifˈaɪv` |
| `H. C.` (initials before a capital) | H C | `ˈeɪtʃ. sˈiː.` | `ˈeɪtʃ sˈiː` |
| `PART I` | Part one | `pˈɑːt ˈaɪ` | `pˈɑːt wˌɒn` |
| `PART II` | Part two | `pˈɑːt ɹˌəʊmən tˈuː` | `pˈɑːt tˈuː` |
| `(A)` | (eh) | `(ɐ)`, the article | `(ˈeɪ)` |
| `D′A′E`, `A′`, `A′C′, A′B′` | D prime, eh prime, E | `dˈiː pɹˈaɪm ɐ pɹˈaɪm ˈiː` (from "D primeA primeE") | `dˈiː pɹˈaɪm ˈeɪ pɹˈaɪm ˈiː` |
| `present` before "the appearance", "to our view" | verb | `pɹˈɛzənt` | `pɹɪzˈɛnt` |
| `increase` before "in" | verb | `ˈɪŋkɹiːs` | `ɪŋkɹˈiːs` |
| `approximate` before "to" | verb | `ɐpɹˈɒksɪmət` | `ɐpɹˈɒksɪmˌeɪt` |
| `excuse` before "my" | verb | `ɛkskjˈuːs` | `ɛkskjˈuːz` |
| `blessed` after "so", "the", "that" | adjective | `blˈɛst` | `blˈɛsɪd` |

The rule for initials excludes A and I, so "A Square", "A note", and the pronoun are untouched; the
verb uses "who are blessed with", "being blessed with" keep `blˈɛst`.

### 2.2 `LEXICON`

The context column is the phrase the reading was checked in; where `espeak`'s reading depends on the
sentence, the "before" column is the reading in the book's sentence.

| Written | Respelled | Context | Before (en-gb) | After (en-gb) | After (en-us) |
| --- | --- | --- | --- | --- | --- |
| AB | eh B | the line AB | `ˌeɪbˈiː`; alone `ˈab` | `ˈeɪ bˈiː` | `ˈeɪ bˈiː` |
| AC, AD | eh C, eh D | the sides AC and AD | `ˌeɪsˈiː`, `ˌeɪdˈiː`; AD alone `ˈad` | `ˈeɪ sˈiː`, `ˈeɪ dˈiː` | same |
| AMB | eh M B | semicircle (AMB) | `ˌeɪˌɛmbˈiː`; alone `ˈam` | `ˈeɪ ˈɛm bˈiː` | same |
| CA | C eh | namely CA and AB | `sˌiːˈeɪ`; alone `kˈɑː` | `sˈiː ˈeɪ` | same |
| DAE | D eh E | a straight line DAE | `dˌiːˌeɪˈiː`; alone `dˈiː` | `dˈiː ˈeɪ ˈiː` | same |
| RO, OF | R O, O F | sides RO, OF, constitute | `ˌɑːɹˈəʊ, ɒv` ("of") | `ˈɑːɹ ˈəʊ, ˈəʊ ˈɛf` | `ˈɑːɹ ˈoʊ, ˈoʊ ˈɛf` |
| BD, CB, CBD, CD | B D, C B, C B D, C D | the other labels | letters already | letters, as the others | same |
| IT | It | IT was the last day | `ˌaɪtˈiː` | `ɪt` | `ɪt` |
| SIX | six | of FOUR FIVE OR EVEN SIX Dimensions | `ˌɛsˌaɪˈɛks` | `sˈɪks` | `sˈɪks` |
| II | two | PART II (a lone "II") | `ɹˌəʊmən tˈuː` | `tˈuː` | `tˈuː` |
| Chromatistes | Chromatistis | | `kɹˌəʊmɐtˈiːsts` | `kɹˌəʊmɐtˈɪstiz` | `kɹˌoʊmɐtˈɪstiz` |
| Vitus | Vytus | St. Vitus's Dance | `vˈɪtəs` | `vˈaɪtəs` | `vˈaɪɾəs` |
| Pentagonal, pentagonal | Pentaganal | | `pˈɛntɐɡənəl` | `pɛntˈaɡənəl` | `pɛntˈæɡənəl` |
| Hexagonal, hexagonal | Hexaganal | | `hˈɛksɐɡənəl` | `hɛksˈaɡənəl` | `hɛksˈæɡənəl` |
| omnividence | om-nivvidence | (Abbott's coinage, like providence) | `ˌɒmnɪvˈaɪdəns` | `ˈɒmnˈɪvɪdəns` | `ˈɑːmnˈɪvɪdəns` |
| conversazione | konversatsi-ohni | | `kənvˌɜːsɐzˈaɪəni` | `kˈɒnvəsˌatsiˈəʊni` | `kˈɑːnvɚsˌætsiˈoʊni` |
| hast | hasst | thou hast lived | `hˈeɪst` ("haste") | `hˈast` | `hˈæst` |
| dost | dust | thou dost surely | `dˈɒst` | `dˈʌst` | `dˈʌst` |
| wont, wonted | woant, woanted | as was their wont | `wˈɒnt`, `wˈɒntɪd` | `wˈəʊnt`, `wˈəʊntɪd` | `wˈoʊnt`, `wˈoʊntᵻd` |
| appertain | apper-tain | | `ɐpˈɜːteɪn` | `ˈapətˈeɪn` | `ˈæpɚtˈeɪn` |
| beneficent | be-neffisent | | `bˈɛnɪfˌɪsənt` | `biːnˈɛfɪsənt` | same |
| Compensative | Compensitive | | `kˈɒmpənsətˌɪv` | `kɒmpˈɛnsɪtˌɪv` | `kɑːmpˈɛnsᵻtˌɪv` |
| demoniacal | deemo-niacal | | `dˈiːməʊnˌɪakəl` | `dˈiːməʊnˈaɪəkəl` | `dˈiːmoʊnˈaɪəkəl` |
| egress | eegress | finding egress cut off | `iːɡɹˈɛs` | `ˈiːɡɹɛs` | same |
| fomented | fohmented | | `fˈəʊməntɪd` | `fəʊmˈɛntɪd` | `foʊmˈɛntɪd` |
| foresaw | forsaw | | `fˈɔːsɔː` | `fɔːsˈɔː` | `fɔːɹsˈɔː` |
| gamboge | gam-boazh | | `ɡˈambəʊdʒ` | `ɡˈambˈəʊʒ` | `ɡˈæmbˈoʊʒ` |
| Grandpapa | Granpa-pah | | `ɡɹandpˈɑːpə` | `ɡɹˈanpəpˈɑː` | `ɡɹˈænpəpˈɑː` |
| Hereon | Here-on | | `hˈiəɹɒn` | `hˈiəɹˈɒn` | `hˈɪɹˈɔn` |
| infinitesimally | infinite-essimally | | `ˈɪnfɪnətˌɛsɪməli` | `ˈɪnfɪnətˈɛsɪməli` | same |
| intercourse | intter-course | | `ˌɪntəkˈɔːs` | `ˈɪntəkˈɔːs` | `ˈɪntɚkˈɔːɹs` |
| Interrupt, interrupt | Interruppt | Interrupt me again (King) | `ˈɪntɚɹˌʌpt` | `ˌɪntəɹˈʌpt` | `ˌɪntɚɹˈʌpt` |
| perfectly | perfektly | | `pˈɜːfɛktlˌɪ` | `pˈɜːfɛktli` | same |
| phantasmal | phan-tasmal | | `fˈantazməl` | `fˈantˈazməl` | `fˈæntˈæzməl` |
| pristine | pristeen | | `pɹɪstˈiːn` | `pɹˈɪstiːn` | same |
| remonstrance | remonnstrance | | `ɹˈɛmɒnstɹəns` | `ɹɪmˈɒnstɹəns` | `ɹᵻmˈɑːnstɹəns` |
| superseded | super-seeded | | `sˈuːpəsˌiːdɪd` | `sˈuːpəsˈiːdɪd` | `sˈuːpɚsˈiːdᵻd` |
| trepannings | trih-pannings | | `tɹˈɛpanɪŋz` | `tɹˈɪpˈanɪŋz` | `tɹˈɪpˈænɪŋz` |
| triennial | tryennial | | `tɹˈaɪnɪəl` (a syllable lost) | `tɹaɪˈɛnɪəl` | same |
| ultramarine | ultra-marine | | `ˌʊltɹɐməɹˈiːn` | `ˈʌltɹəməɹˈiːn` | `ˈʌltɹəmɚɹˈiːn` |
| vouchsafe, vouchsafed | vouch-safe(d) | | `vˈaʊtʃseɪf` | `vˈaʊtʃsˈeɪf` | same |
| Whereas, whereas | Where-azz | Whereas the States | `wˈeəɹaz` | `wˌeəɹˈaz` | `wˌɛɹˈæz` |
| whereby | where-bye | demonstrations whereby they | `wˈeəbaɪ` | `wˌeəbˈaɪ` | `wˌɛɹbˈaɪ` |
| Artisan, Artisans | Artizan(s) | | `ˈɑːtɪsən` | `ˈɑːtɪzən` | `ˈɑːɹɾɪzən` |
| barbarism | barberism | | `bˈɑːbɑːɹˌɪzəm` | `bˈɑːbəɹˌɪzəm` | `bˈɑːɹbɚɹˌɪzəm` |
| chirruped | chirrupt | He chirruped | `tʃˈɪɹuːpt` | `tʃˈɪɹʌpt` | same |
| docile | dohsile | | `dˈɒsəl` | `dˈəʊsaɪl` | `dˈoʊsaɪl` |
| drowsy | drowzy | | `dɹˈaʊsi` | `dɹˈaʊzi` | same |
| placability | plackability | | `plˌeɪsəbˈɪlɪti` | `plˌakəbˈɪlɪti` | `plˌækəbˈɪlᵻɾi` |
| presiding | prezyding | | `pɹɪsˈaɪdɪŋ` | `pɹɪzˈaɪdɪŋ` | same |
| profuse | profuce | my profuse apologies | `pɹəfjˈuːz` | `pɹəfjˈuːs` | same |
| soliloquizing | solilloquizing | | `səlˈɪləkwˌɪzɪŋ` | `səlˈɪləkwˌaɪzɪŋ` | same |
| stomachs | stomach's | | `stˈʌməkz` | `stˈʌməks` | same |
| unemancipable | unemancippable | | `ʌnɪmˈansaɪpəbəl` | `ʌnɪmˈansɪpəbəl` | `ʌnɪmˈænsɪpəbəl` |
| voluble | vollyuble | | `vˈɒlʌbəl` | `vˈɒljuːbəl` | `vˈɑːljuːbəl` |
| wisest | wyzest | | `wˈaɪsɪst` | `wˈaɪzɪst` | same |
| aged | aijid | the weak and aged | `ˈeɪdʒd` | `ˈeɪdʒɪd` | same |
| annexed | an-nexed | the annexed figure | `ˈanɛkst` | `annˈɛkst` | `ænnˈɛkst` |
| august | aw-gust | our august Visitor | `ˈɔːɡəst` (the month) | `ˈɔːɡˈʌst` | same |
| consummate | consummit | consummate loveliness | `kˈɒnsəmˌeɪt` (the verb) | `kənsˈʌmɪt` | same |
| content | contentt | Not content with | `kˈɒntɛnt` | `kəntˈɛnt` | same |
| duplicate | duplicket | a duplicate embrace | `djˈuːplɪkˌeɪt` (the verb) | `djˈuːplɪkɪt` | `dˈuːplɪkɪt` |
| essay | assay | to essay my skill | `ˈɛseɪ` (the noun) | `ɐsˈeɪ` | same |
| estimate | estimait | or estimate by sight | `ˈɛstɪmət` (the noun) | `ˈɛstɪmˌeɪt` | `ˈɛstᵻmˌeɪt` |
| Permit, permit | Permitt | Permit me to ask | `pˈɜːmɪt` (the noun) | `pəmˈɪt` | `pɚmˈɪt` |
| presents | prezents | presents himself | `pɹˈɛzənts` | `pɹɪzˈɛnts` | same |
| proceeds | proceedz | omission proceeds not | `pɹˈəʊsiːdz` (money) | `pɹəsˈiːdz` | same |
| Recall | Rekall | Recall what I told you | `ɹˈiːkɔːl` | `ɹɪkˈɔːl` | `ɹᵻkˈɔːl` |
| seconded | secondded | has seconded the efforts | `sɪkˈɒndɪd` (transferred) | `sˈɛkəndɪd` | `sˈɛkəndᵻd` |
| subjected | sobjected | had been subjected | `sˈʌbdʒɛktɪd` | `sɒbdʒˈɛktɪd` | `sɑːbdʒˈɛktᵻd` |

Each heteronym in this table is respelled everywhere it occurs, because every occurrence in the
book has the sense given (for example, "content" is never the noun, "permit" never the noun).

## 3. Words checked, by category

**Proper nouns.** Flatland, Flatlander, Spaceland, Lineland, Linelander, Pointland, Thoughtland,
Wentbridge, Prometheus, Sphinx, Smith, Jones, Spectator, Chromatistes (fixed), Pantocyclus (kept, see
section 4), Vitus (fixed), the initials H. C. (fixed), and in the front matter, now shown and not
read, Seeley, Essex Street, Strand, Fleet Street, Bread Street Hill, R. Clay, Sons, and Taylor,
London (all correct).

**Capitalized technical terms.** Isosceles (`aɪsˈɒsəlˌiːz`), Equilateral(s), Triangle(s), Triangular,
Rectangles, Square(s), Pentagon(s), Hexagon(s), Polygon(s) and Polygonal (`pˌɒlˈɪɡənəl`), Dodecagons
(`dəʊdˈɛkaɡənz`), Dodecahedron(s), Hexahedrons, Pentahedrons, Cube(s), Sphere(s), Cylinders, Cones,
Pyramids, Circle(s), semicircle, parallelogram, diagonal, diameter, perimeter, circumference, vertex,
vertices, Kinetic(al)(s), Static(al)(s), Arithmetical, Geometrical, geometricians, Dimension(s),
Dimensionality, dimensionable, three-dimensioned, non-dimensional, Extra-Solid(s), Configuration,
Regularity, Irregularity, angularity, and Neo-Therapeutic are all correct. Pentagonal and Hexagonal
were stressed on the first syllable and are fixed.

**Rare and archaic words.** thee, thou, thy, thine, shalt, hast (fixed), dost (fixed), 'Tis, ere,
fro, yon, yonder, lo, hark, nay, fie, naught, aught, methinks, methought, forsooth, haply,
perchance, well-nigh, divers (`dˈaɪvəz`), whither, whence, thence, hence, henceforth, hitherto,
straightway, oftentimes, brethren, besought, betokened, shew and shewed (`ʃˈəʊ`, `ʃˈəʊd`, correct),
intrudest, deign, feign, palled, wont and wonted (fixed), chirruped (fixed), and the colors mauve,
umber, vermilion, ultramarine (fixed), gamboge (fixed).

**Latin, Greek, French, and Italian words.** élite (`ɪlˈiːt`), bâton (read "baton", `bˈatən`),
aides-de-camp, Via Media, conversazione (fixed), Millennium, millennial, millenary, Gymnasium,
phenomena, strata, axiom, sophism, beatitude, omniscience, omnipresence, omnividence (fixed),
lilliputian, iota, ecclesiastical, Chromatistes, and Pantocyclus.

**Words with a diacritic.** élite and bâton (the only two in the lines); the æ of diætetic and
æsthetic is already americanized in the captions.

**Hyphenated compounds.** All 122 are correct, because `espeak` stresses each part, namely
absent-minded, acute-angled, aides-de-camp, all-consummating,
all-seeing, back-motion, ball-room, Bass-voiced (`bˈeɪsvˈɔɪst`, the voice, correct), bi-lingual,
bi-mental, blue-bottles, brain-power, breakfast-bell, carefully-kept, catch-phrase, cut-throat(s),
death-bed, death-dealing, end-ways, Equal-sided(ness), Extra-solid(s), eye-sight, far-distant,
far-off, first-born, five-colored, five-hundred-sided, five-hundredth, five-sided, full-grown,
full-sized, Great-Grandfather, great-great-great-Grandfather, half-grasped, half-hour,
half-instructed, half-seditious, hand-alphabet, high-class, highly-developed, house-angle, the six
ill- compounds, leader-less, lip-reading, lip-speech, long-continued, many-sided(ness),
never-to-be-forgotten, non-dimensional, non-education, non-existent, North-Western,
oft-investigated, oft-regretted, old-fashioned, once-seen, out-number, Peace-cry, pick-pocket,
pin-head, powder-magazines, re-set, recommend-for-the-purposes-of-feeling-and-being-felt,
scarce-possible, the four self- compounds, serf-born, side-walls, side-ways, sitting-room,
six-colored, six-sided, So-and-so, so-called,
Something-which-you-do-not-as-yet-know-a-name-for-but-which-we-call-a-Cube, soul-devouring,
Spell-bound, state-craft, State-secret, sub-lustrous, ten-sided, thunder-peal, ticket-collectors,
trap-door, twelve-sided, twenty-sided, vantage-ground, voice-discrimination, war-cry, the four well-
compounds, working-classes, would-be, and the spelled numbers.

**Numbers.** 0 ("zero"), 1 to 10, 16, 30, 55, 58, 59, 60, 1000, 2000, the existing rules for 1884,
1999, and 1999th, 6·457 ("six point four five seven"), 3² and 3³ ("squared", "cubed"), degrees and
minutes (59° 30′), the numbered items "1." to "3." of the Female Code and of the trial, and "(1)",
"(2)" are all correct. "p. 1255" was read "p. one thousand two hundred and fifty five" and is fixed.

**Letter labels.** AB, AC, AD, AMB, BD, CA, CB, CBD, CD, DAE, RO, OF, the single letters C, D, E, M,
O, R, H, the primed D′, E′, A′, B′, C′, and (A). In a sentence `espeak` spells most two- and
three-letter capitals, but not reliably ("the AB" is read "ab", "OF" is always "of"), and it reads a
lone A as the article. All labels are now spelled in every context, with A as "eh" (`ˈeɪ`).

**Roman numerals.** PART I ("part eye") and PART II ("part Roman two") are fixed. "I." in the
dialogues is a `label`, shown and not spoken.

**Abbreviations.** The existing rules for viz. ("namely"), i.e. ("that is"), Fig., and figs. are
correct; & and CO. now occur only in the imprint, which is shown and not read, and there is no "&c."
or "e.g." in the lines. Mr., St., Sept., p., and the initials kept their full stop, which `Kokoro`
voices as the end of a sentence in mid-phrase; they are fixed.

**Words in capitals.** FLATLAND, A SQUARE, SPACE IN GENERAL, IN PARTICULAR, THREE, ONLY, FOUR FIVE OR
EVEN, THE IMAGINATION, MODESTY, SOLID HUMANITY, THIS WORLD, OTHER WORLDS, and I CALL are correct.
`espeak` spelled SIX ("S I X") and IT ("I T"); both are fixed.

**Heteronyms, checked in every sentence.** present(s), object(s), subject(s), content(s), conduct,
refuse, minute(s), produce(d), rebels, permit, frequent, perfect, separate, estimate, approximate,
duplicate, elaborate, consummate(d), convert, increase(d), insult, survey, abstract, attribute,
complex, contrast, entrance, excuse, proceeds, recall, reject, diffuse, resume, supply, house, mouth,
close, live(s), use(d), lead, read, wound, tear(s), learned, blessed, aged, wont, august, essay,
annexed, seconded, subjected, egress, interrupt, dictate, consort, discourse, concert, contrary,
address, affect, combine, construct, pervert, preface, prospect. `espeak` gets most of them right from
the neighboring words (read, live, lead, learned, close, use, conduct); the wrong ones are fixed in
sections 2.1 and 2.2.

## 4. Checked and kept

- **Pantocyclus** is read `pˈantəsˌaɪkləs`, PAN-to-sy-clus, like pantograph and pantomime. A Latin
  stress rule would give pan-TOSS-i-clus; nothing in the book decides it, so `espeak`'s reading stays.
  To change it, `"Pantocyclus": "Pan-tossiclus"` gives `pˈantˈɒsɪkləs` (`pˈæntˈɔsɪkləs` in `en-us`).
- **A Square** is read with the article (`ɐ skwˈeə`), the usual reading; the pun on A² is not voiced.
- **"O yes! O yes!"** of the herald is read as written ("Oh yes"), not as "Oyez".
- **one** is `wˈɒn` in `espeak`'s `en-gb`, a northern variant of RP `wʌn`, and **BATH words** (last,
  glance, dance, class, after, answer, ask, command, master, grasp) have the short `a`. These are the
  accent of `espeak`'s `en-gb`, not errors, and a respelling that gave RP in `en-gb` would be wrong in
  `en-us` (for example "larst" is `lˈɑːɹst` there).
- **myriads** (`mˈɪɹɪˌadz`), **artillerymen** (`ɑːtˈɪləɹˌɪmɛn`), **retrograde** (stress on "grade"),
  **Evolution** (`ɪvəlˈuːʃən`), **formidable** (`fɔːmˈɪdəbəl`, the modern British stress), and the plural
  **-men** of statesmen, workmen, tradesmen, policemen (`mɛn`) are acceptable variants; the respellings
  tried for myriads and artillerymen were no better.
- **interrupt** (lowercase) and **AC, BD, CB, CBD, CD** were already right in their sentences; they are
  in the lexicon so that every label and both forms of interrupt read alike in any context.
- **0** is "zero" ("the year 0", "a Point has 0 sides").

## 5. Not fully fixed

- `espeak`'s spelling rules put the primary stress on the first syllable of most words, and plain text
  cannot carry stress marks (`phonemizer` treats brackets as punctuation, so `espeak`'s `[[...]]` input
  is not available). Where English has a secondary stress before the main one, the respelling gives
  two primary stresses instead, in appertain, august, conversazione, demoniacal, gamboge, Hereon,
  infinitesimally, intercourse, omnividence, phantasmal, superseded, trepannings, ultramarine, and
  vouchsafe(d). Each is closer to the right stress than before, but not exact.
- Smaller residues remain. Chromatistes ends in `-tiz` rather than `-tiːz`, chirruped has `ʌ` rather
  than `ə`, subjected starts with an unstressed `sɒb`, annexed has a doubled `n`, and Artisan keeps
  the first syllable stressed (`ˈɑːtɪzən`, usual in both accents) rather than RP's `ˌɑːtɪˈzan`.
- Readings that depend on the sentence (words in capitals, heteronyms) were checked in the lines as
  they stand. The lexicon makes the listed words independent of context, but if a line is later
  split or reworded, run the checks in section 7 on it again.

## 6. Notes outside pronunciation, for the owners concerned

1. **Audio already spoken must be redone.** `ManimGX` caches a line under its voice and its caption
   text, not the spoken text, so lines spoken before this change keep the old pronunciation. On
   December 25 at 21:54, 30 of the 139 affected lines were already in `film/voice/` (s04.020 to
   s07.013), and the number grows while the daemon runs. The voice daemon
   (`tools/voice_daemon.py --until-done`, started at 20:33) imported `flatland/voices.py` when it
   started and keeps speaking with the old rules until it is restarted.
   To finish the change, stop and restart the daemon, then delete the `.flac` and `.json` of every
   affected line spoken before the restart, so that the daemon speaks them again. The affected lines
   are those listed in the appendix (the ones whose `spoken()` text changed);
   `tools/clean_voice.py`'s `stem_for(speaker, text)` gives each line's file stem.
2. **Dashes after punctuation.** The dash rule turns ",—", ":—", and "——" into ",,", ":,", and ", ,"
   (for example s05.043, s08.010, s13.050a, s14.007a, s15.045b, s16.107, s18.071), so `Kokoro` sees two
   punctuation marks in a row. This is prosody, not a word, and is left as it is.
3. **A closing quote after a comma** (",’ for") loses the space in the phonemes (`nˈɔːθwəd,pɹədjˈuːs`
   in s21.028 and s21.034). Also prosody; left as it is.
4. **British spellings left in captions.** marvellous, neighbourhood (twice), and worshipped (twice)
   are not in `flatland/text.py`'s list, so `check_lines` passes them ("traveller" was added at 21:49).
   The sound does not depend on it; marvelous, neighborhood, and worshiped read correctly too.

## 7. Maintaining the lexicon

- Check a word in both languages, alone and in its sentence:

  ```python
  from flatland.voices import _kokoro, spoken
  tok = _kokoro().tokenizer
  for text in ["the Pentagonal rank", "Permit me to ask"]:
      s = spoken(text)
      print(s, "|", tok.phonemize(s, "en-gb"), "|", tok.phonemize(s, "en-us"))
  ```

- A respelling must be right in `en-gb` and `en-us` (avoid r-colored spellings such as "or-gust",
  which `en-us` reads with `ɹ`). Prefer ordinary spellings whose letter-to-sound reading is unambiguous
  (doubling a consonant, "z" for a voiced s, a hyphen to split a compound and stress its second part).
- `LEXICON` keys are whole words and case-sensitive; add each case form that occurs. Entries are
  applied in order, so a respelling must not contain another key.
- After any change to `LEXICON` or `_SPOKEN`, delete the cached audio of the lines it affects (section
  6, note 1); the cache does not notice.

## Appendix. Lines whose reading changed (December 25, 21:46)

s00.014, s00.026, s00.038, s02.009a, s02.010a, s02.018, s02.019a, s02.025, s03.016, s03.020f,
s03.023b, s03.027, s03.034, s03.038, s04.020, s04.022, s04.025a, s04.061, s05.003, s05.004, s05.016a,
s05.017b, s05.019a, s05.019b, s05.029, s06.002, s06.008, s06.009, s06.015a, s06.015b, s06.017,
s06.018, s06.019a, s06.019b, s06.027a, s06.027b, s06.027c, s06.030, s06.033, s06.036a, s07.002,
s07.010, s07.012, s07.013, s07.027, s07.031a, s07.044, s08.010, s08.014, s08.017, s08.023, s08.032,
s09.005, s09.007a, s09.022, s09.023a, s09.023b, s09.024, s09.035, s09.039, s10.006, s10.014, s10.021,
s10.030b, s10.031, s10.035, s10.036, s10.041a, s10.048, s11.007b, s11.015, s11.034, s12.016a,
s12b.000, s13.003, s13.068, s13.072, s13.074, s14.008c, s14.012a, s14.016, s14.020, s14.031, s14.035,
s14.039, s14.093, s15.005, s15.045b, s15.049a, s16.005, s16.009, s16.010, s16.015, s16.041, s16.062,
s16.086, s16.127, s17.036, s18.009, s18.013, s18.020, s18.035, s18.039, s18.042, s18.049, s18.053,
s18.057a, s18.058, s18.060a, s18.064, s18.071, s19.031b, s19.034, s19.039, s19.041, s19.043b,
s19.049, s19.050, s19.053a, s19.060, s19.066, s19.077, s19.094, s19.098, s20.007, s20.012, s20.013,
s20.015c, s20.028b, s20.033, s21.015, s21.016, s21.019a, s21.022, s21.024b, s21.033b, s22.022,
s22.028, s22.039.

Line ids are stable (bible Appendix C, ruling 3), but a line split later keeps the old id with a
suffix; a split line has a new caption text and is spoken afresh in any case.
