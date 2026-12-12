"""`leafpeek recording`: what a recording holds, what there are, and cutting out the parts worth keeping."""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

from leafpeek.frames import cutting, data, recording
from leafpeek.frames import labels as labels_module
from leafpeek.tools import moments


def summarise(path: Path) -> list[str]:
    entries = list(recording.read_entries(path))
    header, body = entries[0], entries[1:]
    kinds = Counter(e["type"] for e in body)
    failures = Counter(e["reason"] for e in body if e["type"] == "capture_failure")
    sizes = sorted({(e["drawing"]["width"], e["drawing"]["height"]) for e in body if e["type"] == "frame"})
    gaps, in_gap = 0, False
    for e in body:
        if e["type"] == "capture_failure" and not in_gap:
            gaps, in_gap = gaps + 1, True
        elif e["type"] == "frame":
            in_gap = False
    span = body[-1]["t"] if body else 0.0
    lines = [
        f"recording: {path}",
        f"created: {header['created']} by leafpeek {header['leafpeek']} on {header['platform']}",
        f"length: {span:.1f} s",
        f"frames: {kinds['frame']}",
        "capture failures: " + (f"{sum(failures.values())} (" + ", ".join(f"{r}: {n}" for r, n in sorted(failures.items())) + ")" if failures else "0"),
        f"gaps: {gaps}",
        "drawing sizes: " + (", ".join(f"{w} × {h}" for w, h in sizes) or "none"),
        f"windows found / lost: {kinds['window_found']} / {kinds['window_lost']}",
    ]
    if header.get("category"):
        lines.append(f"category: {header['category']}")
    if "cut_from" in header:
        lines.append("cut from: {recording}, {start:g} to {end:g} s".format(**header["cut_from"]))
    if header.get("notes"):
        lines.append(f"notes: {header['notes']}")
    steps = [e for e in body if e["type"] == "step"]
    if steps:
        # Each attempt of a redone step has its own end, so ends are matched by step and attempt.
        ends = {(e["id"], e.get("attempt")): e for e in body if e["type"] == "step_end"}
        lines.append(f"steps: {len(steps)}")
        for e in steps:
            state = " (discarded)" if ends.get((e["id"], e.get("attempt")), {}).get("discarded") else ""
            lines.append(f"  {e['t']:8.1f} s  {e['id']}{state}")
    for e in body:
        if e["type"] == "note":
            lines.append(f"  {e['t']:8.1f} s  note: {e['text']}")
    if (path / labels_module.FILE).exists():
        labels = list(labels_module.read(path).values())  # one per frame: a later line for a frame wins
        lines.append(f"labelled frames: {len(labels)} ({sum(1 for l in labels if l.get('checked_by'))} checked)")
    samples_file = path / "samples.jsonl"
    if samples_file.exists():
        lines.append(f"sampled frames: {sum(1 for line in samples_file.read_text(encoding='utf-8').splitlines() if line.strip())}")
    return lines


def _add_arguments(parser: argparse.ArgumentParser) -> None:
    actions = parser.add_subparsers(dest="action", metavar="<action>", required=True)
    info = actions.add_parser("info", help="summarise a recording")
    info.add_argument("name", help="a recording's name in the data folder, or a path to it")
    actions.add_parser("list", help="list the recordings by category")
    look = actions.add_parser("moments", help="list what happens in a recording, and make an overview picture of it")
    look.add_argument("name")
    cut = actions.add_parser("cut", help="make a recording of a part of another one; the other one stays")
    cut.add_argument("name", help="the recording to cut from")
    cut.add_argument("new", help="the new recording's name")
    cut.add_argument("--start", type=float, default=0.0, help="seconds")
    cut.add_argument("--end", type=float, required=True, help="seconds")
    describe = actions.add_parser("describe", help="change a recording's category and notes")
    describe.add_argument("name")
    for action, needed in ((cut, True), (describe, True)):
        action.add_argument("--category", required=needed, help="what it is for, for example level-up or shop")
        action.add_argument("--notes", default="" if action is cut else None, help="what it shows")


def _run(args: argparse.Namespace) -> int:
    if args.action == "list":
        for category, name, seconds, frames, size, notes in cutting.listing():
            print(f"{category or '-':14} {name:38} {seconds:6.0f} s {frames:5} frames {size / 1e6:6.0f} MB  {notes}")
        return 0
    path = data.recording_path(args.name)
    try:
        if args.action == "info":
            print("\n".join(summarise(path)))
        elif args.action == "moments":
            for at, what in moments.moments(path):
                print(f"{at:7.1f} s  {what}")
            picture = data.data_folder() / "overviews" / f"{path.name}.png"
            moments.overview(path, picture)
            print(f"overview: {picture}")
        elif args.action == "cut":
            print(f"{args.new}: {cutting.cut(path, data.recording_path(args.new), args.start, args.end, args.category, args.notes)} frames")
        else:
            cutting.describe(path, args.category, args.notes)
    except (recording.RecordingError, FileExistsError) as error:
        print(f"error: {error}")
        return 1
    return 0


COMMAND = ("recording", "work with recordings (info, list, moments, cut, describe)", _add_arguments, _run)
