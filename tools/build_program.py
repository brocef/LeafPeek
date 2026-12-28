"""Builds what is given out of LeafPeek in Rust for the computer that this runs on, and says what it built.

    python tools/build_program.py                    the program for this system, into build/release/<version>/
    python tools/build_program.py --browser          the files for web pages too; needs a Clang that makes WebAssembly, as on a Mac
    python tools/build_program.py --sums FOLDER      only writes SHA256SUMS.txt anew, once the other computer's files lie in that folder too

It builds from a fresh copy of the commit that is checked out, so nothing gets in that Git does not hold. In each zip lie the program, a file to
double-click and LICENCES.txt. No built file may tell who built it or where: each is searched for this computer's folders and the user's name.
Nothing is published here. docs/work/2026-12-27-build-and-give-out-leafpeek-as-single-programs/spec/spec.md says why it is so.

In Rust later: a command of leafpeek-dev, together with build_reader.py and rust_reader.py, whose parts it uses."""

from __future__ import annotations

import argparse
import getpass
import hashlib
import io
import json
import os
import platform
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from collections.abc import Iterable, Mapping
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

import build_reader
import rust_reader
from build_reader import Stop

TREE = Path(__file__).resolve().parents[1]
NEEDED = ("LICENSE", "docs/brand", "leafpeek", "package-lock.json", "rust", "tools", "web/library", "web/local-app/package.json")  # of the repository. Its longest paths, which Windows refuses, are elsewhere
SYSTEMS = {("Darwin", "arm64"): "mac-arm64", ("Windows", "AMD64"): "windows-x64"}  # what is given out, by the names that Python has for a computer
OLDEST_MAC = "14.0"  # the first with SCScreenshotManager, by which rust/mac takes its pictures
SUMS = "SHA256SUMS.txt"
LICENCES = "LICENCES.txt"
IN_THE_PAGE = ("react", "react-dom", "scheduler")  # the packages from outside in the web page that is in the program
REACT_S = "https://github.com/facebook/react"


def git(tree: Path, *words: str) -> bytes:
    # A Windows computer may be set to other line ends, which `git archive` would write too
    done = subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "core.eol=lf", *words], cwd=tree, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if done.returncode:
        raise Stop(f"git {words[0]} failed:\n{done.stderr.decode('utf-8', 'replace').strip()}")
    return done.stdout


def copy_of(tree: Path, commit: str, folder: Path) -> Path:
    """The files of this commit that the build needs, in a new folder."""
    with tarfile.open(fileobj=io.BytesIO(git(tree, "archive", "--format=tar", commit, "--", *NEEDED))) as archive:
        archive.extractall(folder, filter="data")
    return folder


def telling(home: Path, user: str, folders: Iterable[Path]) -> list[tuple[str, re.Pattern[bytes]]]:
    """What would tell somebody of this computer, each with how it looks in a file: with either slash, once or twice, in UTF-8 and in Windows' UTF-16."""
    found = []
    for folder in dict.fromkeys([home, home.resolve(), *folders, *(folder.resolve() for folder in folders)]):
        parts = [part for part in re.split(r"[\\/]+", str(folder)) if part]
        for coding, slash in (("utf-8", rb"[\\/]{1,2}"), ("utf-16-le", rb"(?:[\\/]\0){1,2}")):
            found.append((f"the folder {folder}", re.compile(slash.join(re.escape(part.encode(coding)) for part in parts), re.IGNORECASE)))
    # Alone, as in a folder's name, and not within another word
    name = re.escape(user.encode("utf-8"))
    found.append((f"the user name {user}", re.compile(rb"(?<![A-Za-z0-9])" + name + rb"(?![A-Za-z0-9])")))
    found.append((f"the user name {user}", re.compile(rb"(?<![A-Za-z0-9]\0)" + re.escape(user.encode("utf-16-le")) + rb"(?![A-Za-z0-9]\0)")))
    return found


def check(name: str, data: bytes, tells: Iterable[tuple[str, re.Pattern[bytes]]]) -> None:
    for what, looks in tells:
        if found := looks.search(data):
            around = data[max(0, found.start() - 40):found.end() + 80].decode("utf-8", "replace")
            raise Stop(f"{name} would tell everybody of {what} on this computer: {around!r}")


def _resource(kind: int, number: int, data: bytes) -> bytes:
    """One entry of a .res file, which Microsoft's linker takes: https://learn.microsoft.com/en-us/windows/win32/menurc/resourceheader."""
    return struct.pack("<IIHHHHIHHII", len(data), 32, 0xFFFF, kind, 0xFFFF, number, 0, 0x30, 0x409 if kind else 0, 0, 0) + data + bytes(-len(data) % 4)


def _named(key: str, value: bytes, words: int, text: bool, inside: bytes = b"") -> bytes:
    """A block of a version's information: https://learn.microsoft.com/en-us/windows/win32/menurc/versioninfo. Each part begins at a whole 4 bytes."""
    head = key.encode("utf-16-le") + b"\0\0"
    head += bytes(-(6 + len(head)) % 4)
    if inside:
        value += bytes(-len(value) % 4)
    return struct.pack("<HHH", 6 + len(head) + len(value) + len(inside), words, text) + head + value + inside


def shown_by_windows(icon: bytes, version: str) -> bytes:
    """What Windows shows of the program: its icon, name and version. Virus scanners look at them too."""
    numbers = [int(part) for part in re.findall(r"\d+", version.partition("-")[0])] + [0] * 4
    high, low = numbers[0] << 16 | numbers[1], numbers[2] << 16 | numbers[3]
    fixed = struct.pack("<13I", 0xFEEF04BD, 0x10000, high, low, high, low, 0x3F, 0, 0x40004, 1, 0, 0, 0)
    texts = {"FileDescription": "LeafPeek", "FileVersion": version, "InternalName": "leafpeek", "LegalCopyright": "MIT licence, see LICENCES.txt", "OriginalFilename": "leafpeek.exe",
             "ProductName": "LeafPeek", "ProductVersion": version}
    lines = b""
    for key, text in texts.items():
        line = _named(key, text.encode("utf-16-le") + b"\0\0", len(text) + 1, True)
        lines += line + bytes(-len(line) % 4)
    strings = _named("StringFileInfo", b"", 0, True, _named("040904B0", b"", 0, True, lines))
    languages = _named("VarFileInfo", b"", 0, True, _named("Translation", struct.pack("<HH", 0x409, 0x4B0), 4, False))
    information = _named("VS_VERSION_INFO", fixed, len(fixed), False, strings + bytes(-len(strings) % 4) + languages)
    sizes = struct.pack("<HHH", 0, 1, 1) + struct.pack("<BBBBHHIH", 0, 0, 0, 0, 1, 32, len(icon), 1)  # 0 means 256 pixels
    return _resource(0, 0, b"") + _resource(3, 1, icon) + _resource(14, 1, sizes) + _resource(16, 1, information)


def program(copy: Path, target: str, jobs: int | None) -> bytes:
    """The program `leafpeek`, built with the profile `release`, without the names of its functions."""
    flags = rust_reader.without_folders(copy)
    if "windows" in target:
        # Microsoft's C library goes into the program, since not every computer has it; and the file for debuggers is named without its folder
        shown = copy / "shown.res"
        shown.write_bytes(shown_by_windows((copy / "docs" / "brand" / "leafpeek-icon-256.png").read_bytes(), version_of(copy)))
        flags += ["-Ctarget-feature=+crt-static", "-Clink-arg=/PDBALTPATH:%_PDB%", f"-Clink-arg={shown}"]
    said = rust_reader._asked(copy, "cargo", "build", "--release", "--locked", "--quiet", "--message-format=json", "-p", "leafpeek", *(["--jobs", str(jobs)] if jobs else []),
                              "--config", f"target.{target}.rustflags={json.dumps(flags)}", "--config", 'profile.release.strip="symbols"',
                              more={"MACOSX_DEPLOYMENT_TARGET": OLDEST_MAC, "CARGO_TARGET_DIR": str(copy / "rust" / "target")})
    made = [line["executable"] for line in map(json.loads, filter(None, said.splitlines())) if line.get("executable") and line["target"]["name"] == "leafpeek"]
    if not made:
        raise Stop("cargo did not say where it put the program.")
    data = Path(made[-1]).read_bytes()
    if b"vcruntime140" in data.lower():
        raise Stop("The program needs VCRUNTIME140.dll, which not every computer has.")
    return data


def page_s(copy: Path) -> list[tuple[dict[str, str], str]]:
    """The packages from outside in the web page that the program holds. A new one stops the build until somebody has added its licence."""
    asked = [json.loads((copy / "web" / name / "package.json").read_text(encoding="utf-8")) for name in ("library", "local-app")]
    names = {name for package in asked for kind in ("dependencies", "peerDependencies") for name in package.get(kind, {}) if not name.startswith("@leafpeek/")}
    locked = json.loads((copy / "package-lock.json").read_text(encoding="utf-8"))["packages"]
    for name in IN_THE_PAGE:
        names |= set(locked[f"node_modules/{name}"].get("dependencies", {}))
    if new := sorted(names - set(IN_THE_PAGE)):
        raise Stop(f"The web page holds {', '.join(new)}, whose licence tools/build_program.py does not know.")
    text = build_reader._text((copy / rust_reader.PARTS / "licence-react.txt").read_bytes())
    return [({"name": name, "version": locked[f"node_modules/{name}"]["version"], "licence": "MIT", "source": REACT_S, "note": "In the web page inside the program."}, text) for name in IN_THE_PAGE]


def licences(copy: Path, target: str) -> bytes:
    listed = json.loads((copy / "tools" / "reader-packages.json").read_text(encoding="utf-8"))
    parts = rust_reader.parts_of(copy, listed, rust_reader.crates(copy, ("leafpeek",), target))
    parts[0][0]["version"] = version_of(copy)
    return rust_reader.written("The parts of the program LeafPeek, each with its licence.\n", [*parts, *page_s(copy)])


def version_of(copy: Path) -> str:
    known = json.loads(rust_reader._asked(copy, "cargo", "metadata", "--locked", "--no-deps", "--format-version", "1"))["packages"]
    return next(package["version"] for package in known if package["name"] == "leafpeek")


def zipped(folder: str, files: Mapping[str, tuple[bytes, bool]], commit: str, when: datetime) -> bytes:
    """A zip with one folder in it. Each file is given with whether it can be started. The same files give the same bytes on one computer."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        archive.comment = commit.encode("ascii")  # so that `sums` can see that the files belong together
        for name, (data, starts) in files.items():
            entry = zipfile.ZipInfo(str(PurePosixPath(folder, name)), when.timetuple()[:6])
            entry.compress_type, entry.create_system, entry.external_attr = zipfile.ZIP_DEFLATED, 3, (0o100755 if starts else 0o100644) << 16
            archive.writestr(entry, data)
    return out.getvalue()


def start_file(copy: Path, system: str) -> tuple[str, bytes]:
    """The file to double-click. Windows' own needs Windows' line ends."""
    name = "Start LeafPeek.cmd" if system.startswith("windows") else "Start LeafPeek.command"
    data = (copy / rust_reader.PARTS / name).read_bytes().replace(b"\r\n", b"\n")
    return name, data.replace(b"\n", b"\r\n") if name.endswith(".cmd") else data


def says_its_version(data: bytes, name: str, version: str) -> None:
    """Starts the program once, alone in an empty folder, for its version. It reads and writes nothing else then."""
    with tempfile.TemporaryDirectory(prefix="leafpeek-try-") as folder:
        file = Path(folder) / name
        file.write_bytes(data)
        file.chmod(0o755)
        kept = {name: value for name, value in os.environ.items() if name.upper() == "SYSTEMROOT"}  # without which Windows starts little
        done = subprocess.run([file, "--version"], cwd=folder, env=kept | {"HOME": folder, "USERPROFILE": folder}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
        said = done.stdout.decode("utf-8", "replace").strip()
        if done.returncode or version not in said.split():
            raise Stop(f"The program was built, but `{name} --version` says {said!r} and not {version}.")


def browser(copy: Path, work: Path) -> tuple[str, dict[str, bytes]]:
    """The files for web pages: their version, and each by name."""
    done = subprocess.run([sys.executable, str(copy / "tools" / "build_reader.py"), "--rust", "--to", str(work / "reader")], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if done.returncode:
        raise Stop(f"The files for web pages were not built:\n{done.stderr.decode('utf-8', 'replace').strip()}")
    [folder] = (work / "reader").iterdir()
    return folder.name, {file.name: file.read_bytes() for file in sorted(folder.iterdir())}


def sums(folder: Path) -> list[Path]:
    """Writes the checksums of the zips in this folder, in the form that `shasum -c` reads, and gives the zips."""
    files = sorted(folder.glob("leafpeek-*.zip"))
    if not files:
        raise Stop(f"There is no file of LeafPeek's in {folder}.")
    commits = {}
    for file in files:
        with zipfile.ZipFile(file) as archive:
            commits[file.name] = archive.comment.decode("ascii", "replace")
    if len(set(commits.values())) > 1:
        raise Stop("These files were built from different commits: " + ", ".join(f"{name} from {commit[:12] or 'an unknown one'}" for name, commit in commits.items()))
    lines = "".join(f"{hashlib.sha256(file.read_bytes()).hexdigest()}  {file.name}\n" for file in files)
    (folder / SUMS).write_bytes(lines.encode("ascii"))
    return files


def told(folder: Path, files: Iterable[Path]) -> None:
    for file in files:
        data = file.read_bytes()
        print(f"{file.name}  {len(data) / 1e6:.1f} MB  sha256 {hashlib.sha256(data).hexdigest()}")
        with zipfile.ZipFile(file) as archive:
            for entry in archive.infolist():
                print(f"    {entry.filename}  {entry.file_size:,} bytes")
    print(f"All of it, with {SUMS}, is in {folder}. Nothing was published.")


def build(tree: Path, to: Path, with_browser: bool, work_in: Path | None, jobs: int | None) -> tuple[Path, list[Path]]:
    system = SYSTEMS.get((platform.system(), platform.machine()))
    if system is None:
        raise Stop(f"LeafPeek is given out for {' and '.join(SYSTEMS.values())}, and this computer is {platform.system()} {platform.machine()}.")
    commit = git(tree, "rev-parse", "HEAD").decode("ascii").strip()
    when = datetime.fromtimestamp(int(git(tree, "show", "-s", "--format=%ct", commit)), UTC)
    if git(tree, "status", "--porcelain"):
        print("There are changes here that are not committed. They are not in what is built.", flush=True)
    work = Path(tempfile.mkdtemp(prefix="leafpeek-", dir=work_in))
    try:
        copy = copy_of(tree, commit, work / "copy")
        compiler = rust_reader._asked(copy, "rustc", "-vV")
        target = re.search(r"^host: (\S+)", compiler, re.MULTILINE)[1]
        version = version_of(copy)
        print(f"LeafPeek {version} for {system}, from commit {commit}, with {compiler.splitlines()[0]}. This takes several minutes.", flush=True)
        name = "leafpeek.exe" if system.startswith("windows") else "leafpeek"
        data = program(copy, target, jobs)
        start, starts = start_file(copy, system)
        files = {name: (data, True), start: (starts, True), LICENCES: (licences(copy, target), False)}
        whole = {f"leafpeek-{version}-{system}": (f"leafpeek-{version}-{system}", files)}
        if with_browser:
            inside, others = browser(copy, work)
            whole[f"leafpeek-{version}-browser"] = (inside, {name: (data, False) for name, data in others.items()})
        tells = telling(Path.home(), getpass.getuser(), [tree, work])
        for _, held in whole.values():
            for file, (content, _) in held.items():
                # Licences name their authors, one of whom may be called as this computer's user
                check(file, content, [(what, looks) for what, looks in tells if not (file.lower() in ("licences.txt", "packages.json") and what.startswith("the user name"))])
        says_its_version(data, name, version)
        folder = to / version
        folder.mkdir(parents=True, exist_ok=True)
        for old in (f"leafpeek-{version}-{system}.zip", f"leafpeek-{version}-browser.zip"):
            (folder / old).unlink(missing_ok=True)  # made here before, perhaps from another commit
        for file, (inside, held) in whole.items():
            (folder / f"{file}.zip").write_bytes(zipped(inside, held, commit, when))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return folder, sums(folder)


def main(arguments: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    p.add_argument("--to", type=Path, default=TREE / "build" / "release", metavar="FOLDER", help="where the version's folder is put (default: build/release)")
    p.add_argument("--browser", action="store_true", help="the files for web pages too")
    p.add_argument("--work", type=Path, metavar="FOLDER", help="where the copy is built, about 2 GB (default: the system's folder for temporary files). On Windows a short path")
    p.add_argument("--jobs", type=int, metavar="N", help="how many things cargo does at once")
    p.add_argument("--sums", type=Path, metavar="FOLDER", help="builds nothing: writes the checksums of the files in this folder")
    args = p.parse_args(arguments)
    try:
        folder, files = (args.sums, sums(args.sums)) if args.sums else build(TREE, args.to, args.browser, args.work, args.jobs)
    except Stop as error:
        print(error, file=sys.stderr)
        return 1
    told(folder, files)
    return 0


if __name__ == "__main__":
    sys.exit(main())
