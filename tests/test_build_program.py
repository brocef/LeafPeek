"""tools/build_program.py: what is given out of LeafPeek in Rust. The whole build takes several minutes, so it is not run here; what it makes, it checks
itself with the functions tested here. One small program is built for real, to see that rustc leaves no folder in it."""

from __future__ import annotations

import getpass
import hashlib
import shutil
import stat
import struct
import subprocess
import sys
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import pytest

TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE / "tools"))

import build_program  # noqa: E402
import rust_reader  # noqa: E402
from build_reader import Stop  # noqa: E402

DAY = datetime(2027, 1, 2, 3, 4, 6, tzinfo=UTC)
TELLS = build_program.telling(Path("/Users/ada"), "ada", [Path("/tmp/leafpeek-x1")])


@pytest.mark.parametrize("data", [
    b"\0/Users/ada/.cargo/registry\0", b"C:\\Users\\ada\\x".replace(b"C:", b""), b"\\\\Users\\\\ada\\\\x", "/Users/ada/x".encode("utf-16-le"), b"/tmp/leafpeek-x1/copy/rust",
    b"by ada.", "\\ada\\".encode("utf-16-le"),
])
def test_a_file_that_tells_who_built_it_is_refused(data):
    with pytest.raises(Stop, match="would tell everybody"):
        build_program.check("leafpeek", b"\1\2" + data + b"\3", TELLS)


@pytest.mark.parametrize("data", [b"packages/png-0.18.1/src/lib.rs", b"Canada adapter", "Canada".encode("utf-16-le"), b"/Users/bob", b""])
def test_other_words_are_no_offence(data):
    build_program.check("leafpeek", data, TELLS)


@pytest.mark.skipif(shutil.which("cargo") is None and not (Path.home() / ".cargo/bin/cargo").is_file(), reason="Rust is not on this computer")
def test_a_built_program_names_no_folder_and_a_panic_still_names_its_place(tmp_path):
    """As the packages in rust/ are built: from the folder `rust`, with a file made while building."""
    package = tmp_path / "copy" / "rust" / "small"
    (package / "src").mkdir(parents=True)
    shutil.copy(TREE / "rust" / "rust-toolchain.toml", package.parent)
    (package.parent / "Cargo.toml").write_text('[workspace]\nmembers = ["small"]\nresolver = "3"\n', encoding="utf-8")
    (package / "Cargo.toml").write_text('[package]\nname = "small"\nversion = "1.0.0"\nedition = "2024"\n', encoding="utf-8")
    (package / "build.rs").write_text(
        'fn main() { std::fs::write(std::path::Path::new(&std::env::var("OUT_DIR").unwrap()).join("made.rs"), "pub fn made(n: usize) -> u8 { [1, 2][n] }").unwrap(); }', encoding="utf-8")
    (package / "src" / "main.rs").write_text(
        'include!(concat!(env!("OUT_DIR"), "/made.rs"));\nfn main() {\n    let n = std::env::args().count();\n    if n > 5 { println!("{}", made(n)); }\n    panic!("on purpose");\n}\n', encoding="utf-8")
    copy, target = tmp_path / "copy", package.parent / "target"
    tells = build_program.telling(Path.home(), getpass.getuser(), [tmp_path])
    built = {}
    for flags in ([], rust_reader.without_folders(copy)):
        configured = ["--config", f"build.rustflags={flags}"] if flags else []
        rust_reader._asked(copy, "cargo", "build", "--offline", "--quiet", "--release", *configured, more={"CARGO_TARGET_DIR": str(target)})
        file = next(path for path in (target / "release").iterdir() if path.name in ("small", "small.exe"))
        built[bool(flags)] = file.read_bytes()
    with pytest.raises(Stop, match="would tell"):
        build_program.check("small", built[False], tells)  # else this test would prove nothing
    build_program.check("small", built[True], tells)
    said = subprocess.run([file], stderr=subprocess.PIPE, encoding="utf-8").stderr
    assert f"small{'\\' if sys.platform == 'win32' else '/'}src{'\\' if sys.platform == 'win32' else '/'}main.rs:5" in said


def a_repository(folder):
    def git(*words):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *words], cwd=folder, check=True, stdout=subprocess.DEVNULL)

    for name in build_program.NEEDED:
        path = folder / name if "." in name or name == "LICENSE" else folder / name / "file.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"committed\n")
    git("init", "-q")
    git("add", ".")
    git("commit", "-qm", "one")
    return folder


def test_the_copy_holds_the_commit_alone(tmp_path):
    tree = a_repository(tmp_path / "tree")
    (tree / "rust" / "file.txt").write_bytes(b"changed\n")
    (tree / "rust" / "private.txt").write_bytes(b"untracked\n")
    copy = build_program.copy_of(tree, "HEAD", tmp_path / "copy")
    assert (copy / "rust" / "file.txt").read_bytes() == b"committed\n"
    assert not (copy / "rust" / "private.txt").exists()


def a_zip(folder, name, commit="a" * 40):
    data = build_program.zipped("leafpeek-1", {"leafpeek": (b"program", True), "LICENCES.txt": (b"texts", False)}, commit, DAY)
    (folder / name).write_bytes(data)
    return data


def test_a_zip_holds_one_folder_whose_program_can_be_started(tmp_path):
    assert a_zip(tmp_path, "leafpeek-1-mac.zip") == a_zip(tmp_path, "leafpeek-1-mac.zip")
    with zipfile.ZipFile(tmp_path / "leafpeek-1-mac.zip") as archive:
        modes = {entry.filename: stat.S_IMODE(entry.external_attr >> 16) for entry in archive.infolist()}
        assert modes == {"leafpeek-1/leafpeek": 0o755, "leafpeek-1/LICENCES.txt": 0o644}
        assert archive.read("leafpeek-1/leafpeek") == b"program"


def test_the_checksums_are_of_all_files_from_one_commit(tmp_path, capsys):
    data = {name: a_zip(tmp_path, name) for name in ("leafpeek-1-mac.zip", "leafpeek-1-windows.zip")}
    assert build_program.main(["--sums", str(tmp_path)]) == 0
    assert (tmp_path / "SHA256SUMS.txt").read_text(encoding="ascii") == "".join(f"{hashlib.sha256(data[name]).hexdigest()}  {name}\n" for name in sorted(data))
    a_zip(tmp_path, "leafpeek-1-windows.zip", commit="b" * 40)
    assert build_program.main(["--sums", str(tmp_path)]) == 1
    assert "different commits" in capsys.readouterr().err


def test_the_start_files_have_their_system_s_line_ends():
    name, data = build_program.start_file(TREE, "windows-x64")
    assert name.endswith(".cmd") and data.count(b"\r\n") == data.count(b"\n") > 3 and b"leafpeek.exe" in data
    name, data = build_program.start_file(TREE, "mac-arm64")
    assert name.endswith(".command") and data.startswith(b"#!/bin/sh\n") and b"\r" not in data


def test_what_windows_shows_of_the_program_is_in_the_form_that_its_linker_takes():
    """The linker itself is only on Windows. Here every length must lead to the next part, as Windows walks them."""
    icon = b"\x89PNG and more"
    data, at, found = build_program.shown_by_windows(icon, "0.4.0-dev"), 0, {}
    while at < len(data):
        size, head, _, kind = struct.unpack_from("<IIHH", data, at)
        found[kind] = data[at + head:at + head + size]
        at += head + size + -size % 4
    assert at == len(data) and list(found) == [0, 3, 14, 16] and found[3] == icon

    def blocks(data):
        at, found = 0, {}
        while at < len(data):
            length, words, text = struct.unpack_from("<HHH", data, at)
            end = next(place for place in range(at + 6, at + length, 2) if data[place:place + 2] == b"\0\0")
            begin = end + 2 + -(end + 2) % 4
            after = begin + words * (2 if text else 1)
            inside = data[after + -after % 4:at + length]
            found[data[at + 6:end].decode("utf-16-le")] = blocks(inside) if inside else data[begin:after]
            at += length + -length % 4
        return found

    held = blocks(found[16])["VS_VERSION_INFO"]
    assert struct.unpack_from("<II", found[16], 40 + 8) == (4, 0)  # 0.4 and 0.0
    assert held["StringFileInfo"]["040904B0"]["ProductVersion"].decode("utf-16-le") == "0.4.0-dev\0"
    assert held["VarFileInfo"]["Translation"] == b"\x09\x04\xb0\x04"


def test_what_the_web_page_holds_has_its_licence(tmp_path):
    parts = build_program.page_s(TREE)
    assert [part["name"] for part, _ in parts] == ["react", "react-dom", "scheduler"] and all("Meta Platforms" in text for _, text in parts)
    for name in ("web/library/package.json", "web/local-app/package.json", "package-lock.json"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        text = (TREE / name).read_text(encoding="utf-8")
        (tmp_path / name).write_text(text.replace('"react": "^19.3.1"', '"react": "^19.3.1", "another": "1"') if "local-app" in name else text, encoding="utf-8")
    with pytest.raises(Stop, match="another"):
        build_program.page_s(tmp_path)


@pytest.mark.skipif(shutil.which("cargo") is None and not (Path.home() / ".cargo/bin/cargo").is_file(), reason="Rust is not on this computer")
@pytest.mark.parametrize("target", ["aarch64-apple-darwin", "x86_64-pc-windows-msvc"])
def test_every_part_of_the_program_has_its_licence(target):
    try:
        text = build_program.licences(TREE, target).decode("utf-8")
    except Stop as error:
        if "--offline" in str(error) or "download" in str(error):
            pytest.skip("cargo has not fetched every package on this computer")
        raise
    for part in ("LeafPeek 0.4", "PyYAML 6", "Unicode's data on letters 16", "Rust's standard library", "SQLite 3.", "react-dom 19", "serde_json 1", "windows 0" if "windows" in target else "objc2-app-kit 0"):
        assert f"\n{part}" in text, part
    assert "Ingy döt Net" in text and "UNICODE LICENSE V3" in text and ("Mads Marquart" in text) == ("apple" in target)
