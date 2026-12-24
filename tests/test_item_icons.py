"""Which icon stands for an item: finding it, the shipped list of names whose items share one, and the command that writes the list
(`leafpeek tables icons`, docs/game-data.md). The command's tests use a Git repository made here."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from leafpeek import cli
from leafpeek.tables import icons, items, straight
from leafpeek.tools import item_icons, tables

CURLY = "\N{RIGHT SINGLE QUOTATION MARK}"


def git(folder: Path, *words: str) -> str:
    return subprocess.run(["git", "-C", str(folder), "-c", "user.name=A Test", "-c", "user.email=test@example.com", *words],
                          capture_output=True, text=True, encoding="utf-8", check=True, timeout=60).stdout.strip()


def commit(there: Path) -> None:
    git(there, "add", ".")
    git(there, "commit", "--quiet", "-m", "icons")


@pytest.fixture
def made(tmp_path, monkeypatch):
    """A repository of icons, as OSMS's is laid out, and a tables folder with an `items.json`, which the command writes into."""
    there, into = tmp_path / "there", tmp_path / "tables"
    folder = there / item_icons.FOLDER
    folder.mkdir(parents=True)
    into.mkdir()
    names = {1: "Same", 2: "Same", 3: "Different", 4: "Different", 5: "Alone", 6: "One without", 7: "One without",
             8: f"Curly{CURLY}s", 9: "Curly's", 10: "None have", 11: "None have"}
    (into / "items.json").write_text(json.dumps({"items": [{"id": i, "name": name} for i, name in names.items()]}), encoding="utf-8")
    for item_id, content in {1: "a", 2: "a", 3: "a", 4: "b", 5: "a", 6: "a", 8: "c", 9: "c"}.items():
        (folder / f"{item_id:08d}.png").write_text(content, encoding="utf-8")
    (folder / "00000001.effect.webp").write_text("not an icon", encoding="utf-8")
    (there / "large.bin").write_bytes(b"x" * 1000)
    git(there, "init", "--quiet")
    git(there, "config", "uploadpack.allowFilter", "true")
    commit(there)
    monkeypatch.setattr(item_icons, "REPOSITORY", there.as_uri())
    monkeypatch.setattr(tables, "TABLES", into)
    return there, into


def written(into: Path) -> dict:
    return json.loads((into / "shared-icons.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------------------------------------------------- the command


def test_the_command_lists_exactly_the_names_whose_files_are_the_same(made, capsys):
    there, into = made
    assert cli.main(["tables", "icons"]) == 0
    assert written(into)["names"] == {f"Curly{CURLY}s": [8, 9], "Same": [1, 2]}
    assert written(into)["pictures"] == [[1, 2, 3, 5, 6]]  # different names with one picture; the two spellings of Curly's are one name
    assert written(into)["about"]["commit"] == git(there, "rev-parse", "HEAD") and written(into)["about"]["date"]
    assert capsys.readouterr().out.splitlines() == [f"added Curly{CURLY}s", "added Same", "the shared pictures changed: 1, before 0"]
    assert sorted(path.name for path in into.iterdir()) == ["items.json", "shared-icons.json"]


def test_the_command_copies_no_file_s_content(made, monkeypatch):
    _, into = made
    kinds = []

    def look(copy, real=item_icons.hashes):
        found = real(copy)
        kinds.extend(git(copy, "cat-file", "--batch-check=%(objecttype)", "--batch-all-objects").splitlines())
        assert [path.name for path in copy.iterdir()] == [".git"]
        return found

    monkeypatch.setattr(item_icons, "hashes", look)
    item_icons.update(None, into)
    assert "tree" in kinds and "blob" not in kinds


def test_it_says_what_changed_and_the_same_list_gives_the_same_file(made, capsys):
    there, into = made
    item_icons.update(there, into)  # --from: a copy already there
    first = (into / "shared-icons.json").read_bytes()
    assert cli.main(["tables", "icons", "--from", str(there)]) == 0
    assert "already up to date" in capsys.readouterr().out and (into / "shared-icons.json").read_bytes() == first
    folder = there / item_icons.FOLDER
    (folder / "00000002.png").write_text("changed", encoding="utf-8")
    (folder / "00000004.png").write_text("a", encoding="utf-8")
    commit(there)
    assert item_icons.update(there, into) == ["added Different", "removed Same", "the shared pictures changed: 1, before 1"]


@pytest.mark.parametrize("bad", ["nowhere", "no icons"])
def test_a_repository_that_cannot_be_used_is_said_and_nothing_changes(bad, made, tmp_path, monkeypatch, capsys):
    there, into = made
    item_icons.update(there, into)
    before = (into / "shared-icons.json").read_bytes()
    if bad == "nowhere":
        monkeypatch.setattr(item_icons, "REPOSITORY", (tmp_path / "nowhere").as_uri())
    else:
        git(there, "rm", "--quiet", "-r", item_icons.FOLDER)
        commit(there)
    assert cli.main(["tables", "icons"]) == 1
    assert capsys.readouterr().out.startswith("not updated: ") and (into / "shared-icons.json").read_bytes() == before


# ----------------------------------------------------------------------------------------------------------- finding an icon


@pytest.mark.parametrize("item, found", [
    (2000000, 2000000), (4000011, 4000011), ("Red Potion", 2000000),  # two IDs with one picture
    ("Zelya's Home", None), ("Leaf", None),  # items whose pictures differ
    ("Horny Mushroo...", None), ("No such item", None), ("", None), (999999999, None), (0, None), (10**400, None),
    ("https://example.com/a.png", None), ("../items.json", None)])
def test_which_picture(item, found):
    assert icons.find(item) == found


def test_a_name_that_has_gained_an_item_since_the_list_was_made_shows_none(monkeypatch):
    ids = {i for item in items.all_named("Red Potion") for i in item.ids}
    monkeypatch.setattr(icons, "_shared", lambda: {"Red Potion": frozenset(ids - {max(ids)})})
    assert icons.find("Red Potion") is None and icons.find(2000000) == 2000000
    monkeypatch.setattr(icons, "_shared", lambda: {"Red Potion": frozenset(ids | {1})})  # one gone from the game does no harm
    assert icons.find("Red Potion") == min(ids)


def test_a_straight_apostrophe_finds_a_name_written_with_a_curly_one():
    curly = next(item for item in items.table() if CURLY in item.name and item.id is not None and len(items.all_named(item.name)) == 1)
    assert icons.find(curly.name) == icons.find(curly.name.replace(CURLY, "'")) == curly.id


@pytest.mark.parametrize("damaged", [None, b"not json", b"[]", b'{"names": []}', b'{"names": {"Red Potion": 5}}'])
def test_without_the_list_only_shared_names_lose_their_icon(damaged, tmp_path, monkeypatch, caplog):
    if damaged is not None:
        (tmp_path / "shared-icons.json").write_bytes(damaged)
    monkeypatch.setattr(icons, "FILE", tmp_path / "shared-icons.json")
    icons._shared.cache_clear()
    try:
        assert icons.find("Red Potion") is None and icons.find("Red Potion") is None and icons.find(2000000) == 2000000
        assert len(caplog.records) == 1
    finally:
        icons._shared.cache_clear()


# ---------------------------------------------------------------------------------------------------------- the shipped list


def test_the_shipped_list_fits_the_item_table():
    shipped = json.loads(icons.FILE.read_text(encoding="utf-8"))
    assert icons.FILE.stat().st_size < 10_000 and shipped["names"]
    for name, ids in shipped["names"].items():
        assert ids == sorted(i for item in items.all_named(name) for i in item.ids) and len(ids) > 1, name
        assert icons.find(name) == icons.find(straight(name)) == ids[0]
