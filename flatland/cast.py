"""Who speaks: every speaker id a line file may name, and its voice.

Only words the book puts in quotation marks or sets out as a play are given a character's
voice; everything else, reported speech included, is the narrator's. A Square's own lines in
dialogue ("I." in the book) are spoken by the narrator's voice.
"""

from __future__ import annotations

from flatland.voices import KokoroVoice

NARRATOR = KokoroVoice("bm_george", speed=0.95)

CAST: dict[str, KokoroVoice] = {
    # A Square, narrating and in dialogue
    "narrator": NARRATOR,
    # the Stranger from Spaceland; "sphere_unseen" while he speaks from nowhere
    "sphere": KokoroVoice("bm_fable", speed=0.9, pitch=0.94, reverb=0.22),
    "sphere_unseen": KokoroVoice("bm_fable", speed=0.9, pitch=0.94, reverb=0.45, reverb_seconds=2.4),
    # the King of Lineland: imperious, impatient
    "king": KokoroVoice("am_puck", speed=0.90, pitch=1.04, lang="en-us"),  # 0.98 ran at 3.2 words/s
    # the Monarch of Pointland: a small voice that fills all space
    "point": KokoroVoice("af_nicole", speed=0.92, pitch=1.08, reverb=0.45, reverb_seconds=3.0, lang="en-us"),
    # the Square's household
    "wife": KokoroVoice("bf_emma", speed=0.88),  # 1.0 ran at 3.9 words/s
    "grandson": KokoroVoice("af_heart", speed=1.02, pitch=1.06, lang="en-us"),
    # the Circles: Pantocyclus, the President of the Council, his Chief Clerk
    "pantocyclus": KokoroVoice("am_fenrir", speed=0.9, pitch=0.9, reverb=0.12, lang="en-us"),
    "president": KokoroVoice("am_michael", speed=0.95, pitch=0.95, lang="en-us"),
    "clerk": KokoroVoice("bm_lewis", speed=1.04),
    # others who speak in quotation marks
    "isosceles": KokoroVoice("am_eric", speed=1.0, pitch=1.05, lang="en-us"),
    "critic": KokoroVoice("am_fenrir", speed=1.0, lang="en-us"),  # a Spaceland reader
    "reformer": KokoroVoice("bm_daniel", speed=0.98),  # the promulgators of paradoxes (§ 7)
    "herald": KokoroVoice("bm_lewis", speed=0.96, reverb=0.15),
    "introducer": KokoroVoice("bm_daniel", speed=1.0),  # the introduction formulas (§ 5)
    "crowd": KokoroVoice("am_michael*0.5+bm_lewis*0.5", speed=1.0, reverb=0.3, lang="en-us"),
}


def voice(speaker: str) -> KokoroVoice:
    """The voice of a speaker id; an unknown id is an error, so typos surface at once."""
    try:
        return CAST[speaker]
    except KeyError:
        raise KeyError(f"no voice for speaker {speaker!r}; known: {', '.join(CAST)}") from None
