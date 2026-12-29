# *Flatland: A Romance of Many Dimensions* — the unabridged film

An animated feature film of Edwin A. Abbott's *Flatland: A Romance of Many Dimensions* (1884),
read unabridged from the first edition. Every word of the book is spoken, in order, by neural
voices that run offline (only the Contents page and two running heads are shown rather than read),
over animation drawn in code with [`ManimGX`](https://github.com/academa-labs/manimgx). The score and
the sound effects are synthesized in code as well, with no samples.

https://github.com/user-attachments/assets/ae81cbf5-5bdb-4781-95ec-06fdd77436b2

*A one-minute preview, with scenes of Flatland, the age of color, Lineland, the Sphere, Pointland, and the prison.*

| | |
| --- | --- |
| Running time | 3 h 51 min 55 s (417,452 frames at 30 fps) |
| Picture | 1920 × 1080, 30 fps, H.264 (`x264`, preset medium, CRF 16) |
| Sound | stereo AAC-LC at 48 kHz (320 kb/s target), mastered to −16 LUFS integrated with a true-peak limiter at −1.5 dBTP |
| Chapters | 25 (the front matter, the 22 sections, the Part II title, and the credits) |
| Subtitles | English, 4,912 cues, as a soft track in the MP4 and as a separate `.srt` |
| Voices | 1,518 lines in 16 roles and 11 voices, by `Kokoro-82M` through `kokoro-onnx` |
| Source text | the first edition, London: Seeley & Co., 1884 |

**Watch it.** The film is attached to this repository's [Releases](../../releases) as
`Flatland.mp4`, with `Flatland.srt` beside it.

## The book

*Flatland* was published in London by Seeley & Co. in 1884, "With Illustrations by the Author,
A Square". Its narrator is a Square, a respectable citizen of a world of two dimensions, who writes
his memoir from prison. Part I, "This World" (sections 1 to 12), describes the society of
Flatland, where men are polygons ranked by their number of sides, from the Isosceles soldiers and
workmen up to the circular Priests, women are straight lines bound by law to sound a peace-cry,
irregular figures are destroyed, and color is banned after a revolt. Part II, "Other Worlds"
(sections 13 to 22), follows the Square's vision of Lineland, the visit of a Sphere from Spaceland,
his journey into three dimensions, and his attempts to teach the Theory of Three Dimensions, for
which he is imprisoned. The book is at once a satire of Victorian hierarchy and of the place of
women, and an introduction to higher dimensions by analogy. A Sphere passing through the plane
appears to the Flatlanders as a circle that grows and shrinks, and the Square, having seen three
dimensions, reasons on to four, which the Sphere refuses to accept.

**The author.** Edwin Abbott Abbott (1838–1926) was headmaster of the City of London School from
1865 to 1889, a clergyman, a theologian, and a scholar of Shakespeare's English (*A Shakespearian
Grammar*, 1870). He published *Flatland* under the pseudonym "A Square", which Thomas Banchoff
reads as a pun on his doubled name, *A*² = Abbott Abbott. The book is dedicated "To The Inhabitants
of SPACE IN GENERAL And H. C. IN PARTICULAR", that is, Howard Candler, Abbott's lifelong friend and
the mathematics master at Uppingham School.
([MacTutor](https://mathshistory.st-andrews.ac.uk/Biographies/Abbott/),
[Wikipedia](https://en.wikipedia.org/wiki/Edwin_Abbott_Abbott),
[Banchoff's annotations](https://www.math.brown.edu/tbanchof/abbott/Flatland/FlatlandAnnotI12.html),
[Banchoff, "From Flatland to Hypergraphics"](https://www.math.brown.edu/tbanchof/abbott/Flatland/ISR/ISR201.html))

**Editions.** After a pre-publication issue in October 1884, the first edition came out in
November, in a run of about 1,000 copies, and a second, revised edition followed in December. The
second adds a "Preface to the Second and Revised Edition", signed "By the Editor", who answers the
critics on the Square's behalf. This film reads the first edition, which has no such preface.
([Banchoff, publication history](https://www.math.brown.edu/tbanchof/abbott/Flatland/Publications/index.shtml),
[Wikisource](https://en.wikisource.org/wiki/Flatland))

**Reception and influence.** The book was widely reviewed in 1884 and 1885, in *The Athenaeum*,
*Nature*, and *The Spectator* among others, but it was a minor part of Abbott's reputation in his
lifetime. Relativity revived it. In 1920, the physicist William Garnett used it in *Nature* to
explain time as a fourth dimension, and he introduced its 1926 reissue. Its fourth dimension
developed alongside the work of Charles Howard Hinton, whose essay "What is the Fourth
Dimension?" (1880) came first. It has inspired sequels and homages, among them Dionys Burger's
*Sphereland* (in Dutch as *Bolland*, 1957; in English, 1965), A. K. Dewdney's *The Planiverse*
(1984), Ian Stewart's *Flatterland* (2001), and Rudy Rucker's *Spaceland* (2002). Carl Sagan used
it to explain the fourth dimension in *Cosmos* (1980). Earlier screen versions, among them an
animated short of 1965 and two films of 2007, abridged or freely adapted it.
([Banchoff, contemporary reviews](https://www.math.brown.edu/~banchoff/abbott/Flatland/Reviews/index.shtml),
[Garnett in *Nature*, 1920](https://www.math.brown.edu/~banchoff/abbott/Flatland/Reviews/1920nature.shtml),
[Wikipedia](https://en.wikipedia.org/wiki/Flatland),
[Charles Howard Hinton](https://en.wikipedia.org/wiki/Charles_Howard_Hinton),
[The Public Domain Review](https://publicdomainreview.org/essay/notes-on-the-fourth-dimension))

**Read it.** The book is in the public domain.
- Project Gutenberg: [#45506](https://www.gutenberg.org/ebooks/45506), a proofread transcription
  of the 1884 first edition with the author's illustrations;
  [#97](https://www.gutenberg.org/ebooks/97), the first-edition text; and
  [#201](https://www.gutenberg.org/ebooks/201), the second edition.
- Wikisource: [the first edition](https://en.wikisource.org/wiki/Flatland_%28first_edition%29)
  (validated) and [the second edition](https://en.wikisource.org/wiki/Flatland_%28second_edition%29).
- Scans at the Internet Archive of the first edition
  ([University of Toronto copy](https://archive.org/details/flatlandromanceo00abbouoft),
  [Getty Research Institute copy](https://archive.org/details/gri_33125012922544/mode/1up)) and of
  the [second edition](https://archive.org/details/flatlandromanceo1884abbo).
- [Standard Ebooks](https://standardebooks.org/ebooks/edwin-a-abbott/flatland) (second edition,
  CC0) and a [LibriVox audiobook](https://librivox.org/flatland-a-romance-of-many-dimensions-by-edwin-abbott-abbott/).
- For study, Thomas Banchoff's [Flatland pages](https://www.math.brown.edu/tbanchof/abbott/Flatland/Publications/index.shtml)
  at Brown University, and William F. Lindgren and Thomas F. Banchoff, *Flatland: An Edition with
  Notes and Commentary* (Cambridge University Press, 2009,
  doi: [10.1017/CBO9781139194921](https://doi.org/10.1017/CBO9781139194921)).

## The film

**The adaptation.** The film reads the first edition word for word, with the front matter, both
Part title pages, all 22 sections, and the footnotes, each footnote introduced as "A note:". The
Contents page and the running heads printed over § 1 and § 13 are shown, not read, and the
misprint "ana" in the heading of § 2 is read as "and". Captions and on-screen text use American
spelling. The text was transcribed from a scan of the first edition, included here as
`Abbott 1884 - Flatland - A Romance of Many Dimensions.pdf` (viii + 100 pages), corrected by hand
(`book/sections/`), and split into 1,518 lines with their speakers (`film/lines/`).
`tools/check_lines.py` checks that the lines speak the words of the transcription in order and
nothing else, apart from the section titles, which it does not compare, and the passages shown but
not read.

**The cast.** Each role has a `Kokoro` voice, set in [`flatland/cast.py`](flatland/cast.py).

| Role | Voice | Lines |
| --- | --- | --- |
| A Square, the narrator | `bm_george` | 1,168 |
| The Sphere (and the Sphere unseen, with a longer reverb) | `bm_fable` | 178 + 17 |
| The King of Lineland | `am_puck` | 90 |
| The Monarch of Pointland | `af_nicole` | 12 |
| The Wife | `bf_emma` | 12 |
| The Grandson | `af_heart` | 10 |
| The reformers; the introducer | `bm_daniel` | 6; 3 |
| The President of the Council | `am_michael` | 5 |
| A reader in Spaceland; Pantocyclus | `am_fenrir` | 5; 2 |
| The Chief Clerk; the herald | `bm_lewis` | 4; 1 |
| The crowd (a blend of two voices) | `am_michael` + `bm_lewis` | 3 |
| An Isosceles | `am_eric` | 2 |

**The look.** Flatland is drawn as a plan seen from above, as the Square's readers in Spaceland
would see it, and whenever the text turns to sight, a "sight strip" at the foot of the frame shows
what a Flatlander actually sees, a single line of brightness and fog computed from the plan.
Lineland, Spaceland, and Pointland each have a look of their own. The rules are in the style bible,
[`docs/bible.md`](docs/bible.md). All text is set in New Computer Modern.

**The sound.** The score (47 cues, built on a theme in D minor in 3/4) and the 55 sound-effect
files (with a few parametric effects, such as the Linelanders' chirps, synthesized as the scenes
render) are made in `Python` with `NumPy` by [`flatland/synth/`](flatland/synth/) and
[`tools/render_score.py`](tools/render_score.py). The rules are in
[`docs/sound.md`](docs/sound.md).

**Chapters.**

| Start | Chapter |
| --- | --- |
| 0:00:00 | Flatland: A Romance of Many Dimensions (the front matter) |
| 0:02:34 | § 1 · Of the Nature of Flatland |
| 0:07:23 | § 2 · Of the climate and houses in Flatland |
| 0:13:08 | § 3 · Concerning the Inhabitants of Flatland |
| 0:22:26 | § 4 · Concerning the Women |
| 0:36:01 | § 5 · Of our methods of recognizing one another |
| 0:48:50 | § 6 · Of Recognition by Sight |
| 1:01:31 | § 7 · Of Irregular Figures |
| 1:10:26 | § 8 · Of the Ancient Practice of Painting |
| 1:17:53 | § 9 · Of the Universal Color Bill |
| 1:27:22 | § 10 · Of the Suppression of the Chromatic Sedition |
| 1:38:30 | § 11 · Concerning our Priests |
| 1:45:43 | § 12 · Of the Doctrine of our Priests |
| 1:58:18 | Part II · Other Worlds |
| 1:58:39 | § 13 · How I had a Vision of Lineland |
| 2:09:44 | § 14 · How I vainly tried to explain the nature of Flatland |
| 2:22:26 | § 15 · Concerning a Stranger from Spaceland |
| 2:31:14 | § 16 · How the Stranger vainly endeavored to reveal to me in words the mysteries of Spaceland |
| 2:47:22 | § 17 · How the Sphere, having in vain tried words, resorted to deeds |
| 2:53:52 | § 18 · How I came to Spaceland, and what I saw there |
| 3:05:53 | § 19 · How, though the Sphere showed me other mysteries of Spaceland, I still desired more; and what came of it |
| 3:22:20 | § 20 · How the Sphere encouraged me in a Vision |
| 3:30:42 | § 21 · How I tried to teach the theory of Three Dimensions to my Grandson, and with what success |
| 3:37:30 | § 22 · How I then tried to diffuse the Theory of Three Dimensions by other means, and of the result |
| 3:48:52 | Credits |

## How it was made

1. **Text.** `book/sections/` holds the hand-corrected transcription of the 1884 text, one file per
   section, with page markers. `tools/split_lines.py` drafted the line files, which were then
   edited by hand (`film/lines/*.json`), and `tools/check_lines.py` checks them against the
   transcription.
2. **Voices.** [`flatland/voices.py`](flatland/voices.py) speaks each line with `Kokoro`, offline, and
   keeps the clips in a cache (`film/voice/`, 16-bit FLAC at 24 kHz). Pronunciations were checked
   word by word with `eSpeak NG` ([`docs/pronunciation.md`](docs/pronunciation.md)).
3. **Score and effects.** `tools/render_score.py` synthesizes `music/` and `sfx/`, checks every
   file (format, length, loudness, true peak, loop seams, and a second render of a few cues for
   determinism), and rewrites the manifests, so `git diff music/manifest.json sfx/manifest.json`
   shows whether the new files match the committed ones.
4. **Scenes.** Each section of the book is a scene file (`film/s01.py` to `film/s22.py`, with the
   front matter in `film/s00.py`, the Part II title page in `film/s12b.py`, and the credits in
   `film/credits.py`), written from its shot script (`script/`) on a shared library,
   [`flatland/`](flatland/), which holds the figures, the world and its houses, the sight strip,
   diagrams, color, Lineland, Pointland, and Spaceland, the title and section cards, the camera, and
   the screen layer. The director's rulings ([`docs/rulings.md`](docs/rulings.md)) and brief
   ([`docs/directors_brief.md`](docs/directors_brief.md)) govern the style bible, and
   [`docs/library.md`](docs/library.md) is the guide to the library.
5. **Rendering.** [`tools/render_film.py`](tools/render_film.py) renders the 43 parts with `ManimGX`,
   one process per part, each with a 32-bit float soundtrack. On a laptop with integrated Intel
   graphics (through `Vulkan`), a part renders at 0.7 to 3 times its running time (the parts in color
   or in 3D take the longest), about 1.4 times over the whole film, and the film takes about two
   hours with three parts at once. [`tools/draft.py`](tools/draft.py) makes small, fast drafts for
   review.
6. **Joining.** [`tools/join_film.py`](tools/join_film.py) joins the parts into one film with no
   drift. It stream-copies the video, giving each part its exact length (`ffmpeg`'s millisecond edit
   lists would otherwise drift the picture by 3.6 ms over the film), concatenates the soundtracks
   sample for sample, masters the sound to −16 LUFS with a true-peak limiter at −1.5 dBTP
   ([`tools/master.py`](tools/master.py)), merges and reflows the subtitles (at most two lines of
   42 characters, at least 5/6 s each), adds the chapters, and verifies the result, chapters
   included. Last, [`tools/retime_film.py`](tools/retime_film.py) gives the video new decode
   times, without re-encoding. The concat join keeps each part's own decode times, with which
   seeks landed up to 8 s late and Windows' `Media Foundation` showed the picture 1.2 s behind the
   sound. With the new ones, seeks land on time (at most 2 frames late, except near the 10 longest
   holds), and `VLC` and Windows play picture and sound in sync.
7. **Review.** Every line was drafted and reviewed at its end frame. The finished film was then
   reviewed again at full resolution, in 15 stretches, each checked by a second, skeptical
   reviewer. Of the 99 defects confirmed, all but one were fixed in three rounds, each verified
   frame by frame against the render before it. The one left, a small one, needs a change to the
   Lineland library. The tests are in `tests/`.

The code, scripts, and documents were written with `Claude Code` (Anthropic `Opus 5.5`).

## Repository layout

| Path | What it holds |
| --- | --- |
| `Abbott 1884 - Flatland - A Romance of Many Dimensions.pdf` | the scanned first edition, the film's source |
| `Flatland_Interactive.pdf` | a reference copy of an e-text of the second edition (not the film's source) |
| `book/` | the corrected transcription (`sections/`) and adaptation notes (`notes/`), one file per section |
| `script/` | the shot script of each section |
| `film/` | the scene files, the line files (`lines/`), and the voice cache (`voice/`) |
| `flatland/` | the shared library on `ManimGX`, with the synthesizer (`synth/`) |
| `tools/` | rendering, drafting, joining, retiming, mastering, voicing, and checking tools |
| `tests/` | the tests, plain scripts (`python tests/test_scene.py`) |
| `docs/` | the style bible, library guide and library requests (with the final review), rulings, brief, sound design, running time, continuity and pronunciation records, and notes on `ManimGX`'s API (`api/`) |
| `review/` | the library's style frames (`lib_*.png`, approved by ruling 30, and `lib2_*.png`, from library pass 2) and the casting reel from which the narrator was chosen |
| `music/`, `sfx/` | the synthesized score and effects, with their manifests (generated by `tools/render_score.py`) |
| `build/` | the film's subtitles (`Flatland.srt`), its join report, and the one-minute preview (the film itself is attached to the release) |

## Making the film

`Python 3.13` is needed (`ManimGX 0.1.1` needs 3.13 or later, and `kokoro-onnx 0.6.1` needs earlier than 3.14) and a GPU that [`wgpu`](https://wgpu.rs/) can use, one that blends 32-bit float targets and supports `depth32float-stencil8` (on Linux, `ManimGX` can also render on the CPU, through its bundled `lavapipe`). The film was made on Windows 11.

```sh
python -m venv .venv                  # with Python 3.13; or: uv venv --python 3.13 --seed .venv
.venv\Scripts\activate                # Windows; elsewhere: source .venv/bin/activate
pip install -r requirements.txt
```

The library is imported as `flatland`, from the repository's root. Set `PYTHONPATH` to the
repository's root (several tools need it, among them `tools/join_film.py`, `tools/draft.py`, and
`tools/check_mix.py`), or put a `.pth` file with that path in the environment's `site-packages`.

```sh
python tools/render_score.py          # optional: synthesize music/ and sfx/ again, and rewrite their manifests
python tools/render_film.py --jobs 3  # render the 43 parts into renders/
python tools/join_film.py             # join, master, and retime them into build/Flatland.mp4 and .srt
```

Other useful commands:

```sh
python tools/render_film.py --list    # the playlist, and which parts are out of date
python tools/draft.py S04A            # a 960x540 draft of one part, with a frame per line
python tools/check_lines.py all       # the line files against the transcription
python tools/check_mix.py --renders   # the loudness of the rendered parts
python tests/test_scene.py            # one of the test scripts (each runs on its own)
```

The voice cache already holds every line, so the `Kokoro` model is needed only to speak a line again
after its text, or its voice in `flatland/cast.py`, changes. Then download `kokoro-v1.0.onnx` and
`voices-v1.0.bin` from the
[`kokoro-onnx` model files](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.1)
into `models/kokoro/`, or set `FLATLAND_KOKORO` to their folder.

## Credits and citations

**The book.** Abbott, Edwin A. (as "A Square"). *Flatland: A Romance of Many Dimensions.* London:
Seeley & Co., 1884.

**`ManimGX`**, the animation engine, release 0.1.1 from [PyPI](https://pypi.org/project/manimgx/),
used unmodified ([documentation](https://manimgx.academa.ai/); the owner's fork, for
contributions, is [`mw6136/manimgx`](https://github.com/mw6136/manimgx)). Please cite it as its
[`CITATION.cff`](https://github.com/academa-labs/manimgx/blob/main/CITATION.cff) asks:

```bibtex
@software{manimgx,
  author       = {Atalay, Sina and Geduk, Abdullah},
  title        = {{ManimGX}},
  version      = {0.1.1},
  organization = {Academa, Inc.},
  url          = {https://github.com/academa-labs/manimgx},
  license      = {MIT},
  year         = {2026}
}
```

`ManimGX` implements the API of [`Manim Community Edition`](https://www.manim.community/) (version
0.21.0, which `ManimGX`'s citation file cites, doi:
[10.5281/zenodo.21879335](https://doi.org/10.5281/zenodo.21879335)), which grew from Grant
Sanderson's [`manim`](https://github.com/3b1b/manim), and it typesets text with
[`Typst`](https://typst.app/).

**`Kokoro`**, the voices. [`Kokoro-82M`](https://huggingface.co/hexgrad/Kokoro-82M) by hexgrad
(Apache-2.0) is an open-weight text-to-speech model based on `StyleTTS 2`, by Yinghao Aaron Li, Cong
Han, Vinay S. Raghavan, Gavin Mischler, and Nima Mesgarani, "StyleTTS 2: Towards Human-Level
Text-to-Speech through Style Diffusion and Adversarial Training with Large Speech Language Models",
NeurIPS 2023, doi: [10.48550/arXiv.2306.07691](https://doi.org/10.48550/arXiv.2306.07691). It runs
through [`kokoro-onnx`](https://github.com/thewh1teagle/kokoro-onnx) by thewh1teagle (MIT).

**Other tools.**

| Tool | Role | License |
| --- | --- | --- |
| [`ONNX Runtime`](https://onnxruntime.ai/) | runs the `Kokoro` model | MIT |
| [`eSpeak NG`](https://github.com/espeak-ng/espeak-ng), through [`phonemizer`](https://github.com/bootphon/phonemizer) and [`espeakng-loader`](https://github.com/thewh1teagle/espeakng-loader) | phonemes for `Kokoro` and for the word timings | GPL-3.0-or-later (`phonemizer`, `eSpeak NG`); MIT (loader) |
| [`NumPy`](https://numpy.org/) | geometry, and the whole synthesizer | BSD-3-Clause |
| [`python-soundfile`](https://github.com/bastibe/python-soundfile) and [`libsndfile`](https://libsndfile.github.io/libsndfile/) | FLAC and WAV files | BSD-3-Clause; LGPL |
| [`imageio-ffmpeg`](https://github.com/imageio/imageio-ffmpeg), with an [`FFmpeg 9.0.2`](https://ffmpeg.org/) build from [gyan.dev](https://www.gyan.dev/ffmpeg/builds/) | joining, measuring loudness, and encoding the sound | BSD-2-Clause; GPL-3.0-or-later ([`FFmpeg` licensing](https://ffmpeg.org/legal.html)) |
| [`PyAV`](https://pyav.basswood.io/) | retiming the film's video, and decoding the pictures that the retiming measures | BSD-3-Clause |
| [`x264`](https://www.videolan.org/developers/x264.html) | the H.264 encoder inside `ManimGX` | GPL-2.0-or-later |
| [New Computer Modern](https://ctan.org/pkg/newcomputermodern) by Antonis Tsolomitis, through `Typst` | the typeface | GPL-3.0-or-later with font exception (roman); GUST Font License (italic) |
| [`Pillow`](https://python-pillow.org/) | the tests' frame checks | MIT-CMU |
| [`uv`](https://docs.astral.sh/uv/) | the `Python` environment (optional) | MIT or Apache-2.0 |
