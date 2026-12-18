# Implement round 2

Branch `localhost`, worktree `.claude/worktrees/localhost` on the Windows PC. Merging into main is left to whoever moves the
item on.

## Review round 1's four fixes

1. **An `Origin` with no scheme.** `tests/test_quiet_server.py`: `"localhost:8770"` is among the refused `Origin`s of
   `test_an_origin_that_is_not_the_page_its_host_names_is_refused`. With `origin.startswith("http://")` taken out of
   `own_post`, that case fails, and only it:

   ```
   FAILED tests/test_quiet_server.py::test_an_origin_that_is_not_the_page_its_host_names_is_refused[localhost:8770-localhost:8770]
   1 failed, 37 passed in 0.19s
   ```

   Put back; `git diff leafpeek` is empty.
2. **A `Host` with two ports.** `"localhost:8770:8770"` is in `REFUSED`, so it is checked by `own_host` and, as a
   rebinding pair, by `own_post`. It was refused already: the part before the last colon, `localhost:8770`, is not one of
   the names.
3. **`docs/displays.md`, the browser tools' section.** "their pages open at `localhost` too" became: "The pages of
   `browser-check`, `browser-share` and `browser-app` also open at http://localhost:<port>; readers keep 127.0.0.1."
4. **`docs/displays.md`, the page's two names.** "the two names that always mean this computer" became "the two names for
   this computer": a program listening on `[::1]` can take `localhost` (the spec's Risks).

## Test result

Run just now in this worktree on Windows, with the main tree's `.venv` by its path:

- `tests/test_quiet_server.py`: 38 passed.
- `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.
- **Not run:** the full suite on Windows (after the owner's two-computer test). The Mac ran it at review: 4429 passed, 112
  skipped. Criterion 7, Safari, goes to the owner's QA.

## Records changed

None in this round.

## Rejections answered

Review round 1 ended DONE with the four fixes above; all four are made.
