"""Keeps the commands that rewrite LeafPeek's own files to the copy of LeafPeek they are run in.

`leafpeek tables update`, `build-templates`, `minimap-font`, `description-font` and `python -m leafpeek.look.build` write into
the folder the running program's own code is in. A Git worktree has no `.venv` of its own, and the shared one holds an editable
install of the main tree, so the `leafpeek` program started in a worktree is the main tree's and would change the main tree's
files. What these commands write is made by their own code, so writing one copy's output into another would leave that copy's
files out of step with its code. They refuse instead, and say how to run the other copy's own code (CONTRIBUTING.md, "Commands
that rewrite LeafPeek's own files").

Loading this imports only the standard library and `leafpeek` itself: `leafpeek/cli.py` loads it before NumPy may be imported.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Sequence
from pathlib import Path

import leafpeek


def working_tree(start: Path) -> Path | None:
    """The copy of LeafPeek that `start` is in: the nearest folder, of `start` and those above it, that holds the `leafpeek`
    package. The nearest, since worktrees sit inside the main tree. None when `start` is in no copy."""
    return next((folder for folder in (start, *start.parents) if (folder / "leafpeek" / "__init__.py").is_file()), None)


def refusal(words: Sequence[str]) -> str | None:
    """Why a command that writes into the running program's own files must not go on, or None when it may: the working folder is
    in the running program's own copy, or in none. `words` is what follows `python` in the command that was started, for example
    ["-m", "leafpeek", "tables", "update"]; the message ends with the two lines that run it with the other copy's own code."""
    package = Path(leafpeek.__file__).parent
    tree = working_tree(Path.cwd())
    if tree is None or os.path.samefile(tree / "leafpeek", package):
        return None
    from leafpeek.platform import command_line  # here, as it imports NumPy, which must wait for cli.limit_threads

    return (f"nothing was changed: this program's files are in {package}, but the working folder is in the LeafPeek copy {tree}. "
            f"To run that copy's own code, run:\n  cd {command_line([str(tree)])}\n  {command_line([sys.executable, *words])}")
