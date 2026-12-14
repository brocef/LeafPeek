"""Task results folders: the newest result of a task, the folders in the data folder's `tasks/` with what they hold, and
`leafpeek recording task-folders` (docs/recordings.md, "Collection tasks"). Everything is made in tmp_path."""

from __future__ import annotations

import os

import pytest

from conftest import make_frame
from leafpeek.frames.recording import RecordingWriter
from leafpeek.host import collecting
from leafpeek.host.collecting import newest, task_folders


def result(folder, task, name, frames=1):
    with RecordingWriter(folder / task / name, notes=f"task {task}", start=0) as writer:
        for n in range(frames):
            writer.frame(make_frame(seed=n, at=float(n)))


def write(path, size):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)


def test_newest_is_the_highest_numbered_result_folder(tmp_path):
    folder = tmp_path / "t"
    for name in ("t-2", "t-10", "t-9", "discarded", "t-x"):
        (folder / name).mkdir(parents=True)
    write(folder / "t-11", 1)
    write(folder / ".last", 2)
    assert newest(tmp_path, "t") == "t-10"
    (tmp_path / "u").mkdir()
    assert newest(tmp_path, "u") is None
    assert newest(tmp_path, "missing") is None
    assert newest(None, "t") is None


def test_task_folders_matches_task_files_without_regard_to_case(tmp_path):
    files, results = tmp_path / "files", tmp_path / "results"
    write(files / "a.yaml", 10)
    (files / "b.yaml").write_text("title: x\nnot_a_field: 1\n", encoding="utf-8")  # wrong, but it is there
    result(results, "a", "a-1")
    result(results, "a", "a-2")
    result(results / "a", "discarded", "a-3")
    for name in ("B", "c", "d e"):
        (results / name).mkdir(parents=True)
    write(results / "events.jsonl", 5)
    found = task_folders(results, files)
    assert [f.name for f in found] == ["B", "a", "c", "d e"]
    assert [f.has_task_file for f in found] == [True, True, False, False]
    assert [f.made_by_leafpeek for f in found] == [False, True, True, False]
    a = found[1]
    assert (a.counted, a.discarded, a.path) == (2, 1, results / "a")


def test_task_folders_counts_the_space_deleting_would_free(tmp_path, monkeypatch):
    files, results = tmp_path / "files", tmp_path / "results"
    files.mkdir()
    write(results / "c" / "one", 1000)
    write(results / "c" / "x" / "two", 2345)
    write(tmp_path / "elsewhere", 500)
    os.link(tmp_path / "elsewhere", results / "c" / "shared")  # as `recording cut` links a picture: deleting frees nothing
    (folder,) = task_folders(results, files)
    assert folder.size == 3345

    def walk(*args, **kwargs):
        raise AssertionError("nothing is walked without sizes")

    monkeypatch.setattr(collecting.os, "walk", walk)
    (folder,) = task_folders(results, files, sizes=False)
    assert folder.size is None


def test_task_folders_with_no_results_folder_is_empty(tmp_path):
    (tmp_path / "files").mkdir()
    assert task_folders(tmp_path / "nowhere", tmp_path / "files") == []
