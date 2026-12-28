# `ManimGX` guide: sound, voice, captions, rendering, and project layout

For agents writing scenes of the *Flatland* film. Read this before writing any scene that has
sound or narration, or before choosing render settings and file layout.

## Verified against `manimgx 0.1.1`

Everything below holds for the installed **`manimgx 0.1.1`** (PyPI; its files are identical to the
`v0.1.1` tag). Each name, signature, and default was read in the installed source, and each stated
behavior was run on this machine (Windows 11, Intel Core Ultra 7 165U, Intel integrated GPU through
`Vulkan`, 32 GB) with test scenes in `scratchpad/work/verify-sound/`:

- **Voice** (`t1/`): `say()` with `flatland.cast` voices and `cue()`, `voice=` per line, empty
  spans, a `Sound` on a span, a span inside a word, `speech()` + `add_sound`, a stray bracket.
  Probe animations logged every frame; every animation started on its word to the millisecond.
- **Music** (`t2/`): a stereo chord written with `numpy` and `soundfile`, played with
  `.gain(-16).duck(10).fade_in(2).loop()` under three narrated lines, and stopped with
  `stop(fade=3)`; levels measured in `film.soundtrack()` and in the MP4's AAC decoded by `ffmpeg`.
- **Rendering** (`t3/`): the CLI against `Scene().render()` on a 60-play scene; setting checks,
  missing folders, a locked output, `Cut`, a failing scene, sections and keyframes, a
  286-character path, `Direct3D 12`, per-frame redraw costs.
- **Joining** (`t4/`): three scenes with voice, music, and sync marks (a one-frame white flash and
  a 3 kHz click at the same instant), joined five ways with `ffmpeg 9.0.2` (the previous version of
  this guide's script among them); drift measured at each join. The method of §6.5 was run end to
  end, as printed, with B-frames, mixed settings, and a scene without sound.
- **Loading** (`t5/`): a scene file importing `flatland` and a sibling module, two scenes in one
  file, run from another folder; a scene file named `wave.py`; a relative import.
- **Captions, cache, edits** (`t6/`): the placeholder and recorded voices of §3.7, closing quotes,
  stopped and cut speech, subcaptions, unchecked words, the cache key, a replaced recording, every
  edit, nine audio formats.
- **A long scene** (`long/`): all 31 lines of `s01` (265 s of `cast.voice("narrator")`) over a
  music bed: 294 s of video at 1280x720 and 1920x1080, timed and memory-measured (§6.4, §7.1).

Timings were taken while other agents rendered on the same machine: read them as ±30 %. Not run:
the `preview` window, `m.Window`, `present`, and Fal beyond its two errors (no key; the film does
not use it). They are described from the source and say so.

**Source.** Citations are `path:line` in the installed package,
`scratchpad/venv/Lib/site-packages/manimgx/`: `sound.py` is `audio/sound.py`, `fal.py` is
`audio/fal.py`, `film.py` is `rendering/film.py`, `window.py` is `rendering/window.py`, the others
are named by their path in the package (`scene.py`, `config.py`, `cli/export.py`). `Rust` sources,
tests, and docs are cited in the v0.1.1 checkout `scratchpad/mgx011/`. "main only" marks what the
newer `main` branch (not installed) has and 0.1.1 lacks.

---

## 0. Version: write for 0.1.1, not `main`

| Topic | 0.1.1 (installed) | `main` (not installed) |
|---|---|---|
| Voice names | `m.voices.Fal`, `m.voices.Word`, `m.voices.timed`, ... (`m.voices` is `manimgx.audio`); `m.Speech`, `m.Sound` are top level | `m.Fal`, `m.Voice`, `m.Word`, `m.timed`, `m.estimate`, `m.cached` |
| Settings module | `manimgx.config`. `import manimgx.config as c` binds the `Config` object, not the module (the package attribute `config` shadows it): write `from manimgx.config import Config, config` | `manimgx.settings` |
| `from manimgx import *` | also binds `np` and `voices` | no `np` |
| Stray `[` or `]` in `say` | spoken, cached, and captioned; in `"a [b [c] d] e"` only `[c]` is a span | `ValueError` |
| Words (timing, spans, captions) | white-space pieces (`_WORD = \S+`, `sound.py:412`): `shadows—only` is one word | Unicode line-break pieces |
| Empty `[]` after the last word | starts at the last word's start | at its end |
| Words a voice returns | not checked | `ValueError` unless they are pieces of the text |
| Captions | 42 characters; a sentence ends only after a piece ending in `.`, `!`, or `?` | 42 columns; Unicode sentence ends |
| `render -o new/dir/x.mp4`, `Scene.render("new/dir/x.mp4")` | `RuntimeError: The system cannot find the path specified. (os error 3)`: make the folder first | folder created |
| `Fal(...)` settings | checked at construction (`TypeError`, `fal.py:527-535`) | not checked at run time |

`ManimGX` needs `Python 3.13` or newer (`pyproject.toml:8`); its Windows wheel bundles `x264`, `FFmpeg`'s
audio decoders (no `ffmpeg` command), and `DXC`. Imports that work in 0.1.1:

```python
import manimgx as m              # m.Sound, m.Speech, m.Scene, m.config, m.Film, m.Window, m.voices
import numpy as np               # 0.1.1 also has m.np; import numpy yourself
from manimgx.audio import Fal, Speech, Word, cached, estimate, timed    # the same as m.voices.<name>
from manimgx.audio.sound import RATE, Clip, Sound, mix
from manimgx.config import Config, config
from manimgx.rendering.film import Caption, Cut, Export, Film, Frame, Play, Section
```

---

## 1. Names at a glance

| Name | Signature (defaults) | Source |
|---|---|---|
| `m.Sound` | `Sound(source, *, rate=None)` | `sound.py:61`, `81-93` |
| edits | `gain(decibels)`, `fade_in(seconds)`, `fade_out(seconds)`, `trim(start=0.0, end=None)`, `loop(duration=None)`, `speed(factor)`, `pan(position)`, `duck(decibels=12)` | `sound.py:103-143` |
| `Sound.of` | classmethod `of(function, duration)` | `sound.py:145-156` |
| `Scene.add_sound` | `add_sound(sound, time_offset=0, gain=None) -> Clip` | `scene.py:1690-1721` |
| `Clip.stop` | `stop(fade=0.05)` | `sound.py:218-221` |
| `Scene.say` | `say(script, *animations, voice=None) -> Speech` | `scene.py:1605-1659` |
| `Scene.speech` | `speech(text, voice=None) -> Speech` | `scene.py:1661-1683` |
| `Scene.voice` | class attribute, a voice or `None` (default `None`, meaning `Fal()`) | `scene.py:1685` |
| `m.Speech` | `Speech(source, *, text, words=(), rate=None)` | `sound.py:358-401` |
| `m.voices.Word` | frozen dataclass `Word(text: str, start: float, end: float)` | `sound.py:348-355` |
| `m.voices.Voice` | type alias `Callable[[str], Speech]` | `sound.py:404` |
| `m.voices.timed` | `timed(text, pieces) -> tuple[Word, ...]` | `sound.py:665-687` |
| `m.voices.estimate` | `estimate(text, samples) -> tuple[Word, ...]` | `sound.py:415-449` |
| `m.voices.cached` | `cached(voice, text, folder) -> Speech` | `sound.py:513-554` |
| `m.voices.Fal` | `Fal(model="fal-ai/elevenlabs/tts/eleven-v3", /, *, key=None, **settings)` | `fal.py:447-545` |
| `Scene.add_subcaption` | `add_subcaption(content, duration=1, offset=0)` | `scene.py:1589-1603` |
| `Scene.next_section` | `next_section(name="unnamed", section_type="default.normal", skip_animations=False, *, notes="")` | `scene.py:1555-1587` |
| `Scene.render` | `render(video=None, *, preset="medium", crf=23.0, frames=None, plays=None, take=None) -> Film` | `scene.py:617-687` |
| `m.Film` | per-scene result, see §5.5 | `film.py:216` |
| `m.Window` | `Window(title="ManimGX", *, time=0.0)` (not run here) | `window.py:31`, `45` |
| constants | `RATE = 48_000`, `CUT = 0.005`, `DUCK_ATTACK = 0.15`, `DUCK_RELEASE = 0.5`, `BITRATE = 224_000` | `sound.py:29-35` |

Not exported in `m`: `Clip`, `RATE`, `mix` (`manimgx.audio.sound`); `Cut`, `Frame`, `Play`,
`Section`, `Caption`, `Export`, `X264Preset` (`manimgx.rendering.film`); `Config`
(`manimgx.config`).

---

## 2. Sound

### 2.1 Sources and formats

`Sound(source, *, rate=None)` takes one of three sources (`sound.py:38-41`, `81-93`).

| Source | Rule |
|---|---|
| `str` or `os.PathLike` | The file must exist when the `Sound` is made, else `FileNotFoundError("no sound file at '...'")` (`sound.py:86-87`). A relative path is resolved against the **current working directory**, not the scene file. Build paths from `Path(__file__)`. |
| `bytes` | A whole audio file's bytes. |
| `np.ndarray` | Floats in -1..1, shape `(n,)` mono or `(n, channels)`; `rate=` is required, finite and positive, and allowed only here (`ValueError("give a rate with samples, and only with samples")`). The array is copied when the sound is made. |

Decoding is done by the `FFmpeg` compiled into the engine (`_engine.pyi:149-153`). Run here: MP3, Ogg
Vorbis, Opus, AAC in M4A, FLAC, AIFF, FLAC in Matroska, 16-bit and float WAV, and the sound of a
`ManimGX` MP4 all decode. The format is detected from the bytes, not the extension; more than two
channels are mixed down to stereo. AC-3 is refused: inside a container with
`ValueError("not an audio file ManimGX reads: its sound is ac3, which ManimGX doesn't decode")`, as
a bare `.ac3` stream (or junk) with `ValueError("not an audio file ManimGX reads: Invalid data found
when processing input")`. Everything is resampled to 48,000 Hz float32 with a Kaiser-windowed sinc
(`rust/engine/src/audio.rs:1-47`). Decoding is lazy (junk bytes make a `Sound` without error; the
first use of `.samples` or `.duration` fails), except that `add_sound` decodes at once, so a bad
file fails at that line (`scene.py:1717-1718`).

### 2.2 Edits

Every edit returns a **new** sound; the original is unchanged (`sound.py:96-101`). Each row was
run on a constant 0.5 signal.

| Method | Effect | Repeated call |
|---|---|---|
| `gain(decibels)` | multiply by `10**(dB/20)` (-6 halves: 0.5 becomes 0.2506) | adds: `gain(-6).gain(-6)` is -12 dB (0.1256) |
| `fade_in(seconds)` | linear ramp from silence over the first `seconds` | replaces |
| `fade_out(seconds)` | linear ramp to silence over the last `seconds` | replaces |
| `trim(start=0.0, end=None)` | keep source seconds `[start, end)` | replaces; always in source time (`trim(0.2, 0.7).trim(0, 0.1)` is `[0, 0.1)`) |
| `loop(duration=None)` | repeat to last `duration` s; `None` means endless (`duration` is `inf`): until the film ends or the clip is stopped | replaces |
| `speed(factor)` | resample like tape: faster and higher (`speed(2)` halves the duration) | multiplies; `ValueError("the resulting speed must be finite and positive")` |
| `pan(position)` | -1 left, 0 center, 1 right; left gain `min(1, 1-p)`, right gain `min(1, 1+p)` (`pan(0.5)` of 0.5: left 0.25, right 0.5); a mono sound becomes stereo, but `pan(0)` changes nothing and leaves it mono | replaces |
| `duck(decibels=12)` | dip by `decibels` while any `Speech` plays (§2.5) | replaces |
| `Sound.of(function, duration)` | `function(t)` gets sample times in seconds (float array) and returns values in -1..1 (1-D mono, or `(n, 2)`), at 48 kHz | n/a |

The processing order is fixed whatever the call order (`sound.py:257-277`; `gain(-6).trim(0, 0.5)`
equals `trim(0, 0.5).gain(-6)`): trim, speed, finite loop, gain, fades, pan. For an endless loop,
`_make` skips the fades and the mix applies `fade_in` where the clip starts and
`max(fade_out, stop fade, 5 ms)` where it ends (`sound.py:314-316`).

Properties (`sound.py:159-196`). `samples` is a float32 array `(n, 1 or 2)` at 48 kHz, made once per
object. `duration` is in seconds (`inf` for an endless loop). `run_time` returns `duration`;
assigning it is ignored, and reading it on an endless loop raises
`ValueError("an endless sound (loop()) never ends: add it with add_sound, and stop its clip, instead of playing it")`.

There are no other effects: no EQ, filter, reverb, compressor, limiter, normalization, or
pitch-preserving time stretch. Prepare such audio offline or synthesize it with `numpy`; the film's
voices add their own pitch, reverb, and level (`flatland/voices.py`).

### 2.3 Placing sounds

| How | When it starts | Scene time it takes |
|---|---|---|
| `clip = self.add_sound(sound, time_offset=0, gain=None)` | now + `time_offset` (`scene.py:1719`); from an updater, at the updater's instant (a `dt` updater runs on the simulation clock, so at a tick, `tests/unit/audio/test_sound.py:93-113`) | none; the scene continues at once |
| `self.play(anim, m.Sound(...))` | when its window opens: the play's start, or its slot inside `LaggedStart`, `Succession`, `AnimationGroup` (`scene.py:1272-1278`) | the play lasts at least the sound's duration |
| `self.play(m.Sound(...))` alone | now | the sound's duration (it acts as a wait, `scene.py:1279-1283`) |
| `self.say("... [word] ...", m.Sound(...))` | at the span's first word (run: a bell cued on "bell" started 0.440 s into the line, the word's start) | the line lasts until the sound ends if it is longer |

`add_sound` accepts a `Sound` or a file path; `gain` (dB) is applied with `.gain()`
(`scene.py:1713-1716`). A play's `run_time=` never changes a sound
(`tests/unit/audio/test_sound.py:124-131`): a sound always plays its full length, and inside a group
with an explicit `run_time` it can continue past the play's end. **Never let a clip start before
0**: `add_sound(s, time_offset=-0.5)` at the start of a scene makes the mix fail when the film
closes (`ValueError: operands could not be broadcast together ...`), so the whole render is lost. A
negative offset that still lands at or after 0 is fine.

`Clip` (`sound.py:206-221`) has fields `sound`, `start` (a `Fraction` of scene seconds), `end`
(`None` until stopped), and `fade`. `clip.stop(fade=0.05)` fades the sound out linearly from the
current scene instant over `fade` seconds and silences it afterward (run with `fade=3`: -24.9 dBFS
at the stop, -35.2 dBFS 2 s later, silence after 3 s). Stopping a clip before it starts silences it
entirely.

### 2.4 Recipes

A music bed under a whole scene (run as `t2/music.py`, there with a generated chord file):

```python
from pathlib import Path

import manimgx as m

from flatland import cast
from flatland.lines import load

MUSIC = Path(__file__).resolve().parent / "music"       # never a CWD-relative path
S01 = load("s01")

class S01A(m.Scene):
    voice = cast.voice("narrator")

    def construct(self) -> None:
        bed = self.add_sound(m.Sound(MUSIC / "flatland_theme.flac").gain(-16).duck(10).fade_in(2).loop())
        self.wait(3)                                      # the music alone, full after 2 s
        for line in S01.part("S01A"):
            self.say(line.text, voice=cast.voice(line.speaker))
            self.wait(line.pause)
        bed.stop(fade=3)
        self.wait(3)                                      # let the fade finish inside the film
```

Measured with a chord peaking at -0.9 dBFS in its file and the narrator at its `level=-20` dBFS RMS:
the bed sat at -24.6 dBFS RMS alone and -34.6 under speech (exactly the 10 dB duck), began dipping
0.15 s before each line, and was back 0.5 s after it; the mix peaked at -5.5 dBFS with no sample
over 1. Because the duck recovers within 0.65 s, the bed swells back to within 2.1 dB of full even
in a 0.45 s pause inside a paragraph, and fully in the 1.2 s pauses between paragraphs. The brief
wants it to rise only between paragraphs: the attack and release are module globals that the mix
reads when the film closes, so `import manimgx.audio.sound as snd; snd.DUCK_RELEASE = 1.5`
(internal API; set it in the module that defines the base scene) holds the bed at -6.0 dB in
0.45 s pauses and lets it reach -1.8 dB in 1.2 s pauses (computed with the mix's own `_ducked`).

In Lineland, pan each voice by its position on the line:
`m.Sound.of(lambda t: 0.2 * np.sin(2 * np.pi * 330 * t) * np.exp(-3 * t), 0.8).pan(dot.get_x() / 7)`.
The Sphere crossing the plane can carry a synthesized pitch sweep that follows the circle:

```python
from manimgx.audio.sound import RATE

def sweep(t: np.ndarray, length: float = 6.0) -> np.ndarray:
    freq = 220 + 220 * np.sin(np.pi * t / length)          # rises, then falls
    phase = 2 * np.pi * np.cumsum(freq) / RATE
    edge = np.minimum(1, np.minimum(t, length - t) / 0.3)    # 0.3 s fades, no clicks
    return 0.15 * np.sin(phase) * edge

self.play(circle_grows_then_shrinks, m.Sound.of(sweep, 6.0))
```

### 2.5 How the mix works

The soundtrack is built once, when the film closes (`film.py:329-335`, `542-557`;
`sound.py:292-345`).

- **Length.** Exactly the video's length, `film.frame_count / film.fps` seconds, at 48,000 Hz (run:
  1,499,200 samples for 937 frames at 30 fps). The video is one or two frames longer than the
  scene's clock (§5.5).
- **Channels.** Stereo if any clip is stereo or panned off center, otherwise mono (run: narration
  alone gave a mono track, a stereo music file a stereo one); a mono clip is added at full level to
  both channels of a stereo track (`sound.py:303`, `322`).
- **Summing.** Clip samples are added at sample `round(start * 48000)`. There is no limiter, no
  normalization, and no clipping before the AAC encoder (only a take's preview WAV is clipped,
  `film.py:157-172`). Keep headroom: the film's voices are leveled to -20 dBFS RMS and peaked near
  -6 dBFS; give music -14 to -20 dB of gain.
- **Cuts.** A clip longer than the film, or than its stop, is cut with a fade of
  `max(stop fade, CUT = 5 ms)` (`sound.py:317-319`). `manimgx render` reports each such sound
  (`film.py:357-366`, `cli/storyboard.py:174-179`; run:
  `sound: say 'This last speech is cut by …' at 11.00s is cut 1.79s short: the film ends first`).
- **Ducking.** A ducking clip gets a gain envelope on a 10 ms grid that dips to `10**(-dB/20)` from
  0.15 s before each `Speech` clip starts until 0.5 s after it ends (its whole duration, the voice's
  leading and trailing silence and any reverb tail included, or its stop), easing linearly
  (`sound.py:326-345`; measured in §2.4). Only `Speech` ducks music (`speaks = True`,
  `sound.py:372`). Narration loaded as a plain `m.Sound` neither ducks anything nor gets captions
  (run); wrap it as `m.Speech(path, text="...")`.
- **No sound, no track.** A scene that placed no clip has no audio stream at all (run;
  `tests/integration/test_sound.py:80-86`).
- **Encoding.** AAC-LC by the engine's own encoder at a nominal `BITRATE` x channels (224 kbps mono,
  448 kbps stereo); measured averages were 188 kbps for mono speech and 419-434 kbps for stereo
  music. The encoder's 1024-sample priming is hidden by an MP4 edit list (`rust/engine/src/mp4.rs:9-10`,
  `286-310`). Run: the MP4's AAC decoded by `ffmpeg` had exactly the mix's length, no lag (0 samples by
  cross-correlation), and an error 45 dB below the signal (-67.5 dBFS against -22.4 dBFS RMS).

---

## 3. Voice and narration

### 3.1 `say`: one spoken line with animations on its words

The film says the lines of its line files, never retyped (`flatland/lines.py`):

```python
from flatland import cast
from flatland.lines import cue, load

S01 = load("s01")

line = S01["s01.005"]                                    # "Imagine a vast sheet of paper ..."
self.say(
    cue(line.text, "vast sheet", "Triangles"),           # "Imagine a [vast sheet] ... [Triangles], ..."
    m.FadeIn(sheet),
    m.Create(triangle),
    voice=cast.voice(line.speaker),
)
self.wait(line.pause)
```

Rules (`scene.py:1605-1659`, `sound.py:474-507`), each run in `t1/voice_path.py`.

1. A span is a `[`, text without brackets, and a `]` (`_SPAN`, `sound.py:474`); spans do not nest.
   **In 0.1.1 any other bracket is not an error**: it stays in the text and is spoken, cached, and
   captioned (`"A stray ] bracket and [a span]."` was captioned with its `]`; in `"a [b [c] d] e"`
   only `[c]` is a span). `flatland.lines.load` refuses brackets in line text and `cue()` adds only
   balanced spans, so build every script with `cue()` (main only: such a bracket raises).
2. With spans, give exactly one animation per span, in order, else
   `ValueError("N bracketed spans for M animations: give one animation per span")`
   (`scene.py:1645-1649`). This check runs before the voice is called, so a malformed line costs
   nothing. Brackets without animations are therefore an error; they cannot mark emphasis.
3. Without spans, every animation plays over the whole line: it starts at 0 and is stretched to the
   speech's duration if it is shorter (`scene.py:1655-1656`; run: a 1 s animation took the line's
   5.528 s).
4. An animation starts when the first word its span touches starts, and lasts
   `max(its own run_time, last word's end - first word's start)` (`scene.py:1655-1657`; run:
   `[vast sheet]` started at 0.665 s, the start of "vast", and kept its own 1.0 s because the two
   words took 0.575 s). An empty span `[]` starts at the start of the next word and keeps its own run
   time; **after the last word it starts at the last word's start**, not its end (run: 1.362 s, the
   start of "four.", whose end was 1.856 s; main only: the end).
5. **Words are white-space pieces** (`sound.py:412`, `494-507`). A span that covers part of a piece
   selects the whole piece: `"shad[ows]—only"` started at the start of `shadows—only`. Abbott joins
   words by a dash without spaces 137 times in 88 of the 1389 lines (`edges—and`, `Triangle—who`):
   a cue on the second word of such a pair starts with the first.
6. The line is one play, `AnimationGroup(speech, *animations)` (`scene.py:1658`). It lasts until
   both the speech and the last animation have ended (run: a 3 s animation cued on the last word,
   2.515 s in, made the play 5.515 s long, past the 3.321 s speech); then `construct` continues and
   `say` returns the `Speech` (`.words`, `.duration`, `.text`). Lines never overlap, and `say` adds
   no pause between them: follow each with `self.wait(line.pause)`.
7. Brackets are removed from the text that is spoken, cached, and captioned (`spans`,
   `sound.py:477-490`), so changing cues does not regenerate audio. Changing any word does.
8. The speech includes the voice's silences. A `KokoroVoice` line starts 0.09 to 0.17 s before its
   first word and lasts 0.25 to 0.28 s past its last; a voice with reverb adds its tail
   (`cast.voice("sphere")`, reverb 0.22 over 1.6 s: "Fie, fie, how franticly I square my talk!" ends
   its last word at 3.50 s and lasts 5.53 s). `say` waits for the whole speech, tail included, and
   the music stays ducked through it. To start the next line inside a tail, use `speech()` and
   `add_sound` (§3.2) and wait only until `t0 + speech.words[-1].end`.

### 3.2 `speech`: narration that runs under later plays

`speech(text, voice=None)` returns the cached `Speech` without playing it (`scene.py:1661-1683`).
Add it with `add_sound` to let the scene continue while it speaks, and use its word times to place
animations. Words keep their punctuation (`"larger,"`). Run as printed (`t1`, with the narrator):
the two plays started 1.090 s and 3.215 s into the line, the starts of "grow" and "smaller,".

```python
line = self.speech("I saw a Circle grow larger and larger, then smaller, until it vanished.")
t0 = self.time                                    # (in the film the text comes from a line file)

def at(word: str) -> float:                       # scene time of the first occurrence of a word
    return t0 + next(w.start for w in line.words if w.text.strip(",.;:!?").lower() == word)

def until(t: float) -> None:                      # not Scene.wait_until, which takes a condition
    if (gap := t - self.time) > 0:
        self.wait(gap)

self.add_sound(line)                              # speaks while the scene goes on
until(at("grow"));    self.play(circle.animate.scale(3), run_time=2)
until(at("smaller")); self.play(circle.animate.scale(0.01), run_time=1.5)
until(t0 + line.duration)                         # else the film's end may cut the line
```

`Scene.wait_until(stop_condition, max_time=60)` (`scene.py:1541-1553`) is a different method: it
waits until a condition checked at each frame holds.

### 3.3 Choosing voices

- **Scene voice.** Set the class attribute `voice` (`scene.py:1685`). It is read with
  `inspect.getattr_static` (`scene.py:1680-1682`), so a plain function assigned in the class body is
  not bound as a method; `staticmethod(f)` also works; `self.voice = ...` set in `setup` wins; base
  classes pass it on (run: a base class in a sibling module gave its voice to both scenes of a
  file). Do not use `self.voice` or `self.speech` for anything else.
- **One line of dialogue.** `self.say("...", voice=cast.voice("sphere"))` or
  `self.speech("...", voice=...)` (run). Each voice has its own cache entries.
- **The film's voices** are `flatland.voices.KokoroVoice` frozen dataclasses cast by speaker id in
  `flatland/cast.py` (`cast.voice("narrator")` is `Kokoro`'s `bm_george` at speed 0.95). They
  synthesize offline, time each white-space piece from `Kokoro`'s phoneme timings, and return 16-bit
  FLAC leveled to -20 dBFS RMS.
- **No voice means Fal.** `say` and `speech` use the `voice=` argument, else the scene's voice, else
  `Fal()` (`scene.py:1683`).
  Without `FAL_KEY` the first uncached line then raises
  ``RuntimeError("no key for fal.ai: set FAL_KEY (fal's dashboard gives one), or give `key=`")``
  (`fal.py:547-553`). Set `voice` in the film's base scene.
- **Fal** (not used by the film; only its errors were run): ElevenLabs `Eleven v3` on fal.ai, with
  real word timestamps. Its settings (`ElevenV3`, `fal.py:35-49`) are `voice` (default `"Rachel"`),
  `stability`, `language_code`, and `apply_text_normalization`; in 0.1.1 a misspelled setting raises
  `TypeError` at construction, listing the four (`fal.py:527-535`). Each uncached line is one POST
  to `https://fal.run/<model>` with a 300 s timeout and no retry (`fal.py:563`, `622-626`); the key
  is left out of its repr, which is its cache identity (`fal.py:542-545`). ElevenLabs audio tags
  such as `[whispers]` would be read as spans by `say`.

### 3.4 `Speech`, `Word`, `timed`, `estimate`

- `Speech(source, *, text, words=(), rate=None)` (`sound.py:358-401`) is a `Sound` that speaks
  (`speaks = True`). `words` are the voice's timings in source seconds; if empty, they are estimated
  from the audio on first use. A trim or speed edit moves the words with the audio and drops those
  trimmed away (`sound.py:386-401`).
- **0.1.1 does not check the words** (`sound.py:374-384`; main only: `ValueError`). A voice must
  return exactly one `Word` per white-space piece of `text`, in order, each with that piece's text.
  Run: with too few words, `say` fails inside `times()` with `IndexError: tuple index out of range`;
  with the right number but other texts, the captions print the voice's texts, because captions join
  `word.text` (`sound.py:453-469`), not `speech.text`. `KokoroVoice` complies (`flatland/voices.py`,
  `_words_of` uses `\S+` on 0.1.1). When `Kokoro`'s spoken words do not match the written pieces one
  to one (a dash read as a pause in `shadows—only`, `&c.` read as "et cetera"), it shares the spoken
  time among all the written words of the line by their letters, which is coarser for that line.
- `Word(text, start, end)`: a piece of the text and its times in seconds from the speech's start.
- `timed(text, pieces)` (`sound.py:665-687`): `pieces` is a sequence of `(piece_text, start_s, end_s)`
  in reading order (characters, tokens, or words from a TTS engine). Letters and digits are compared
  case-insensitively; if they differ (the engine said "two" for "2"), it returns `()` and the speech
  falls back to an estimate. A piece of punctuation alone gets zero-length times beside the word
  before it (run: the `—` of "Yes — no").
- `estimate(text, samples)` (`sound.py:415-449`): `samples` at 48 kHz. It finds the voiced span
  (10 ms hops louder than 0.02), then shares it among the white-space words by letters plus a pause
  weight of 6 after `. ! ? : ;`, 3 after `,`, 1 otherwise. Silent audio is split evenly by word count
  (run).

### 3.5 The `voice/` cache

`cached(voice, text, folder)` (`sound.py:513-554`) runs inside `say` and `speech`.

| Step | Detail |
|---|---|
| folder | `voice/` beside the file that defines the scene's class (`scene.py:2208-2214`), not the CWD and not a base class's file (run: a scene in `t5/` rendered from its parent folder wrote `t5/voice/`); a class with no file (notebook, `exec`) uses `~/.cache/manimgx/voice` |
| key | `f"{digest(identity.encode(), b'\0', text.encode()):016x}"`, the engine's xxh3-64 of the three parts joined (run: keys recomputed this way matched the files' names), where `identity = _identity(voice)` (§3.6) and `text` is bracket-free |
| stem | `slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40]`, then `<slug>-<key[:10]>` |
| files | `<stem>.json` and `<stem><suffix>` (audio) |
| miss | calls `voice(text)`, writes the audio, then the JSON `{"text", "voice", "suffix", "audio", "edit", "words"}` (`"voice"` holds the identity, here `KokoroVoice(name='bm_george', speed=0.95, ...)`) |
| hit | reads the JSON and audio; if the JSON `"audio"` digest equals the file's digest, the stored words are used, else the words are re-estimated from the file; stored edits (`"edit"`) are re-applied |

The audio suffix (`sound.py:619-638`): a path source keeps its suffix and bytes; a bytes source is
sniffed (`RIFF` gives `.wav`, `fLaC` `.flac`, `OggS` `.ogg`, `ftyp` `.m4a`, anything else `.mp3`); a
`numpy` source is stored as 32-bit float WAV at 48 kHz (run: 11.5 MB per minute mono). `KokoroVoice`
returns 16-bit FLAC at 24 kHz: s01's 265 s took 6.4 MB, about 1.45 MB a minute, so the book's speech
is about 0.3 GB. The cache is never pruned: edited lines leave orphan files. Commit `voice/`; it
makes renders reproducible and offline.

**Replacing a line with a recording.** Find the line by searching `voice/*.json` for its `"text"`;
its audio is `meta.with_suffix(record["suffix"])`. Overwrite that file with any decodable recording
under the **same name and extension**. The next render re-estimates the words from the recording,
at every load, and the JSON is not rewritten (run: a 1.38 s line replaced by a 2.0 s recording came
back 2.0 s long with new word times). Edits the voice applied (`"edit"`) apply to the recording too.
For exact timings, also write `"words"` (source seconds) and set `"audio"` to
`f"{digest(new_bytes):016x}"` with `from manimgx._engine import digest` (internal API).

**Warming the cache.** `python tools/voice_lines.py s04 ...` speaks every line of the sections into
`film/voice/` through `cached` with the cast's voices: the same keys a scene in `film/` looks up.
`manimgx inspect file.py Scene` and `Scene().render()` without a path also call the voice for each
uncached line (a render without a path only counts frames: 0.03 s for a 3 s scene). `Kokoro` loads in
8.4 s in each new process, then synthesizes at about real time when alone (a 4.76 s line in 5.07 s)
and at half speed while renders run (s01: 265 s of speech in 552 s). Speak the lines in one process
before rendering scenes in parallel; two processes missing the same line both synthesize it and
race on the same files.

### 3.6 What keeps a cache key stable (`_identity`, `sound.py:557-616`)

| Voice kind | Identity string | Changes when | Does not change when |
|---|---|---|---|
| dataclass instance, including `KokoroVoice` and `Fal` | `repr(voice)` (fields with `repr=True`; no module name; run: equal to the repr for `cast.voice("narrator")`) | a represented field changes | `Python` is upgraded, the module is renamed, `__call__` code changes |
| function, lambda, closure, `staticmethod` | `module.qualname`, a digest of its bytecode (file name and line numbers stripped, nested functions included), and its plain closure cells, defaults, and keyword defaults | its code or constants change; the module name changes; the **`Python` minor version** changes (bytecode differs); a plain closure or default value changes | it moves within the file; functions it calls change (globals are not included) |
| bound method | the function's identity plus the plain fields of `self` | as above, or a plain field of `self` changes | |
| object with `__call__` (not a dataclass) | `module.qualname` plus its plain fields, sorted | a plain field, the class name, or the module changes | `__call__` code changes |

"Plain" means `None`, `str`, `int`, `float`, `bool`, `bytes`, or tuples of them. Lists, dicts, `Path`
objects, and clients are left out, so changing them does not invalidate the cache.

The module name differs by entry point. The CLI names a scene module by its file stem
(`cli/scenes.py:213-218`; run: `loaded as 'scene_a'`); `python f01.py` names it `__main__`. A
function voice defined in a scene file therefore gets a different key under each, which silently
regenerates every line. Renaming the file does the same.

**Recommendation.** Define each voice once, in a helper module, as a frozen dataclass with plain
`str` and number fields and a `version: int` field to bump when its code changes, as
`flatland.voices.KokoroVoice` does. Keep paths as relative strings, or mark them `field(repr=False)`;
a `Path` field puts an absolute, machine-specific path into the key.

### 3.7 Writing a custom voice

A voice is any `Callable[[str], Speech]` (`sound.py:404`). The film's `flatland.voices.KokoroVoice`
is the worked example of the first pattern below. Three patterns follow.

**A TTS engine that reports timings** (a pattern; `my_engine` stands for your client):

```python
from dataclasses import dataclass
from manimgx.audio import Speech, timed

@dataclass(frozen=True)
class EngineVoice:
    speaker: str = "narrator"
    pace: float = 1.0
    version: int = 1          # bump after editing __call__: the key is repr(self)

    def __call__(self, text: str) -> Speech:
        audio, marks = my_engine.synthesize(text, speaker=self.speaker, pace=self.pace)
        # audio: bytes of a WAV/MP3/FLAC file (or a float array with rate=...)
        # marks: [(word_or_character, start_s, end_s), ...] in reading order
        return Speech(audio, text=text, words=timed(text, marks))
```

Without timings, return `Speech(audio, text=text)` and the words are estimated. For a `numpy` result,
pass `Speech(samples, text=text, rate=24_000, words=...)`. Words you build yourself must be one per
white-space piece of `text` (§3.4).

**Pre-generated WAV files** (a human narrator, or TTS run elsewhere), named by a stable id; a
manifest maps text to id. Run unchanged in `t6/rec/`:

```python
# flatland/recorded.py
import csv, json
from dataclasses import dataclass, field
from pathlib import Path
from manimgx.audio import Speech, timed

KIT = Path(__file__).resolve().parent

@dataclass(frozen=True)
class Recorded:
    folder: str = "../narration"                 # relative to this file: a plain, portable key
    version: int = 1                             # bump after re-recording: copies everything again
    lines: dict[str, str] = field(default_factory=dict, repr=False, compare=False)

    def __post_init__(self) -> None:             # narration/lines.csv: id,text
        with open(KIT / self.folder / "lines.csv", encoding="utf-8", newline="") as f:
            self.lines.update({row["text"]: row["id"] for row in csv.DictReader(f)})

    def __call__(self, text: str) -> Speech:
        wav = KIT / self.folder / f"{self.lines[text]}.wav"     # KeyError: line not in the manifest
        marks = wav.with_suffix(".json")                         # optional [[word, start, end], ...]
        words = timed(text, json.loads(marks.read_text(encoding="utf-8"))) if marks.is_file() else ()
        return Speech(wav, text=text, words=words)
```

The first use of each line copies its WAV into `voice/`. Later edits to `narration/*.wav` are not
seen (cache hit) until you bump `version` or delete that line's `voice/` entry. `__post_init__` can
mutate the dict because the frozen dataclass forbids reassigning the field, not mutating its value;
the repr, and so the key, is `Recorded(folder='../narration', version=1)` (run).

**An offline placeholder** for drafting timing and layout without synthesis (run in `t6/`):

```python
import numpy as np
from dataclasses import dataclass
from manimgx.audio import Speech
from manimgx.audio.sound import RATE

@dataclass(frozen=True)
class Placeholder:
    seconds_per_letter: float = 0.06

    def __call__(self, text: str) -> Speech:
        n = round(max(1, len(text)) * self.seconds_per_letter * RATE)
        return Speech(np.zeros(n, np.float32), text=text, rate=RATE)   # words spread evenly
```

Switching from the placeholder to the real voice creates new cache entries, as it should.

### 3.8 Path lengths on this machine

Long paths are disabled here (`HKLM\SYSTEM\CurrentControlSet\Control\FileSystem\LongPathsEnabled`
is 0), so `Python` file operations fail beyond 259 characters (directories beyond 247).

- A cache file name is at most 56 characters (40 slug + `-` + 10 hex + `.json` or `.flac`), so a
  cache path is `len(scene folder) + 63` characters. **The folder holding the scene files must be at
  most 196 characters long.**
- The project folder is 180 characters. `<root>\film\` is 185, so a cache path there is at most 248
  characters: keep scene files directly in `film\`.
- Other files beside a video: `<video>.part` during the render, `<stem>.storyboard-12.png`,
  `<stem>.srt`. Keep output names and scene class names short. Sound and recording paths are read by
  `Python` too and obey the same limit.
- The engine itself handles long paths. Run: `Scene.render()` wrote an MP4 to a 286-character path,
  which `Python` then could not see (`os.path.exists` false without the `\\?\` prefix);
  `manimgx render -o` to that path wrote the MP4, then exited 1 with a `FileNotFoundError` from the
  storyboard PNG (`cli/export.py:87`, `92`).

---

## 4. Captions

- **What goes into the `.srt`.** `Film.captions()` (`film.py:381-392`): every `add_subcaption`
  caption, plus the text of every clip whose sound is a `Speech` (from `say`, `play(speech)`, or
  `add_sound(speech)`; run), sorted by start time.
- **Speech lines** (`lines`, `sound.py:452-469`). The voice's words joined by single spaces (double
  spaces left by empty spans disappear) into lines of at most **42 characters**. A line ends after a
  word whose last character is `.`, `!`, or `?`: a sentence closed inside quotes (`Lord.”`) does not
  end a line in 0.1.1 (run: `He said, “Yes, my Lord.” Then the Sphere` was one caption); 117 of the
  1389 lines have one. A line is shown from its first word's start until the next line's first word
  starts, or until its last word ends if it ends a sentence or the speech. Each cue is one line (run:
  the 5-minute scene gave 118 cues, the longest 42 characters). A single piece longer than 42
  characters makes a longer line: `s05.018` (54 characters) and `s16.121` (74).
- **Width.** 42 is the default of the internal `lines()`, and `Film.captions` passes no width; there
  is no public setting. Post-process the SRT for another width.
- **`add_subcaption(content, duration=1, offset=0)`** (`scene.py:1589-1603`) shows `content`
  verbatim from now + `offset` for `duration` seconds. No wrapping is done, and a blank line inside
  `content` breaks the SRT cue (run).
- **Known gaps** (run). A stopped `Speech` clip, or one cut by the film's end, still gets captions
  for its whole text, past the stop or past the end of the video (`film.py:386-391` ignores
  `clip.end`).
- **Who writes the file.** Only `manimgx render`, as `<video stem>.srt` beside the video, when there
  is at least one caption (`cli/export.py:100-104`); on Windows its lines end in CRLF (`write_text`
  in text mode). `present` embeds captions in its page instead; `Scene.render()` writes nothing
  (run). From `Python`:
  `video.with_suffix(".srt").write_text(film.subtitles(), encoding="utf-8", newline="\n")`
  (`film.py:368-379`).
- **Format.** `1\n00:00:00,112 --> 00:00:01,455\nSection one.\n\n` (run). Captions are a sidecar
  file, not burned into the picture; §6.5 muxes them into the film as a soft track.
- `Manim CE`'s `self.play(..., subcaption="...")` does not exist here. `play` sets each keyword as an
  attribute of each animation (`scene.py:1239-1242`), so it is silently ignored.

---

## 5. Rendering

### 5.1 Commands and options

`manimgx` (or `python -m manimgx`) has four commands (`cli/__init__.py:74-77`) plus `--version`
(`manimgx 0.1.1`) and `-h/--help`. Each takes `FILE [SCENE]`; `SCENE` is needed only when the file
defines several scenes (run: `error: joinme.py defines 4 scenes (Marked, JoinA, JoinB, JoinC): name
one after the file`, exit 2). There is one scene per invocation and no "all scenes" flag. The options
below match each command's `--help`.

| Command | Options (defaults) | Writes |
|---|---|---|
| `render FILE [SCENE]` (`cli/export.py:49-105`) | `-o/--output PATH` (`<Scene>.mp4` beside FILE; must end `.mp4`; **its folder must exist**: otherwise exit 1 with `RuntimeError: The system cannot find the path specified. (os error 3)`); `-r/--resolution WxH` (file's `m.config`, 1920x1080; even and positive); `--fps INT` (file's config, 60; >= 1); `--preset` (`medium`; `ultrafast superfast veryfast faster fast medium slow slower veryslow placebo`); `--crf FLOAT` (23; accepted from 0 to 51, but below 1 `x264` fails with `high profile doesn't support lossless` and `RuntimeError: x264 could not open an encoder`, exit 1) | the MP4; `<stem>.storyboard.png`, then `<stem>.storyboard-2.png` ... (six tiles per sheet, one per play end that changes the picture); `<stem>.srt` if there are captions |
| `inspect FILE [SCENE]` (`cli/export.py:128-233`) | `-t/--time TIME` (repeat, or comma-separate; seconds such as `2.5` or `7/3`, or `end`; default: the end of every play and wait); `-o/--output PATH` (`<Scene>.storyboard.png`; must end `.png`). **No `-r` or `--fps`**: uses the file's config | storyboard sheets and a report; no video |
| `preview FILE [SCENE]` (`cli/preview.py:47`; not run here) | `-t/--time SECONDS` (0, playhead start); `-r/--resolution`; `--fps` | nothing; opens a window |
| `present FILE [SCENE]` (`cli/export.py:236-299`; not run here) | `-o/--output PATH` (`<Scene>.mp4`; page `.html` beside it); `-r`; `--fps`; `--pdf/--no-pdf` (off); `--open/--no-open` (on). No `--preset` or `--crf` | MP4, HTML page, optional PDF; no `.srt`, no storyboard |

Notes per command.

- **render** prints `<video>  <seconds> s, WxH at F fps, <MB> MB (rendered in <t> s)`, the storyboard
  and subtitle paths, then the layout report and any cut sounds. The seconds are the scene's clock,
  not the video's length (`60.00 s` was printed for a 60.03 s video). It exits 0 even when layout
  problems are found (run). At the end of every play and wait it draws a full-resolution picture and
  runs the layout checks, and adds a tile only when the picture changed (`cli/storyboard.py:125-164`;
  run: 60 plays made 60 tiles on ten sheets, a narrated scene of 63 plays whose waits repeat the
  picture made six sheets). That cost 60 to 150 ms per play at 1280x720 (§7.1), and there is no flag
  to turn it off.
- **inspect** runs `construct` completely (calling the voice for uncached lines) unless `-t` is given
  without `end`, in which case it stops after the play that contains the last requested frame
  (`cli/export.py:200-206`). It prints the timeline (`#3  12.00-17.40s  f01.py:42  say 'Imagine a
  vast…' with Create(Rectangle)`).
- **preview** (from the source) reruns the scene when the file, or a module or package imported from
  the scene's folder, is saved (`cli/preview.py:169-229`); the window keeps its place. With several
  scenes and none named, it plays the first; N and P switch; `?` lists the keys. The soundtrack
  reaches the window only when the take is complete (`film.py:558-565`), so sound starts after the
  scene finishes running. It needs a desktop session.

**Exit codes** (`cli/__init__.py:9-11`): 0 success; 1 the scene raised (or `inspect` found layout
problems, or a `-t` time lies past the end, or the video could not be opened or written); 2 the
command was wrong (bad option, missing file, unknown scene name, several scenes and none named, wrong
output suffix). Errors go to stderr with the scene's own frames and hints (`cli/scenes.py:166-189`;
run: `error: joinme.py has no scene 'JoinX'. Did you mean JoinC or JoinB or JoinA? Its scenes: ...`).

### 5.2 What `inspect` checks (`cli/diagnostics.py:380-462`)

Only 2D scenes and only the sampled moments are checked; a 3D scene gets pictures and the timeline
with `layout: not checked (a 3D scene)`. "Texts" are `Typst` mobjects (`Text`, `Tex`, `MathTex`),
`DecimalNumber`, and `Code` (`cli/diagnostics.py:20`). `render` reports the same problems.

| Kind | Condition | Counts for exit 1 |
|---|---|---|
| cut | a named group or text crosses a frame edge by more than 0.02 units (`cli/diagnostics.py:372`; run: a full-frame flash rectangle was reported as `white (Rectangle): 7.89 past the left edge, ...`) | yes |
| runs off | lines or graphs leaving the frame, things wholly outside it, partial views under a moved or zoomed camera | no (a note) |
| overlap | two texts overlap by more than 5% of the smaller box (`:421`) | yes |
| small | a text is less than 20 px tall, measured as if the frame were 1080 px high (`SMALL`, `:285`, `:383`) | yes |
| crossing | a stroke, or a filled shape's edge, passes within 0.03 units of a text box (`TOUCH`, `:283`), unless it is a grid line or behind the text's opaque backdrop | yes |
| covered | a fill of opacity >= 0.5 is drawn over more than 30% of a text (`:453-455`) | yes |

### 5.3 Output files

| File | Where |
|---|---|
| video | `-o` path, else `<Scene>.mp4` beside the scene file (run); a relative `-o` is relative to the CWD (run); the folder must exist |
| in progress | `<video>.part`: the encoded video samples, streamed through a 1 MB buffer (`rust/engine/src/mp4.rs:61-62`). At the end the final file is written whole, header first, the samples copied from the `.part`, and the sound from memory (`mp4.rs:130-160`); the `.part` is then deleted, also after a failure (`mp4.rs:440-445`; run). Disk needs about twice the video's size briefly. |
| storyboard, `.srt`, page | as in the table of §5.1 |
| narration cache | `voice/` beside the scene file |
| `Typst` layouts and font scans | `%LOCALAPPDATA%\manimgx`, or `MANIMGX_CACHE_DIR` (`rust/engine/src/typeset.rs:119-122`) |

On Windows, close a rendered MP4 in any player before rendering to the same name again. The final
file is created only at the end, so a locked file fails the render after all its work. Run: with the
target held open for reading, a 60-play render ran its 8.1 s, then raised
`RuntimeError: The process cannot access the file because it is being used by another process. (os
error 32)`; nothing new was written and the old file stayed.

### 5.4 `m.config` (`config.py:19-177`)

| Field | Default | Notes |
|---|---|---|
| `pixel_width`, `pixel_height` | 1920, 1080 | even for video |
| `frame_rate` | 60 | a video needs a whole number (`30`, not `29.97`); the film uses 30 |
| `simulation_rate` | 60 | ticks per second for `dt` updaters that are not flows; frames fall on ticks only if `frame_rate` divides it (30 does) |
| `background_color` | `BLACK` | |
| `background_opacity` | 1.0 | MP4 has no alpha |
| `frame_height` | `8 * max(1, h / w)` | settable |
| `frame_width` | derived | **read-only**: assigning raises `AttributeError: property 'frame_width' of 'Config' object has no setter` (run) |
| `frame_x_radius`, `frame_y_radius`, `top`, `bottom`, `left_side`, `right_side`, `aspect_ratio`, `background` | derived | read-only |

Dict access works (`m.config["pixel_height"] = 720`). Assigning a name from `Manim CE` that `Config`
lacks (`quality`, `media_dir`, `output_file`, `disable_caching`, `format`, `transparent`, ...)
succeeds silently and has no effect (run), because `Config` is a plain dataclass without slots. Set
fields before making mobjects or scenes. The CLI resets `m.config` to defaults before loading each
file (`cli/scenes.py:208-210`) and applies `-r`/`--fps` after the file has loaded
(`cli/scenes.py:312-313`), so mobjects built at module import time see the file's values, not the
override. Build mobjects inside `setup` or `construct`.

### 5.5 Rendering from `Python`

```python
from pathlib import Path
import manimgx as m

m.config.pixel_width, m.config.pixel_height, m.config.frame_rate = 1920, 1080, 30   # before making the scene
out = Path("film/out"); out.mkdir(parents=True, exist_ok=True)                       # 0.1.1 does not make it
film = S04A().render(out / "s04-S04A.mp4", preset="slow", crf=18)                   # a new scene each time
(out / "s04-S04A.srt").write_text(film.subtitles(), encoding="utf-8", newline="\n")
```

- `render` (`scene.py:617-687`) runs `setup`, `construct`, `tear_down`, then a closing frame, so the
  last animation is seen landing, and returns the `Film`. The video is one frame longer than a scene
  that ends on a frame (run: a 3.00 s scene at 30 fps has 91 frames) and up to two frames longer
  otherwise (a 36.053 s scene gave 1083 frames, 36.10 s).
- Resolution and frame rate come from `m.config` when `render` starts; preset and CRF are its keywords
  (defaults `"medium"` and 23.0, the engine's: `film.py:47-52`, `rust/engine/src/python.rs:16-17`).
  There is no other encoder setting.
- Invalid settings raise before anything is written (`film.py:255-270`; run):
  `ValueError("unknown x264 preset 'quick'")`,
  `ValueError("x264 CRF must be a finite number from 0 to 51, not 60")`,
  `ValueError("a video needs a whole number of frames per second, not 29.97")`,
  `ValueError("a video needs an even width and height, not 641x360")`. A missing folder raises
  `RuntimeError("The system cannot find the path specified. (os error 3)")` and a CRF below 1
  `RuntimeError("x264 could not open an encoder")`, both as the video opens (`film.py:282-285`).
- With no video and no `frames` sink, frames are counted, not drawn (run: 0.03 s for a 3 s scene);
  the voice is still called, and a fractional frame rate is allowed.
- `Python` renders write no storyboard and no `.srt` and run no layout checks (run), which saved 60 to
  150 ms per play against the CLI (§7.1).
- If the scene raises, no file is written, not even a `.part` (run). A `frames` or `plays` hook may
  raise `Cut` (`from manimgx.rendering.film import Cut`) to end the film early; the video is then
  written up to that point (run: `Cut` at the end of play 2 gave a 45-frame video of plays 0 to 2).
- One render per instance: a second `render()` of the same instance raises nothing but makes a wrong
  film (run: 90 frames instead of 91). Make a new scene object every time. Scenes render one after
  another in one process (run: three scenes, the GPU brought up once), never concurrently in one
  process, because the clock and `m.config` are global.

`Film` (`film.py:216-605`):

| Member | Meaning |
|---|---|
| `fps` | `Fraction` |
| `frame_count` | frames so far, the closing frame included; video seconds = `frame_count / fps` |
| `plays` | `Play(index, start, end, where)` per play or wait; `where` is the scene's file and line |
| `sections` | `Section(name, start, frame, type, notes)`; the first is `"unnamed"` at 0 unless replaced |
| `clips`, `subcaptions` | placed `Clip`s and `Caption(start, end, text)`s |
| `captions()`, `subtitles()` | captions in order; the SRT text |
| `soundtrack()` | the mix as float32 `(n, channels)` at 48 kHz, or `None`; recomputed on each call |
| `cut()` | `[(clip, seconds_lost)]` for sounds the end cuts short |
| `export` | `Export(seconds, x264, converted, bytes)` once written, else `None` |
| `video` | the path while writing, `None` afterward |

`export.seconds` counts from the start of the render, so it includes `construct` and any synthesis;
`export.x264` is the encoder's share (run: 93 of 115 s for a 1080p `slow` scene).

The docs page `docs/content/reference/rendering/from-python.md:15` shows `film.export("video.mp4")`;
that is wrong, because `export` is an attribute. Pass the path to `render`.

`m.Window` plays a film live from `Python` (not run here; it needs a desktop):
`with m.Window() as w: OurWorld().render(take=w); w.wait()` (`window.py:1-14`).

### 5.6 Encoding

| Aspect | Setting | Source |
|---|---|---|
| video codec | H.264, 8-bit 4:2:0, `x264` built into the engine, its profile capped at High: `medium` and slower presets make High, `ultrafast` makes Constrained Baseline (run) | `rust/x264/src/shim.c:22-42` |
| rate control | constant rate factor only: `crf` (default 23; at least 1 in practice) and `preset` (default `medium`) | `rust/engine/src/python.rs:16-17` |
| parameter sets | SPS and PPS only in the MP4's `avcC`, never repeated in the stream; they differ between presets and CRFs (run) | `shim.c:30-31` |
| not available | bitrate target or cap, keyframe interval, tune, profile, 10-bit; `Player.begin_export` takes `x264` options, but `Film` never passes them | `film.py:282-285`, `python.rs:149-158` |
| color tags | limited range, matrix smpte170m (BT.601), primaries BT.709, transfer sRGB (iec61966-2-1) (run: `ffmpeg` reports `yuv420p(tv, smpte170m/bt709/iec61966-2-1)`); keep these tags if `ffmpeg` re-encodes, or colors shift | `shim.c:38-41` |
| timing | movie and video timescale = fps; a held picture is one sample with a long duration, no bits spent (run: a still scene showed as 0.03 fps); with B-frames (`medium` and slower), signed composition offsets and no video edit list (run) | `rust/engine/src/encode.rs:1-7`, `mp4.rs:4-8` |
| keyframes | `x264`'s defaults (run: 32 in a 294 s scene) plus an IDR at each section start (run) | `encode.rs:19-20`, `117-125` |
| container | MP4: `ftyp`, `moov`, `mdat` (fast start; run), 64-bit sizes past 4 GB | `mp4.rs:1-14`, `135` |
| audio | AAC-LC 48 kHz, §2.5; absent if no clips | |
| other formats | none: no GIF, WebM, ProRes, or image sequence (a `frames` sink gives RGBA bytes via `frame.pixels()`) | `cli/export.py:84-85` |

For the master, flat colors and fog gradients band at high CRF: use CRF 16 to 18 at preset `slow`
(run: a 5-minute 1080p30 scene at `slow`/18 was 19.6 MB). For drafts, `-r 960x540 --fps 30 --preset
ultrafast`; keep 30 fps so draft timing is the film's.

### 5.7 Sections

`next_section(name="unnamed", section_type="default.normal", skip_animations=False, *, notes="")`
(`scene.py:1555-1587`) begins a section at the next frame; if the clock lies between frames, the
picture holds until that frame (run: after a play ending at 1.01 s, the section began at 1.0333 s,
frame 31, and the next play started there). A section start is an IDR keyframe in the same video
(run: keyframes at 0, 1.0333, and 3.0333 s), not a separate file. `skip_animations` is accepted for
`Manim` compatibility and **ignored** (run). Section types (`film.py:118-127`) matter only to
`present`. For the film, `film.sections` can give chapter marks (§6.5 makes one chapter per scene).

### 5.8 GPU backend on Windows, and headless rendering

- The engine creates a `wgpu` instance with `Backends::PRIMARY` (`Vulkan` and `Direct3D 12` on Windows)
  and requests the high-performance adapter (`rust/engine/src/render.rs:1076-1097`). The adapter must
  blend float32 targets and support `depth32float-stencil8`, else rendering fails with that message.
- **This machine draws through `Vulkan`** (run:
  `python -c "from manimgx import _engine; print(_engine.adapter_info())"` prints `backend: Vulkan`,
  `name: Intel(R) Graphics`, `device_type: IntegratedGpu`, `driver_info: 101.8801`;
  `rust/engine/src/python.rs:495`), although the docs say "Direct3D 12 on Windows"
  (`docs/content/developer-guide/index.md:37`).
- **No `wgpu` environment variable selects the backend**: the instance is built without `with_env()`
  (`render.rs:1097`), so `WGPU_BACKEND`, `WGPU_ADAPTER_NAME`, and `WGPU_POWER_PREF` are ignored (run:
  `WGPU_BACKEND=dx12` still gave `Vulkan`).
- To force `Direct3D 12`, hide the `Vulkan` drivers from the Khronos loader for that process:
  `VK_LOADER_DRIVERS_DISABLE='*'` (run: `adapter_info()` then reports `Dx12`). It renders correctly
  but was slower here (a 60-play scene in 21.6 s against 13.9 s through `Vulkan` in the same session),
  and its frames differ from `Vulkan`'s by at most 6 of 255 levels on a few dozen pixels.
- The `DX12` path loads `dxcompiler.dll` from beside the engine module; if it is missing, GPU start-up
  fails with "the engine's shader compiler is missing" (`rust/engine/src/dxc.rs:10-13`).
- **Headless.** `render` and `inspect` open no window (every test here ran from a non-interactive
  shell); `present --no-open` likewise; `preview` needs a desktop. Remote Desktop and service
  sessions were not tried. `Mesa lavapipe` is bundled only in Linux wheels (`pyproject.toml:15`).

| Environment variable | Effect |
|---|---|
| `FAL_KEY` | fal.ai key for `Fal` voices (`fal.py:548`) |
| `MANIMGX_CACHE_DIR` | moves the `Typst` layout and font-scan caches |
| `WGPU_*` | ignored (run) |
| `VK_LOADER_DRIVERS_DISABLE='*'` | read by the `Vulkan` loader: `ManimGX` falls back to `Direct3D 12` (run) |
| `FLATLAND_KOKORO` | the project's own: where `flatland/voices.py` finds the `Kokoro` model |

---

## 6. Project structure

### 6.1 How the CLI loads a scene file (`cli/scenes.py:204-232`)

All run in `t5/`:

1. It resets `m.config` to its defaults.
2. It executes the file as a module named by its **stem**, not `__main__` (an
   `if __name__ == "__main__":` block does not run), and registers it as `sys.modules[stem]`. Its
   module-level code runs, so keep test code out of scene files. A stem equal to a module already in
   use replaces that module for the whole process (run: in `wave.py`, `sys.modules["wave"]` was the
   scene file). The film's `sNN.py` names are safe.
3. It inserts the file's folder first on `sys.path`. Sibling modules and packages import normally
   (run: `from kit import FlatScene`), as does `flatland`, which the venv finds through
   `flatland_root.pth`. The scene file itself has no package, so it cannot use relative imports
   (run: `ImportError: attempted relative import with no known parent package`).
4. It reads the source fresh each time (no `.pyc` reuse for the scene file, `cli/scenes.py:196-201`).
5. Its scenes are the `Scene` subclasses defined in that file, in order (`cli/scenes.py:224-232`). A
   base class defined in the same file counts as a scene (run: `Marked` was listed with `JoinA`,
   `JoinB`, `JoinC`); put shared bases in the `flatland` package. Scene classes merely imported into
   the file do not count.

Helpers outside the scene's folder need `PYTHONPATH`, installation, or a `.pth` file, and `preview`
neither watches nor reloads them (it owns only modules found in the scene's folder,
`cli/preview.py:169-229`).

### 6.2 Layout for this film

```
<root>\                       180 characters: keep every path one short folder deep
  flatland\                   the shared library, importable in the venv (flatland_root.pth)
    voices.py cast.py lines.py text.py ...     + the base scene, style, figures, music cues
  film\                       185 characters
    lines\sNN.json            every spoken line
    sNN.py                    one file per section; one scene class per 4-8 minute part
    voice\                    ManimGX's narration cache (tools/voice_lines.py fills it; commit it)
    music\                    the generated score, as FLAC or WAV
    out\                      renders; create it first (0.1.1 does not)
  tools\                      check_lines.py, split_lines.py, voice_lines.py, render_scenes.py, join_film.py
```

```python
# flatland/scene.py (the equivalent ran as t5/kit.py)
import manimgx as m

from flatland.cast import NARRATOR

class FlatlandScene(m.Scene):
    voice = NARRATOR                          # every scene inherits the narrator; dialogue passes voice=
```

The cache stays `film/voice/`, beside each scene file, whatever file defines the base (run).

Optionally, a base `setup` can give every scene a stereo track spanning it:
`self.add_sound(m.Sound(np.zeros((1, 2), np.float32), rate=RATE))` (run). The join of §6.5 does not
need it: it decodes every scene to stereo and gives a scene without sound silence.

Draft a chosen scene with
`manimgx render film/s04.py S04A -r 960x540 --fps 30 --preset ultrafast -o film/out/draft-s04-S04A.mp4`
(the CLI gives the storyboard, the layout report, and the `.srt`); render the master with
`tools/render_scenes.py` (§6.5) or the same command at `-r 1920x1080 --fps 30 --preset slow --crf 18`.
A misspelled scene name exits 2 with close matches (run).

### 6.3 What is cached, and what is not

- **No video caching.** Every render starts at frame 0 and renders the whole scene: there are no
  partial movie files, no `--disable_caching`, no "from animation N", and `skip_animations` is
  ignored. Decide yourself which scenes to re-render (compare the modification times of the scene
  file, `flatland\`, and `film\voice\*.json` with the output's).
- **On disk.** The narration in `voice/`; `Typst` layouts and font scans in `%LOCALAPPDATA%\manimgx`.
- **In memory, per process.** Bounded memos of texts, formulas, SVGs, geometry, and decoded audio
  (`caches.py`; `_DECODED = Memo(64)`, `sound.py:43`), each cleared at once when full.
  `from manimgx import caches; caches.clear()` (internal API) frees them between scenes.

### 6.4 How long one scene can be

No hard limit was found: frame counts are integers, and MP4 files over 4 GB are supported. The
limits are memory and the cost of failure. Measured on the 5-minute `s01` scene (one animation over
every line, a stereo music bed):

| Scene | Peak working set | Peak commit | Render |
|---|---|---|---|
| 60 plays, no sound, 60 s, 1280x720 (baseline) | 0.77 GB | 1.30 GB | 8.1 s |
| narration, 294 s, 1280x720, `medium` | 1.12 GB (CLI: 1.42) | 1.92 GB (CLI: 1.97) | 53.6 s (CLI: 62.9 s) |
| the same twice, 588 s, 1280x720, `medium` | 1.62 GB | 2.49 GB | 111.7 s |
| narration, 294 s, 1920x1080, `slow`, CRF 18 | 1.51 GB | 2.55 GB | 115.9 s |

Memory grows by about 0.1 to 0.12 GB per minute of scene, as the source predicts: at the film's
close the stereo soundtrack exists as several float32 copies (the mix, an endless loop tiled to the
scene's length and its ducked copy, `tobytes()`, the engine's), 23 MB per minute each
(`sound.py:303-323`, `film.py:545-556`). An 8-minute 1080p scene therefore needs about 1.8 GB of
working set and 2.9 GB of commit, so three in parallel fit easily in 32 GB. Any exception discards
the whole video, so a failure at minute 7 loses 7 minutes of rendering. Keep the planned 4 to 8
minute parts.

### 6.5 Joining scenes into the film

`ManimGX` has no joining API or command (`Film` is per scene), and the `FFmpeg` inside the engine is only
its audio decoder; use the `ffmpeg` of `imageio-ffmpeg` (in the venv:
`imageio_ffmpeg.get_ffmpeg_exe()`, here version 9.0.2). Render all scenes with the same resolution,
frame rate, preset, and CRF: stream copy keeps the first scene's `avcC`, and scenes rendered with other
settings carry other SPS/PPS. (Run: a join with a `medium`/28 scene between `slow`/18 scenes still
decoded without error, because `ffmpeg` wrote the changed sets in-band, but not every player need
follow.)

Measured with sync marks (a one-frame flash and a click at the same instant) at the start and end of
three scenes; "error" is the offset added by the join:

| Method | Error at the marks |
|---|---|
| `ffmpeg -f concat -i list.txt -c copy` | -12 ms in the first scene, +28 ms in the second, +65 ms in the third: each join adds about 40 ms of audio delay, with `Non-monotonic DTS` warnings; about 1.5 s by the end of 40 scenes |
| `-f concat ... -c:v copy -c:a aac` | -12 ms everywhere: no accumulation, but the joined video starts one frame late (`start 0.033333`) and the audio 1024 samples late |
| concat of the full MP4s with an exact WAV (the previous version of this guide, run as written) | -33 ms everywhere: the video one frame late; with `slow`'s B-frames also `Invalid DTS ... replacing by guess` |
| **video-only copies, concatenated, with one exact WAV of every scene's decoded sound** (below) | **0**: every mark where it was in its scene (within 0.4 ms), with `slow`'s B-frames, a scene without sound, and mixed settings |

The likely cause, read from the MP4's boxes: the movie timescale is the frame rate, the video track
has no edit list, and the audio track's edit list skips 1024 samples of priming, so the audio starts
21.3 ms before the film; the concat demuxer shifts each input by its earliest start, which lands on
a whole 1/30 s frame. With stream-copied audio, each scene's priming and its last AAC frame's padding
are played as well, which matches the 37 to 40 ms gained per join. Whatever the cause, copying each
scene's video into a file of its own keeps audio out of the concat inputs, and the measured offsets
vanish. The sound of each MP4 decodes to exactly `frame_count / fps x 48000` samples (run), so
joining the decoded sound is exact; it is encoded once more as AAC at 320 kbps.

Render the scenes (the CLI also works: `-o film/out/sNN-<Scene>.mp4`, its `.srt` lands beside):

```python
"""tools/render_scenes.py: python tools/render_scenes.py film/s04.py film/out S04A S04B ..."""
import importlib.util
import sys
import time
from pathlib import Path

import manimgx as m

SIZE, FPS, PRESET, CRF = (1920, 1080), 30, "slow", 18.0


def load(path: Path):
    """The scene file as the CLI runs it: a module named by its stem, its folder first on sys.path."""
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = module
    spec.loader.exec_module(module)
    return module


def main(file: str, out: str, *names: str) -> None:
    path = Path(file).resolve()
    module = load(path)
    folder = Path(out).resolve()
    folder.mkdir(parents=True, exist_ok=True)  # 0.1.1 does not make it
    for name in names:
        m.config.pixel_width, m.config.pixel_height = SIZE  # after the import: the file's own lose
        m.config.frame_rate = FPS
        video = folder / f"{path.stem}-{name}.mp4"
        started = time.perf_counter()
        film = getattr(module, name)().render(video, preset=PRESET, crf=CRF)  # a new scene each time
        video.with_suffix(".srt").write_text(film.subtitles(), encoding="utf-8", newline="\n")
        print(f"{video.name}: {film.frame_count} frames ({film.frame_count / film.fps:.2f} s)"
              f" in {time.perf_counter() - started:.0f} s", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
```

Join them, in order:

```python
"""tools/join_film.py: python tools/join_film.py film/out/Flatland.mp4 film/out/s00-*.mp4 ... (in order)

Video is stream-copied. The sound of every scene is decoded and joined sample-exactly into one
WAV, encoded once. Each scene's .srt (beside its MP4, if any) is shifted by the exact length of
the scenes before it. Each scene becomes a chapter.
"""
import os
import struct
import subprocess
import sys
import wave
from fractions import Fraction
from pathlib import Path

import numpy as np

RATE = 48_000
FFMPEG = os.environ.get("FFMPEG") or __import__("imageio_ffmpeg").get_ffmpeg_exe()


def header(mp4: Path) -> tuple[int, int, bool]:
    """A ManimGX MP4's frame count, frame rate and whether it has sound, exactly: its movie
    header (mvhd) has the frame rate as its timescale and the frame count as its duration."""
    with mp4.open("rb") as f:
        while len(head := f.read(8)) == 8:
            size, kind = struct.unpack(">I4s", head)
            if size == 0:
                break
            body = size - 8 if size != 1 else struct.unpack(">Q", f.read(8))[0] - 16
            if kind == b"moov":
                moov = f.read(body)
                at = moov.index(b"mvhd") + 4  # its version byte
                if moov[at] == 0:
                    scale, duration = struct.unpack(">II", moov[at + 12:at + 20])
                else:
                    scale, duration = struct.unpack(">IQ", moov[at + 20:at + 32])
                return duration, scale, b"soun" in moov
            f.seek(body, 1)
    raise ValueError(f"{mp4}: no moov box")


def sound(mp4: Path, samples: int, has_sound: bool) -> np.ndarray:
    """The scene's sound as stereo float32 at 48 kHz, exactly `samples` long (silence if none)."""
    if not has_sound:
        return np.zeros((samples, 2), np.float32)
    run = subprocess.run([FFMPEG, "-v", "error", "-i", str(mp4), "-map", "0:a:0", "-f", "f32le",
                          "-ac", "2", "-ar", str(RATE), "-"], capture_output=True, check=True)
    track = np.frombuffer(run.stdout, np.float32).reshape(-1, 2)[:samples]
    return np.pad(track, ((0, samples - len(track)), (0, 0)))


def stamp(t: Fraction) -> str:
    ms = round(t * 1000)
    return f"{ms // 3_600_000:02d}:{ms // 60_000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def seconds(text: str) -> Fraction:
    h, m, rest = text.strip().split(":")
    s, ms = rest.split(",")
    return Fraction(int(h) * 3600 + int(m) * 60 + int(s)) + Fraction(int(ms), 1000)


def cues(srt: Path, offset: Fraction) -> list[tuple[Fraction, Fraction, str]]:
    """A scene's captions (the CLI writes CRLF on Windows), shifted by `offset` seconds."""
    if not srt.is_file():
        return []
    out = []
    for block in srt.read_text(encoding="utf-8").replace("\r\n", "\n").strip().split("\n\n"):
        lines = block.split("\n")
        if len(lines) >= 3 and "-->" in lines[1]:
            a, b = lines[1].split("-->")
            out.append((offset + seconds(a), offset + seconds(b), "\n".join(lines[2:])))
    return out


def join(out: Path, scenes: list[Path]) -> None:
    work = out.with_name(out.stem + "_join")
    work.mkdir(parents=True, exist_ok=True)
    offset, fps0, videos, captions, chapters = Fraction(0), None, [], [], []
    with wave.open(str(work / "film.wav"), "wb") as wav:  # 16-bit: under 4 GB up to 6.2 h
        wav.setnchannels(2), wav.setsampwidth(2), wav.setframerate(RATE)
        for k, mp4 in enumerate(scenes):
            frames, fps, has_sound = header(mp4)
            if fps0 not in (None, fps):
                raise ValueError(f"{mp4}: {fps} fps, but the film is {fps0} fps")
            fps0 = fps
            length = Fraction(frames, fps)  # the video's length: the closing frame included
            if (length * RATE).denominator != 1:
                raise ValueError(f"{mp4}: {fps} fps is not a whole number of samples a frame")
            # video only: an audio stream among the concat inputs delays the video by a frame
            video = work / f"v{k:03d}.mp4"
            subprocess.run([FFMPEG, "-v", "error", "-y", "-i", str(mp4), "-map", "0:v:0", "-c", "copy",
                            str(video)], check=True)
            videos.append(f"file '{video.resolve().as_posix()}'\n")
            track = sound(mp4, int(length * RATE), has_sound)
            wav.writeframes((np.clip(track, -1, 1) * 32767).round().astype("<i2").tobytes())
            captions += cues(mp4.with_suffix(".srt"), offset)
            chapters.append((offset, offset + length, mp4.stem))
            offset += length
    (work / "videos.txt").write_text("".join(videos), encoding="utf-8")
    (work / "film.srt").write_text("".join(
        f"{i}\n{stamp(a)} --> {stamp(b)}\n{text}\n\n" for i, (a, b, text) in enumerate(captions, 1)),
        encoding="utf-8")
    (work / "chapters.txt").write_text(";FFMETADATA1\n" + "".join(
        f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={round(a * 1000)}\nEND={round(b * 1000)}\ntitle={name}\n"
        for a, b, name in chapters), encoding="utf-8")
    subs = ["-i", str(work / "film.srt")] if captions else []
    subprocess.run([
        FFMPEG, "-v", "error", "-y",
        "-f", "concat", "-safe", "0", "-i", str(work / "videos.txt"),
        "-i", str(work / "film.wav"), *subs,
        "-f", "ffmetadata", "-i", str(work / "chapters.txt"),
        "-map", "0:v", "-map", "1:a", *(["-map", "2:s"] if captions else []),
        "-map_chapters", "3" if captions else "2",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
        *(["-c:s", "mov_text", "-metadata:s:s:0", "language=eng"] if captions else []),
        "-movflags", "+faststart", str(out),
    ], check=True)
    print(f"{out}: {len(scenes)} scenes, {float(offset):.3f} s, {len(captions)} captions")


if __name__ == "__main__":
    join(Path(sys.argv[1]), [Path(p) for p in sys.argv[2:]])
```

Run (three scenes rendered by `render_scenes.py` at `slow`/18, then joined): no decode errors, High
profile and the color tags kept, chapters at 0, 5.4, and 15.667 s, the merged captions muxed as a
`mov_text` track and read back at their exact offsets. Offsets come from the frame counts in each
MP4's `mvhd`, never from the CLI's printed seconds, which are the scene's clock and one or two frames
short of the video. The 16-bit WAV of the whole film is 2.6 GB for 3¾ hours (a RIFF file holds
4 GB). For a review copy of one section, pass only its scenes.

---

## 7. Performance and reliability

### 7.1 What makes renders slow

Measured here (1280x720, 30 fps, `medium` unless stated; the machine shared with other renders):

| Case | Result |
|---|---|
| 10 s holding a still picture (text and a polygon) | 1.7 s (with start-up) |
| 10 s of `Rotate` of one polygon | 1.7 s: plays that only move leaves are precomputed |
| 10 s of a `DecimalNumber` updated every frame | 5.3 s: about 12 ms a frame |
| 10 s of `always_redraw(lambda: m.Text(...))` | 13.7 s: about 40 ms a frame, slower than real time |
| 60 plays of 1 s (dots and labels), `Python` `render()` | 8.1 to 8.6 s (process 10.8 to 11.4 s) |
| the same through the CLI (storyboard and layout checks at each play) | 11.2 to 12.7 s (process 15.9 to 16.9 s): about 60 ms more per play (150 ms per play in the narrated scene below) |
| 5-minute narrated scene (294 s), `Python` | 53.6 s, 0.18x real time; `x264` 32 s of it |
| the same through the CLI | 62.9 s |
| the same at 1920x1080, `slow`, CRF 18 (the master) | 115.9 s, 0.39x real time; `x264` 93 s of it |
| two 5-minute renders in parallel processes | 73.6 and 75.8 s each, about 79 s for both against 113 s in turn: 1.4x throughput |
| `Kokoro` | 8.4 s to load per process; about 1x real time alone, 2x while rendering |

At the master's 0.39x, the film's 3¾ hours of simple 2D take about 1.5 hours of rendering; busier
scenes cost more. A lit 3D sphere scene was reported in the project setup at about 9x slower than
real time at `medium` (not rerun here).

- **Moving frames.** `Python` evaluates each frame in which anything changes; cost grows with the
  number of moving leaves. A held picture is free (`tests/benchmarks/test_laws.py:26-27`), so
  narration over a still image is cheap. Any updater makes every frame "moving".
- **Rebuilt shapes.** Building new shapes every frame (`always_redraw` of `Text` or `MathTex`,
  boolean operations such as `Union` or `Intersection` for fog masks) is the expensive pattern, about
  40 ms a frame for one `Text`. Update a `DecimalNumber`, or move and recolor existing mobjects.
- **Simulated updaters.** `dt` updaters that are not flows step on `config.simulation_rate` ticks (60
  by default) as well as at frames (`config.py:44-53`).
- **Copies share uploads** (`test_laws.py:24-25`): a crowd of identical polygons uploads one shape.
- **Pixels and the encoder.** `x264` is most of a render at `slow`: draft at 960x540 and `ultrafast`.
- **The CLI's storyboard** adds 60 to 150 ms per play at 720p: render the master from `Python`.
- **Parallel renders**: two processes gave 1.4x throughput on this laptop (one GPU, 14 threads); a
  third was not tried.
- **3D**: lighting, shadows, ambient occlusion, and bloom cost GPU time; the player uses 4x MSAA
  (`rust/engine/src/python.rs:80`, clamped to what the GPU allows, `render.rs:2066`).

### 7.2 Determinism

- Frames are functions of the code and an exact rational clock (`animation/clock.py`), and the mix is
  deterministic `numpy`. Run: the same scene rendered in two processes gave byte-identical MP4s and
  SRTs. `Direct3D 12` and `Vulkan` differ by a few levels on a few pixels (§5.8).
- `ManimGX` seeds nothing. `random_color` uses `Python`'s `random`, `random_bright_color` `numpy`'s global
  generator (`drawing/paint.py`), `Mobject.shuffle` `Python`'s `random`. For crowds and rain, use
  `rng = np.random.default_rng(seed)`.
- The committed `voice/` cache is what makes audio reproducible; `KokoroVoice` also seeds its reverb
  (`flatland/voices.py`).

### 7.3 Traps a long project will hit

1. Output folders are not created in 0.1.1 (`-o` or `render(path)`): exit 1, os error 3 (§5.1).
2. A locked output file fails the render after all its work (§5.3).
3. Rendering the same scene instance twice silently makes a wrong film (§5.5).
4. CRF below 1 fails to open the encoder (§5.1).
5. Stray brackets are spoken and captioned in 0.1.1; build every script with `cue()` (§3.1).
6. Words are white-space pieces: dash-joined words share a cue start, and a voice must return one
   word per piece or `say` fails or the captions change (§3.1, §3.4).
7. Reverb voices make `say` wait for their tails (§3.1).
8. The duck recovers within 0.65 s, so the bed swells between lines, not only between paragraphs
   (§2.4).
9. Joining with the concat demuxer drifts or delays the video by a frame; use §6.5.
10. The CLI's printed seconds are the scene's clock, not the video's length (§5.1, §6.5).
11. Function voices regenerate every line after a `Python` upgrade, a file rename, or running
    `python file.py` (§3.6); dataclass voices never notice code changes: bump `version`.
12. A relative `Sound` path depends on the CWD (§2.1); paths over 259 characters fail in `Python`
    (§3.8).
13. A clip starting before 0 breaks the mix at the end of the render (§2.3).
14. No limiter: loud overlaps clip in players (§2.5).
15. Narration as a plain `Sound` neither ducks music nor makes captions (§2.5).
16. `add_sound(speech)` near the end of a scene is cut unless you wait, and its captions are not
    (§3.2, §4).
17. Captions: 42 characters, quote-closed sentences do not end a line, stopped or cut speech keeps
    its captions (§4).
18. A failed render writes nothing; `next_section(skip_animations=True)` skips nothing (§5.5, §5.7).
19. Unknown `m.config` names and `CE`'s `play(subcaption=...)` are silently ignored (§5.4, §4);
    `import manimgx.config as c` gives the `Config` object (§0).
20. The GPU backend is `Vulkan` here, and `WGPU_*` variables do nothing (§5.8).
21. A scene file named like a standard module (`wave.py`) replaces it (§6.1).
22. The voice cache is never pruned; prune orphans by hand if needed (§3.5).

---

## 8. Differences from `Manim CE` that matter here

From `docs/content/user-guide/coming-from-manim-ce.md` and the source.

| Topic | `Manim CE` | `ManimGX 0.1.1` |
|---|---|---|
| Render | `manim -pqh file.py Scene` | `manimgx render file.py Scene -r WxH --fps N` |
| Quality flags | `-ql`, `-qm`, `-qh`, `-qk` | `-r` and `--fps`; `--preset`, `--crf` |
| Missing CLI features | `-p`, `-a`, `-s`, `-n`, `-t`, `--format gif`, `--save_sections`, `--disable_caching` | none of these exist; MP4 only |
| Output | `media/videos/<file>/<quality>/Scene.mp4` | `<Scene>.mp4` beside the file, or `-o` (the folder must exist) |
| Caching | partial movie files by hash | none for video; `voice/` for narration |
| Sections | `--save_sections` writes files; `skip_animations` skips | one video, keyframed; `skip_animations` ignored |
| Sound | `add_sound(file, time_offset, gain)` | same call, returns a `Clip` to `stop`; `m.Sound` edits; a `Sound` can be part of `play` |
| Voiceover | `manim-voiceover`, `with self.voiceover(...) as tracker` | `self.say("... [words] ...", anim)` and `self.speech(...)`; no plugin |
| Subcaptions | `add_subcaption` and `play(subcaption=...)` | `add_subcaption` only, plus automatic speech captions |
| Config | large `config`, `quality`, `media_dir`, ... | small `Config`; unknown keys silently ignored; `frame_width` read-only |
| Preview | `-p` opens a player after rendering | `manimgx preview`: live window that reloads on save |
| `LaTeX` | system `LaTeX` | converted to `Typst`; packages and `\def` do not convert |
| Star import | brings `np` | brings `np` and `voices` too in 0.1.1 (main: `ManimGX` names only) |
| Behavior | `CE`'s | `ManimGX`'s own: exact frame times, updaters on their own clock, `.animate` applied when the animation starts; `CE` code runs, but timing and geometry may differ |
