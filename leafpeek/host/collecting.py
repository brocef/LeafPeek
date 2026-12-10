"""Collecting recordings and captures for collection tasks, as the Development plugin asks (docs/recordings.md, "Collection tasks").

Only `leafpeek run` with LEAFPEEK_DEVELOPMENT=1 makes a collector, and the host passes it requests only from the Development plugin
(design section 12.5). Nothing here imports from `leafpeek/devtools/`, which a packaged release leaves out."""

from __future__ import annotations

import logging
import re
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from leafpeek.frames.clips import Clips

log = logging.getLogger("leafpeek")
TASK = re.compile(r"[a-z0-9][a-z0-9-]{0,59}")  # a task's id: no `/`, `.` or `..`, so it cannot lead out of the tasks folder
LONGEST = 600  # seconds one task recording may last: about 3 GB, at about 300 MB a minute
KINDS = ("capture", "record", "stop")
LAST = ".last"  # in a task's results folder: the highest number a result of it has been given


class TaskCollector:
    """Passes a task's requests to Clips, with the result's path in `folder / <task>` and the notes `task <task>`."""

    def __init__(self, clips: Clips, folder: Path) -> None:
        """`folder` is `<data folder>/tasks`, worked out once, so that a change of data folder while running cannot move results."""
        self._clips = clips
        self.folder = folder

    def next_name(self, task: str) -> str:
        """`<task>-<n>`, `n` one more than the larger of the highest number kept in `.last` and the highest result there, so the
        number of a deleted result is never used again, even the highest's."""
        pattern = re.compile(re.escape(task) + r"-([0-9]+)")
        try:
            numbers = [int(m.group(1)) for p in (self.folder / task).iterdir() if (m := pattern.fullmatch(p.name))]
        except OSError:  # no folder yet
            numbers = []
        return f"{task}-{max(self._last(task), *numbers, 0) + 1}"

    def _last(self, task: str) -> int:
        """The highest number used, kept in the task's results folder; 0 when there is none, or it cannot be read."""
        try:
            return int((self.folder / task / LAST).read_text(encoding="utf-8").strip())
        except FileNotFoundError:
            return 0
        except (OSError, ValueError) as error:
            log.warning("the highest number used for the collection task %s could not be read (%s); the results there are used instead", task, error)
            return 0

    def _keep(self, task: str, name: str) -> Callable[[], None]:
        """Writes `name`'s number to `.last` before the result is started, making the task's folder if need be. Returns what
        puts things back as they were, for a refusal, which leaves nothing behind: the folder it made, or the number before."""
        folder, number = self.folder / task, name.rsplit("-", 1)[1]
        made = [f for f in (folder, self.folder) if not f.is_dir()]  # the folders it makes, the innermost first
        try:
            before = (folder / LAST).read_text(encoding="utf-8")
        except OSError:
            before = None
        folder.mkdir(parents=True, exist_ok=True)
        (folder / LAST).write_text(number + "\n", encoding="utf-8")

        def undo() -> None:
            try:
                if before is not None:
                    (folder / LAST).write_text(before, encoding="utf-8")
                else:
                    (folder / LAST).unlink(missing_ok=True)
                    for made_folder in made:
                        made_folder.rmdir()  # empty unless something else wrote there meanwhile, in which case it stays
            except OSError as error:
                log.warning("after a refused request of the collection task %s, %s could not be put back: %s", task, folder, error)

        return undo

    def end(self) -> None:
        """Ends any task recording, as when the Development plugin ends (turned off, or crashed): it alone starts them. The
        recording's `saved` or `failed` goes to the plugin's next run, if there is one by then."""
        try:
            if self._clips.stop_recording():
                log.info("the Development plugin ended, so its task recording was stopped")
        except Exception:
            log.exception("the task recording could not be stopped when the Development plugin ended")

    def ask(self, message: Mapping[str, Any], answer: Callable[[dict[str, Any]], object]) -> None:
        """Does what `message` (a `collect`) asks, and calls `answer` with each `collected`. Never raises."""
        task, kind = message.get("task"), message.get("kind")
        name = ""

        def tell(status: str, text: str) -> None:
            answer({"type": "collected", "task": task if isinstance(task, str) else "", "kind": kind if isinstance(kind, str) else "",
                    "status": status, "name": name, "text": text})

        if kind not in KINDS:
            return tell("refused", f"kind must be one of {', '.join(KINDS)}")
        # `stop` names no task: there is one task recording at most, and the Development plugin sends it when it starts, to end
        # one left by a run of it that crashed.
        if kind != "stop" and (not isinstance(task, str) or not TASK.fullmatch(task)):
            return tell("refused", "a task's id must be lowercase letters, digits and -, at most 60")
        seconds = message.get("seconds")
        if kind == "record" and (isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or not 1 <= seconds <= LONGEST):
            return tell("refused", f"seconds must be a number from 1 to {LONGEST}")
        try:
            if kind == "stop":
                if not self._clips.stop_recording():
                    tell("refused", "nothing is being recorded")
                return  # the recording's own `saved` follows
            name = self.next_name(task)
            path, notes = self.folder / task / name, f"task {task}"
            # The number is kept before the result is started, so that it is never used again, even if LeafPeek stops part way.
            undo = self._keep(task, name)
            if kind == "capture":
                refused = self._clips.capture_to(path, notes, tell)
            else:
                refused = self._clips.record_to(path, notes, float(seconds), tell)
            if refused:
                undo()  # a refusal leaves nothing behind
        except Exception as error:
            log.exception("the request of the collection task %s could not be done", task)
            return tell("failed", f"it could not be done: {error}")
        if refused:
            name = ""
            tell("refused", refused)
