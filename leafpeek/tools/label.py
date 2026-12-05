"""`leafpeek label`: a window for viewing recorded frames and writing or checking their labels (milestone 0
spec, "leafpeek label").

It shows one frame at a time, zoomable, with the status bar (the frame's bottom eighth) enlarged beside it, the
recording's notes, the display settings, and a form with one row per value: the value's text and its state
(see `leafpeek/frames/labelling.py`, which holds everything here that is not drawing). Buttons move between
frames, jump to the next label not yet checked, save, and mark the frame checked by the person named with `--who`.

Labels another process drafts meanwhile (Claude drafts them by writing `labels.jsonl` directly) are picked up:
the file is looked at once a second, and the form is refreshed when it has no unsaved changes; otherwise the
window says a newer draft is on disk. Saving keeps every other frame's line as it is on disk.

Tk does not come with every Python (pyenv builds made without tcl-tk, Homebrew's Python without python-tk, and
most Linux distributions leave it out), so a missing Tk is reported with how to get one rather than a crash.
"""

from __future__ import annotations

import argparse
import base64
import getpass
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from leafpeek.frames import data, labelling, labels, recording, replay
from leafpeek.frames.labelling import Field, FormError, Labelling
from leafpeek.frames.sampling import bottom_eighth

NO_TK = """error: this Python has no Tk, which the label window needs.
Pythons that include it: the python.org installers, Pythons installed by uv (`uv python install`), and ordinary
Windows installs. Homebrew's Python needs `brew install python-tk@<version>`; pyenv needs `tcl-tk` installed
before the Python is built; Linux distributions usually have a package such as python3-tk.
Then make the project's virtual environment with that Python."""

ZOOMS = (0.5, 1, 2, 3, 4)
STATUS_WIDTH = 900  # pixels the enlarged status bar is drawn across
POLL_MS = 1000
UI_SIZES = ("default", "ideal", "unknown")
FILTERS = ("on", "off", "unknown")


def _photo(tk: Any, pixels: np.ndarray, scale: float) -> Any:
    """A Tk picture of blue-green-red pixels, scaled without smoothing so single pixels stay sharp."""
    if scale != 1:
        h, w = pixels.shape[:2]
        pixels = cv2.resize(pixels, (max(1, round(w * scale)), max(1, round(h * scale))),
                            interpolation=cv2.INTER_NEAREST if scale > 1 else cv2.INTER_AREA)
    ok, png = cv2.imencode(".png", pixels)
    if not ok:
        raise recording.RecordingError("a frame could not be shown")
    return tk.PhotoImage(data=base64.b64encode(png.tobytes()).decode("ascii"))


def _display_to_form(display: dict[str, Any]) -> tuple[str, str]:
    ui = display.get("ui_size") or "unknown"
    f = display.get("filter")
    return ui, "on" if f is True else "off" if f is False else "unknown"


def _form_to_display(ui: str, f: str) -> dict[str, Any]:
    return {"ui_size": None if ui == "unknown" else ui, "filter": True if f == "on" else False if f == "off" else None}


class LabelWindow:
    def __init__(self, session: Labelling, root: Any = None) -> None:
        import tkinter as tk
        from tkinter import ttk

        self.tk, self.session = tk, session
        self.root = root or tk.Tk()
        self.root.title(f"leafpeek label: {session.path.name}")
        self.zoom = 1
        self.dirty = False
        self.leave_anyway = False  # a second press of a move button discards unsaved changes
        self.loading = False
        self.seen_mtime = self._mtime()
        self._images: list[Any] = []  # Tk drops a picture that nothing in Python refers to

        left = ttk.Frame(self.root, padding=6)
        left.grid(row=0, column=0, sticky="nsew")
        right = ttk.Frame(self.root, padding=6)
        right.grid(row=0, column=1, sticky="nsew")
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        # The frame, in a scrolled canvas, and the enlarged status bar under it.
        self.canvas = tk.Canvas(left, width=960, height=560, background="black", highlightthickness=0)
        xs = ttk.Scrollbar(left, orient="horizontal", command=self.canvas.xview)
        ys = ttk.Scrollbar(left, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=xs.set, yscrollcommand=ys.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        ys.grid(row=0, column=1, sticky="ns")
        xs.grid(row=1, column=0, sticky="ew")
        left.columnconfigure(0, weight=1)
        left.rowconfigure(0, weight=1)
        self.status_bar = ttk.Label(left)
        self.status_bar.grid(row=2, column=0, columnspan=2, pady=(6, 0))

        zooms = ttk.Frame(left)
        zooms.grid(row=3, column=0, columnspan=2, sticky="w", pady=(6, 0))
        ttk.Label(zooms, text="zoom").pack(side="left")
        for z in ZOOMS:
            ttk.Button(zooms, text=f"{z:g}×", width=4, command=lambda z=z: self._set_zoom(z)).pack(side="left")

        # Where we are, the notes, the display settings and the form.
        self.where = ttk.Label(right, font=("TkDefaultFont", 12, "bold"))
        self.where.grid(row=0, column=0, columnspan=3, sticky="w")
        ttk.Label(right, text=f"notes: {session.notes or '(none)'}", wraplength=380, justify="left").grid(
            row=1, column=0, columnspan=3, sticky="w", pady=(2, 8))

        self.ui_size, self.filter = tk.StringVar(), tk.StringVar()
        for row, (title, var, options) in enumerate((("UI size", self.ui_size, UI_SIZES),
                                                     ("filter", self.filter, FILTERS)), start=2):
            ttk.Label(right, text=title).grid(row=row, column=0, sticky="w")
            ttk.OptionMenu(right, var, options[-1], *options).grid(row=row, column=1, sticky="w")
            var.trace_add("write", self._changed)

        self.texts: dict[str, Any] = {}
        self.states: dict[str, Any] = {}
        for row, name in enumerate(labels.VALUE_NAMES, start=4):
            ttk.Label(right, text=name).grid(row=row, column=0, sticky="w")
            text, state = tk.StringVar(), tk.StringVar(value="unset")
            ttk.Entry(right, textvariable=text, width=18).grid(row=row, column=1, sticky="w")
            ttk.OptionMenu(right, state, "unset", *labelling.STATES).grid(row=row, column=2, sticky="w")
            text.trace_add("write", lambda *_, n=name: self._typed(n))
            state.trace_add("write", self._changed)
            self.texts[name], self.states[name] = text, state

        buttons = ttk.Frame(right)
        buttons.grid(row=20, column=0, columnspan=3, sticky="w", pady=(10, 0))
        for text, command in (("◀ previous", lambda: self._move(self.session.index - 1)),
                              ("next ▶", lambda: self._move(self.session.index + 1)),
                              ("next unchecked", self._next_unchecked), ("save", self._save),
                              ("checked", self._checked)):
            ttk.Button(buttons, text=text, command=command).pack(side="left")
        self.drafter = ttk.Label(right)
        self.drafter.grid(row=21, column=0, columnspan=3, sticky="w", pady=(8, 0))
        self.message = ttk.Label(right, foreground="#b00", wraplength=380, justify="left")
        self.message.grid(row=22, column=0, columnspan=3, sticky="w", pady=(4, 0))

        self.root.bind("<Prior>", lambda _: self._move(self.session.index - 1))
        self.root.bind("<Next>", lambda _: self._move(self.session.index + 1))
        self.show()
        self.root.after(POLL_MS, self._poll)

    # --- drawing -----------------------------------------------------------------------------------------------

    def show(self) -> None:
        """Draws the current frame and fills the form from its label as saved on disk."""
        s = self.session
        pixels = replay.load_pixels(s.path, s.entry)
        self._images = [_photo(self.tk, pixels, self.zoom)]
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self._images[0])
        self.canvas.configure(scrollregion=(0, 0, self._images[0].width(), self._images[0].height()))
        strip = bottom_eighth(pixels)
        self._images.append(_photo(self.tk, strip, STATUS_WIDTH / strip.shape[1]))
        self.status_bar.configure(image=self._images[1])
        self._fill_form()

    def _fill_form(self) -> None:
        s = self.session
        self.loading = True
        ui, f = _display_to_form(s.display())
        self.ui_size.set(ui)
        self.filter.set(f)
        for name, field in labelling.fields_of(s.label).items():
            self.texts[name].set(field.text)
            self.states[name].set(field.state)
        self.loading = False
        self.dirty = self.leave_anyway = False
        found = s.label
        labelled, checked = s.counts()
        self.where.configure(text=f"frame {s.index + 1} of {len(s.frames)}  ·  t = {s.entry['t']:.2f} s  ·  "
                                  f"{labelled} labelled, {checked} checked")
        self.drafter.configure(text="no label yet" if found is None else
                               f"drafted by {found['drafted_by']}; " +
                               (f"checked by {found['checked_by']}" if found.get("checked_by") else "not checked"))
        self.message.configure(text="")

    def _set_zoom(self, zoom: float) -> None:
        self.zoom = zoom
        dirty = self.dirty
        form = self._form()  # keep what is being typed
        self.show()
        if dirty:
            self._restore(form)

    # --- the form ----------------------------------------------------------------------------------------------

    def _changed(self, *_: Any) -> None:
        if not self.loading:
            self.dirty = True
            self.leave_anyway = False

    def _typed(self, name: str) -> None:
        if not self.loading and self.texts[name].get().strip() and self.states[name].get() == "unset":
            self.states[name].set("value")  # typing a value means it is a value
        self._changed()

    def _form(self) -> tuple[dict[str, Any], dict[str, Field]]:
        display = _form_to_display(self.ui_size.get(), self.filter.get())
        return display, {n: Field(self.states[n].get(), self.texts[n].get()) for n in labels.VALUE_NAMES}

    def _restore(self, form: tuple[dict[str, Any], dict[str, Field]]) -> None:
        display, fields = form
        ui, f = _display_to_form(display)
        self.ui_size.set(ui)
        self.filter.set(f)
        for name, field in fields.items():
            self.texts[name].set(field.text)
            self.states[name].set(field.state)
        self.dirty = True

    # --- actions -----------------------------------------------------------------------------------------------

    def _may_leave(self) -> bool:
        if not self.dirty or self.leave_anyway:
            return True
        self.leave_anyway = True
        self.message.configure(text="this frame has unsaved changes: save them, or press again to leave without")
        return False

    def _move(self, index: int) -> None:
        if self._may_leave():
            self.session.go(index)
            self.show()

    def _next_unchecked(self) -> None:
        if self._may_leave():
            found = self.session.next_unchecked()
            self.show()
            if not found:
                self.message.configure(text="no unchecked label after this one")

    def _save(self) -> bool:
        display, fields = self._form()
        try:
            self.session.save(fields, display)
        except FormError as error:
            self.message.configure(text=str(error))
            return False
        self.seen_mtime = self._mtime()
        self._fill_form()
        self.message.configure(text="saved")
        return True

    def _checked(self) -> None:
        if self.dirty and not self._save():
            return
        try:
            self.session.mark_checked()
        except FormError as error:
            self.message.configure(text=str(error))
            return
        self.seen_mtime = self._mtime()
        self._fill_form()
        self.message.configure(text=f"checked by {self.session.who}")

    # --- drafts written by another process ---------------------------------------------------------------------

    def _mtime(self) -> float | None:
        path = self.session.path / labels.FILE
        return path.stat().st_mtime_ns if path.exists() else None

    def _poll(self) -> None:
        now = self._mtime()
        if now != self.seen_mtime:
            self.seen_mtime = now
            self.session.reload()
            if self.dirty:
                self.message.configure(text="labels.jsonl changed on disk; this frame's form has unsaved changes")
            else:
                self._fill_form()
        self.root.after(POLL_MS, self._poll)


def _add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("recording", help="a recording's name in the data folder, or its folder")
    parser.add_argument("--who", default=getpass.getuser(),
                        help="the name written as drafted_by and checked_by (default: your login name)")


def _run(args: argparse.Namespace) -> int:
    try:
        import tkinter  # noqa: F401
    except ImportError:
        print(NO_TK)
        return 1
    given = Path(args.recording)
    path = given if (given / recording.ENTRIES_FILE).exists() else data.recording_path(args.recording)
    if not (path / recording.ENTRIES_FILE).exists():
        print(f"error: no recording at {path}")
        return 1
    try:
        session = Labelling(path, who=args.who)
    except recording.RecordingError as error:
        print(f"error: {error}")
        return 1
    window = LabelWindow(session)
    window.root.mainloop()
    return 0


COMMAND = ("label", "view recorded frames and write or check their labels", _add_arguments, _run)
