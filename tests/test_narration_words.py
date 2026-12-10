"""`scripts/lib/narration_words.py` - where each narration line starts in a clip, from the clip's word timings."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

LIB = Path(__file__).resolve().parent.parent / "plugins" / "odoo-ai-agents" / "scripts" / "lib"
sys.path.insert(0, str(LIB))
import narration_words as nw  # noqa: E402

WORDS = [("Open", 0.0, 0.3), ("the", 0.35, 0.5), ("list,", 0.5, 0.8), ("then", 1.1, 1.3), ("save.", 1.65, 1.9),
         ("Close", 2.4, 2.8), ("it,", 2.85, 3.4), ("done.", 3.7, 4.5)]


def test_lines_start_at_their_first_word_when_the_words_are_the_lines_tokens():
    assert nw.line_onsets(["Open the list, then save.", "Close it, done."], WORDS) == [0.0, 2.4]
    assert nw.line_onsets(["Open the list,", "then save.", "Close it, done."], WORDS) == [0.0, 1.1, 2.4]


def test_a_pause_at_a_comma_does_not_start_a_line():
    # the longest pauses of the clip are at the commas (0.5 s -> 1.1 s), the sentence ends at the second one
    onsets = nw.line_onsets(["Open the list, then save.", "Close it, done."], WORDS)
    assert onsets[1] == pytest.approx(2.4)


def test_words_that_differ_from_the_tokens_are_placed_by_the_letters_they_share_with_the_lines():
    # the engine heard "twenty five" for "25": eight words for seven tokens
    words = [("Pay", 0.0, 0.3), ("twenty", 0.4, 0.8), ("five", 0.85, 1.1), ("now.", 1.2, 1.5), ("Then", 2.1, 2.4),
             ("wait", 2.5, 2.8), ("a", 2.85, 2.9), ("bit.", 2.95, 3.2)]
    assert nw.line_onsets(["Pay 25 now.", "Then wait a bit."], words) == [0.0, 2.1]


def test_a_clip_with_fewer_words_than_lines_places_nothing():
    assert nw.line_onsets(["One line.", "Another line."], [("One", 0.0, 0.2)]) is None


def test_a_line_never_starts_before_the_previous_word_ends():
    words = [("a", 0.0, 1.0), ("b", 0.5, 0.9)]
    assert nw.line_onsets(["a", "b"], words) == [0.0, 1.0]


def test_the_same_words_give_the_same_onsets():
    lines = ["Open the list, then save.", "Close it, done."]
    assert nw.line_onsets(lines, WORDS) == nw.line_onsets(lines, list(WORDS))


def test_a_file_is_read_only_for_the_clip_and_language_it_was_made_from(tmp_path):
    clip = tmp_path / "s1.wav"
    clip.write_bytes(b"RIFF....WAVE" + b"0" * 100)
    assert nw.read(str(clip), "en_US") is None                       # no file yet
    path = nw.write(str(clip), "en_US", "Open", [{"word": "Open", "start": 0.0, "end": 0.3},
                                                  {"word": ",", "start": 0.3, "end": 0.3}])
    assert path == str(tmp_path / "s1.words.json")
    assert nw.read(str(clip), "en_US") == [("Open", 0.0, 0.3)]       # a bare comma is no word
    assert nw.read(str(clip), "vi_VN") is None
    clip.write_bytes(b"RIFF....WAVE" + b"0" * 101)
    assert nw.read(str(clip), "en_US") is None
    (tmp_path / "s1.words.json").write_text("not json", encoding="utf-8")
    assert nw.read(str(clip)) is None
    assert nw.write(str(clip), "en_US", "", []) is None
    assert json.loads(json.dumps(nw.words_path(str(clip)))) == str(tmp_path / "s1.words.json")


def test_a_respelled_brand_does_not_move_the_start_of_the_next_line():
    # the engine was fed "Vin đu" for "Viindoo" and its words say so: six words for five tokens
    words = [("Mở", 0.0, 0.2), ("Vin", 0.3, 0.5), ("đu", 0.5, 0.8), ("ngay.", 0.9, 1.3), ("Bấm", 1.9, 2.1),
             ("Lưu.", 2.2, 2.6)]
    assert nw.line_onsets(["Mở Viindoo ngay.", "Bấm Lưu."], words) == [0.0, 1.9]
