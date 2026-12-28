"""The book of what of a picture may be shown to somebody else (tools/answers_showable.py): Python still gives its answers."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))


def test_python_gives_the_books_answers():
    import answers_showable as book

    kept = book.BOOK.read_text(encoding="ascii").splitlines()
    now = [one.rstrip("\n") for one in book.lines_of_the_book(book.of_the_book())]
    assert len(kept) == len(now) and [number for number, (one, other) in enumerate(zip(now, kept)) if one != other] == []


def test_two_pictures_that_differ_in_the_names_alone_show_the_same():
    """Of players' plates, the chat, a shop's title and seller, an item's maker and the character: what a page may show to somebody else has none of them."""
    import answers_showable as book
    from test_showable import covered, s

    for browser, one, other in (("Google Chrome 159 on Win32", "names-1-windows", "names-2-windows"), ("Google Chrome 159 on MacIntel", "names-double-1-mac", "names-double-2-mac")):
        seen, shown = [book.pictures.read(str(book.FOLDER / f"{name}.png")) for name in (one, other)], book.of_a_page(browser, [one, other], book.FOLDER)
        assert (seen[0] != seen[1]).any(axis=-1).sum() > 10_000 and len(shown[0]["shown"]) > 10
        ours, theirs = (covered(pixels, s.Showable(tuple(places["shown"]), tuple(places["hidden"])))[0] for pixels, places in zip(seen, shown))
        assert (ours == theirs).all()
