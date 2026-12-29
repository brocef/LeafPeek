"""Makes the files with which a web page runs LeafPeek's reader: Python for the browser, NumPy, OpenCV, PyYAML and LeafPeek itself.

    python tools/build_reader.py                    into build/reader/<version>/
    python tools/build_reader.py --download-only    only fetches what is missing, for the tests that compare browser and desktop
    python tools/build_reader.py --rust             the reader in Rust in place of Python's (rust_reader.py): for a page the two are the same

docs/browser-reader.md says what is in them and how to give them out. What is downloaded, and every package in it with its licence, stands in
reader-packages.json beside this file. The licences' texts go out too, in licences.txt. This needs nothing but Python's standard library and never imports `leafpeek`, so a plain Python can run it.

The same source gives the same bytes on every computer, and so the same version; with --rust only on computers with the same compilers, since each builds the program itself and its own
Clang compiles SQLite. What is downloaded is given out byte for byte as it was published.
leafpeek.zip is not compressed, since each compression library gives other bytes; its line ends, the order of its files, their times and modes are fixed.

What is made here is public. So of LeafPeek only files that Git tracks are packed."""

from __future__ import annotations

import argparse
import email
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import urllib.request
import zipfile
from collections.abc import Callable, Iterable, Mapping
from contextlib import suppress
from pathlib import Path, PurePosixPath
from typing import Any

TREE = Path(__file__).resolve().parents[1]
LIST = Path(__file__).with_name("reader-packages.json")
WORKER = "web/library/reader/worker.js"  # the reader itself, built and committed (`npm run build:reader`)
LOCK = "pyodide-lock.json"  # Pyodide's own list of packages, by which it finds and checks them
PYODIDE = (LOCK, "pyodide.asm.mjs", "pyodide.asm.wasm", "pyodide.mjs", "python_stdlib.zip")
TEXT = {".css", ".json", ".py", ".svg", ".yaml"}
# Of leafpeek/: the commands and the web pages.
LEFT_OUT = ("tools/", "cli.py", "__main__.py", "host/web/")  # and devtools/, but for --development
# Of leafpeek/platform/ these alone. The rest takes pictures of the screen or draws on it, also in a file that is new there.
OF_PLATFORM = ("__init__.py", "base.py", "posix.py")
VERSION = r"[0-9A-Za-z][0-9A-Za-z._-]*-[0-9a-f]{12}"
FILE = re.compile(r"[0-9A-Za-z][0-9A-Za-z._-]*")
LICENCES = "tools/reader-licences"  # the texts that no package holds. The first line of each file names the part and its version, as the list does
NO_TEXT = {"blessing": "In the public domain, so there is no licence.", "LicenseRef-public-domain": "In the public domain, so there is no licence.",
           "Nexon's; not under a free licence": "No licence covers them."}
# These have their text in LICENSE-3RD-PARTY.txt of OpenCV's package, in the passage that begins so. FFmpeg's there lacks the end, so it is in the folder.
PASSAGES = {"libwebp": "libwebp and libwebpmux are", "libtiff": "TIFF library is", "Protocol Buffers": "Protobuf library is", "FlatBuffers": "Flatbuffers library is"}
COMMENTS = {"OpenCV's files for finding faces and number plates": "cv2/data/"}  # in the comment with which each file of this folder begins
LINE = "#" * 78
LIMIT = 300  # seconds for a server to go on answering
DAY = 86400  # seconds; no run takes as long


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


def tracked(tree: Path, handed: Path | None = None) -> list[str]:
    """The files of leafpeek/ and tasks/ that Git tracks, by their path in the tree. Whatever else lies there may be private. `handed` is a file with
    this list, for a place without Git."""
    try:
        said = handed.read_bytes() if handed else subprocess.run(["git", "ls-files", "-z", "leafpeek", "tasks"], cwd=tree, stdout=subprocess.PIPE, check=True).stdout
        names = said.decode("utf-8").split("\0")
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        names, why = [], f" ({error})"
    else:
        why = ""
    if "leafpeek/__init__.py" not in names:
        raise Stop(f"{handed or f'Git in {tree}'} does not say which files of LeafPeek Git tracks{why}. Only those are packed. "
                   "Where there is no Git, hand in its list: git ls-files -z leafpeek tasks > FILE in the clone, and then --tracked FILE here.")
    return [name for name in names if name]


def _goes_in(name: str, development: bool) -> bool:
    if PurePosixPath(name).suffix not in TEXT | {".png"} or name.endswith(".untracked.png") or "/." in name:
        return False  # a picture with that ending may show players' names (design section 14.5)
    folder, _, inside = name.partition("/")
    if folder == "tasks" or inside.startswith("devtools/"):  # the Development plugin looks for its tasks beside leafpeek/
        return development and (folder == "leafpeek" or name.endswith(".yaml"))
    if inside.startswith("platform/"):
        return inside.removeprefix("platform/") in OF_PLATFORM
    return folder == "leafpeek" and not inside.startswith(LEFT_OUT)


def leafpeek_files(tree: Path, names: Iterable[str], development: bool = False) -> dict[str, bytes]:
    """What of these files goes into leafpeek.zip, as it stands in the working folder, with the line ends that Git holds. Git on Windows may have written others."""
    found = {}
    for name in names:
        if not _goes_in(name, development):
            continue
        if link := next((part for part in (name, *map(str, PurePosixPath(name).parents[:-1])) if (tree / part).is_symlink()), None):
            raise Stop(f"{link} is a link to another place, and what lies there may be private. Only files that lie in {tree} themselves are packed.")
        try:
            data = (tree / name).read_bytes()
        except FileNotFoundError:
            raise Stop(f"Git tracks {name}, but it is not in {tree}. Whoever deleted or renamed it tells Git so with git add.") from None
        found[name] = data.replace(b"\r\n", b"\n") if PurePosixPath(name).suffix in TEXT else data
    return found


def _check_packages(lock: Mapping[str, Any], packages: Iterable[Mapping[str, Any]]) -> None:
    """Pyodide loads packages by its own list. That must name the same files as ours, and need nothing that is not given out."""
    names = {download["name"] for download in packages}
    for download in packages:
        name, entry = download["name"], lock["packages"].get(download["name"], {})
        if (entry.get("file_name"), entry.get("sha256")) != (_file_name(download), download["sha256"]):
            raise Stop(f"Pyodide's own list has another file or checksum for {name} than {LIST.name}. They must be of one version of Pyodide.")
        if lost := [other for other in entry["depends"] if other not in names]:
            raise Stop(f"{name} needs {', '.join(lost)}, which {LIST.name} does not name.")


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


def _text(data: bytes) -> str:
    return data.decode("utf-8").replace("\r\n", "\n").strip("\n")


def texts_beside(tree: Path, packages: Iterable[Mapping[str, Any]]) -> dict[str, str]:
    """The texts in the folder beside this file, by the part's name. One for another version than the list has may be out of date, and stops the command."""
    parts, found = {f"{package['name']} {package['version']}".strip(): package["name"] for package in packages}, {}
    for file in sorted((tree / LICENCES).glob("*.txt")):
        title, _, text = _text(file.read_bytes()).partition("\n")
        if title not in parts:
            raise Stop(f"{LICENCES}/{file.name} is for {title!r}, which {LIST.name} does not name. Bring the text of the version that it names.")
        found[parts[title]] = text.strip("\n")
    return found


def _texts_inside(name: str, wheel: zipfile.ZipFile) -> dict[str, str]:
    """The texts that this package holds for this part, by the name of their file."""
    if name in COMMENTS:
        begins = {file: re.match(rb"\s*<\?xml[^>]*\?>\s*<!--(.*?)-->", wheel.read(file), re.DOTALL) for file in wheel.namelist() if file.startswith(COMMENTS[name])}
        return {file: _text(begin[1]) for file, begin in begins.items() if begin}
    licences = {file: _text(wheel.read(file)) for file in wheel.namelist() if re.search(r"\.dist-info/.*(licen[cs]e|copying|notice)", file, re.IGNORECASE)}
    if name in PASSAGES:
        return {file: passage.strip("\n") for file, text in licences.items() for passage in re.split(r"(?m)^-{78}\n", text) if passage.startswith(PASSAGES[name])}
    own = {email.message_from_bytes(wheel.read(file))["Name"].lower().replace("_", "-") for file in wheel.namelist() if file.endswith(".dist-info/METADATA")}
    return licences if name in own else {}


def licence_texts(tree: Path, packages: Iterable[Mapping[str, Any]], files: Mapping[str, bytes]) -> bytes:
    """One text file with every part of the list and the text of its licence. A part without one stops the command."""
    packages = list(packages)
    beside = texts_beside(tree, packages) | {"LeafPeek": _text((tree / "LICENSE").read_bytes())}
    out = ["The parts of LeafPeek's reader for a browser, each with its licence. packages.json, beside this file, says in which file each part is.\n"]
    for package in packages:
        name, title = package["name"], f"{package['name']} {package['version']}".strip()
        texts = [beside.get(name) or NO_TEXT.get(package["licence"], "")]
        for file in package["in"]:
            if file.endswith(".whl"):
                with zipfile.ZipFile(io.BytesIO(files[file])) as wheel:
                    texts += [f"----- {inside} -----\n\n{text}" for inside, text in _texts_inside(name, wheel).items() if text.strip()]
        if not any(text.strip() for text in texts):
            raise Stop(f"There is no licence text for {title}, neither in its package nor in {LICENCES}.")
        facts = [f"{what}: {package[key]}" for what, key in (("Licence", "licence"), ("Source", "source"), ("How it was built", "recipe"), ("Note", "note")) if key in package]
        out.append("\n".join([LINE, title, *facts, LINE, "", *(f"{text}\n" for text in texts if text.strip())]))
    return "\n".join(out).encode("utf-8")


def make(tree: Path, names: Iterable[str], listed: Mapping[str, Any], downloads: Path, development: bool = False) -> tuple[str, dict[str, bytes]]:
    """The version, and every file of it by name. `names` are the files that `tracked` gives. Nothing is written, and nothing is fetched."""
    if lost := missing(listed["downloads"], downloads):
        raise Stop(f"{', '.join(_file_name(download) for download in lost)} cannot be found in {downloads}.")
    archive, *wheels = [_kept(download, downloads) for download in listed["downloads"]]
    packages = listed["downloads"][1:]
    with tarfile.open(fileobj=io.BytesIO(archive)) as content:
        files = {name: content.extractfile(f"package/{name}").read() for name in PYODIDE}
    _check_packages(json.loads(files[LOCK]), packages)
    files |= {_file_name(download): data for download, data in zip(packages, wheels, strict=True)}
    files["leafpeek.zip"] = _zipped(leafpeek_files(tree, names, development))
    files["worker.js"] = (tree / WORKER).read_bytes().replace(b"\r\n", b"\n")
    _check_named(files, listed["packages"])
    files["packages.json"], files["licences.txt"] = _json(listed["packages"]), licence_texts(tree, listed["packages"], files)
    return version_of(tree, files), files


def version_of(tree: Path, files: Mapping[str, bytes], where: str = "leafpeek/__init__.py", line: str = r'^__version__ = "([^"]+)"') -> str:
    """LeafPeek's version with a checksum of the files, so that an address never changes what it holds. `where` and `line` say which file has it."""
    own = re.search(line, (tree / where).read_text(encoding="utf-8"), re.MULTILINE)
    if own is None:
        raise Stop(f"{where} does not say its version.")
    version = f"{own[1]}-{_sha256(''.join(f'{_sha256(files[name])} {name}\n' for name in sorted(files)).encode())[:12]}"
    if not re.fullmatch(VERSION, version):
        raise Stop(f"{version!r} cannot be part of an address: LeafPeek's version may hold only letters, digits, '.', '_' and '-'.")
    return version


def put(files: Mapping[str, bytes], version: str, folder: Path) -> Path:
    """Makes the folder of this version whole in one step, and then removes the versions that were made here before. Anything else there stays.
    Several runs may do this at once: each works in a folder of its own."""
    target = folder / version
    folder.mkdir(parents=True, exist_ok=True)
    if not _is_there(target, files):
        with tempfile.TemporaryDirectory(prefix=f".{version}.", suffix=".new", dir=folder) as own:
            new = Path(own) / "new"
            new.mkdir()
            for name, data in files.items():
                (new / name).write_bytes(data)
            with suppress(FileNotFoundError):
                target.rename(Path(own) / "damaged")
            try:
                new.rename(target)
            except OSError:  # another run was quicker
                if not _is_there(target, files):
                    raise
    for other in folder.iterdir():
        made_here = re.fullmatch(VERSION, other.name) and (other / "packages.json").is_file()
        with suppress(FileNotFoundError):  # another run removed it
            if made_here and other != target or re.fullmatch(rf"\.{VERSION}\..+\.new", other.name) and time.time() - other.stat().st_mtime > DAY:  # its run was ended
                shutil.rmtree(other)
    return target


def _is_there(target: Path, files: Mapping[str, bytes]) -> bool:
    return target.is_dir() and {path.name for path in target.iterdir()} == set(files) and all((target / name).read_bytes() == data for name, data in files.items())


def main(arguments: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    p.add_argument("--to", type=Path, default=TREE / "build" / "reader", metavar="FOLDER", help="where the version's folder is put (default: build/reader)")
    p.add_argument("--downloads", type=Path, default=downloads_folder(), metavar="FOLDER", help="where the downloads are kept (default: %(default)s)")
    p.add_argument("--tracked", type=Path, metavar="FILE", help="where there is no Git: a file that holds what `git ls-files -z leafpeek tasks` gives")
    p.add_argument("--development", action="store_true", help="for LeafPeek's developers: the Development plugin and its tasks too")
    p.add_argument("--download-only", action="store_true", help="fetch what is missing, and make nothing")
    p.add_argument("--rust", action="store_true", help="the reader in Rust, which is built here with cargo and needs no downloads")
    args = p.parse_args(arguments)
    if args.rust and (args.development or args.download_only or args.tracked):
        p.error("--rust knows none of the other options but --to")
    listed = the_list()
    try:
        if args.rust:
            sys.modules.setdefault("build_reader", sys.modules[__name__])  # rust_reader raises this very `Stop`, also when this file is the program
            import rust_reader

            version, files = rust_reader.make(TREE, listed)
            target = put(files, version, args.to)
            print(f"{target}: {len(files)} files, {sum(map(len, files.values())) / 1e6:.1f} MB. How to give them out: docs/browser-reader.md.")
            return 0
        fetch(listed["downloads"], args.downloads)
        if args.download_only:
            print(f"The downloads are in {args.downloads}.")
            return 0
        version, files = make(TREE, tracked(TREE, args.tracked), listed, args.downloads, args.development)
        target = put(files, version, args.to)
    except Stop as error:
        print(error, file=sys.stderr)
        return 1
    print(f"{target}: {len(files)} files, {sum(map(len, files.values())) / 1e6:.0f} MB. How to give them out: docs/browser-reader.md.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
