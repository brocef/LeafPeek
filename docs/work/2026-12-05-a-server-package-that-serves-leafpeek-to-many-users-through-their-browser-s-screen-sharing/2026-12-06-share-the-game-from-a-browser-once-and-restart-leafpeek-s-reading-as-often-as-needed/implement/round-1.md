# Implement, round 1

## What was done, by plan step

1. `leafpeek/tools/browser_check.py`: `Results` (the folder, the readings, `add`) separated from `Check`, which now extends
   it. `tests/test_browser_check.py` passed unchanged (9 passed).
2. `leafpeek/tools/browser_share.py` (new): `Share` serves `/` (the page), `POST /picture` (its own page only: `Host`,
   `Origin`, size, PNG checks), and `GET /latest?after=N` (needs `X-LeafPeek: reader`; waits up to 2 s; never gives a
   picture older than 5 s; answers `X-Share`, the share's run id, also with 204, and `X-Number`, `X-About` rebuilt from the
   page's JSON with only its known fields, each cut to 200 characters). Its server uses daemon threads, so a reader killed
   while waiting holds nothing up. The `browser-share` command prints when pictures start and stop arriving and how many
   every 10 s, and stops on SIGINT or SIGTERM. `leafpeek/tools/browser_share.html` (new): the check's way of taking a
   picture, with no time limit, no `/done`, no giving up: on "still" the last PNG is sent again (marked `again`), on a failed
   send it says the share is not answering and tries again a second later, keeping the stream.
3. `SharedInput` (in `browser_share.py`, not in the framework's inputs): a daemon thread asks `/latest` with a 4 s timeout,
   catches every error and waits a second, starts over from 0 when `X-Share` changes or the number goes down, and hands
   pictures to a `PushInput`, whose `next()` it uses (so a lost share is `STREAM_LOST` after 3 s). `close()` does not wait.
4. `browser-check --shared [--share ADDRESS] --seconds N`: reads from the share with `latest` into `Results`, opens no
   server, prints the same summary; "pictures read" says how many were sent again. With nothing answering, it names
   `leafpeek browser-share` and exits 1. `main(argv)` added for tests.
5. `leafpeek/host/web_page.py` (new): the plugins page and `serve`, moved from `examples/web_page.py`, which imports it; the
   existing `test_the_example_web_page` passes unchanged.
6. `leafpeek/tools/browser_app.py` (new): `host_for(folder, share)` is `Host(SharedInput(share), folder / "browser-app",
   [folder / "plugins"], browser=True)`; the command serves the page, stops on SIGINT or SIGTERM with `host.stop()`. Both
   commands are registered in `leafpeek/cli.py`.
7. `docs/capabilities/tools/browser-share/` (new, Supported), `tools/browser-check` changed, `docs/displays.md` (a new
   section), `README.md`, `docs/design.md` (one sentence).

## Tests, run just now

- `.venv/bin/pytest -q`: 747 passed, 4 skipped.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `tcw validate`: 0 errors, 0 warnings.
- New: `tests/test_browser_share.py` (14 tests: criteria 1–4 and 6) and two in `tests/test_browser_check.py` (criterion 5).
  Red first: the share tests failed on import before the module existed; the two check tests failed before `--shared`; with
  the reader's restart-following line disabled, the restart test fails (and, before its waits were bounded, it hung, so
  every wait in it now gives up after 10 s).

## What the plan or spec got wrong

- **Criterion 3's first test was wrong about where the browser flag comes from.** `SharedInput` cannot make pictures
  browser pictures; the engine's builder says so. The test now checks `browser_app.host_for`'s host instead, which is what
  the request asks for.
- **The progression tracker writes nothing without a session**, so the SIGTERM test starts a session through the page
  first, then checks that `current.json` was saved.
- **`X-Share` is sent with 204 too.** The spec put it only with a picture; a reader waiting for a number the restarted share
  will not reach for a long time gets only 204s, and must see the new id there.
- **The example `examples/web_page.py` is now three lines.** Its page lives in the package; its docstring points there.

## Records changed

`capabilities.yaml`: new `tools/browser-share`, changed `tools/browser-check`; both written and checked against the code.

## Rejections answered

None; the first round.
