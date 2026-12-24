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

VERSION_OF_THE_MADE_TREE = "1.2.3-a4b23c7c7077"  # the same on every system: see the test that uses it
SOURCES = {
    "leafpeek/__init__.py": b'__version__ = "1.2.3"\n', "leafpeek/B.py": b"b = 1\n", "leafpeek/a.py": b"a = 1\n\n", "leafpeek/a/z.json": b'{"z": 1}\n',
    "leafpeek/platform/__init__.py": b"", "leafpeek/platform/base.py": b"", "leafpeek/platform/posix.py": b"", "leafpeek/look/look.css": b"a {}\n", "leafpeek/tables/picture.png": b"\x89PNG\r\n\x1a\n and more\r\n", "leafpeek/plugins/one/plugin.yaml": b"name: one\n",
}
NOT_IN = {
    "leafpeek/platform/mac/capture.py": b"", "leafpeek/platform/linux/capture.py": b"", "leafpeek/platform/wayland.py": b"", "leafpeek/tools/run.py": b"", "leafpeek/cli.py": b"", "leafpeek/__main__.py": b"",
    "leafpeek/host/web/panel.html": b"", "leafpeek/host/web/app/built-from.json": b"{}", "leafpeek/tables/meowdb.json": b"{}",
    "leafpeek/.hidden.json": b"", "leafpeek/notes.txt": b"", "leafpeek/tables/names.untracked.png": b"a player's name",
}
NOT_TRACKED = {"leafpeek/tables/frame.local.png": b"a player's name", "leafpeek/my-keys.json": b"{}", "tasks/mine.yaml": b"title: mine\n"}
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


def part(name, version, *files, licence="MIT"):
    return {"name": name, "version": version, "licence": licence, "in": [*files], "source": f"https://example.invalid/{name}"}


class Made:
    """A small tree, its downloads and its list, each as a test can change it."""

    def __init__(self, folder):
        self.tree, self.downloads = folder / "tree", folder / "downloads"
        self.names = [*SOURCES, *NOT_IN, *FOR_DEVELOPERS]  # what Git tracks
        write(self.tree, SOURCES | NOT_IN | FOR_DEVELOPERS | NOT_TRACKED | {build_reader.WORKER: b"// the reader\n", "LICENSE": b"LeafPeek's text\n",
                                                                            f"{build_reader.LICENCES}/pyodide.txt": "Pyodide 9\n\nPyodide's text ©\n".encode()})
        self.wheels = {"num": {"num/a.so": b"\0asm num", "num-1.0.dist-info/METADATA": metadata("Num", "1.0"), "num-1.0.dist-info/licenses/LICENSE.txt": b"num's text\r\n",
                               "num-1.0.dist-info/licenses/num/random/COPYING": b"the text of a part of num\n"},
                       "open-cv": {"cv/cv.so": b"\0asm cv", "cv/data/face.xml": b"<face/>", "cv/data/__init__.py": b"", "open_cv-2.0.dist-info/METADATA": metadata("Open_CV", "2.0"),
                                   "open_cv-2.0.dist-info/LICENSE.txt": b"open-cv's text"}}
        self.depends, self.pyodide = {"num": [], "open-cv": ["num"]}, {name: name.encode() for name in build_reader.PYODIDE if name != "pyodide-lock.json"}
        self.locked = {}  # what Pyodide's own list says otherwise than the download is
        self.packages = [part("Pyodide", "9", *build_reader.PYODIDE), part("LeafPeek", "", "leafpeek.zip", "worker.js"), part("num", "1.0", "num-1.0.whl"), part("open-cv", "2.0", "open_cv-2.0.whl")]

    def written(self):
        """The list, once the downloads are in their folder."""
        files = {"num": ("num-1.0.whl", zipped(self.wheels["num"])), "open-cv": ("open_cv-2.0.whl", zipped(self.wheels["open-cv"]))}
        lock = {"info": {"python": "3.14.2"}, "packages": {"other": {"name": "other"}}}
        lock["packages"] |= {name: {"name": name, "file_name": file, "depends": self.depends[name], "sha256": self.locked.get(name, sha256(data))} for name, (file, data) in files.items()}
        self.published = self.pyodide | {"pyodide-lock.json": json.dumps(lock).encode()} | dict(files.values())
        out = io.BytesIO()
        with tarfile.open(fileobj=out, mode="w:gz") as archive:
            for name, data in (self.pyodide | {"pyodide-lock.json": self.published["pyodide-lock.json"], "console.html": b"not given out"}).items():
                entry = tarfile.TarInfo(f"package/{name}")
                entry.size = len(data)
                archive.addfile(entry, io.BytesIO(data))
        files = {"pyodide": ("pyodide-9.tgz", out.getvalue())} | files
        write(self.downloads, dict(files.values()))
        downloads = [{"name": name, "address": f"https://example.invalid/{file}", "bytes": len(data), "sha256": sha256(data)} for name, (file, data) in files.items()]
        return {"downloads": downloads, "packages": self.packages}

    def make(self, **options):
        return build_reader.make(self.tree, self.names, self.written(), self.downloads, **options)


@pytest.fixture
def made(tmp_path):
    return Made(tmp_path)


def inside(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return {name: archive.read(name) for name in archive.namelist()}


def test_a_version_holds_these_files_and_no_others(made):
    version, files = made.make()
    assert set(files) == {*build_reader.PYODIDE, "num-1.0.whl", "open_cv-2.0.whl", "leafpeek.zip", "worker.js", "packages.json", "licences.txt"}
    assert all(re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z._-]*", name) for name in [version, *files])
    assert re.fullmatch(r"1\.2\.3-[0-9a-f]{12}", version)
    assert json.loads(files["packages.json"]) == made.packages


def test_what_was_downloaded_is_given_out_byte_for_byte_as_published(made):
    _, files = made.make()
    assert {name: data for name, data in files.items() if name not in ("leafpeek.zip", "worker.js", "packages.json", "licences.txt")} == made.published
    assert files["worker.js"] == b"// the reader\n"


def test_leafpeek_is_packed_without_what_a_browser_does_not_need(made):
    assert inside(made.make()[1]["leafpeek.zip"]) == SOURCES


def test_a_developer_s_build_holds_the_development_plugin_and_its_tasks_too(made):
    version, files = made.make(development=True)
    assert inside(files["leafpeek.zip"]) == SOURCES | FOR_DEVELOPERS
    assert version != made.make()[0]


def git(folder, *arguments):
    subprocess.run(["git", "-C", str(folder), *arguments], check=True, capture_output=True, timeout=60)


def test_only_files_that_git_tracks_are_packed_and_as_they_stand_in_the_working_folder(made):
    git(made.tree, "init")
    git(made.tree, "add", "--force", "--", *made.names)
    write(made.tree, {".gitignore": b"*.local.png\n", "leafpeek/a.py": b"a = 2\n"})  # one of the other files is ignored, and one unknown
    names = build_reader.tracked(made.tree)
    assert sorted(names) == sorted(made.names)
    assert build_reader.leafpeek_files(made.tree, names, development=True) == SOURCES | FOR_DEVELOPERS | {"leafpeek/a.py": b"a = 2\n"}


def test_without_git_nothing_is_packed_until_its_list_is_handed_in(made, tmp_path):
    with pytest.raises(build_reader.Stop, match="hand in its list: git ls-files -z leafpeek tasks"):
        build_reader.tracked(made.tree)
    with pytest.raises(build_reader.Stop, match="hand in its list"):
        build_reader.tracked(made.tree, tmp_path / "missing")
    (tmp_path / "list").write_bytes("\0".join([*made.names, ""]).encode())
    assert build_reader.tracked(made.tree, tmp_path / "list") == made.names
    (tmp_path / "list").write_bytes("\n".join(made.names).encode())  # made without -z
    with pytest.raises(build_reader.Stop, match="hand in its list"):
        build_reader.tracked(made.tree, tmp_path / "list")


@pytest.mark.parametrize("name", ["leafpeek/a.py", "leafpeek/look"])
def test_a_link_in_the_place_of_a_tracked_file_or_folder_stops_the_build(made, tmp_path, name):
    private = tmp_path / "private"
    (made.tree / name).rename(private)
    try:
        (made.tree / name).symlink_to(private, target_is_directory=private.is_dir())
    except OSError:
        pytest.skip("this account may not make links")
    with pytest.raises(build_reader.Stop, match=f"{name} is a link"):
        build_reader.leafpeek_files(made.tree, made.names)


def test_a_tracked_file_that_is_not_there_stops_the_build(made):
    (made.tree / "leafpeek/B.py").unlink()
    assert "Git tracks leafpeek/B.py, but it is not in" in stopped(made)


@pytest.mark.parametrize("development", [False, True])
def test_of_the_real_tree_every_tracked_file_is_packed_or_left_out_by_name(development):
    """Of platform/ goes in what belongs to no one system: what stands in it, and no folder of it. Also: no text file in the repository has Windows'
    line ends, which packing would change."""
    listed = subprocess.run(["git", "-C", str(TREE), "ls-files", "-z", "--cached", "leafpeek", "tasks"], capture_output=True, check=True, timeout=60).stdout.decode("utf-8").split("\0")
    out = (*(f"leafpeek/{name}" for name in build_reader.LEFT_OUT), *(() if development else ("leafpeek/devtools/", "tasks/")))
    wanted = {name for name in listed if name and not name.startswith(out) and not re.match("leafpeek/platform/.*/", name)}
    packed = build_reader.leafpeek_files(TREE, build_reader.tracked(TREE), development)
    assert set(packed) == wanted and len(wanted) > 200
    assert not [name for name, data in packed.items() if not name.endswith(".png") and b"\r" in data]


def test_the_made_tree_has_the_same_version_on_every_system(made, tmp_path):
    """The number was worked out on a Mac with Python 3.14. Another one on Windows, or with another Python, means that the same source gives different
    files there. After a change to what is packed or how, write the new number here."""
    # Only what this file writes byte for byte: the made downloads are compressed, so they differ between systems, and the real ones do not.
    files = {"leafpeek.zip": build_reader._zipped(build_reader.leafpeek_files(made.tree, made.names)), "a.json": build_reader._json({"é": [1, 2.5]})}
    assert build_reader.version_of(made.tree, files) == VERSION_OF_THE_MADE_TREE
    write(tmp_path / "windows", SOURCES | NOT_IN | FOR_DEVELOPERS, windows=True)
    again = files | {"leafpeek.zip": build_reader._zipped(build_reader.leafpeek_files(tmp_path / "windows", reversed(made.names)))}
    assert again == files and build_reader.version_of(tmp_path / "windows", dict(reversed(again.items()))) == VERSION_OF_THE_MADE_TREE


def test_any_changed_file_gives_another_version(made):
    before = made.make()[0]
    write(made.tree, {"leafpeek/a.py": b"a = 2\n"})
    after = made.make()[0]
    made.pyodide["pyodide.mjs"] += b" "
    assert len({before, after, made.make()[0]}) == 3


def stopped(made, listed=None):
    with pytest.raises(build_reader.Stop) as stop:
        build_reader.make(made.tree, made.names, listed or made.written(), made.downloads)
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


def test_the_licence_s_text_of_each_part_goes_out_from_its_package_or_from_the_folder_beside_the_tool(made):
    made.packages.append(part("SQLite", "3", "pyodide.asm.wasm", licence="blessing"))
    text = made.make()[1]["licences.txt"].decode("utf-8")
    parts = [("Pyodide 9", "Pyodide's text ©"), ("LeafPeek", "LeafPeek's text"), ("num 1.0", "num's text"), ("num 1.0", "the text of a part of num"), ("open-cv 2.0", "open-cv's text"),
             ("SQLite 3", "In the public domain")]
    places = [(text.index(f"\n{name}\nLicence: "), text.index(said)) for name, said in parts]
    assert places == sorted(places) and all(name < said for name, said in places)
    assert "Source: https://example.invalid/num\n" in text and "\r" not in text


def test_a_part_without_its_licence_s_text_stops_the_build(made):
    made.packages.append(part("inner", "3", "num-1.0.whl"))
    assert "no licence text for inner 3" in stopped(made)
    write(made.tree, {f"{build_reader.LICENCES}/inner.txt": b"inner 3\n\n \n"})
    assert "no licence text for inner 3" in stopped(made)


def test_a_package_that_comes_without_its_licence_s_text_stops_the_build(made):
    del made.wheels["open-cv"]["open_cv-2.0.dist-info/LICENSE.txt"]
    assert "no licence text for open-cv 2.0" in stopped(made)


def test_a_text_that_was_kept_for_another_version_stops_the_build(made):
    made.packages[0]["version"] = "10"
    assert "pyodide.txt is for 'Pyodide 9'" in stopped(made)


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
    write(tmp_path, {f".{TWO}.abc.new/new/half.js": b"", f".{TWO}.def.new/new/half.js": b""})
    os.utime(tmp_path / f".{TWO}.abc.new", (1, 1))  # left long ago by a run that was ended; the other one may be at work
    target = build_reader.put(files | {"b.js": b"b"}, TWO, tmp_path)
    assert {path.name for path in tmp_path.iterdir()} == {TWO, f".{TWO}.def.new", *others}
    assert {path.name: path.read_bytes() for path in target.iterdir()} == files | {"b.js": b"b"}


@pytest.mark.parametrize("damaged", [False, True])
def test_two_runs_at_once_leave_one_whole_version(tmp_path, damaged):
    files = {"packages.json": b"[]", "a.js": b"a"}

    class Meanwhile(dict):
        """The files of the first run. While it writes them, a second run makes the same version from beginning to end."""
        def items(self):
            first, *others = super().items()
            yield first
            build_reader.put(files, ONE, tmp_path)
            yield from others

    if damaged:
        write(tmp_path, {f"{ONE}/packages.json": b"["})
    target = build_reader.put(Meanwhile(files), ONE, tmp_path)
    assert [path.name for path in tmp_path.iterdir()] == [ONE]
    assert {path.name: path.read_bytes() for path in target.iterdir()} == files


def test_a_run_that_finds_the_version_made_in_the_last_moment_takes_it(tmp_path, monkeypatch):
    files, rename, others = {"packages.json": b"[]", "a.js": b"a"}, Path.rename, [None]

    def late(path, to):
        if path.name == "new" and others:
            others.pop()
            build_reader.put(files, ONE, tmp_path)
        return rename(path, to)

    monkeypatch.setattr(Path, "rename", late)
    target = build_reader.put(files, ONE, tmp_path)
    assert not others and [path.name for path in tmp_path.iterdir()] == [ONE]
    assert {path.name: path.read_bytes() for path in target.iterdir()} == files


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


def test_the_real_texts_are_those_of_the_listed_versions():
    """Those beside the tool, for which no download is needed. A part that has none there finds it in its package, which the next test looks at."""
    listed = build_reader.the_list()["packages"]
    texts = build_reader.texts_beside(TREE, listed)
    from_packages = {"numpy", "pyyaml", "opencv-python", "LeafPeek", *build_reader.PASSAGES, *build_reader.COMMENTS}
    without = {package["name"] for package in listed if package["licence"] in build_reader.NO_TEXT}
    assert {name.lower() for name in (*texts, *from_packages, *without)} == {package["name"].lower() for package in listed}
    assert without == {"SQLite", "liblzma (XZ Utils)", "Names and pictures from the game"}
    assert "Mozilla Public License Version 2.0" in texts["Pyodide"] and "PYTHON SOFTWARE FOUNDATION LICENSE VERSION 2" in texts["Python"]
    assert "How to Apply These Terms to Your New Libraries" in texts["FFmpeg"]  # the end of the LGPL's text, which the copy in OpenCV's package lacks


def test_the_real_licences_are_all_in_the_file():
    listed, folder = build_reader.the_list(), build_reader.downloads_folder()
    if build_reader.missing(listed["downloads"], folder):
        pytest.skip(f"the reader's downloads are not in {folder}. To fetch them once (20 MB): python tools/build_reader.py --download-only")
    text = build_reader.make(TREE, build_reader.tracked(TREE), listed, folder)[1]["licences.txt"].decode("utf-8")
    entries = dict(zip([f"{package['name']} {package['version']}" for package in listed["packages"]], text.split(build_reader.LINE)[2::2], strict=True))
    of = {name: next(entry for title, entry in entries.items() if title.startswith(name)) for name in ("numpy", "opencv-python", "OpenCV's files", "FFmpeg", "libwebp", "libtiff", "Protocol", "FlatBuffers", "pyyaml")}
    assert "NumPy Developers" in of["numpy"] and "Kirill Simonov" in of["pyyaml"] and "Olli-Pekka Heinisuo" in of["opencv-python"]
    assert of["OpenCV's files"].count("----- cv2/data/") == 15 and "Intel License Agreement" in of["OpenCV's files"] and "Joseph Howse" in of["OpenCV's files"]
    assert "Version 2.1, February 1999" in of["FFmpeg"]
    assert "Copyright (c) 2010, Google Inc." in of["libwebp"] and "Sam Leffler" in of["libtiff"] and "Copyright 2008 Google Inc." in of["Protocol"] and "END OF TERMS AND CONDITIONS" in of["FlatBuffers"]
    assert len(of["libwebp"]) < 2000  # its own passage, and not the whole list that OpenCV's package holds


def test_the_page_for_the_owner_shows_the_same_downloads_as_the_list():
    page = (TREE / "docs" / "browser-reader.md").read_text(encoding="utf-8")
    shown = re.findall(r"^\| ([a-z-]+)[^|]* \| ([\d.]+) \| (\d+) \| `([0-9a-f]{64})` \|", page, re.MULTILINE)
    listed = build_reader.the_list()
    assert shown == [(download["name"], download["version"], str(download["bytes"]), download["sha256"]) for download in listed["downloads"]]
    parts = {package["name"]: package["version"] for package in listed["packages"]}
    assert f"Python {parts['Python']} |" in page and f"FFmpeg {parts['FFmpeg']} |" in page and f"every part, {len(parts)} with those" in page
