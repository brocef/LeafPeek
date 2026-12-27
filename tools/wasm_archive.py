#!/usr/bin/env python3
"""Packs object files into an archive, in place of `ar`, while SQLite is built for the browser on a Mac.

Why it is needed: Apple's own `ar` leaves out every object file of WebAssembly and says nothing. The program is then linked without SQLite and fails
with hundreds of missing names. `llvm-ar` would do it, but neither Apple's tools nor Rust's usual ones bring it.

`rust/.cargo/config.toml` names this file for the target wasm32-unknown-unknown alone, so nothing else is packed by it. Cargo's package `cc` calls it as
`ar`: first `cq <archive> <object>...`, perhaps several times, then `sD <archive>` for a list of the names inside. rustc makes that list itself, so the second
call only checks that the archive holds objects of WebAssembly and nothing else. A build stops on any failure here."""

from __future__ import annotations

import sys
from collections.abc import Iterator
from pathlib import Path

START, WASM = b"!<arch>\n", b"\0asm"
HEAD = 60  # bytes before each member


def members(data: bytes) -> Iterator[bytes]:
    """What an archive holds, file by file."""
    if not data.startswith(START):
        raise ValueError("it is no archive")
    at = len(START)
    while at < len(data):
        head = data[at:at + HEAD]
        if len(head) < HEAD or not head.endswith(b"`\n"):
            raise ValueError("it is cut off, or damaged")
        size = int(head[48:58])
        yield data[at + HEAD:at + HEAD + size]
        at += HEAD + size + size % 2


def member(number: int, data: bytes) -> bytes:
    """One file with its head: a name of its own, no date and no owner, so that the same objects always give the same archive."""
    return f"{f'{number}.o/':<16}{0:<12}{0:<6}{0:<6}{100644:<8}{len(data):<10}`\n".encode() + data + b"\n" * (len(data) % 2)


def add(archive: Path, objects: list[Path]) -> None:
    data = archive.read_bytes() if archive.exists() else START
    before = list(members(data))
    new = [path.read_bytes() for path in objects]
    for path, its in zip(objects, new):
        if not its.startswith(WASM):
            raise ValueError(f"{path} is no object file of WebAssembly")
    data += b"".join(member(number, its) for number, its in enumerate(new, len(before)))
    archive.write_bytes(data)
    if list(members(archive.read_bytes())) != before + new:
        raise ValueError(f"{archive} does not hold what was put in")


def check(archive: Path) -> None:
    found = list(members(archive.read_bytes()))
    if not found or not all(its.startswith(WASM) for its in found):
        raise ValueError(f"{archive} does not hold object files of WebAssembly alone")


def main(given: list[str]) -> int:
    try:
        match given:
            case [how, archive, *objects] if how.startswith("cq") and objects:
                add(Path(archive), [Path(one) for one in objects])
            case ["s" | "sD", archive]:
                check(Path(archive))
            case _:
                raise ValueError(f"called in a way that it does not know: {given[:2]}")
    except (OSError, ValueError) as error:
        print(f"tools/wasm_archive.py: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
