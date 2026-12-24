"""`leafpeek tables icons`: writes `leafpeek/tables/shared-icons.json`, the names of several items that all have the same icon, and
the icons that items of different names have (docs/game-data.md, "The items' icons"). A developer runs it after `leafpeek tables update`.

It downloads no picture. Git copies only the file list of the public repository that OSMS Data Explorer's site is made from, and that
list has a hash of each file's content: the same hash is the same picture."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

from leafpeek.tables import straight
from leafpeek.tables.icons import FILE

REPOSITORY = "https://github.com/ohmi69/osms_datamine_dashboard.git"
FOLDER = "data/current/images/items"  # in that repository; an icon is <the item's ID in 8 digits>.png
SLOWEST = 300  # seconds one Git command may take
ABOUT = "The names that several of the game's items have, and whose items all have the same icon, with their IDs; and under 'pictures' the IDs of the " \
        "items of each icon that items of different names have. No icon is kept here. Made with `leafpeek tables icons` (docs/game-data.md) by comparing the hashes in the repository's file list."


def _git(*words: str) -> str:
    """What Git prints. It never asks for a name or password, and uses none that is saved."""
    command = ["git", "-c", "credential.helper=", *words]
    try:
        done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=SLOWEST,
                              stdin=subprocess.DEVNULL, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
    except subprocess.TimeoutExpired:
        raise ValueError(f"git took more than {SLOWEST} seconds") from None
    if done.returncode:
        raise ValueError(f"git could not do it: {done.stderr.strip()}")
    return done.stdout.strip()


def fetch(into: Path) -> Path:
    """Copies the repository's newest file list into `into`, with no file's content and no history. The copy's folder."""
    copy = into / "copy"
    _git("clone", "--quiet", "--depth", "1", "--filter=blob:none", "--no-checkout", REPOSITORY, str(copy))
    return copy


def hashes(copy: Path) -> dict[int, str]:
    """The hash of each item's icon, by ID, from the file list of a copy of the repository."""
    found = {}
    for line in _git("-C", str(copy), "ls-tree", "HEAD", f"{FOLDER}/").splitlines():
        about, _, path = line.partition("\t")
        _, kind, hashed = about.split()
        name = path.rpartition("/")[2]
        digits = name.removesuffix(".png")
        if kind == "blob" and digits != name and len(digits) == 8 and digits.isascii() and digits.isdigit():
            found[int(digits)] = hashed
    if not found:
        raise ValueError(f"{copy} has no icon in {FOLDER}")
    return found


def shared(records: list[dict], pictures: dict[int, str]) -> dict[str, list[int]]:
    """Each name that several of these items have when all have the same picture, with their IDs. A name written with a curly and with
    a straight apostrophe is one name, as it is wherever names are looked up."""
    groups: dict[str, list[dict]] = {}
    for record in records:
        groups.setdefault(straight(record["name"]), []).append(record)
    found = {}
    for group in groups.values():
        ids = sorted({record["id"] for record in group})
        seen = {pictures.get(i) for i in ids}
        if len(ids) > 1 and len(seen) == 1 and None not in seen:
            found[group[0]["name"]] = ids
    return dict(sorted(found.items()))


def of_several(records: list[dict], pictures: dict[int, str]) -> list[list[int]]:
    """The IDs of the items of each picture that items of different names have. The two apostrophes make no different names, as in `shared`."""
    groups: dict[str, list[dict]] = {}
    for record in records:
        if record["id"] in pictures:
            groups.setdefault(pictures[record["id"]], []).append(record)
    return sorted(sorted({record["id"] for record in group}) for group in groups.values() if len({straight(record["name"]) for record in group}) > 1)


def text(commit: str, date: str, names: dict[str, list[int]], several: list[list[int]]) -> str:
    """The file as written: one name or picture on a line, so that a change shows as a few changed lines."""
    about = {"what": ABOUT, "repository": REPOSITORY.removesuffix(".git"), "commit": commit, "date": date}
    lines = ",\n".join(f"  {json.dumps(name, ensure_ascii=False)}: {json.dumps(ids)}" for name, ids in names.items())
    groups = ",\n".join(f"  {json.dumps(ids)}" for ids in several)
    return f'{{\n "about": {json.dumps(about, ensure_ascii=False)},\n "names": {{\n{lines}\n }},\n "pictures": [\n{groups}\n ]\n}}\n'


def _old(path: Path) -> tuple[dict[str, list[int]], list[list[int]]]:
    try:
        table = json.loads(path.read_text(encoding="utf-8"))
        names, several = table["names"], table.get("pictures")
        return names if isinstance(names, dict) else {}, several if isinstance(several, list) else []
    except (OSError, ValueError, KeyError, TypeError, AttributeError):  # none yet, or not one that can be read
        return {}, []


def update(source: Path | None, into: Path) -> list[str]:
    """Writes the list for the items in `into`'s item table, from `source`, a copy of the repository, or from a new one. What changed."""
    records = json.loads((into / "items.json").read_text(encoding="utf-8"))["items"]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temporary:  # Windows will not delete Git's read-only files
        copy = source or fetch(Path(temporary))
        pictures = hashes(copy)
        names, several = shared(records, pictures), of_several(records, pictures)
        commit, date = _git("-C", str(copy), "log", "-1", "--format=%H %cs").split()
    path = into / FILE.name
    (old, before), new = _old(path), path.with_name(f"{path.name}.new")
    try:
        new.write_text(text(commit, date, names, several), encoding="utf-8", newline="\n")
        new.replace(path)
    finally:
        new.unlink(missing_ok=True)
    return ([f"added {name}" for name in names if name not in old] + [f"removed {name}" for name in old if name not in names]
            + [f"changed {name}" for name in names if name in old and old[name] != names[name]]
            + [f"the shared pictures changed: {len(several)}, before {len(before)}"] * (several != before))
