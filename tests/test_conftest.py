"""The tests' own safety: every test without the `owner_data` marker gets a temporary data folder, and the guard in
conftest.py refuses any change the limit's code would make outside the tests' temporary folders."""

import os
import shutil
import tempfile
from pathlib import Path

import pytest

import conftest
from leafpeek.frames import data, keeping


def test_an_unmarked_test_has_a_temporary_data_folder(tmp_path, data_folder):
    assert data.data_folder() == data_folder == tmp_path / "data"
    assert Path(os.environ["LEAFPEEK_DATA"]).is_relative_to(tmp_path)


def test_the_guard_refuses_a_change_outside_the_temporary_folders(tmp_path_factory):
    outside = Path(tempfile.mkdtemp())  # not under pytest's base temporary folder
    assert not outside.resolve().is_relative_to(tmp_path_factory.getbasetemp().resolve())
    try:
        recordings = outside / "recordings"
        dot = recordings / f".capture-{20261201:08}-{1:06}.deleting"
        (dot / "frames").mkdir(parents=True)
        before = len(conftest.REFUSED)
        caught_by_exception = False
        with pytest.raises(conftest.OwnerDataTouched):
            try:
                keeping._change("delete folder", recordings, dot.name)
            except Exception:  # what the code's own handlers catch; the refusal must get past them
                caught_by_exception = True
        assert not caught_by_exception
        assert dot.is_dir()  # nothing was deleted
        assert len(conftest.REFUSED) == before + 1 and str(dot) in conftest.REFUSED[-1]
        del conftest.REFUSED[before:]  # this refusal was asked for; the check after the test must not fail it
    finally:
        shutil.rmtree(outside)


def test_the_guard_passes_a_change_inside_the_temporary_folders_on(tmp_path):
    recordings = tmp_path / "recordings"
    dot = recordings / f".capture-{20261201:08}-{1:06}.deleting"
    (dot / "frames").mkdir(parents=True)
    keeping._change("delete folder", recordings, dot.name)
    assert not dot.exists()


def test_the_guard_is_in_place():
    assert getattr(keeping._change, "guard", False)
