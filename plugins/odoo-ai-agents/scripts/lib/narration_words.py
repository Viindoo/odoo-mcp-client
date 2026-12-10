#!/usr/bin/env python3
"""narration_words.py - the word timings of a narration clip, kept in a file beside the clip.

The odoo-media server's `speech_transcribe` (with `save_words`) writes them next to the scene's WAV
as `<clip stem>.words.json`; `video_publish.py sidecar` reads them to time the caption cues. The
timings go from the speech engine to the file and never through the calling agent's context.

File: {"lang": "xx_YY", "audio_bytes": <size of the clip it was made from>, "text": "<transcript>",
"words": [{"word": "...", "start": s, "end": s}, ...]}. A file whose `audio_bytes` is not the clip's
size now (the clip was synthesized again) is stale and is not read.

`line_onsets` places the narration lines in those words: the offset in the clip where each line
starts. A line's first word is found from the words' own text: when the transcript has as many
words as the lines have whitespace-separated tokens, token by token; otherwise by matching the
letters the lines hold against the letters the words hold (the start of a line is carried across
the matches) and taking the pause - the gap between two words - nearest to it. The same words and
lines always give the same offsets.

Stdlib only.
"""
from __future__ import annotations

import difflib
import json
import math
import os
import unicodedata

SUFFIX = ".words.json"
MIN_MATCH = 3   # a run of letters shared by the lines and the words counts as a match from this length


def words_path(audio):
    """Where the word timings of the clip `audio` are kept."""
    return os.path.splitext(audio)[0] + SUFFIX


def write(audio, lang, text, words):
    """Write the timings beside `audio`; returns the path, or None when there are no words or the
    folder cannot be written to."""
    if not words:
        return None
    path = words_path(audio)
    tmp = path + ".tmp"
    try:
        payload = {"lang": lang, "audio_bytes": os.path.getsize(audio), "text": text, "words": words}
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        os.replace(tmp, path)
    except OSError:
        return None
    return path


def read(audio, lang=None):
    """The `[(word, start, end)]` kept for the clip `audio`, in time order; None when there is no
    file, it is unreadable, it is for another language (when `lang` is given) or it was made from
    a different clip. Entries that are not a word with finite times are dropped."""
    try:
        with open(words_path(audio), encoding="utf-8") as fh:
            data = json.load(fh)
        if data.get("audio_bytes") != os.path.getsize(audio) or (lang and data.get("lang") != lang):
            return None
        raw = data.get("words") or []
    except (OSError, ValueError, AttributeError):
        return None
    out = []
    for w in raw:
        try:
            word, start, end = str(w["word"]), float(w["start"]), float(w["end"])
        except (KeyError, TypeError, ValueError):
            continue
        if math.isfinite(start) and math.isfinite(end) and end >= start and _letters(word):
            out.append((word, start, end))
    return sorted(out, key=lambda w: w[1])


def _letters(text):
    """The letters and digits of `text`, case-folded, as one string."""
    return "".join(ch for ch in unicodedata.normalize("NFC", text).casefold() if ch.isalnum())


def _word_offset(at, blocks, a_len, b_len):
    """Where offset `at` of the lines' letters falls in the words' letters: through the matching
    block that holds it, else in proportion between the blocks around it."""
    before_a = before_b = 0
    for i, j, n in blocks:
        if at < i:
            return before_b + (at - before_a) * (j - before_b) / float(i - before_a) if i > before_a else before_b
        if at < i + n:
            return j + at - i
        before_a, before_b = i + n, j + n
    return before_b + (at - before_a) * (b_len - before_b) / float(a_len - before_a) if a_len > before_a else before_b


def line_onsets(lines, words):
    """``[offset]`` - one per line, the first 0.0 - of where each narration line starts in the clip:
    the start of the line's first word, never before the previous word ends. None when the clip has
    fewer words than there are lines. `words` is what `read` returns."""
    lines = [ln for ln in lines if ln.strip()]
    n, count = len(words), len(lines)
    if count < 2 or n < count:
        return None
    tokens = [len(ln.split()) for ln in lines]
    if sum(tokens) == n:
        firsts = [sum(tokens[:k]) for k in range(1, count)]
    else:
        # the engine's words are not the line's tokens (a numeral spoken out, a name respelled, a
        # language written without spaces): match the two letter streams and carry each line's
        # start across the matches
        spoken = [0]
        for w in words:
            spoken.append(spoken[-1] + len(_letters(w[0])))
        starts, text = [], ""
        for ln in lines[:-1]:
            text += _letters(ln)
            starts.append(len(text))
        text += _letters(lines[-1])
        said = "".join(_letters(w[0]) for w in words)
        found = difflib.SequenceMatcher(None, text, said, autojunk=False).get_matching_blocks()
        blocks = [m for m in found if m.size >= MIN_MATCH]
        firsts, prev = [], 0
        for at in starts:
            target = _word_offset(at, [(m.a, m.b, m.size) for m in blocks], len(text), len(said))
            room = range(prev + 1, n - (count - len(firsts) - 1) + 1)   # every line still to come keeps a word
            prev = min(room, key=lambda b: (abs(spoken[b] - target), -(words[b][1] - words[b - 1][2]), b))
            firsts.append(prev)
    return [0.0] + [max(words[b][1], words[b - 1][2]) for b in firsts]
