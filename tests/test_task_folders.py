"""Task results folders: the newest result of a task, the folders in the data folder's `tasks/` with what they hold, and
`leafpeek recording task-folders` (docs/recordings.md, "Collection tasks"). Everything is made in tmp_path."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from conftest import make_frame
from leafpeek import cli
from leafpeek.frames.recording import RecordingWriter
from leafpeek.host import collecting
from leafpeek.host.collecting import newest, task_folders, without_task_file
from leafpeek.tools import info


def result(folder, task, name, frames=1, notes=None):
    with RecordingWriter(folder / task / name, notes=notes or f"task {task}", start=0) as writer:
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


def test_a_folder_spelled_differently_is_counted_under_its_task(tmp_path):
    """The collector writes task `b`'s results into `tasks/b`, which on a disk that ignores case may be a folder spelled `B`."""
    files, results = tmp_path / "files", tmp_path / "results"
    write(files / "b.yaml", 10)
    result(results, "B", "b-1", notes="task b")
    (folder,) = task_folders(results, files)
    assert (folder.name, folder.counted) == ("B", 1)


def test_without_task_file_names_the_folders_task_folders_marks(tmp_path):
    files, results = tmp_path / "files", tmp_path / "results"
    write(files / "a.yaml", 10)
    write(files / "b.yaml", 10)
    for name in ("a", "B", "old", "My Stuff"):
        (results / name).mkdir(parents=True)
    write(results / "events.jsonl", 5)
    marked = [f.name for f in task_folders(results, files) if not f.has_task_file]
    assert without_task_file(results, files) == marked == ["My Stuff", "old"]
    assert without_task_file(tmp_path / "nowhere", files) == []


# `leafpeek recording task-folders`

def git(folder, *words):
    subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
                    *words], check=True, capture_output=True)


@pytest.fixture
def repository(tmp_path):
    """A git checkout of its own: `tasks/a.yaml` on `main`, and a branch `other` that adds `tasks/old.yaml`."""
    if shutil.which("git") is None:
        pytest.skip("git is not here")
    repo = tmp_path / "repo"
    (repo / "tasks").mkdir(parents=True)
    git(repo, "init", "-q", "-b", "main")
    write(repo / "tasks" / "a.yaml", 10)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "a")
    git(repo, "checkout", "-q", "-b", "other")
    write(repo / "tasks" / "old.yaml", 10)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "old")
    git(repo, "checkout", "-q", "main")
    return repo


def run(capsys, task_files):
    code = cli.main(["recording", "task-folders", "--task-files", str(task_files)])
    out, err = capsys.readouterr()
    return code, out.splitlines(), err


def results_folder(tmp_path):
    return tmp_path / "data" / "tasks"


def three(tmp_path):
    results = results_folder(tmp_path)
    write(results / "a" / "x", 2_000_000)
    write(results / "old" / "x", 3_000_000)
    write(results / "Old-Stuff" / "x", 1_000_000)
    write(results / "events.jsonl", 10)
    return results


def test_the_command_lists_each_folder_with_its_size_and_marks(tmp_path, capsys, repository):
    results = three(tmp_path)
    code, lines, err = run(capsys, repository / "tasks")
    assert (code, err) == (0, "")
    assert lines == [
        f"Task results in {results}",
        f"Task files from {repository / 'tasks'} (checkout {repository.resolve()}, branch main)",
        f"  {'Old-Stuff':<20}   0 counted  {'':<11} {'1 MB':>8}  no task file in this checkout; not made by LeafPeek",
        f"  {'a':<20}   0 counted  {'':<11} {'2 MB':>8}",
        f"  {'old':<20}   0 counted  {'':<11} {'3 MB':>8}  no task file in this checkout; on branch other",
        '2 folders have no task file in this checkout (4 MB). Check the branches named, then delete as docs/recordings.md, '
        '"Collection tasks", step 3 says, once not needed.',
    ]


def test_the_command_without_git_says_not_a_checkout(tmp_path, capsys, monkeypatch):
    three(tmp_path)
    write(tmp_path / "files" / "a.yaml", 1)
    monkeypatch.setattr(info, "GIT", "no-such-git-program")
    code, lines, _ = run(capsys, tmp_path / "files")
    assert code == 0 and lines[1] == f"Task files from {tmp_path / 'files'} (not a git checkout)"
    assert lines[4].endswith("no task file in this checkout")


def test_the_header_on_a_detached_head_names_the_commit(tmp_path, capsys, repository):
    three(tmp_path)
    git(repository, "checkout", "-q", "--detach")
    code, lines, _ = run(capsys, repository / "tasks")
    assert code == 0
    assert re.fullmatch(re.escape(f"Task files from {repository / 'tasks'} (checkout {repository.resolve()}, detached at ") +
                        r"[0-9a-f]{7,}\)", lines[1])


def test_the_header_in_a_checkout_with_no_commits_names_its_branch(tmp_path, capsys):
    if shutil.which("git") is None:
        pytest.skip("git is not here")
    three(tmp_path)
    repo = tmp_path / "new"
    write(repo / "tasks" / "a.yaml", 10)
    git(repo, "init", "-q", "-b", "main")
    code, lines, _ = run(capsys, repo / "tasks")
    assert code == 0 and lines[1] == f"Task files from {repo / 'tasks'} (checkout {repo.resolve()}, branch main)"


def unreadable(monkeypatch, folder):
    """Listing `folder` raises PermissionError, as a folder with no read access does; no chmod, so it is the same on Windows."""
    real = Path.iterdir

    def iterdir(self):
        if self == folder:
            raise PermissionError(13, "Permission denied", str(self))
        return real(self)

    monkeypatch.setattr(Path, "iterdir", iterdir)


@pytest.mark.parametrize("which", ["results", "task files"])
def test_a_folder_that_cannot_be_read_gives_one_line(tmp_path, capsys, monkeypatch, which):
    results = three(tmp_path)
    write(tmp_path / "files" / "a.yaml", 1)
    folder = results if which == "results" else tmp_path / "files"
    unreadable(monkeypatch, folder)
    code, lines, err = run(capsys, tmp_path / "files")
    assert code == 1 and lines == []
    assert err.splitlines() == [f"Cannot read {folder}: Permission denied"]
    assert "Traceback" not in err


def test_the_command_counts_a_folder_spelled_differently(tmp_path, capsys):
    results = results_folder(tmp_path)
    result(results, "B", "b-1", notes="task b")
    write(tmp_path / "files" / "b.yaml", 1)
    code, lines, _ = run(capsys, tmp_path / "files")
    assert code == 0
    assert [line for line in lines if line.startswith("  B ")][0].split()[:3] == ["B", "1", "counted"]


def snapshot(*folders):
    return sorted((str(p), p.stat().st_mtime_ns, p.stat().st_size) for folder in folders for p in [folder, *folder.rglob("*")])


def test_the_command_changes_nothing(tmp_path, capsys, repository):
    results = three(tmp_path)
    before = snapshot(results.parent, repository)
    run(capsys, repository / "tasks")
    assert snapshot(results.parent, repository) == before


def test_the_command_without_task_files_exits_two(tmp_path, capsys):
    three(tmp_path)
    code, lines, err = run(capsys, tmp_path / "nowhere")
    assert code == 2 and lines == []
    assert err.strip() == (f"No task files at {tmp_path / 'nowhere'}: run it in a copy of the repository, or name the folder with "
                           "--task-files")


def test_the_command_with_no_results_says_so(tmp_path, capsys):
    (tmp_path / "files").mkdir()
    code, lines, _ = run(capsys, tmp_path / "files")
    assert code == 0 and lines == [f"No task results in {results_folder(tmp_path)}."]


def test_every_folder_with_a_task_file_says_so(tmp_path, capsys):
    write(results_folder(tmp_path) / "a" / "x", 10)
    write(tmp_path / "files" / "a.yaml", 1)
    code, lines, _ = run(capsys, tmp_path / "files")
    assert code == 0 and lines[-1] == "Every folder has a task file in this checkout."


def test_sizes_are_in_megabytes_below_a_gigabyte():
    assert [info._size(n) for n in (None, 12_400_000, 2_140_000_000)] == ["size unknown", "12 MB", "2.1 GB"]


def test_the_recording_command_names_task_folders_in_its_help(capsys):
    with pytest.raises(SystemExit):
        cli.main(["--help"])
    assert "describe, task-folders)" in " ".join(capsys.readouterr().out.split())
