"""The film's voices: Kokoro text-to-speech, run offline, as ManimGX voices.

Each character speaks through a `KokoroVoice`, a frozen dataclass. Its repr is the key
ManimGX caches a line under (see `manimgx.audio.sound.cached`), so each line is
synthesized once and then read from `film/voice/`, offline. Raise `version` after changing
how the audio is processed, so that every line is synthesized again.

ManimGX's cache key covers the voice and the caption text, not what the voice is told to say,
so a pronunciation fix in `spoken` would leave the old audio in place. Every synthesis is
therefore recorded in `film/voice/spoken.jsonl` (cache stem and spoken text), and
`tools/clean_voice.py` moves aside the files whose line now reads differently, so they are
synthesized again (the voicing daemon does this before every sweep).

Kokoro reports when each phoneme is spoken; the phonemes are grouped into words and
matched to the words of the line, so `Scene.say` starts each animation on its words.
"""

from __future__ import annotations

import io
import json
import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np

import manimgx as m
from manimgx.audio.sound import Word

try:  # ManimGX after 0.1.1 divides a line into words where Unicode allows a line break
    from manimgx.audio.sound import _pieces as _manimgx_pieces

    def _words_of(text: str) -> list[str]:
        return [text[a:b] for a, b, _ in _manimgx_pieces(text)]

except ImportError:  # ManimGX 0.1.1 divides it at white space (`_WORD` in its sound.py)

    def _words_of(text: str) -> list[str]:
        return re.findall(r"\S+", text)

ROOT = Path(__file__).resolve().parent.parent
# the Kokoro model files (kokoro-v1.0.onnx, voices-v1.0.bin): models/kokoro/ in the repository
# (not committed), or wherever FLATLAND_KOKORO points; needed only to speak lines again
KOKORO_DIR = Path(os.environ.get("FLATLAND_KOKORO", ROOT / "models" / "kokoro"))
RATE = 24_000  # Kokoro's sample rate
SPOKEN_LOG = Path(os.environ.get("FLATLAND_SPOKEN_LOG", ROOT / "film" / "voice" / "spoken.jsonl"))


def cache_stem(voice: Callable[[str], m.Speech], text: str) -> str:
    """The file stem ManimGX 0.1.1 gives a line in its voice cache (`cached` in its sound.py)."""
    from manimgx._engine import digest
    from manimgx.audio.sound import _identity

    key = f"{digest(_identity(voice).encode(), b'\0', text.encode()):016x}"
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40]
    return f"{slug}-{key[:10]}"


def record_spoken(stem: str, said: str) -> None:
    """Note in `SPOKEN_LOG` the text a cached line was synthesized from."""
    SPOKEN_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(SPOKEN_LOG, "a", encoding="utf-8") as log:
        log.write(json.dumps({"stem": stem, "said": said}, ensure_ascii=False) + "\n")


def spoken_record() -> dict[str, str]:
    """The text each cached line was synthesized from, by cache stem (the latest entry wins)."""
    if not SPOKEN_LOG.exists():
        return {}
    out = {}
    for row in SPOKEN_LOG.read_text(encoding="utf-8").splitlines():
        if row.strip():
            entry = json.loads(row)
            out[entry["stem"]] = entry["said"]
    return out


@cache
def _kokoro():  # noqa: ANN202 - kokoro_onnx is imported only when a line is synthesized
    from kokoro_onnx import Kokoro

    return Kokoro(str(KOKORO_DIR / "kokoro-v1.0.onnx"), str(KOKORO_DIR / "voices-v1.0.bin"))


# What the voice says for what the script spells. The captions keep the script's text.
_SPOKEN: list[tuple[re.Pattern[str], str | Callable[[re.Match[str]], str]]] = [
    (re.compile(r"[*_]"), ""),  # emphasis marks
    (re.compile(r"&c\."), "et cetera"),
    (re.compile(r"\s*&\s*"), " and "),
    (re.compile(r"\bCO\."), "Company"),
    (re.compile(r"\bi\.\s?e\.", re.IGNORECASE), "that is"),
    (re.compile(r"\be\.\s?g\.", re.IGNORECASE), "for example"),
    (re.compile(r"\bviz\.", re.IGNORECASE), "namely"),
    (re.compile(r"\bfigs\.\s*", re.IGNORECASE), "figures "),
    (re.compile(r"\bfig\.\s*", re.IGNORECASE), "figure "),
    (re.compile(r"\bA\.\s+Square\b"), "A Square"),
    # abbreviations whose full stop would otherwise end the sentence (docs/pronunciation.md)
    (re.compile(r"\bMr\.\s*"), "Mister "),
    (re.compile(r"\bSt\.\s*(?=[A-Z])"), "Saint "),
    (re.compile(r"\bSept\.\s*"), "September "),
    (re.compile(r"\bp\.\s*1255\b"), "page twelve fifty-five"),
    (re.compile(r"\b([B-HJ-Z])\.\s+(?=[A-Z])"), r"\1 "),  # initials: "R. CLAY", "H. C."
    (re.compile(r"\bPART II\b"), "Part two"),  # not "Roman two"
    (re.compile(r"\bPART I\b"), "Part one"),  # not "part eye"
    (re.compile(r"§\s*"), "Section "),
    (re.compile(r"(\d+)°\s*(\d+)\u2032"), r"\1 degrees \2 minutes"),
    (re.compile(r"(\d+)°"), r"\1 degrees"),
    (re.compile(r"(\d)\u00b2"), r"\1 squared"),
    (re.compile(r"(\d)\u00b3"), r"\1 cubed"),
    (re.compile(r"(\d)\u00b7(\d+)"), lambda m: f"{m.group(1)} point {' '.join(m.group(2))}"),
    (re.compile(r"\b1999th\b"), "nineteen hundred and ninety-ninth"),
    (re.compile(r"\b1999\b"), "nineteen ninety-nine"),
    (re.compile(r"\b1884\b"), "eighteen eighty-four"),
    # diagram letters: "D′A′E" is three letters; a lone A is the letter, not the article
    (re.compile(r"\u2032(?=[A-Z])"), "\u2032 "),
    (re.compile(r"\bA\u2032"), "eh prime"),
    (re.compile(r"\(A\)"), "(eh)"),
    (re.compile(r"\b([A-Z])\u2032"), r"\1 prime"),
    (re.compile(r"\((\d)\)"), r"\1,"),  # "(1) the Merchant"
    (re.compile(r"\u00e6"), "e"),
    (re.compile(r"\u00c6"), "E"),
    (re.compile(r"\u00e2"), "a"),
    # heteronyms read in the wrong sense in these contexts (verb, not noun; adjective, not verb)
    (re.compile(r"\bpresent(?= the appearance| to our view)"), "prezent"),
    (re.compile(r"\bincrease(?= in\b)"), "incriese"),
    (re.compile(r"\bapproximate(?= to\b)"), "approximait"),
    (re.compile(r"\b([Ee])xcuse(?= my\b)"), r"\1xcuze"),
    (re.compile(r"\b(so|the|that|So|The|That) blessed\b"), r"\1 blessid"),
    (re.compile(r"\s*[\u2014\u2013]+\s*"), ", "),  # a dash, or an interruption's two: a short pause
    (re.compile(r"([,;:.!?])\s*,\s*"), r"\1 "),  # ";—", ":—", ",—": the book's own mark, once
    (re.compile(r",\s+([\u201d\u2019])"), r",\1"),  # "wives——”": the quote closes on the comma
    # a closing single quote after a mark: espeak takes it for an apostrophe and joins the words
    (re.compile(r"([,;:.!?])\u2019(?=\s)"), r"\1"),
]

# Respellings for words the phonemizer reads wrongly, matched as whole words.
# Each is checked in both en-gb and en-us; the reasons are in docs/pronunciation.md.
LEXICON: dict[str, str] = {
    # diagram letters, spelled out in every context ("AB" alone is read "ab", "OF" "of")
    "AB": "eh B",
    "AC": "eh C",
    "AD": "eh D",
    "AMB": "eh M B",
    "BD": "B D",
    "CA": "C eh",
    "CB": "C B",
    "CBD": "C B D",
    "CD": "C D",
    "DAE": "D eh E",
    "RO": "R O",
    "OF": "O F",
    # capitals read as letters, a Roman numeral
    "IT": "It",
    "SIX": "six",
    "II": "two",
    # names and coined terms
    "Chromatistes": "Chromatistis",
    "Vitus": "Vytus",
    "Pentagonal": "Pentaganal",
    "pentagonal": "pentaganal",
    "Hexagonal": "Hexaganal",
    "hexagonal": "hexaganal",
    "omnividence": "om-nivvidence",
    "conversazione": "konversatsi-ohni",
    # archaic forms
    "hast": "hasst",
    "dost": "dust",
    "wont": "woant",
    "wonted": "woanted",
    # stress
    "appertain": "apper-tain",
    "beneficent": "be-neffisent",
    "Compensative": "Compensitive",
    "demoniacal": "deemo-niacal",
    "egress": "eegress",
    "fomented": "fohmented",
    "foresaw": "forsaw",
    "gamboge": "gam-boazh",
    "Grandpapa": "Granpa-pah",
    "Hereon": "Here-on",
    "infinitesimally": "infinite-essimally",
    "intercourse": "intter-course",
    "Interrupt": "Interruppt",  # verb; line-initial "Interrupt me" is read as a noun
    "interrupt": "interruppt",
    "perfectly": "perfektly",
    "phantasmal": "phan-tasmal",
    "pristine": "pristeen",
    "remonstrance": "remonnstrance",
    "superseded": "super-seeded",
    "trepannings": "trih-pannings",
    "triennial": "tryennial",
    "ultramarine": "ultra-marine",
    "vouchsafe": "vouch-safe",
    "vouchsafed": "vouch-safed",
    "Whereas": "Where-azz",
    "whereas": "where-azz",
    "whereby": "where-bye",  # "where-by" loses its stress before "they"
    # sounds
    "Artisan": "Artizan",
    "Artisans": "Artizans",
    "barbarism": "barberism",
    "chirruped": "chirrupt",
    "docile": "dohsile",
    "drowsy": "drowzy",
    "placability": "plackability",
    "presiding": "prezyding",
    "profuse": "profuce",
    "soliloquizing": "solilloquizing",
    "stomachs": "stomach's",
    "unemancipable": "unemancippable",
    "voluble": "vollyuble",
    "wisest": "wyzest",
    # heteronyms, in the sense every occurrence in the book has
    "aged": "aijid",  # "the weak and aged"
    "annexed": "an-nexed",  # verb, "the annexed figure"
    "august": "aw-gust",  # adjective
    "consummate": "consummit",  # adjective
    "content": "contentt",  # adjective and verb, never the noun
    "duplicate": "duplicket",  # adjective
    "essay": "assay",  # verb, "to essay my skill"
    "estimate": "estimait",  # verb
    "Permit": "Permitt",  # verb
    "permit": "permitt",
    "presents": "prezents",  # verb
    "proceeds": "proceedz",  # verb
    "Recall": "Rekall",  # verb
    "seconded": "secondded",  # supported, not transferred
    "subjected": "sobjected",  # verb
}


def spoken(text: str) -> str:
    """The text as the voice should read it."""
    for pattern, replacement in _SPOKEN:
        text = pattern.sub(replacement, text)
    for word, respelled in LEXICON.items():
        text = re.sub(rf"\b{re.escape(word)}\b", respelled, text)
    return re.sub(r"\s+", " ", text).strip()


_MARKS = set(",.;:!?\"'()[]\u2014\u2013-\u2026\u201c\u201d\u2018\u2019\u00ab\u00bb")
_PROSODY = set("\u02c8\u02cc\u02d0")  # stress and length marks: part of a word, not a sound


def _spoken_words(timings: list) -> list[tuple[float, float, int]]:  # noqa: ANN001
    """Each spoken word's start, end, and number of phonemes, from Kokoro's timings."""
    words: list[list] = []
    current: list = []
    for t in timings:
        if t.phoneme.isspace():
            if current:
                words.append(current)
                current = []
        elif t.phoneme not in _MARKS:
            current.append(t)
    if current:
        words.append(current)
    out = []
    for w in words:
        sounds = [t for t in w if t.phoneme not in _PROSODY]
        if sounds:
            out.append((w[0].start, w[-1].end, len(sounds)))
    return out


_NOT_A_PHONE = _MARKS | _PROSODY | {" "}


@cache
def _backend(lang: str):  # noqa: ANN202 - phonemizer's espeak backend, made once per language
    _kokoro()  # points phonemizer at the espeak-ng library kokoro_onnx bundles
    from phonemizer.backend import EspeakBackend

    return EspeakBackend(lang, preserve_punctuation=True, with_stress=True)


def _phones_of_words(pieces: list[str], lang: str) -> list[list[str]]:
    """Each written word's phones, as Kokoro would say the word on its own."""
    from kokoro_onnx.tokenizer import _espeak_lock

    vocab = _kokoro().tokenizer.vocab
    said = [spoken(p) if any(c.isalnum() for c in p) else "" for p in pieces]
    with _espeak_lock:
        out = _backend(lang).phonemize([s or "." for s in said], strip=True)
    return [
        [c for c in phones if c in vocab and c not in _NOT_A_PHONE] if s else []
        for s, phones in zip(said, out, strict=True)
    ]


def word_times(text: str, timings: list, lang: str = "en-gb") -> list[Word]:  # noqa: ANN001
    """The words of `text` (as ManimGX divides it), timed by Kokoro's phoneme timings.

    Kokoro times every phone of the line as it said it, but its phonemizer runs short words
    together ("of the" is one word, "ɒvðə") and reads a dash as a pause. So each written word
    is phonemized on its own, the phones of all the words are matched in order against the
    phones Kokoro said, and each word takes the span from its first to its last matched
    phone. A word with no matched phone (a lone dash) shares the gap between its neighbors.
    Only if nothing matches is the timeline shared among the words by their letters.
    """
    import difflib

    pieces = _words_of(text)
    heard = [(t.start, t.end) for t in timings if t.phoneme not in _NOT_A_PHONE]
    heard_phones = [t.phoneme for t in timings if t.phoneme not in _NOT_A_PHONE]
    if not pieces or not heard:
        return []
    expected, owner = [], []
    for i, phones in enumerate(_phones_of_words(pieces, lang)):
        expected += phones
        owner += [i] * len(phones)
    matcher = difflib.SequenceMatcher(None, heard_phones, expected, autojunk=False)
    spans: list[list[int]] = [[] for _ in pieces]
    for block in matcher.get_matching_blocks():
        for k in range(block.size):
            spans[owner[block.b + k]].append(block.a + k)
    times: list[tuple[float, float] | None] = [
        (heard[min(s)][0], heard[max(s)][1]) if s else None for s in spans
    ]
    if any(t is not None for t in times):
        filled: list[tuple[float, float]] = []
        i = 0
        while i < len(times):
            if times[i] is not None:
                start, end = times[i]
                if filled:  # keep the words in order
                    start = max(start, filled[-1][0])
                    end = max(end, start)
                filled.append((start, end))
                i += 1
                continue
            j = i
            while j < len(times) and times[j] is None:
                j += 1
            after = filled[-1][1] if filled else heard[0][0]
            before = times[j][0] if j < len(times) else heard[-1][1]
            before = max(before, after)
            for k in range(i, j):  # share the gap evenly
                a = after + (before - after) * (k - i) / (j - i)
                b = after + (before - after) * (k - i + 1) / (j - i)
                filled.append((a, b))
            i = j
        return [Word(p, s, e) for p, (s, e) in zip(pieces, filled, strict=True)]
    said = _spoken_words(timings)
    if not said:
        return []
    letters = np.array([max(1, sum(c.isalnum() for c in p)) for p in pieces], float)
    counts = np.array([n for *_, n in said], float)
    written = np.concatenate([[0.0], np.cumsum(letters)]) / letters.sum()
    voiced = np.concatenate([[0.0], np.cumsum(counts)]) / counts.sum()
    edges = np.array([s for s, _, _ in said] + [said[-1][1]])
    shared = np.interp(written, voiced, edges)
    return [Word(p, float(shared[i]), float(shared[i + 1])) for i, p in enumerate(pieces)]


def _resampled(audio: np.ndarray, rate: float, to: float) -> np.ndarray:
    from manimgx._engine import resample_audio  # the engine's windowed sinc

    out = resample_audio(np.ascontiguousarray(audio, np.float32).tobytes(), 1, rate, to)
    return np.frombuffer(out, np.float32).copy()


def _reverb(audio: np.ndarray, seconds: float, wet: float) -> np.ndarray:
    """A synthetic room: exponentially decaying noise, 60 dB down after `seconds`."""
    n = int(seconds * RATE)
    t = np.arange(n) / RATE
    ir = np.random.default_rng(1884).standard_normal(n) * np.exp(-6.9 * t / seconds)
    onset = int(0.015 * RATE)
    ir[:onset] *= np.linspace(0.0, 1.0, onset)
    ir /= np.sqrt(np.sum(ir**2))
    size = len(audio) + n - 1
    nfft = 1 << (size - 1).bit_length()
    tail = np.fft.irfft(np.fft.rfft(audio, nfft) * np.fft.rfft(ir, nfft), nfft)[:size]
    dry = np.concatenate([audio, np.zeros(n - 1, np.float32)])
    return ((1.0 - wet) * dry + wet * tail).astype(np.float32)


def _leveled(audio: np.ndarray, decibels: float) -> np.ndarray:
    """The audio at an RMS of `decibels` (dBFS) over its voiced frames, peaks below 0.97."""
    frame = RATE // 50
    k = len(audio) // frame
    if k == 0:
        return audio
    rms = np.sqrt(np.mean(audio[: k * frame].reshape(k, frame) ** 2, axis=1))
    voiced = rms[rms > 0.01]
    level = float(np.sqrt(np.mean(voiced**2))) if len(voiced) else 1e-9
    out = audio * (10 ** (decibels / 20) / level)
    peak = float(np.max(np.abs(out)))
    return (out * (0.97 / peak) if peak > 0.97 else out).astype(np.float32)


def _flac(audio: np.ndarray) -> bytes:
    import soundfile as sf

    buffer = io.BytesIO()
    sf.write(buffer, np.clip(audio, -1.0, 1.0), RATE, format="FLAC", subtype="PCM_16")
    return buffer.getvalue()


@dataclass(frozen=True)
class KokoroVoice:
    """A Kokoro voice for `Scene.say`, `voice=`, or `Scene.speech`.

    Args:
        name: A Kokoro voice ("bm_george"), or a blend ("bm_george*0.6+bm_fable*0.4").
        speed: Speaking rate; 1 is Kokoro's own.
        pitch: Pitch factor (1.1 is about a semitone and a half higher), by resampling,
            with the rate kept.
        reverb: Wet share of a synthetic room, 0 to 1.
        reverb_seconds: That room's decay time.
        level: Loudness, in dBFS RMS over voiced frames.
        lang: The phonemizer's language: "en-gb" or "en-us".
        sentence_pause: Silence after a full stop, in seconds.
        clause_pause: Silence after a comma, in seconds.
        tail: Silence after the line, in seconds.
        version: Raise to synthesize every line again after a change to the processing.
    """

    name: str = "bm_george"
    speed: float = 1.0
    pitch: float = 1.0
    reverb: float = 0.0
    reverb_seconds: float = 1.6
    level: float = -20.0
    lang: str = "en-gb"
    sentence_pause: float = 0.35
    clause_pause: float = 0.12
    tail: float = 0.0
    version: int = 1

    def style(self) -> str | np.ndarray:
        """The voice Kokoro takes: a name, or a blend of styles."""
        parts = [p.split("*") for p in self.name.split("+")]
        if len(parts) == 1 and len(parts[0]) == 1:
            return self.name
        kokoro = _kokoro()
        return sum(
            (kokoro.get_voice_style(n.strip()) * float(w) for n, w in parts),
            np.zeros_like(kokoro.get_voice_style(parts[0][0].strip())),
        ).astype(np.float32)

    def __call__(self, text: str) -> m.Speech:
        said = spoken(text)
        audio, rate, timings = _kokoro().create_timed(
            said,
            voice=self.style(),
            speed=self.speed / self.pitch,
            lang=self.lang,
            sentence_pause=self.sentence_pause,
            clause_pause=self.clause_pause,
        )
        assert rate == RATE
        audio = np.asarray(audio, np.float32)
        words = word_times(text, timings, self.lang)
        if self.pitch != 1.0:
            audio = _resampled(audio, RATE * self.pitch, RATE)
            words = [Word(w.text, w.start / self.pitch, w.end / self.pitch) for w in words]
        if self.reverb > 0:
            audio = _reverb(audio, self.reverb_seconds, self.reverb)
        audio = _leveled(audio, self.level)
        if self.tail > 0:
            audio = np.concatenate([audio, np.zeros(int(self.tail * RATE), np.float32)])
        speech = m.Speech(_flac(audio), text=text, words=words)
        record_spoken(cache_stem(self, text), said)
        return speech
