"""The build step that makes the files with which a web page runs LeafPeek's reader (tools/build_reader.py), with small made-up downloads.
tests/test_reader_in_browser.py runs the real ones."""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

import pytest

TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE / "tools"))

import build_reader  # noqa: E402

VERSION_OF_THE_MADE_TREE = "1.2.3-5844d1075d97"  # the same on every system: see the test that uses it
SOURCES = {
    "leafpeek/__init__.py": b'__version__ = "1.2.3"\n', "leafpeek/B.py": b"b = 1\n", "leafpeek/a.py": b"a = 1\n\n", "leafpeek/a/z.json": b'{"z": 1}\n',
    "leafpeek/look/look.css": b"a {}\n", "leafpeek/tables/picture.png": b"\x89PNG\r\n\x1a\n and more\r\n", "leafpeek/plugins/one/plugin.yaml": b"name: one\n",
}
NOT_IN = {
    "leafpeek/platform/mac/capture.py": b"", "leafpeek/platform/win/capture.py": b"", "leafpeek/tools/run.py": b"", "leafpeek/cli.py": b"", "leafpeek/__main__.py": b"",
    "leafpeek/host/web/panel.html": b"", "leafpeek/host/web/app/built-from.json": b"{}", "leafpeek/tables/meowdb.json": b"{}", "leafpeek/__pycache__/a.cpython-314.py": b"",
    "leafpeek/.hidden.json": b"", "leafpeek/notes.txt": b"", "leafpeek/tables/names.untracked.png": b"a player's name",
}
FOR_DEVELOPERS = {"leafpeek/devtools/development/main.py": b"d = 1\n", "tasks/one.yaml": b"title: one\n"}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def write(folder, files, windows=False):
    """Writes these files; `windows` as Git does there, with other line ends, in another order and with other times."""
    for name, data in reversed(files.items()) if windows else files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data.replace(b"\n", b"\r\n") if windows and not name.endswith(".png") else data)
        if windows:
            os.utime(path, (1_700_000_000, 1_700_000_000))


def zipped(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return out.getvalue()


def metadata(name, version):
    return f"Metadata-Version: 2.4\nName: {name}\nVersion: {version}\nLicense: MIT\n\nVersion: of the text below\n".encode()


class Made:
    """A small tree, its downloads and its list, each as a test can change it."""

    def __init__(self, folder):
        self.tree, self.downloads = folder / "tree", folder / "downloads"
        write(self.tree, SOURCES | NOT_IN | FOR_DEVELOPERS)
        self.wheels = {"num": {"num/a.so": b"\0asm num", "num-1.0.dist-info/METADATA": metadata("Num", "1.0")},
                       "open-cv": {"cv/cv.so": b"\0asm cv", "cv/data/face.xml": b"<face/>", "cv/data/__init__.py": b"", "open_cv-2.0.dist-info/METADATA": metadata("Open_CV", "2.0")}}
        self.depends, self.pyodide = {"num": [], "open-cv": ["num"]}, {name: name.encode() for name in build_reader.PYODIDE}
        self.locked = {}  # what Pyodide's own list says otherwise than the download is
        self.packages = [{"name": "Pyodide", "version": "9", "in": [*build_reader.PYODIDE, "pyodide-lock.json"]}, {"name": "LeafPeek", "version": "", "in": ["leafpeek.zip"]},
                         {"name": "num", "version": "1.0", "in": ["num-1.0.whl"]}, {"name": "open-cv", "version": "2.0", "in": ["open_cv-2.0.whl"]}]

    def written(self):
        """The list, once the downloads are in their folder."""
        files = {"num": ("num-1.0.whl", zipped(self.wheels["num"])), "open-cv": ("open_cv-2.0.whl", zipped(self.wheels["open-cv"]))}
        lock = {"info": {"python": "3.14.2"}, "packages": {"other": {"name": "other"}}}
        lock["packages"] |= {name: {"name": name, "file_name": file, "depends": self.depends[name], "sha256": self.locked.get(name, sha256(data))} for name, (file, data) in files.items()}
        out = io.BytesIO()
        with tarfile.open(fileobj=out, mode="w:gz") as archive:
            for name, data in (self.pyodide | {"pyodide-lock.json": json.dumps(lock).encode(), "console.html": b"not given out"}).items():
                entry = tarfile.TarInfo(f"package/{name}")
                entry.size = len(data)
                archive.addfile(entry, io.BytesIO(data))
        files = {"pyodide": ("pyodide-9.tgz", out.getvalue())} | files
        write(self.downloads, dict(files.values()))
        downloads = [{"name": name, "address": f"https://example.invalid/{file}", "bytes": len(data), "sha256": sha256(data)} for name, (file, data) in files.items()]
        downloads[-1]["left-out"] = "cv/data/*.xml"
        return {"downloads": downloads, "packages": self.packages}

    def make(self, **options):
        return build_reader.make(self.tree, self.written(), self.downloads, **options)


@pytest.fixture
def made(tmp_path):
    return Made(tmp_path)


def inside(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def test_a_version_holds_these_files_and_no_others(made):
    version, files = made.make()
    assert set(files) == {*build_reader.PYODIDE, "pyodide-lock.json", "num-1.0.whl", "open_cv-2.0.whl", "leafpeek.zip", "packages.json"}
    assert all(re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z._-]*", name) for name in [version, *files])
    assert re.fullmatch(r"1\.2\.3-[0-9a-f]{12}", version)
    assert {name: files[name] for name in build_reader.PYODIDE} == made.pyodide
    assert json.loads(files["packages.json"]) == made.packages


def test_packages_lose_only_what_the_list_leaves_out_and_pyodide_s_list_holds_them_alone(made):
    _, files = made.make()
    assert inside(files["num-1.0.whl"]) == made.wheels["num"]
    assert inside(files["open_cv-2.0.whl"]) == {name: data for name, data in made.wheels["open-cv"].items() if name != "cv/data/face.xml"}
    lock = json.loads(files["pyodide-lock.json"])
    assert lock["info"] == {"python": "3.14.2"}
    assert {name: (entry["file_name"], entry["sha256"]) for name, entry in lock["packages"].items()} == {
        "num": ("num-1.0.whl", sha256(files["num-1.0.whl"])), "open-cv": ("open_cv-2.0.whl", sha256(files["open_cv-2.0.whl"]))}


def test_leafpeek_is_packed_without_what_a_browser_does_not_need(made):
    assert inside(made.make()[1]["leafpeek.zip"]) == SOURCES


def test_a_developer_s_build_holds_the_development_plugin_and_its_tasks_too(made):
    version, files = made.make(development=True)
    assert inside(files["leafpeek.zip"]) == SOURCES | FOR_DEVELOPERS
    assert version != made.make()[0]


@pytest.mark.parametrize("development", [False, True])
def test_of_the_real_tree_exactly_the_files_that_git_does_not_ignore_are_packed(development):
    """Also: no text file in the repository has Windows' line ends, which packing would change."""
    listed = subprocess.run(["git", "-C", str(TREE), "ls-files", "-z", "--cached", "--others", "--exclude-standard", "leafpeek", "tasks"], capture_output=True, check=True, timeout=60).stdout.decode("utf-8").split("\0")
    out = ("leafpeek/platform/mac/", "leafpeek/platform/win/", "leafpeek/tools/", "leafpeek/host/web/", "leafpeek/cli.py", "leafpeek/__main__.py", "leafpeek/tables/meowdb.json")
    wanted = {name for name in listed if name and (TREE / name).is_file() and not name.startswith(out) and (development or not name.startswith(("leafpeek/devtools/", "tasks/")))}
    packed = build_reader.leafpeek_files(TREE, development)
    assert set(packed) == wanted and len(wanted) > 200
    assert not [name for name, data in packed.items() if not name.endswith(".png") and b"\r" in data]


def test_the_made_tree_has_the_same_version_on_every_system(made, tmp_path):
    """The number was worked out on a Mac with Python 3.14. Another one on Windows, or with another Python, means that the same source gives different
    files there. After a change to what is packed or how, write the new number here."""
    # Only what this file writes byte for byte: the made downloads are compressed, so they differ between systems, and the real ones do not.
    files = {"leafpeek.zip": build_reader._zipped(build_reader.leafpeek_files(made.tree)), "a.json": build_reader._json({"é": [1, 2.5]})}
    assert build_reader.version_of(made.tree, files) == VERSION_OF_THE_MADE_TREE
    write(tmp_path / "windows", SOURCES | NOT_IN | FOR_DEVELOPERS, windows=True)
    again = files | {"leafpeek.zip": build_reader._zipped(build_reader.leafpeek_files(tmp_path / "windows"))}
    assert again == files and build_reader.version_of(tmp_path / "windows", dict(reversed(again.items()))) == VERSION_OF_THE_MADE_TREE


def test_any_changed_file_gives_another_version(made):
    before = made.make()[0]
    write(made.tree, {"leafpeek/a.py": b"a = 2\n"})
    after = made.make()[0]
    made.pyodide["pyodide.mjs"] += b" "
    assert len({before, after, made.make()[0]}) == 3


def stopped(made, listed=None):
    with pytest.raises(build_reader.Stop) as stop:
        build_reader.make(made.tree, listed or made.written(), made.downloads)
    return str(stop.value)


def test_a_damaged_download_counts_as_missing(made):
    listed = made.written()
    file = made.downloads / "num-1.0.whl"
    file.write_bytes(file.read_bytes()[:-1] + b"?")
    assert [download["name"] for download in build_reader.missing(listed["downloads"], made.downloads)] == ["num"]
    assert "num-1.0.whl cannot be found in" in stopped(made, listed)


def test_a_package_that_pyodide_s_own_list_has_otherwise_stops_the_build(made):
    made.locked["num"] = "0" * 64
    assert "another file or checksum for num" in stopped(made)


def test_a_package_that_needs_one_that_is_not_given_out_stops_the_build(made):
    made.depends["num"] = ["other"]
    assert "num needs other" in stopped(made)


def test_a_package_without_a_place_in_the_list_stops_the_build(made):
    made.wheels["num"]["vendored-3.1.dist-info/METADATA"] = metadata("vendored", "3.1")
    assert "num-1.0.whl holds the package vendored 3.1" in stopped(made)


def test_a_file_without_a_place_in_the_list_stops_the_build(made):
    made.packages[1]["in"] = []
    assert "names no package for leafpeek.zip" in stopped(made)


def test_a_version_that_cannot_stand_in_an_address_stops_the_build(made):
    write(made.tree, {"leafpeek/__init__.py": b'__version__ = "1.2.3+here"\n'})
    assert "cannot be part of an address" in stopped(made)


def test_what_is_missing_is_fetched_once_and_a_wrong_file_is_not_kept(made, tmp_path):
    listed, folder, asked = made.written()["downloads"], tmp_path / "new", []

    def get(address, most):
        asked.append(address)
        return (made.downloads / address.rsplit("/", 1)[1]).read_bytes()

    build_reader.fetch(listed, folder, get)
    build_reader.fetch(listed, folder, get)
    assert asked == [download["address"] for download in listed] and build_reader.missing(listed, folder) == []
    (folder / "num-1.0.whl").unlink()
    with pytest.raises(build_reader.Stop, match="num-1.0.whl does not have the checksum"):
        build_reader.fetch(listed, folder, lambda address, most: b"something else")
    assert sorted(path.name for path in folder.iterdir()) == ["open_cv-2.0.whl", "pyodide-9.tgz"]


def test_a_server_that_cannot_be_reached_is_told_in_words(made, tmp_path):
    def get(address, most):
        raise OSError("no route")

    with pytest.raises(build_reader.Stop, match="pyodide-9.tgz could not be downloaded: no route"):
        build_reader.fetch(made.written()["downloads"], tmp_path / "new", get)


ONE, TWO = "1.2.3-aaaaaaaaaaaa", "1.2.3-bbbbbbbbbbbb"


def test_the_folder_holds_one_whole_version_and_everything_else_in_it_stays(tmp_path):
    files = {"packages.json": b"[]", "a.js": b"a"}
    write(tmp_path, {"notes/packages.json": b"[]", "1.0-cccccccccccc/mine.txt": b"", "README.md": b""})  # not made by the command
    others = {"notes", "1.0-cccccccccccc", "README.md"}
    build_reader.put(files, ONE, tmp_path)
    write(tmp_path, {f".{TWO}.new/half.js": b""})  # left by a run that was ended
    target = build_reader.put(files | {"b.js": b"b"}, TWO, tmp_path)
    assert {path.name for path in tmp_path.iterdir()} == {TWO, *others}
    assert {path.name: path.read_bytes() for path in target.iterdir()} == files | {"b.js": b"b"}


def test_a_version_that_is_whole_is_left_alone_and_a_damaged_one_is_made_anew(tmp_path):
    files = {"packages.json": b"[]", "a.js": b"a"}
    target = build_reader.put(files, ONE, tmp_path)
    os.utime(target / "a.js", (1, 1))
    build_reader.put(files, ONE, tmp_path)
    assert (target / "a.js").stat().st_mtime == 1
    (target / "extra.js").write_bytes(b"")
    (target / "a.js").write_bytes(b"damaged")
    build_reader.put(files, ONE, tmp_path)
    assert {path.name: path.read_bytes() for path in target.iterdir()} == files


def test_a_plain_python_without_any_package_runs_the_command(tmp_path):
    ran = subprocess.run([sys.executable, "-I", "-S", "-X", "importtime", str(TREE / "tools" / "build_reader.py"), "--help"], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert ran.returncode == 0 and "--download-only" in ran.stdout
    loaded = {line.rsplit("|", 1)[1].strip().split(".")[0] for line in ran.stderr.splitlines() if "|" in line}
    assert "zipfile" in loaded and not loaded & {"leafpeek", "numpy", "cv2", "yaml"}


def test_the_real_list_is_whole():
    """Each download is exact, each file that is given out has a package, and each package has a licence and a source."""
    listed = build_reader.the_list()
    assert [download["name"] for download in listed["downloads"]] == ["pyodide", "numpy", "opencv-python", "pyyaml"]
    for download in listed["downloads"]:
        assert re.fullmatch(r"[0-9a-f]{64}", download["sha256"]) and download["version"] in download["address"] and download["address"].startswith("https://")
        assert (download["name"], download["version"]) in {(package["name"].lower(), package["version"]) for package in listed["packages"]}
    for package in listed["packages"]:
        assert package["licence"] and package["in"] and package["source"].startswith("https://"), package["name"]
    ffmpeg = next(package for package in listed["packages"] if package["name"] == "FFmpeg")
    assert ffmpeg["licence"].startswith("LGPL") and len(ffmpeg["source-sha256"]) == 64 and ffmpeg["recipe"].endswith("/libffmpeg")


def test_the_page_for_the_owner_shows_the_same_downloads_as_the_list():
    page = (TREE / "docs" / "browser-reader.md").read_text(encoding="utf-8")
    shown = re.findall(r"^\| ([a-z-]+)[^|]* \| ([\d.]+) \| (\d+) \| `([0-9a-f]{64})` \|", page, re.MULTILINE)
    listed = build_reader.the_list()
    assert shown == [(download["name"], download["version"], str(download["bytes"]), download["sha256"]) for download in listed["downloads"]]
    parts = {package["name"]: package["version"] for package in listed["packages"]}
    assert f"Python {parts['Python']} |" in page and f"FFmpeg {parts['FFmpeg']} |" in page and f"every part, {len(parts)} with those" in page
