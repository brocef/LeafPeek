"""Makes the files with which a web page runs LeafPeek's reader: Python for the browser, NumPy, OpenCV, PyYAML and LeafPeek itself.

    python tools/build_reader.py                    into build/reader/<version>/
    python tools/build_reader.py --download-only    only fetches what is missing, for the tests that compare browser and desktop

docs/browser-reader.md says what is in them and how to give them out. What is downloaded, and every package in it with its licence, stands in
reader-packages.json beside this file. This needs nothing but Python's standard library and never imports `leafpeek`, so a plain Python can run it.

The same source gives the same bytes on every computer, and so the same version: nothing here is compressed, since each compression library gives
other bytes; and line ends, the order of files, and the times and modes in a zip are fixed."""

from __future__ import annotations

import argparse
import email
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tarfile
import urllib.request
import zipfile
from collections.abc import Callable, Iterable, Mapping
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any

TREE = Path(__file__).resolve().parents[1]
LIST = Path(__file__).with_name("reader-packages.json")
PYODIDE = ("pyodide.asm.mjs", "pyodide.asm.wasm", "pyodide.mjs", "python_stdlib.zip")  # given out as they are
LOCK = "pyodide-lock.json"  # Pyodide's own list of packages, by which it finds and checks them
TEXT = {".css", ".json", ".py", ".svg", ".yaml"}
# Of leafpeek/: what takes pictures or draws on the screen, the commands, the web pages, links that nothing in a browser needs, development aids.
LEFT_OUT = ("platform/mac/", "platform/win/", "tools/", "cli.py", "__main__.py", "host/web/", "tables/meowdb.json", "devtools/")
VERSION = r"[0-9A-Za-z][0-9A-Za-z._-]*-[0-9a-f]{12}"
FILE = re.compile(r"[0-9A-Za-z][0-9A-Za-z._-]*")
LIMIT = 300  # seconds for a server to go on answering


class Stop(Exception):
    """Why no files are made, in words for whoever ran the command."""


def downloads_folder() -> Path:
    """One for all working copies, outside them."""
    return Path(os.environ.get("LEAFPEEK_READER_DOWNLOADS") or Path.home() / ".cache" / "leafpeek-reader-files")


def the_list() -> dict[str, Any]:
    return json.loads(LIST.read_text(encoding="utf-8"))


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _file_name(download: Mapping[str, Any]) -> str:
    return download["address"].rsplit("/", 1)[1]


def _kept(download: Mapping[str, Any], folder: Path) -> bytes | None:
    """The download when it is there and whole. One of another version, or a damaged one, counts as missing."""
    try:
        data = (folder / _file_name(download)).read_bytes()
    except FileNotFoundError:
        return None
    return data if _sha256(data) == download["sha256"] else None


def missing(downloads: Iterable[Mapping[str, Any]], folder: Path) -> list[Mapping[str, Any]]:
    return [download for download in downloads if _kept(download, folder) is None]


def _from_the_internet(address: str, most: int) -> bytes:
    with urllib.request.urlopen(address, timeout=LIMIT) as answer:
        return answer.read(most + 1)


def fetch(downloads: Iterable[Mapping[str, Any]], folder: Path, get: Callable[[str, int], bytes] = _from_the_internet) -> None:
    """Brings what is missing into the folder. Nothing is kept that has another checksum than the list."""
    for download in missing(downloads, folder):
        print(f"downloading {download['address']} ({download['bytes'] / 1e6:.1f} MB)", flush=True)
        try:
            data = get(download["address"], download["bytes"])
        except OSError as error:
            raise Stop(f"{download['address']} could not be downloaded: {error}") from error
        if _sha256(data) != download["sha256"]:
            raise Stop(f"{download['address']} does not have the checksum in {LIST.name}. Nothing of it was kept.")
        folder.mkdir(parents=True, exist_ok=True)
        part = folder / f"{_file_name(download)}.{os.getpid()}.part"
        part.write_bytes(data)
        part.replace(folder / _file_name(download))


def _zipped(files: Mapping[str, bytes]) -> bytes:
    """A zip that depends on nothing but the names and what is in the files."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as archive:
        for name in sorted(files):
            entry = zipfile.ZipInfo(name)  # of 1980-01-01
            entry.create_system, entry.external_attr = 3, 0o644 << 16  # as made on Mac or Linux; else Windows writes its own number
            archive.writestr(entry, files[name])
    return out.getvalue()


def _unzipped(data: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return {entry.filename: archive.read(entry) for entry in archive.infolist() if not entry.is_dir()}


def _source_files(folder: Path, inside: str) -> dict[str, bytes]:
    """The source files under a folder of the tree, by their name in the zip, with the line ends that Git holds. Git on Windows may have written others."""
    found = {}
    for path in folder.rglob("*"):
        name = f"{inside}/{path.relative_to(folder).as_posix()}"
        if path.suffix not in TEXT | {".png"} or name.endswith(".untracked.png") or "/." in name or "__pycache__" in name or not path.is_file():
            continue  # a picture with that ending may show players' names (design section 14.5)
        data = path.read_bytes()
        found[name] = data.replace(b"\r\n", b"\n") if path.suffix in TEXT else data
    return found


def leafpeek_files(tree: Path, development: bool = False) -> dict[str, bytes]:
    """What of LeafPeek goes into leafpeek.zip, by its name there."""
    out = tuple(f"leafpeek/{name}" for name in LEFT_OUT if not (development and name == "devtools/"))
    found = {name: data for name, data in _source_files(tree / "leafpeek", "leafpeek").items() if not name.startswith(out)}
    if development:  # where the Development plugin looks for its tasks: beside leafpeek/
        found |= {name: data for name, data in _source_files(tree / "tasks", "tasks").items() if name.endswith(".yaml")}
    return found


def _packages(lock: Mapping[str, Any], wheels: Iterable[tuple[Mapping[str, Any], bytes]]) -> dict[str, bytes]:
    """The published packages, packed again without compression, and Pyodide's own list cut down to them."""
    files, kept = {}, {}
    for download, data in wheels:
        name, file = download["name"], _file_name(download)
        entry = lock["packages"].get(name, {})
        if (entry.get("file_name"), entry.get("sha256")) != (file, download["sha256"]):
            raise Stop(f"Pyodide's own list has another file or checksum for {name} than {LIST.name}. They must be of one version of Pyodide.")
        left_out = download.get("left-out", "")
        files[file] = _zipped({inside: content for inside, content in _unzipped(data).items() if not fnmatchcase(inside, left_out)})
        kept[name] = entry | {"sha256": _sha256(files[file])}
    for name, entry in kept.items():
        if lost := [other for other in entry["depends"] if other not in kept]:
            raise Stop(f"{name} needs {', '.join(lost)}, which {LIST.name} does not name.")
    files[LOCK] = _json(dict(lock) | {"packages": kept})
    return files


def _json(what: Any) -> bytes:
    return (json.dumps(what, indent=1) + "\n").encode("ascii")


def _check_named(files: Mapping[str, bytes], packages: Iterable[Mapping[str, Any]]) -> None:
    """Every file, and every package that says its name in one, stands in the list, so that no licence is forgotten."""
    named = {(package["name"], package["version"], file) for package in packages for file in package["in"]}
    held = {file for _, _, file in named}
    for file, data in files.items():
        if not FILE.fullmatch(file):
            raise Stop(f"{file!r} cannot be given out: a name may hold only letters, digits, '.', '_' and '-'.")
        if file not in held:
            raise Stop(f"{LIST.name} names no package for {file}.")
        if not zipfile.is_zipfile(io.BytesIO(data)):
            continue
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for inside in archive.namelist():
                if not inside.endswith(".dist-info/METADATA"):
                    continue
                said = email.message_from_bytes(archive.read(inside))
                name, version = said["Name"].lower().replace("_", "-"), said["Version"]
                if (name, version, file) not in named:
                    raise Stop(f"{file} holds the package {name} {version}, which {LIST.name} does not name with its licence.")


def make(tree: Path, listed: Mapping[str, Any], downloads: Path, development: bool = False) -> tuple[str, dict[str, bytes]]:
    """The version, and every file of it by name. Nothing is written, and nothing is fetched."""
    if lost := missing(listed["downloads"], downloads):
        raise Stop(f"{', '.join(_file_name(download) for download in lost)} cannot be found in {downloads}.")
    (pyodide, archive), *wheels = [(download, _kept(download, downloads)) for download in listed["downloads"]]
    with tarfile.open(fileobj=io.BytesIO(archive)) as content:
        files = {name: content.extractfile(f"package/{name}").read() for name in PYODIDE}
        lock = json.loads(content.extractfile(f"package/{LOCK}").read())
    files |= _packages(lock, wheels)
    files["leafpeek.zip"] = _zipped(leafpeek_files(tree, development))
    _check_named(files, listed["packages"])
    files["packages.json"] = _json(listed["packages"])
    return version_of(tree, files), files


def version_of(tree: Path, files: Mapping[str, bytes]) -> str:
    """LeafPeek's version with a checksum of the files, so that an address never changes what it holds."""
    own = re.search(r'^__version__ = "([^"]+)"', (tree / "leafpeek" / "__init__.py").read_text(encoding="utf-8"), re.MULTILINE)
    if own is None:
        raise Stop("leafpeek/__init__.py does not say its version.")
    version = f"{own[1]}-{_sha256(''.join(f'{_sha256(files[name])} {name}\n' for name in sorted(files)).encode())[:12]}"
    if not re.fullmatch(VERSION, version):
        raise Stop(f"{version!r} cannot be part of an address: LeafPeek's version may hold only letters, digits, '.', '_' and '-'.")
    return version


def put(files: Mapping[str, bytes], version: str, folder: Path) -> Path:
    """Makes the folder of this version whole in one step, and then removes the versions that were made here before. Anything else there stays."""
    target, new = folder / version, folder / f".{version}.new"
    folder.mkdir(parents=True, exist_ok=True)
    if not _is_there(target, files):
        shutil.rmtree(new, ignore_errors=True)
        new.mkdir()
        for name, data in files.items():
            (new / name).write_bytes(data)
        if target.exists():
            shutil.rmtree(target)
        new.rename(target)
    for other in folder.iterdir():
        made_here = re.fullmatch(VERSION, other.name) and (other / "packages.json").is_file() or re.fullmatch(rf"\.{VERSION}\.new", other.name)
        if made_here and other != target:
            shutil.rmtree(other)
    return target


def _is_there(target: Path, files: Mapping[str, bytes]) -> bool:
    return target.is_dir() and {path.name for path in target.iterdir()} == set(files) and all((target / name).read_bytes() == data for name, data in files.items())


def main(arguments: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    p.add_argument("--to", type=Path, default=TREE / "build" / "reader", metavar="FOLDER", help="where the version's folder is put (default: build/reader)")
    p.add_argument("--downloads", type=Path, default=downloads_folder(), metavar="FOLDER", help="where the downloads are kept (default: %(default)s)")
    p.add_argument("--development", action="store_true", help="for LeafPeek's developers: the Development plugin and its tasks too")
    p.add_argument("--download-only", action="store_true", help="fetch what is missing, and make nothing")
    args = p.parse_args(arguments)
    listed = the_list()
    try:
        fetch(listed["downloads"], args.downloads)
        if args.download_only:
            print(f"The downloads are in {args.downloads}.")
            return 0
        version, files = make(TREE, listed, args.downloads, args.development)
        target = put(files, version, args.to)
    except Stop as error:
        print(error, file=sys.stderr)
        return 1
    print(f"{target}: {len(files)} files, {sum(map(len, files.values())) / 1e6:.0f} MB. Give them out compressed: docs/browser-reader.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
