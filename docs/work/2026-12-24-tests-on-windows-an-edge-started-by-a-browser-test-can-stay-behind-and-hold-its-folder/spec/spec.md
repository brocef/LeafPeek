# Spec: a test's browser ends with the program that started it

## Cause

The browser began at 15:13:17, in a run that ended by itself at about that time: a test in another worker sent half a letter to pytest-xdist, which then ended the whole run and killed its workers. The `finally` that ends the browser never ran in the worker that was killed.

- **Shown:** a Python that starts a headless Edge through `chromium.start` and is then killed leaves Edge running.
- **Inferred:** the missing parent of the Edge that was found was such a worker. The times fit; its number was not written down anywhere.
- **Not the cause:** `terminate`. Edge ended with all its programs when it was ended 0 to 4 seconds after its start (seven tries), so nothing is started anew.

A run that is stopped by hand can do the same.

## Decision

`tools/browser_reading/chromium.py`, `start`: on Windows the browser is put in a job object of its own, made as LeafPeek makes one for each plugin (`leafpeek/platform/win/_jobs.py`, "kill on close"). Windows closes the job with the program that made it, however that ends. All tests and tools that start a browser go through `start`, so nothing else changes.

As with LeafPeek's plugins, a moment of about 1.5 ms between the start and the job is accepted.

**Not on a Mac or Linux:** they have nothing of the kind, and a browser whose worker is killed stays there as before.

## Criteria

1. On Windows a browser is gone after the program that started it was killed (`test_a_browser_ends_with_the_program_that_started_it_even_when_that_one_is_killed`, with a real browser).
2. All tests that use a browser pass as before.
3. Only browsers that `start` started are ended, never the person's own.
