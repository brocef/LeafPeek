"""What `leafpeek check-rules` looks for in Rust, beside the names that `leafpeek.tools.rules` looks for in every language (design section 2).

- **Source** (`.rs`): the names that Rust's own packages give to such calls, calls by an address looked up while running or written as machine code,
  and the network, which only the files named in the folder's list may use.
- **Packages** (`Cargo.toml`, `Cargo.lock`): each one from outside must be on the folder's list, `approved.toml` beside `Cargo.lock`, with the reason
  that it is there, and come from crates.io with its checksum.
- **Nothing beside what is read here:** source may not be taken from outside the folder, or from a file whose name does not end in `.rs`. Data may
  (`include_str!`, `include_bytes!`), and so may what a build script writes (`OUT_DIR`).

Comments are not looked through: they call nothing.

Like the scan of Python it is an early warning, not proof: it does not read the packages' own source, nor what a build script writes."""

from __future__ import annotations

import re
import tomllib
from collections.abc import Iterator
from pathlib import Path
from typing import Any

APPROVED = "approved.toml"
CRATES_IO = "registry+https://github.com/rust-lang/crates.io-index"
Finding = tuple[int, str, str]  # the line, the name, and what is wrong with it

RULES = "which LeafPeek's rules forbid"
NETWORK = f"which uses the network, and the file is not named for that in {APPROVED}"

# Names that only Rust code uses for what the shared list forbids. Matched as whole words.
NAMES = ("mach_vm_read_overwrite", "vm_read_overwrite", "process_vm_readv", "process_vm_writev", "proc_pidinfo", "proc_pidfdinfo", "proc_pidpath", "proc_listpids", "proc_listallpids",
         # a call by an address looked up while running, or by a number, does not name what it calls
         "GetProcAddress", "dlsym", "link_ordinal")
_STRING = r'(?:r(?P<hashes>#*)"(?P<raw>[^"]*)"(?P=hashes)|"(?P<text>[^"]*)")'  # one that names a file or a program
_NAMES = re.compile(r"\b(" + "|".join(NAMES) + r")\b"
                    r"|\b(CGEvent\s*::\s*(?:post\w*|new_(?:keyboard|mouse|scroll)\w*)|post_to_(?:pid|psn))\b"  # as Apple's packages name the functions that send input
                    r"|\b((?:global_|naked_)?asm!)"
                    r"|(/proc/[^\"\s]*/mem)\b")
_NETWORK = re.compile(r"\b((?:std|core)\s*::\s*(?:os\s*::\s*\w+\s*::\s*)?net|TcpStream|TcpListener|UdpSocket|UnixStream|UnixListener|UnixDatagram|ToSocketAddrs|WinSock|WSA[SC]\w+|WinHttp\w+"
                      r"|InternetOpen\w*|URLDownloadToFile\w*|NSURLSession|NSURLConnection|tungstenite)\b"
                      r"|\bextern\s*\"[^\"]*\"\s*\{[^}]*?\bfn\s+(socket|connect|bind|recv|recvfrom|sendto|getaddrinfo)\b")
_USED_TOGETHER = re.compile(r"\b(?:std|core)\s*::\s*\{[^;]*?\b(net)\b[^;]*;")  # use std::{io, net::TcpStream};
_STARTED = re.compile(r"\bCommand\s*::\s*new\s*\(\s*" + _STRING)
_NET_PROGRAMS, _LISTING_PROGRAMS = ("curl", "wget"), ("ps",)
_TAKEN = re.compile(r"\b(?P<macro>include\s*!\s*[(\[{])\s*(?:" + _STRING + r")?|#\s*!?\[\s*(?:cfg_attr\s*\([^\]]*?)?\bpath\s*=\s*"
                    + _STRING.replace("hashes", "hashes2").replace("<raw>", "<raw2>").replace("<text>", "<text2>"))
_COMMENT = re.compile(r"""r(#*)".*?"\1|"(?:\\.|[^"\\])*"|'(?:\\[^']*|[^'\\])'|(?P<comment>//[^\n]*|/\*.*?\*/)""", re.DOTALL)
ELSEWHERE = "Rust source that is not looked through: it lies outside the folder, or its name does not end in .rs"


def code(text: str) -> str:
    """The source with every comment as spaces, each thing still on its line."""
    return _COMMENT.sub(lambda match: re.sub(r"[^\n]", " ", match[0]) if match["comment"] else match[0], text)


def _number(text: str, place: int) -> int:
    return text.count("\n", 0, place) + 1


def _read_here(folder: Path, name: str, root: Path) -> bool:
    """Whether a file of source that is named from `folder` is one that the scan of `root` reads."""
    return name.endswith(".rs") and (folder / name).resolve().is_relative_to(root)


def _source(text: str, path: Path, root: Path, network: bool) -> Iterator[Finding]:
    """What is wrong in a file of Rust source without its comments, whole, since a path can be written over several lines."""
    for pattern, wrong in ((_NAMES, RULES), *(() if network else ((_NETWORK, NETWORK), (_USED_TOGETHER, NETWORK)))):
        for match in pattern.finditer(text):
            at = next(n for n, group in enumerate(match.groups(), start=1) if group is not None)
            yield _number(text, match.start(at)), "".join(match.group(at).split()), wrong
    for match in _STARTED.finditer(text):
        program = re.split(r"[/\\]", match["raw"] or match["text"] or "")[-1].lower().removesuffix(".exe")
        if program in _LISTING_PROGRAMS or program in _NET_PROGRAMS and not network:
            yield _number(text, match.end()), program, RULES if program in _LISTING_PROGRAMS else NETWORK
    for match in _TAKEN.finditer(text):
        name = next((match[group] for group in ("raw", "text", "raw2", "text2") if match[group] is not None), None)
        if name is None:  # put together from pieces: only what the build script wrote
            if not re.match(r'\s*concat!\s*\(\s*env!\s*\(\s*"OUT_DIR"', text[match.end():]):
                yield _number(text, match.start()), "include!", ELSEWHERE
        elif not _read_here(path.parent, name, root):
            yield _number(text, match.start()), name, ELSEWHERE


class Approved:
    """The folder's list: the packages from outside, and the files that may use the network, each with a reason."""

    def __init__(self, root: Path) -> None:
        self.path = root / APPROVED
        read = tomllib.loads(self.path.read_text(encoding="utf-8-sig")) if self.path.is_file() else {}
        self.packages: dict[str, Any] = read.get("packages", {})
        self._network: dict[str, Any] = read.get("network", {})
        self.unknown = read.keys() - {"packages", "network"}

    def network(self, path: Path) -> bool:
        return path.relative_to(self.path.parent).as_posix() in self._network

    def wrong(self) -> Iterator[Finding]:
        """An entry without a reason approves nothing."""
        for kind, entries in (("packages", self.packages), ("network", self._network)):
            for name, reason in entries.items():
                if not isinstance(reason, str) or not reason.strip():
                    yield 1, name, f"in [{kind}] without a reason"
        for name in sorted(self.unknown):
            yield 1, name, "which this list has no part for"


def _line(text: str, name: str) -> int:
    """The first line on which a package is named, or 1."""
    whole = re.compile(rf"(?<![\w-]){re.escape(name)}(?![\w-])")
    return next((number for number, line in enumerate(text.splitlines(), start=1) if whole.search(line)), 1)


def _dependencies(table: dict[str, Any]) -> Iterator[tuple[str, Any]]:
    """Each dependency that a Cargo.toml names, wherever it may stand: for running, tests and building, for one system, for the workspace, and replaced."""
    for key, value in table.items():
        if not isinstance(value, dict):
            continue
        if key in ("dependencies", "dev-dependencies", "dev_dependencies", "build-dependencies", "build_dependencies", "replace"):
            yield from value.items()
        elif key == "patch":
            for replaced in value.values():
                yield from replaced.items()
        elif key in ("target", "workspace") or "dependencies" in " ".join(value):  # [target.'cfg(windows)'.dependencies], [workspace.dependencies]
            yield from _dependencies(value)


def _built(manifest: dict[str, Any]) -> Iterator[str]:
    """The files of source that a Cargo.toml names itself."""
    for kind in ("lib", "bin", "example", "test", "bench"):
        targets = manifest.get(kind, [])
        yield from (target["path"] for target in (targets if isinstance(targets, list) else [targets]) if "path" in target)
    build = manifest.get("package", {}).get("build")
    if isinstance(build, str):
        yield build


def _manifest(text: str, folder: Path, root: Path, approved: Approved) -> Iterator[Finding]:
    manifest = tomllib.loads(text)
    for name in _built(manifest):
        if not _read_here(folder, name, root):
            yield _line(text, name), name, ELSEWHERE
    for name in manifest.get("workspace", {}).get("members", []):
        if not (folder / name.split("*")[0]).resolve().is_relative_to(root):
            yield _line(text, name), name, "a package that lies outside the folder"
    for name, how in _dependencies(manifest):
        how = how if isinstance(how, dict) else {}
        if how.get("workspace") is True:
            continue  # it is judged where the workspace names it
        real, line = how.get("package", name).split(":")[0], _line(text, name)
        if "path" in how:
            if not (folder / how["path"]).resolve().is_relative_to(root):
                yield line, real, "a package that lies outside the folder"
        elif {"git", "registry-index"} & how.keys() or how.get("registry", "crates-io") != "crates-io":
            yield line, real, "a package that does not come from crates.io"
        elif real not in approved.packages:
            yield line, real, f"a package that is not in {APPROVED}"


def _locked(text: str, own: set[str], approved: Approved) -> Iterator[Finding]:
    """Cargo.lock names every package that is built, also those that the others bring."""
    for package in tomllib.loads(text).get("package", []):
        name, source = package["name"], package.get("source")
        if source is None:
            if name not in own:
                yield _line(text, name), name, "a package that comes from nowhere in this folder"
        elif source != CRATES_IO:
            yield _line(text, name), name, "a package that does not come from crates.io"
        elif name not in approved.packages:
            yield _line(text, name), name, f"a package that is not in {APPROVED}"
        elif not package.get("checksum"):
            yield _line(text, name), name, "a package without a checksum"


def _root(path: Path) -> Path:
    """The folder that a file is judged in: the outermost above it with a list, or else with a Cargo.lock, or else with a Cargo.toml, or its own. The
    outermost, since a folder inside, such as that of `cargo fuzz`, can be locked by itself."""
    above = list(path.resolve().parents)
    return next((folder for name in (APPROVED, "Cargo.lock", "Cargo.toml") for folder in reversed(above) if (folder / name).is_file()), above[0])


def files(folder: Path) -> list[Path]:
    """The files of Rust under `folder`, without what Cargo builds: the folder `target` beside a Cargo.lock."""
    found = [path for pattern in ("*.rs", "Cargo.toml", "Cargo.lock", APPROVED) for path in folder.rglob(pattern) if path.is_file()]
    built = {path.parent / "target" for path in found if path.name == "Cargo.lock"}
    return sorted(path for path in found if not built & set(path.parents))


def findings(path: Path) -> list[Finding]:
    """What is wrong in one of `files`, in the order of its lines. The names of the shared list are not looked for here."""
    path = path.resolve()
    text, root = path.read_text(encoding="utf-8-sig", errors="replace"), _root(path)
    try:
        approved = Approved(root)
        if path.suffix == ".rs":
            found = _source(code(text), path, root, approved.network(path))
        elif path.name == APPROVED:
            found = Approved(path.parent).wrong()
        elif path.name == "Cargo.toml":
            found = _manifest(text, path.parent, root, approved)
        else:
            own = {tomllib.loads(one.read_text(encoding="utf-8-sig")).get("package", {}).get("name") for one in files(root) if one.name == "Cargo.toml"}
            found = _locked(text, own, approved)
        return sorted(set(found))
    except (tomllib.TOMLDecodeError, KeyError, AttributeError, TypeError) as error:  # what cannot be read cannot be judged
        return [(1, path.name, f"which cannot be read, or {APPROVED} beside it ({type(error).__name__})")]
