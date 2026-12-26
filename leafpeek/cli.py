"""The `leafpeek` command.

Each subcommand lives in its own module, which exposes a COMMAND entry: (name, help, add_arguments, run).
This file only collects those entries and dispatches to them.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Callable, Sequence

import leafpeek
from leafpeek import own_tree

# name, one-line help, function adding the subcommand's arguments, function running it (returns an exit code)
Command = tuple[str, str, Callable[[argparse.ArgumentParser], None], Callable[[argparse.Namespace], int]]


def _commands() -> list[Command]:
    # Imported here so that `leafpeek --version` stays fast and a missing optional package only affects the
    # subcommand that needs it.
    from leafpeek.host import process
    from leafpeek.tools import browser_app, browser_check, browser_share, build_templates, collect, description_font, doctor, events, info, items, label, minimap_font, overlay, price, read, record, rules, run, tables

    return [run.COMMAND, overlay.COMMAND, read.COMMAND, events.COMMAND, record.COMMAND, collect.COMMAND, info.COMMAND, items.COMMAND, tables.COMMAND, price.COMMAND, label.COMMAND,
            build_templates.COMMAND, minimap_font.COMMAND, description_font.COMMAND, doctor.COMMAND, rules.COMMAND, browser_check.COMMAND, browser_share.COMMAND, browser_app.COMMAND, process.COMMAND]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="leafpeek",
        description="Read-only analysis of MapleStory Classic World from pictures of the screen.",
    )
    parser.add_argument("--version", action="version", version=f"leafpeek {leafpeek.__version__}")
    subcommands = parser.add_subparsers(dest="command", metavar="<command>")
    for name, help_text, add_arguments, run in _commands():
        sub = subcommands.add_parser(name, help=help_text, description=help_text)
        add_arguments(sub)
        sub.set_defaults(run=run)
    return parser


# The commands that write into the running program's own files: each is refused in another copy of LeafPeek (leafpeek/own_tree.py).
WRITES_OWN_TREE = ("tables", "build-templates", "minimap-font", "description-font")

UNLIMITED = ("host-process",)  # runs on a server, not beside the game: left alone (the plugins-on-Windows item)


def limit_threads(argv: Sequence[str]) -> None:
    """For every `leafpeek` command but `host-process`, NumPy's OpenBLAS starts one thread instead of one per logical processor:
    each of its threads reserves memory on the computer the game runs on as soon as NumPy is imported (about 480 MB in all on a
    Windows PC with 16), and no command uses NumPy's matrix arithmetic, which is all the extra threads would speed up. This
    includes `leafpeek` alone, `leafpeek --version` and any command added later. Plugins inherit it, since the host starts them
    with a copy of this environment (docs/plugins.md, "NumPy's threads"). A value already set is kept. It must run before NumPy
    is first imported, which reads it then. `leafpeek host-process` is left alone: it runs on a server, not beside the game."""
    # The command is guessed as the first argument not starting with "-". That is right only while no option of the parser
    # itself (one before the command) takes a value: `leafpeek --option value run` would take "value" for the command.
    # tests/test_cli_openblas.py, test_no_top_level_option_takes_a_value, fails if such an option is added.
    command = next((word for word in argv if not word.startswith("-")), None)
    if command not in UNLIMITED:
        os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")


def main(argv: Sequence[str] | None = None) -> int:
    words = sys.argv[1:] if argv is None else argv
    limit_threads(words)  # first: before anything imports NumPy
    from leafpeek import platform

    platform.prepare_process()  # first, before any window is made (on Windows: physical pixels; elsewhere nothing)
    for stream in (sys.stdout, sys.stderr):
        # LeafPeek writes UTF-8 on every system (spec decision 7): a Windows console's or pipe's own encoding (cp1252) cannot
        # write every name, and a program reading LeafPeek's output reads UTF-8. Each keeps its error handler (standard error's
        # backslashreplace prints what cannot be written rather than fail). A stream without `reconfigure` (none, under
        # pythonw; or one a caller put there) is left as it is.
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors=stream.errors)  # standard error keeps its backslashreplace
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "run", None):
        parser.print_help()
        return 0
    if args.command in WRITES_OWN_TREE and (refusal := own_tree.refusal(["-m", "leafpeek", *words])):
        if args.command == "tables":  # says why it did not update the way its other failures do (leafpeek/tools/tables.py)
            print(f"not updated: {refusal}")
        else:
            print(f"{args.command}: {refusal}", file=sys.stderr)
        return 1
    from leafpeek.held import StillHeld

    try:
        return args.run(args)
    except StillHeld as error:  # the settings, or the learned items: no command goes on without knowing what they hold
        print(error, file=sys.stderr)
        return 1
