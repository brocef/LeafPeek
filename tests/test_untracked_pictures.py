"""Pictures that show players' names end in `.untracked.png` and stay out of Git (design section 14.5): `.gitignore` ignores the
ending in every folder, and no file Git tracks may end that way, since `git add -f` gets past `.gitignore`."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest
from untracked_pictures import ENDING, ROOT, untracked_picture


def git(*arguments: str, folder: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(folder), *arguments], capture_output=True, timeout=60)


def tracked_untracked_pictures(folder: Path) -> list[str]:
    """Every file Git tracks in `folder`'s working tree whose name ends in `.untracked.png`. The ending is matched here rather
    than by a Git pattern, so no folder depth or pattern rule can hide one."""
    found = git("ls-files", "-z", folder=folder)
    assert found.returncode == 0, found.stderr.decode("utf-8", "replace")
    return [name for name in found.stdout.decode("utf-8").split("\0") if name.endswith(ENDING)]


def needs_this_repository() -> None:
    """Skips unless `git` is on the PATH and the repository's folder is the top of a Git working tree: an unpacked source copy
    has no history, and one unpacked inside some other working tree must not be judged by that tree's files."""
    if shutil.which("git") is None:
        pytest.skip("git is not on the PATH")
    top = git("rev-parse", "--show-toplevel", folder=ROOT)
    if top.returncode != 0 or Path(top.stdout.decode("utf-8").strip()).resolve() != ROOT:
        pytest.skip(f"{ROOT} is not the top of a Git working tree")


def test_no_tracked_file_ends_in_untracked_png():
    needs_this_repository()
    found = tracked_untracked_pictures(ROOT)
    assert not found, ("Git tracks pictures that may show players' names; remove them from Git with `git rm --cached`:\n"
                       + "\n".join(found))


def test_a_forced_picture_is_found(tmp_path):
    if shutil.which("git") is None:
        pytest.skip("git is not on the PATH")
    assert git("init", "-q", folder=tmp_path).returncode == 0
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "b.untracked.png").write_bytes(b"picture")
    (tmp_path / "c.png").write_bytes(b"picture")
    (tmp_path / ".gitignore").write_text(f"*{ENDING}\n", encoding="utf-8")
    assert git("add", "-f", "a/b.untracked.png", "c.png", folder=tmp_path).returncode == 0
    assert tracked_untracked_pictures(tmp_path) == ["a/b.untracked.png"]


# A folder name no real folder has, so a picture a contributor keeps locally under one of these paths changes nothing.
UNUSED = "no-such-folder-6c1e0f4a-93b2-4d57-a8e1-2f7d05c9b318"


@pytest.mark.parametrize("path, ignored", [(f"{UNUSED}/x.untracked.png", True),
                                           (f"tests/fixtures/{UNUSED}/deep/x.untracked.png", True),
                                           (f"tests/fixtures/{UNUSED}/x.png", False)])
def test_the_ending_is_ignored_in_every_folder(path, ignored):
    """Judges only the repository's `.gitignore`. The contributor's own global excludes file is switched off, and `-v` names the
    file and pattern that decided, so a rule in `.git/info/exclude` can neither stand in for a missing repository rule nor
    fail the ordinary picture."""
    needs_this_repository()
    answer = git("-c", f"core.excludesFile={os.devnull}", "check-ignore", "-v", "-n", "--no-index", "--", path, folder=ROOT)
    assert answer.returncode in (0, 1), answer.stderr.decode("utf-8", "replace")
    rule, _, named = answer.stdout.decode("utf-8").rstrip("\n").partition("\t")
    assert named == path
    source, _, rest = rule.partition(":")
    pattern = rest.partition(":")[2]
    if ignored:
        assert (source, pattern) == (".gitignore", f"*{ENDING}"), f"decided by {rule!r}, not by .gitignore's *{ENDING}"
    else:
        assert source != ".gitignore", f".gitignore ignores an ordinary picture: {rule!r}"


def test_a_present_picture_is_given_back(tmp_path):
    picture = tmp_path / "chat.untracked.png"
    picture.write_bytes(b"picture")
    assert untracked_picture(picture) == picture


def test_a_missing_picture_skips_the_test_naming_it(tmp_path):
    with pytest.raises(pytest.skip.Exception, match="nameplates.untracked.png"):
        untracked_picture(tmp_path / "nameplates.untracked.png")


def test_a_picture_with_another_ending_is_refused(tmp_path):
    with pytest.raises(ValueError, match="does not end in .untracked.png"):
        untracked_picture(tmp_path / "missing.png")
