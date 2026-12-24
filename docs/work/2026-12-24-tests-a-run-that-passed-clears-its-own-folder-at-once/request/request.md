On 2026-12-24 about 200 runs on the Windows PC left 9 GB in `C:\Temp\leafpeek-tests`, mostly browser profiles, and the disk came down to 8 GB. `tests/conftest.py` clears a run's folder only when it is older than 6 hours.

To do: a run in which nothing failed deletes its own folder at its end. One with a failure keeps it, for looking into.
