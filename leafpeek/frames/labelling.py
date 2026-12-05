"""The part of `leafpeek label` that does not need a window (milestone 0 spec, "leafpeek label").

`Labelling` holds one recording's frames, which frame is shown, and turns the label form's fields into a label
and back. The window in `leafpeek/tools/label.py` only draws what this holds, so everything here is tested
without a display.

Each form field has a value and a state:

- "value": the value is visible and certain; it goes into `values`.
- "uncertain": visible but not readable with certainty; it is listed in `uncertain` and has no value.
- "covered": not visible (behind a window or off screen); it is listed in `covered` and has no value.
- "unset": not labelled yet; it is in none of the three.

Labels never guess, so a field whose text cannot be read as its kind (a number for a number field) is refused
rather than saved as something else.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from leafpeek.frames import labels, recording

STATES = ("unset", "value", "uncertain", "covered")
INTEGERS = {"level", "exp", "hp", "hp_max", "mp", "mp_max"}
DECIMALS = {"exp_percent"}  # every other value name is text


class FormError(ValueError):
    pass


@dataclass
class Field:
    state: str = "unset"
    text: str = ""


def parse(name: str, text: str) -> Any:
    """A form field's text as the value it stands for. Raises FormError when it cannot be read as its kind."""
    text = text.strip()
    if not text:
        raise FormError(f"{name}: a value is needed, or choose another state")
    try:
        if name in INTEGERS:
            return int(text.replace(",", ""))
        if name in DECIMALS:
            return float(text.rstrip("%"))
    except ValueError:
        raise FormError(f"{name}: {text!r} is not a number") from None
    return text


def fields_of(label: dict[str, Any] | None) -> dict[str, Field]:
    """The form fields showing a label (all unset when there is none)."""
    fields = {name: Field() for name in labels.VALUE_NAMES}
    if label is None:
        return fields
    for name, value in label.get("values", {}).items():
        if name in fields:
            fields[name] = Field("value", str(value))
    for state in ("uncertain", "covered"):
        for name in label.get(state, []):
            if name in fields:
                fields[name] = Field(state)
    return fields


def label_of(frame: str, display: dict[str, Any], fields: dict[str, Field], previous: dict[str, Any] | None,
             drafted_by: str) -> dict[str, Any]:
    """The label the form describes. Keeps the previous label's other parts (`blurred`, `drafted_by`);
    `checked_by` is never set here (see `labels.save`)."""
    label = labels.new(frame, display, previous["drafted_by"] if previous else drafted_by)
    if previous:
        label["blurred"] = list(previous.get("blurred", []))
    errors = []
    for name, field in fields.items():
        if field.state not in STATES:
            errors.append(f"{name}: unknown state {field.state!r}")
        elif field.state == "value":
            try:
                label["values"][name] = parse(name, field.text)
            except FormError as error:
                errors.append(str(error))
        elif field.state in ("uncertain", "covered"):
            label[field.state].append(name)
    if errors:
        raise FormError("; ".join(errors))
    return label


class Labelling:
    """One recording opened for labelling."""

    def __init__(self, path: Path, who: str) -> None:
        self.path = Path(path)
        self.who = who
        entries = list(recording.read_entries(self.path))
        self.notes = entries[0].get("notes", "") if entries else ""
        self.frames = [e for e in entries if e["type"] == "frame"]
        if not self.frames:
            raise recording.RecordingError(f"{self.path} has no frames to label")
        self.index = 0
        self.labels = labels.read(self.path)

    @property
    def entry(self) -> dict[str, Any]:
        return self.frames[self.index]

    def _name_at(self, index: int) -> str:
        """A frame's name in labels.jsonl: its file, or for a frame stored as crops, its first crop's file."""
        e = self.frames[index]
        return e["file"] if "file" in e else e["crops"][0]["file"]

    @property
    def name(self) -> str:
        return self._name_at(self.index)

    def reload(self) -> None:
        """Re-reads labels.jsonl, picking up drafts another process wrote."""
        self.labels = labels.read(self.path)

    @property
    def label(self) -> dict[str, Any] | None:
        return self.labels.get(self.name)

    def go(self, index: int) -> None:
        self.index = max(0, min(len(self.frames) - 1, index))
        self.reload()

    def next_unchecked(self) -> bool:
        """Moves to the next frame after this one that has a label not yet checked; False when there is none.
        Frames with no label are passed over: in a collected recording only the sampled frames have labels."""
        self.reload()
        for index in range(self.index + 1, len(self.frames)):
            found = self.labels.get(self._name_at(index))
            if found is not None and found.get("checked_by") is None:
                self.index = index
                return True
        return False

    def display(self) -> dict[str, Any]:
        """The display settings for this frame: its label's, or unknown."""
        found = self.label
        return dict(found["display"]) if found else {"ui_size": None, "filter": None}

    def save(self, fields: dict[str, Field], display: dict[str, Any] | None = None) -> dict[str, Any]:
        self.reload()
        label = label_of(self.name, display if display is not None else self.display(), fields, self.label, self.who)
        labels.save(self.path, label)
        self.reload()
        return self.label

    def mark_checked(self) -> None:
        """Records that `who` checked this frame's label as it is saved now."""
        self.reload()
        if self.label is None:
            raise FormError("save a label for this frame before marking it checked")
        labels.mark_checked(self.path, self.name, self.who)
        self.reload()

    def counts(self) -> tuple[int, int]:
        """(labelled, checked) frames in this recording."""
        names = {self._name_at(i) for i in range(len(self.frames))}
        found = [v for k, v in self.labels.items() if k in names]
        return len(found), sum(1 for v in found if v.get("checked_by"))
