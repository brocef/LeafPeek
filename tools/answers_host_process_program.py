"""As `answers_host_process.py`, and where a test starts `leafpeek host-process`, the program `leafpeek` in Rust itself is started, in place of leafpeek-dev's.

    PYTHONPATH=.:tools .venv/bin/python -m pytest -n 0 -p answers_host_process_program tests/test_host_process.py tests/test_host_process_less.py tests/test_host_process_server.py"""

from __future__ import annotations

from typing import Any

import answers_host_process as base
from answers_host_process import *  # noqa: F403 - its fixtures and what pytest calls

own = base.platform.processes


class Starts:
    def __init__(self) -> None:
        self._own = own()

    def start(self, command: list[str], **more: Any) -> Any:
        if command[1:2] == ["host-process"] and command[0] == str(base.RUST):
            command = [str(base.RUST.with_name("leafpeek")), *command[1:]]
        return self._own.start(command, **more)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._own, name)


base.platform.processes = Starts
