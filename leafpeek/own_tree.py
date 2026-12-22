"""Keeps the commands that rewrite LeafPeek's own files to the copy of LeafPeek they are run in.

`leafpeek tables update`, `tables icons`, `build-templates`, `minimap-font`, `description-font` and `python -m leafpeek.look.build` write into
the folder the running program's own code is in. A Git worktree has no `.venv` of its own, and the shared one holds an editable
install of the main tree, so the `leafpeek` program started in a worktree is the main tree's and would change the main tree's
files. What these commands write is made by their own code, so writing one copy's output into another would leave that copy's
files out of step with its code. They refuse instead, and say how to run the other copy's own code (CONTRIBUTING.md, "Commands
that rewrite LeafPeek's own files"). `tools/learn_pictures.py` and `tools/cut_pointer_hand.py` write into the tree they are in
themselves, whichever copy's `leafpeek` they import, so they ask about that tree (`refuse_script`).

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


def refusal(words: Sequence[str], script_tree: Path | None = None) -> str | None:
    """Why a command that writes into LeafPeek's own files must not go on, or None when it may: the working folder is in the
    running program's own copy, or in none. `script_tree` is for a script of `tools/`: the tree it is in, compared instead. `words` is
    what follows `python` in the command that was started, for example ["-m", "leafpeek", "tables", "update"]; the message's
    last line runs it with the other copy's own code. It is run in the same folder, with every word as it was typed, so that a
    path given from that folder still names the same place. In a working folder that has been deleted, every command and script
    is refused, with one line."""
    package = Path(leafpeek.__file__).parent
    try:
        folder = Path.cwd()
    except FileNotFoundError:
        return "nothing was changed: the working folder no longer exists. Go to a folder that does, and run this again."
    tree = script_tree or working_tree(folder)
    if tree is None or os.path.samefile(tree / "leafpeek", package):
        return None
    from leafpeek.platform import command_line  # here, as it imports NumPy, which must wait for cli.limit_threads

    # PYTHONPATH comes before the installed copy. -P keeps the working folder off the import path: in a copy's `leafpeek` folder,
    # `platform` would be LeafPeek's and not the standard library's.
    line = command_line([sys.executable, "-P", *words], PYTHONPATH=str(tree))
    where = "the script belongs to" if script_tree else "the working folder is in"
    always = "The script refuses with every option. " if script_tree else ""  # also with one that writes nothing, or elsewhere
    return (f"nothing was changed: this program's code is in {package}, but {where} the LeafPeek copy {tree}. {always}"
            f"To run that copy's own code, run this in the same folder:\n  {line}")


def refuse_script(script: str, arguments: Sequence[str]) -> None:
    """Ends a script of `tools/` that writes into the tree it is in, with the message and exit status 1, when the `leafpeek` it
    imported is another tree's, or the working folder has been deleted. `script` is its `__file__`, and `arguments` the words it
    was given."""
    path = Path(script).resolve()
    if message := refusal([script, *arguments], script_tree=path.parent.parent):
        raise SystemExit(f"{path.stem}: {message}")  # Python prints it to standard error
