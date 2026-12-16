"""The one-line messages for a port a LeafPeek command cannot use: one no system has, or one another program listens on.
Standard library only, so that importing leafpeek.cli stays light (tests/test_cli_openblas.py)."""

from __future__ import annotations

HIGHEST = 65535


def out_of_range(port: int, what: str, default: int) -> str | None:
    """None for a port from 0 to 65535; otherwise the line to print. Binding such a port raises OverflowError, not OSError,
    so a command checks this first."""
    if 0 <= port <= HIGHEST:
        return None
    return f"{what} on port {port}: a port is a number from 0 to {HIGHEST}; start with --port and another number, for example --port {default}."


def in_use(port: int, what: str, error: OSError) -> str:
    """The line for a port that could not be bound, suggesting the next one up (the one below, for the highest)."""
    other = port + 1 if port < HIGHEST else port - 1
    return (f"{what} on port {port}: {error.strerror or error}. Another program, perhaps another LeafPeek, is using it; "
            f"start with --port and another number, for example --port {other}.")
