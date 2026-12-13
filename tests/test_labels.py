"""labels.jsonl (spec "Recording format", Labels)."""

from __future__ import annotations

import json

from leafpeek.frames import labels


def test_prefill_adds_display_settings_without_touching_existing_labels(tmp_path):
    labels.save(tmp_path, labels.new("frames/000001.png", {"ui_size": "default", "filter": False}, "claude") | {"values": {"level": 40}})
    labels.prefill(tmp_path, ["frames/000001.png", "frames/000002.png"], {"ui_size": "ideal", "filter": True}, "leafpeek collect")
    found = labels.read(tmp_path)
    assert found["frames/000001.png"]["values"] == {"level": 40}
    assert found["frames/000001.png"]["display"]["ui_size"] == "default"
    second = found["frames/000002.png"]
    assert second["display"] == {"ui_size": "ideal", "filter": True}
    assert second["values"] == {} and second["checked_by"] is None and second["drafted_by"] == "leafpeek collect"


def test_saving_one_label_keeps_a_draft_written_meanwhile(tmp_path):
    labels.save(tmp_path, labels.new("frames/000001.png", {"ui_size": "default", "filter": None}, "a"))
    with open(tmp_path / "labels.jsonl", "a", encoding="utf-8") as file:  # another process drafts frame 2
        file.write(json.dumps(labels.new("frames/000002.png", {"ui_size": "default", "filter": None}, "b")) + "\n")
    changed = labels.read(tmp_path)["frames/000001.png"] | {"values": {"hp": 100}}
    labels.save(tmp_path, changed)
    found = labels.read(tmp_path)
    assert set(found) == {"frames/000001.png", "frames/000002.png"} and found["frames/000001.png"]["values"] == {"hp": 100}


def test_only_the_check_action_sets_checked_by(tmp_path):
    label = labels.new("frames/000001.png", {"ui_size": "default", "filter": None}, "claude")
    labels.save(tmp_path, label | {"checked_by": "someone"})
    assert labels.read(tmp_path)["frames/000001.png"]["checked_by"] is None
    labels.mark_checked(tmp_path, "frames/000001.png", "owner")
    assert labels.read(tmp_path)["frames/000001.png"]["checked_by"] == "owner"


# The label window's model (spec acceptance criterion 7, without the window).

import pytest

from conftest import make_frame, make_window
from leafpeek.frames import labelling, recording
from leafpeek.frames.labelling import Field, FormError, Labelling

DISPLAY = {"ui_size": "default", "filter": True}


def three_frames(path):
    window = make_window()
    with recording.RecordingWriter(path, notes="three frames") as writer:
        names = [writer.frame(make_frame(seed=i, window=window)) for i in range(3)]
    return names


def fields(**given):
    found = labelling.fields_of(None)
    for name, (state, text) in given.items():
        found[name] = Field(state, text)
    return found


def test_the_form_becomes_a_label_with_uncertain_and_covered_values_kept_apart(tmp_path):
    names = three_frames(tmp_path / "rec")
    session = Labelling(tmp_path / "rec", who="owner")
    assert session.notes == "three frames" and session.name == names[0]
    saved = session.save(fields(level=("value", "40"), exp_percent=("value", "12.5%"), hp=("value", "1,234"),
                                mp=("uncertain", "99"), job=("covered", "")), DISPLAY)
    assert saved["values"] == {"level": 40, "exp_percent": 12.5, "hp": 1234}
    assert saved["uncertain"] == ["mp"] and saved["covered"] == ["job"]
    assert saved["drafted_by"] == "owner" and saved["checked_by"] is None and saved["display"] == DISPLAY
    # And back into the form.
    form = labelling.fields_of(saved)
    assert form["hp"] == Field("value", "1234") and form["mp"].state == "uncertain" and form["exp"].state == "unset"


def test_a_value_that_is_not_its_kind_is_refused_not_guessed(tmp_path):
    three_frames(tmp_path / "rec")
    session = Labelling(tmp_path / "rec", who="owner")
    with pytest.raises(FormError, match="level"):
        session.save(fields(level=("value", "4O")), DISPLAY)
    with pytest.raises(FormError, match="hp"):
        session.save(fields(hp=("value", " ")), DISPLAY)
    assert session.label is None


def test_saving_keeps_a_draft_written_by_another_process_and_its_drafter(tmp_path):
    names = three_frames(tmp_path / "rec")
    session = Labelling(tmp_path / "rec", who="owner")
    # Claude drafts frames 1 and 2 while the window is open.
    labels.save(tmp_path / "rec", labels.new(names[0], DISPLAY, "claude") | {"values": {"level": 39}})
    labels.save(tmp_path / "rec", labels.new(names[1], DISPLAY, "claude") | {"values": {"level": 40}})
    session.go(0)  # moving re-reads the file
    assert labelling.fields_of(session.label)["level"] == Field("value", "39")
    session.save(fields(level=("value", "40")))
    found = labels.read(tmp_path / "rec")
    assert found[names[0]]["values"] == {"level": 40} and found[names[0]]["drafted_by"] == "claude"
    assert found[names[0]]["display"] == DISPLAY  # kept from the draft when the form gives none
    assert found[names[1]]["values"] == {"level": 40}


def test_checking_needs_a_saved_label_and_only_the_check_action_sets_checked_by(tmp_path):
    three_frames(tmp_path / "rec")
    session = Labelling(tmp_path / "rec", who="owner")
    with pytest.raises(FormError):
        session.mark_checked()
    session.save(fields(level=("value", "40")), DISPLAY)
    session.mark_checked()
    assert session.label["checked_by"] == "owner"
    session.save(fields(level=("value", "41")))  # saving again keeps the check as it was
    assert session.label["checked_by"] == "owner"
    assert session.counts() == (1, 1)


def test_next_unchecked_skips_frames_without_a_label(tmp_path):
    # Only sampled frames get labels, so most frames of a collected recording have none; "next unchecked" goes to
    # the next label waiting for a check (found live 2026-12-02: it took 40 presses to reach the second sample).
    names = three_frames(tmp_path / "rec")
    labels.save(tmp_path / "rec", labels.new(names[0], DISPLAY, "claude"))
    labels.mark_checked(tmp_path / "rec", names[0], "owner")
    labels.save(tmp_path / "rec", labels.new(names[2], DISPLAY, "claude"))  # frame 1 (index 1) has no label
    session = Labelling(tmp_path / "rec", who="owner")
    assert session.next_unchecked() and session.index == 2
    assert not session.next_unchecked() and session.index == 2
    session.go(99)
    assert session.index == 2
    session.go(-5)
    assert session.index == 0
