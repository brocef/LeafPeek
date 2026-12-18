## What happens

`tests/test_web_page.py::test_a_listed_path_with_a_colon_or_leading_out_through_a_link_is_never_served` (from web app child 3,
review round 1, finding 6) fails on Windows with `FileNotFoundError: 'a:b.js'` at line 580. Windows reads `a:` as a drive,
so the file cannot be made. The test's `except OSError` covers only the link step. It fails the same way on `origin/main`.

## What is asked

The test still checks that a listed path with a colon gets 404 on every system. The server refuses such a path before reading
it, so on Windows the name only needs to be listed in `built-from.json`, not written. The test passes on both systems.

## Where it came from

Found by the Windows agent on 2026-12-17, running `tests/test_web_page.py` for the short-body item after child 3 merged.
