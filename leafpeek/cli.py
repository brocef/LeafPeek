"""The `leafpeek` command.

Each subcommand lives in its own module, which exposes a COMMAND entry: (name, help, add_arguments, run).
This file only collects those entries and dispatches to them.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence

import leafpeek

# name, one-line help, function adding the subcommand's arguments, function running it (returns an exit code)
Command = tuple[str, str, Callable[[argparse.ArgumentParser], None], Callable[[argparse.Namespace], int]]


def _commands() -> list[Command]:
    # Imported here so that `leafpeek --version` stays fast and a missing optional package only affects the
    # subcommand that needs it.
    from leafpeek.host import process
    from leafpeek.tools import browser_app, browser_check, browser_share, build_templates, collect, doctor, events, info, items, label, minimap_font, overlay, read, record, rules, run, tables

    return [run.COMMAND, overlay.COMMAND, read.COMMAND, events.COMMAND, record.COMMAND, collect.COMMAND, info.COMMAND, items.COMMAND, tables.COMMAND, label.COMMAND,
            build_templates.COMMAND, minimap_font.COMMAND, doctor.COMMAND, rules.COMMAND, browser_check.COMMAND, browser_share.COMMAND, browser_app.COMMAND, process.COMMAND]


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


def main(argv: Sequence[str] | None = None) -> int:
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
    return args.run(args)
