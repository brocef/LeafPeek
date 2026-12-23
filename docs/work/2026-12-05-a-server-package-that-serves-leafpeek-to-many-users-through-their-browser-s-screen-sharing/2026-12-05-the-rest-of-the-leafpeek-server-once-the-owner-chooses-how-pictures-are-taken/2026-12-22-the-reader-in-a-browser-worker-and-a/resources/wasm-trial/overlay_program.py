"""With `--overlay`: `leafpeek overlay` as a program of its own, which gets the newest view as a line and gives the player's clicks as lines (docs/displays.md).

It runs only while views come: from the start of a share until its end, or until nothing came for SILENT seconds (the page is gone, or its reader hangs). When it
ends, all it drew is gone. Views are held in memory only, and only the newest."""
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

SILENT = 5.0  # seconds without a view; the worker gives one at least each second
ENDS_WITHIN = 5.0  # seconds the program has to end by itself once its input is closed
MOST_MESSAGES = 100


class _Run:
    """One run of the program."""

    def __init__(self, command: list[str], folder: Path, repository: Path, turn: threading.Condition) -> None:
        self._turn = turn
        self._newest: str | None = None
        self.messages: list[object] = []
        self.over = False  # nothing more goes to it
        self.silent = False  # it was ended because no view came
        folder.mkdir(parents=True, exist_ok=True)
        # Its places and its log stay out of the player's own LeafPeek folder. A process group of its own: Ctrl+C in the terminal is for this program, which then
        # ends it. If this program is killed, its input closes and it ends by itself.
        apart = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"process_group": 0}
        self.process = subprocess.Popen(command, cwd=repository, env={**os.environ, "LEAFPEEK_DATA": str(folder), "PYTHONPATH": str(repository)},
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8", **apart)
        self._writer = threading.Thread(target=self._write, daemon=True)
        self._writer.start()
        threading.Thread(target=self._read, daemon=True).start()

    def give(self, view: str) -> None:
        """A newer view takes the place of one that still waits. Called with the turn."""
        self._newest = view
        self._turn.notify_all()

    def finish(self) -> None:
        """Called with the turn."""
        self.over = True
        self._turn.notify_all()

    def gone(self) -> None:
        """Waits until it has ended, and ends it if it does not."""
        try:
            self.process.wait(ENDS_WITHIN)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()

    def _write(self) -> None:
        try:
            while True:
                with self._turn:
                    came = self._turn.wait_for(lambda: self._newest is not None or self.over, SILENT)
                    if not came:
                        self.silent = self.over = True
                    if self.over:
                        break
                    view, self._newest = self._newest, None
                self.process.stdin.write(view + "\n")
                self.process.stdin.flush()
        except OSError:  # it ended
            pass
        try:
            self.process.stdin.close()
        except OSError:
            pass
        self.gone()

    def _read(self) -> None:
        for line in self.process.stdout:
            try:
                message = json.loads(line)
            except ValueError:
                continue
            with self._turn:
                self.messages = [*self.messages, message][-MOST_MESSAGES:]
                self._turn.notify_all()
        with self._turn:
            self.over = True
            self._turn.notify_all()


class OverlayProgram:
    def __init__(self, folder: Path, repository: Path, command: list[str] | None = None) -> None:
        self._command = command or [sys.executable, "-m", "leafpeek", "overlay"]
        self._folder, self._repository = folder, repository
        self._turn = threading.Condition()
        self._run: _Run | None = None

    def start(self) -> None:
        """A share begins."""
        self.end()
        with self._turn:
            self._run = _Run(self._command, self._folder, self._repository, self._turn)

    def view(self, text: str) -> str:
        """The newest view, one line. "running", or "closed" when the player closed the overlay or it failed: then it comes back with the next share."""
        with self._turn:
            if self._run is None:
                return "closed"
            if self._run.over:
                if not self._run.silent:
                    return "closed"
                self._run = _Run(self._command, self._folder, self._repository, self._turn)  # the reader is back
            self._run.give(text)
            return "running"

    def messages(self, wait: float) -> tuple[str, list[object]]:
        """What the player did on the overlay, as soon as there is something, or nothing after `wait` seconds."""
        def closed() -> bool:
            return self._run is None or self._run.over and not self._run.silent
        with self._turn:
            self._turn.wait_for(lambda: closed() or self._run.messages, wait)
            if self._run is None:
                return "closed", []
            found, self._run.messages = self._run.messages, []
            return "closed" if closed() else "running", found

    def end(self) -> None:
        """The share ended, or this program does. Afterwards the overlay is gone."""
        with self._turn:
            run, self._run = self._run, None
            if run is not None:
                run.finish()
            self._turn.notify_all()
        if run is not None:
            run.gone()
