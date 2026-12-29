"""The files with which a web page runs LeafPeek's reader in Rust, for `python tools/build_reader.py --rust` (docs/browser-reader.md, "The reader in Rust").

There are two that a player's browser loads: leafpeek.wasm, which cargo builds here, and worker.js. Beside them lie packages.json and licences.txt, as for Python's reader.
What the program is made of is asked of cargo, and each package must stand in rust/approved.toml. Nothing is fetched but what cargo itself has to fetch once."""

from __future__ import annotations

import getpass
import html
import json
import os
import re
import shutil
import subprocess
import tomllib
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

import build_reader
from build_reader import Stop

WORKER = "web/library/reader-rust/worker.js"  # built and committed, as Python's (`npm run build:reader`)
PROGRAM, TARGET, FEATURE = "leafpeek-web", "wasm32-unknown-unknown", "page"
FILE = "leafpeek.wasm"
CARGO_S = "https://crates.io/crates/"
# In the program besides cargo's packages. LeafPeek's data and the game's stand in reader-packages.json, for Python's reader too.
SQLITE = {"name": "SQLite", "licence": "blessing", "source": "https://sqlite.org"}
# What SQLite needs of a C library, which that package brings too, without saying of which versions.
MUSL = {"name": "musl", "version": "", "licence": "MIT", "source": "https://musl.libc.org", "note": "Small functions of this C library, inside sqlite-wasm-rs, for SQLite."}
PRINTF = {"name": "printf by Marco Paland", "version": "", "licence": "MIT", "source": "https://github.com/mpaland/printf", "note": "Inside sqlite-wasm-rs, for SQLite."}
PYYAML = {"name": "PyYAML", "version": "6.0.4", "licence": "MIT", "source": "https://github.com/yaml/pyyaml", "note": "LeafPeek's reader of settings follows its rules."}
UNICODE = {"name": "Unicode's data on letters", "licence": "Unicode-3.0", "source": "https://www.unicode.org/ucd/", "note": "As Python has them, in rust/python/src/unicode.rs."}
PARTS = "tools/program-parts"  # what goes out with LeafPeek besides what cargo builds
# Packages that hold no text themselves: by where they come from, the file in PARTS with that source's own text (its LICENSE-MIT.txt, read on 2026-12-27).
FROM_THE_SOURCE = {"https://github.com/madsmtm/objc2": "licence-objc2.txt"}
# These would add flags of this computer's own, or take another compiler than rust/rust-toolchain.toml names.
NOT_HANDED_ON = ("RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS", "CARGO_BUILD_RUSTFLAGS", "RUSTUP_TOOLCHAIN")
MUSL_S = ("emscripten.txt", "----- system/lib/libc/musl/COPYRIGHT")  # the file in tools/reader-licences and the line in it with which musl's own text begins


def _tool(name: str) -> str:
    found = shutil.which(name) or str(Path.home() / ".cargo" / "bin" / name)
    if not Path(found).is_file():
        raise Stop(f"The program in Rust is built here, which needs {name}. docs/browser-reader.md says how to get Rust.")
    return found


def _asked(tree: Path, name: str, *words: str, more: Mapping[str, str] | None = None) -> str:
    environment = {name: value for name, value in os.environ.items() if name.upper() not in NOT_HANDED_ON} | dict(more or {})
    done = subprocess.run([_tool(name), *words], cwd=tree / "rust", env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")
    if done.returncode:
        raise Stop(f"{name} {words[0]} failed:\n{done.stderr.strip()}")
    return done.stdout


def _number(data: bytes, at: int) -> tuple[int, int]:
    """A whole number as WebAssembly writes it, and where it ends."""
    value = shift = 0
    while True:
        byte, at = data[at], at + 1
        value, shift = value | (byte & 127) << shift, shift + 7
        if byte < 128:
            return value, at


def bare(wasm: bytes) -> bytes:
    """Without what only tells developers about the program, such as the names of its functions: the sections of kind 0."""
    if wasm[:8] != b"\0asm\1\0\0\0":
        raise Stop(f"cargo built no WebAssembly for {FILE}.")
    kept, at = [wasm[:8]], 8
    while at < len(wasm):
        size, inside = _number(wasm, at + 1)
        if wasm[at]:
            kept.append(wasm[at:inside + size])
        at = inside + size
    return b"".join(kept)


def without_folders(tree: Path) -> list[str]:
    """What rustc is told so that no folder of this computer gets into a program. LeafPeek's own files are named from `rust/` on in any case, since cargo
    hands them over so: a panic still says `host/src/core.rs`. A later line goes before an earlier one."""
    home = Path(_asked(tree, "rustc", "--print", "sysroot").strip())
    packages = Path(os.environ.get("CARGO_HOME") or Path.home() / ".cargo") / "registry" / "src"
    folders = [(Path.home(), "home"), (tree, "leafpeek"), (tree.resolve(), "leafpeek"), (packages, "packages"), (packages.resolve(), "packages"), (home, "rust")]
    return [f"--remap-path-prefix={folder}={name}" for folder, name in folders]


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


def built(tree: Path) -> bytes:
    """The program. Places in this computer's folders are not in it: the same source gives the same bytes in any folder."""
    flags = json.dumps(without_folders(tree))
    said = _asked(tree, "cargo", "build", "--release", "--locked", "--quiet", "--message-format=json", "-p", PROGRAM, "--features", FEATURE, "--target", TARGET,
                  "--config", f"target.{TARGET}.rustflags={flags}")
    made = [file for line in said.splitlines() if line.startswith("{") for file in json.loads(line).get("filenames") or [] if file.endswith("leafpeek_web.wasm")]
    if not made:
        raise Stop("cargo did not say where it put the program.")
    wasm = bare(Path(made[-1]).read_bytes())
    check(FILE, wasm, telling(Path.home(), getpass.getuser(), [tree]))
    return wasm


def crates(tree: Path, program: Iterable[str] = (PROGRAM, "--features", FEATURE), target: str = TARGET) -> list[dict[str, Any]]:
    """The packages from outside that are in the program, as cargo describes them. One that only runs while building is not in it."""
    lines = _asked(tree, "cargo", "tree", "--locked", "-p", *program, "--target", target, "-e", "normal,no-proc-macro", "--prefix", "none", "-f", "{p}").splitlines()
    inside = {tuple(re.match(r"(\S+) v(\S+)", line).groups()) for line in lines if line.strip()}
    known = json.loads(_asked(tree, "cargo", "metadata", "--locked", "--format-version", "1", "--filter-platform", target))["packages"]
    approved = tomllib.loads((tree / "rust" / "approved.toml").read_text(encoding="utf-8"))["packages"]
    found = [crate for crate in known if crate["source"] and (crate["name"], crate["version"]) in inside]
    if lost := sorted(crate["name"] for crate in found if crate["name"] not in approved):
        raise Stop(f"rust/approved.toml does not name {', '.join(lost)}, which would be in what is built.")
    return sorted(found, key=lambda crate: (crate["name"], crate["version"]))


def own_texts(crate: Mapping[str, Any]) -> str:
    files = sorted(path for path in Path(crate["manifest_path"]).parent.iterdir() if re.match(r"(licen[cs]e|copying|notice|unlicense)", path.name, re.IGNORECASE) and path.is_file())
    return "\n\n".join(f"----- {path.name} -----\n\n{build_reader._text(path.read_bytes())}" for path in files)


def texts_of(found: list[dict[str, Any]], tree: Path = build_reader.TREE) -> dict[tuple[str, str], str]:
    """The licence of each package. One that has no text of its own takes that of another from the same source and under the same licence, or the one that
    we took from its source."""
    texts = {(crate["name"], crate["version"]): own_texts(crate) for crate in found}
    for crate in found:
        name = crate["name"], crate["version"]
        if texts[name]:
            continue
        if (file := FROM_THE_SOURCE.get(crate["repository"] or "")) and "MIT" in re.split(r" OR |/", crate["license"]):
            texts[name] = f"Its package holds no text. This is that of its source, under the MIT licence.\n\n{build_reader._text((tree / PARTS / file).read_bytes())}"
            continue
        same = [other for other in found if crate["repository"] and (other["repository"], other["license"]) == (crate["repository"], crate["license"]) and own_texts(other)]
        if not same:
            raise Stop(f"There is no licence text in {name[0]} {name[1]}.")
        texts[name] = f"Its package holds no text. This is that of {same[0]['name']}, from the same source and under the same licence.\n\n{own_texts(same[0])}"
    return texts


def of_rust_itself(tree: Path) -> tuple[dict[str, Any], str]:
    """Rust's own library, which is in every program: the notice that comes with the compiler."""
    version = re.search(r"^release: (\S+)", _asked(tree, "rustc", "-vV"), re.MULTILINE)
    notice = Path(_asked(tree, "rustc", "--print", "sysroot").strip()) / "share" / "doc" / "rust" / "COPYRIGHT-library.html"
    if not (version and notice.is_file()):
        raise Stop(f"The compiler does not bring the licences of Rust's own library: {notice} is missing.")
    page = re.sub(r"(?s)<(style|script|head)\b.*?</\1>", "", notice.read_text(encoding="utf-8"))
    text = re.sub(r"\n\s*\n\s*(\n\s*)+", "\n\n", html.unescape(re.sub(r"(?s)<[^>]+>", "", page))).strip()
    return {"name": "Rust's standard library", "version": version[1], "licence": "MIT OR Apache-2.0, and others for parts of it", "source": "https://github.com/rust-lang/rust"}, text


def make(tree: Path, listed: Mapping[str, Any]) -> tuple[str, dict[str, bytes]]:
    """The version, and every file of it by name, as `build_reader.make` gives them for Python's reader."""
    files = {FILE: built(tree), "worker.js": (tree / WORKER).read_bytes().replace(b"\r\n", b"\n")}
    parts = parts_of(tree, listed, crates(tree))
    for package, _ in parts:
        package.setdefault("in", [FILE, *(["worker.js"] if package["name"] == "LeafPeek" else [])])
    head = "The parts of LeafPeek's reader for a browser, each with its licence. packages.json, beside this file, says in which file each part is.\n"
    files["packages.json"], files["licences.txt"] = build_reader._json([package for package, _ in parts]), written(head, parts)
    return build_reader.version_of(tree, files, "rust/Cargo.toml", r'(?s)^\[workspace\.package\][^\[]*?^version = "([^"]+)"'), files  # the reader in Rust has its own version


def parts_of(tree: Path, listed: Mapping[str, Any], found: list[dict[str, Any]]) -> list[tuple[dict[str, Any], str]]:
    """All that is in a program with these packages of cargo's, each with the text of its licence."""
    ours = [{key: value for key, value in package.items() if key != "in"} for package in listed["packages"] if "leafpeek.zip" in package["in"]]
    texts = {package["name"]: build_reader._text((tree / "LICENSE").read_bytes()) if package["name"] == "LeafPeek" else build_reader.NO_TEXT.get(package["licence"], "") for package in ours}
    beside = build_reader.texts_beside(tree, listed["packages"])
    parts = [(package, beside.get(package["name"]) or texts[package["name"]]) for package in ours]
    parts.append(({**PYYAML}, build_reader._text((tree / "rust" / "yaml" / "LICENSE-PyYAML").read_bytes())))
    parts.append(({**UNICODE, "version": unicode_s(tree)}, build_reader._text((tree / PARTS / "licence-unicode.txt").read_bytes())))
    parts.append(of_rust_itself(tree))
    its = texts_of(found, tree)
    for crate in found:
        name = crate["name"], crate["version"]
        parts.append(({"name": name[0], "version": name[1], "licence": crate["license"], "source": crate["repository"] or CARGO_S + name[0]}, its[name]))
        if name[0] in ("sqlite-wasm-rs", "libsqlite3-sys"):
            parts.append(({**SQLITE, "version": sqlite_s(crate), "note": f"Inside {name[0]}."}, build_reader.NO_TEXT["blessing"]))
        if name[0] == "sqlite-wasm-rs":
            parts += [({**MUSL}, musl_s(tree)), ({**PRINTF}, printf_s(crate))]
    return parts


def written(head: str, parts: Iterable[tuple[Mapping[str, Any], str]]) -> bytes:
    """One text file with every part and the text of its licence. A part without one stops the command."""
    out = [head]
    for package, text in parts:
        if not text.strip():
            raise Stop(f"There is no licence text for {package['name']}.")
        facts = [f"{what}: {package[key]}" for what, key in (("Licence", "licence"), ("Source", "source"), ("Note", "note")) if key in package]
        out.append("\n".join([build_reader.LINE, f"{package['name']} {package['version']}".strip(), *facts, build_reader.LINE, "", f"{text}\n"]))
    return "\n".join(out).encode("utf-8")


def unicode_s(tree: Path) -> str:
    """The version of Unicode whose tables LeafPeek holds."""
    if found := re.search(r'^pub const VERSION: &str = "([^"]+)"', (tree / "rust" / "python" / "src" / "unicode.rs").read_text(encoding="utf-8"), re.MULTILINE):
        return found[1]
    raise Stop("rust/python/src/unicode.rs does not say its version of Unicode any more.")


def sqlite_s(crate: Mapping[str, Any]) -> str:
    """The version of SQLite in this package, from SQLite's own source there."""
    for header in sorted(Path(crate["manifest_path"]).parent.rglob("sqlite3.h")):
        if found := re.search(r'^#define SQLITE_VERSION\s+"([^"]+)"', header.read_text(encoding="utf-8", errors="replace"), re.MULTILINE):
            return found[1]
    raise Stop(f"{crate['name']} does not say which SQLite it holds.")


def musl_s(tree: Path) -> str:
    """musl's own text, which sqlite-wasm-rs leaves out. It stands among the licences of Python's reader, whose C library is musl too."""
    file, begins = MUSL_S
    _, found, after = build_reader._text((tree / build_reader.LICENCES / file).read_bytes()).partition(begins)
    if not found:
        raise Stop(f"{build_reader.LICENCES}/{file} does not hold musl's text any more.")
    return re.split(r"(?m)^----- ", after.partition("\n")[2])[0].strip("\n")


def printf_s(crate: Mapping[str, Any]) -> str:
    """The licence of the small printf, which stands at the top of its source."""
    file = Path(crate["manifest_path"]).parent / "shim" / "printf" / "printf.c"
    head = re.match(r"(?:[ \t]*//[^\n]*\n)+", file.read_text(encoding="utf-8").replace("\r\n", "\n")) if file.is_file() else None
    if head is None or "Permission is hereby granted" not in head[0]:
        raise Stop("sqlite-wasm-rs does not hold the licence of its printf where it was.")
    return re.sub(r"(?m)^[ \t]*// ?/*", "", head[0]).strip("\n")
