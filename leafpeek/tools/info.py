"""`leafpeek recording`: what a recording holds, what there are, cutting out the parts worth keeping, and the collection tasks'
results folders (`task-folders`)."""

from __future__ import annotations

import argparse
import subprocess
import sys
from collections import Counter
from pathlib import Path

import leafpeek
from leafpeek.frames import cutting, data, recording
from leafpeek.frames import labels as labels_module
from leafpeek.tools import moments


def _made_by(header: dict) -> str:
    """The program and version a header names. Recordings made before the project was renamed name it under `maplesyrup`."""
    if "leafpeek" in header:
        return f"leafpeek {header['leafpeek']}"
    if "maplesyrup" in header:
        return f"maplesyrup {header['maplesyrup']} (LeafPeek's earlier name)"
    return "an unknown program"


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
        f"created: {header.get('created', 'unknown')} by {_made_by(header)} on {header.get('platform', 'unknown')}",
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
    folders = actions.add_parser("task-folders", help="list the collection tasks' results folders in the data folder, with the space "
                                 "each uses, and those with no task file in this checkout")
    folders.add_argument("--task-files", type=Path, default=None,
                         help="the repository's tasks folder (default: the one beside this leafpeek package)")


GIT = "git"  # the program asked which checkout and branches the task files are in; a test names one that is not there


def _git(folder: Path, *words: str) -> str | None:
    """What git prints for `words` in `folder`, stripped, when it ends well; None without git, outside a checkout, or after 10
    seconds. It only reads."""
    try:
        done = subprocess.run([GIT, "-C", str(folder), *words], capture_output=True, text=True, encoding="utf-8", timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def _branches_with(folder: Path) -> dict[str, list[str]]:
    """For each task file on some branch (local or remote-tracking) as it is today, casefolded without `.yaml`: the branches
    that have it. Not `git log --all`, which also names every task file deleted when its task was finished, as a true
    leftover's was."""
    found: dict[str, list[str]] = {}
    for ref in (_git(folder, "for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes") or "").splitlines():
        if not ref or ref.endswith("/HEAD"):  # `origin/HEAD` only points at another branch
            continue
        branch = ref.removeprefix("refs/heads/").removeprefix("refs/remotes/")
        # `./` with `-C folder`: the same folder, relative to the checkout's top, on each branch.
        for path in (_git(folder, "ls-tree", "--name-only", ref, "--", "./") or "").splitlines():  # the full name: a tag or a
            # local branch with the short name would otherwise be read instead
            name = path.rsplit("/", 1)[-1]
            if name.casefold().endswith(".yaml"):
                found.setdefault(name[:-len(".yaml")].casefold(), []).append(branch)
    return found


def _size(size: int | None) -> str:
    if size is None:
        return "size unknown"
    return f"{size / 1e6:.0f} MB" if size < 1e9 else f"{size / 1e9:.1f} GB"


def _checkout(task_files: Path) -> tuple[str, bool]:
    """Which checkout and branch the task files are from, for the listing's header, and whether they are in a checkout at all. `symbolic-ref` names the branch also in a
    checkout with no commits yet, where `rev-parse --abbrev-ref HEAD` fails, and fails on a detached HEAD, where the commit is
    named instead."""
    top = _git(task_files, "rev-parse", "--show-toplevel")
    if top is None:
        return "not a git checkout", False
    if (branch := _git(task_files, "symbolic-ref", "--short", "-q", "HEAD")) is not None:
        return f"checkout {Path(top)}, branch {branch}", True
    if (commit := _git(task_files, "rev-parse", "--short", "HEAD")) is not None:
        return f"checkout {Path(top)}, detached at {commit}", True
    return f"checkout {Path(top)}, branch unknown", True


def _task_folders(task_files: Path | None) -> int:
    """`leafpeek recording task-folders`: lists; changes nothing (docs/recordings.md, "Collection tasks", step 3)."""
    from leafpeek.host.collecting import task_folders  # here: only this action needs the host's module

    task_files = task_files or Path(leafpeek.__file__).resolve().parents[1] / "tasks"  # as `leafpeek run` finds them
    results = data.data_folder() / "tasks"
    if not task_files.is_dir():
        print(f"No task files at {task_files}: run it in a copy of the repository, or name the folder with --task-files", file=sys.stderr)
        return 2
    try:
        found = task_folders(results, task_files)
    except OSError as error:  # the results folder or the task files folder cannot be listed: say which, without a traceback
        print(f"Cannot read {error.filename or results}: {error.strerror or type(error).__name__}", file=sys.stderr)
        return 1
    if not found:
        print(f"No task results in {results}.")
        return 0
    print(f"Task results in {results}")
    checkout, known = _checkout(task_files)
    print(f"Task files from {task_files} ({checkout})")
    left = [f for f in found if not f.has_task_file]
    elsewhere = _branches_with(task_files) if known and left else {}
    for f in found:
        marks = [] if f.has_task_file else ["no task file in this checkout"]
        if not f.has_task_file and (branches := elsewhere.get(f.name.casefold())):
            marks.append(f"on branch{'' if len(branches) == 1 else 'es'} {', '.join(branches)}")
        if not f.made_by_leafpeek:
            marks.append("not made by LeafPeek")
        disc = f"{f.discarded} discarded" if f.discarded else ""
        print(f"  {f.name:<20} {f.counted:>3} counted  {disc:<11} {_size(f.size):>8}" + (f"  {'; '.join(marks)}" if marks else ""))
    if not left:
        print("Every folder has a task file in this checkout.")
    else:
        n = len(left)
        total = "size unknown" if any(f.size is None for f in left) else _size(sum(f.size or 0 for f in left))
        print(f"{n} folder{'' if n == 1 else 's'} {'has' if n == 1 else 'have'} no task file in this checkout ({total}). Check the "
              "branches named, then delete as docs/recordings.md, \"Collection tasks\", step 3 says, once not needed.")
    return 0


def _run(args: argparse.Namespace) -> int:
    if args.action == "task-folders":
        return _task_folders(args.task_files)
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


COMMAND = ("recording", "work with recordings (info, list, moments, cut, describe, task-folders)", _add_arguments, _run)
