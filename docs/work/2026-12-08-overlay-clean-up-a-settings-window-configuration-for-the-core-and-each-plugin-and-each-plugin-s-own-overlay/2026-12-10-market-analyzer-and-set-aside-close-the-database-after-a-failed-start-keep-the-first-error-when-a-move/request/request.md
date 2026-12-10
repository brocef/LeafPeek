Found by review round 1 of the wrong-kind values item (2026-12-10); none loses data.
1. leafpeek/plugins/market_analyzer/store.py, `Store.__init__`: an error after the `try` (the ADDED migration, or `update visits set finished = 1`) leaves `self._db`, the connection to the file, open; `opened` then uses ":memory:". Seen with a read-only file and with another program holding a lock. Close it before falling back.
2. leafpeek/plugin.py `_move`: if both `unlink(source)` and `unlink(target)` fail, the file is left under two names and the first error is lost. Report both.
3. On a disk without hard links, each run says "scans.sqlite3 could not be opened (Operation not supported)", which does not say the file was found damaged. Say that it is damaged and could not be moved aside.
