"""Pictures that show players' names (nameplates, chat) may sit inside the repository's folders only with a name ending in
`.untracked.png`. Git ignores every such file (.gitignore), and tests/test_untracked_pictures.py fails if one is tracked anyway,
so they never reach the public repository (design section 14.5). Other machines and fresh clones do not have them, so a test
that uses one asks for it through `untracked_picture`, which skips the test, naming the file, where the picture is absent."""

from __future__ import annotations

from pathlib import Path

import pytest

ENDING = ".untracked.png"
ROOT = Path(__file__).resolve().parent.parent


def _shown(path: Path) -> str:
    """The path as a reader finds it: from the repository's folder when it is inside it."""
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def untracked_picture(path: Path | str) -> Path:
    """`path` when that picture exists; otherwise the calling test is skipped with a reason that names it. Only for names ending
    in `.untracked.png`: an ordinary fixture that is missing is a defect, not a reason to skip, so any other name is refused."""
    path = Path(path)
    if not path.name.endswith(ENDING):
        raise ValueError(f"{path.name} does not end in {ENDING}; only such pictures may be missing")
    if not path.is_file():
        pytest.skip(f"needs {_shown(path)}, a picture with players' names kept only on the machine that made it "
                    "(design section 14.5)")
    return path
