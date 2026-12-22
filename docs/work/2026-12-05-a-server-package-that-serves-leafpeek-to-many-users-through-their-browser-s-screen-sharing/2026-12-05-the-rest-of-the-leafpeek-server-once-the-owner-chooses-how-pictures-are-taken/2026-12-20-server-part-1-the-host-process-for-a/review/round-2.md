---
verdict: rejected
judges: 2
---

# Review round 2

**Who reviewed:** a second independent, read-only agent, at 6baeb9a5: NOT DONE, with two points to fix before merging. The orchestrator read the round's change. It wrote none of the code.

**What holds:** round 1's five points are answered. Cut texts leave no half of a folder; the slowest of 3,032 hostile texts took 0.09 s; standard error is whole; hosts that do not hide are as before. Full run at 6baeb9a5: 9295 passed, 154 skipped; timing 78 passed; exit 0.

## What implement must do: these two, and nothing more

1. **A `G` can end the process on Python 3.13** (`process.py`, the `G` branch). `self.host.page(…)` is now called outside `_page`, and `OSError` is no longer caught there. On 3.13, `Path.exists()` raises `PermissionError` for a `web` folder that cannot be opened. Find the page inside `_page`'s `try`. The test makes `Host.page` raise the error, so that it does not depend on the Python in use.
2. **A known folder shows on a Mac in the error of a library that cannot be loaded.** macOS also names `/System/Volumes/Preboot/Cryptexes/OS<whole path>`. Reproduced with a real process: the `--plugins` folder stood whole in a plugin's log. Add this prefix, also with `/private` after it, and make the room allowed before a folder fit it.

## For an item of its own

Known folders inside the encoded part of a web address, or after a JSON-escaped sign such as `\u300c`. Seen only in made-up texts; filed.
