"""The collection tasks in the repository's tasks/ folder: each loads, and names a work item that exists (docs/recordings.md,
"Collection tasks"). With no task files there is nothing to check, which is allowed: every task can be finished."""

from __future__ import annotations

from pathlib import Path

import pytest

from leafpeek.devtools.development.tasks import load

REPOSITORY = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("path", sorted((REPOSITORY / "tasks").glob("*.yaml")), ids=lambda p: p.name)
def test_each_task_in_the_repository_loads_and_names_a_work_item_that_exists(path):
    task = load(path)
    item = REPOSITORY / "docs" / "work" / task.work.removeprefix("leafpeek.work/")
    assert (item / "tcw-work-item.yaml").exists(), f"{path.name} names {task.work}, which is not in docs/work"
