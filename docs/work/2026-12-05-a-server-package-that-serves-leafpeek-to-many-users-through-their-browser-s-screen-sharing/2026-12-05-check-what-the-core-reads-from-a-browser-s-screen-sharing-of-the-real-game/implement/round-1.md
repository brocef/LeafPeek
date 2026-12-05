# Implement round 1: `leafpeek browser-check`

## What was done

1. `leafpeek/tools/browser_check.py`: a server on 127.0.0.1 only (Host checked on every request, Origin on every
   POST). `/picture` reads a PNG with `analyse()` and the built-in extensions and answers with the readings; `/done`
   answers with the summary. The first picture and every fifth are kept with their readings in
   `<data folder>/browser-check/<date-time>/`. Bodies over 40 MB, non-PNG bodies and pictures over 16 million pixels
   are refused; any other failure gets a 500 with its reason. The command `browser-check` (`--port 8771`,
   `--seconds 20`) is added to `leafpeek/cli.py`.
2. `leafpeek/tools/browser_check.html`: shares a window with `getDisplayMedia`, reads frames through
   `MediaStreamTrackProcessor` (which gives the pixel format and colour space), or through a `<video>` where that is
   missing, and sends one PNG a second. It is added to package data in `pyproject.toml`.
3. PNG decoding with the pixel limit moved into `leafpeek.engine.inputs.decode_png`, shared with
   `PushInput.submit` (a review finding).
4. `tests/test_browser_check.py`: criteria 1 and 2, plus a header that claims 40000 × 40000 pixels, and the page
   served to its own address with `?seconds=`.
5. Records: capability `tools/browser-check` (Supported), "Checking a browser's pictures" in `docs/displays.md`, a
   README line, and the first run in the epic's `spec/browser-capture-findings.md`.

## Test result

`.venv/bin/pytest -q`, run just now: 575 passed, 4 skipped. `leafpeek check-rules leafpeek/` exits 0;
`tcw validate`: 0 errors.

## What the plan or spec got wrong

- The spec did not say that Chrome sends a new frame only when the shared picture changes. With a still picture the
  page waited forever; it now waits at most a second for each frame and says so.
- The page is opened with `?seconds=`, which the first version refused (found by running it).
- Shared tabs arrive as `I420` and windows as `NV12`: both are video formats.

## Rejections answered

None (first round). The two passes by read-only reviewers are recorded in the review round.

## Autonomous decisions

- The owner decided in chat (2026-12-05) that the web app is React and that there are no plain HTML pages. This page
  stays for now, because nothing replaces it until the server's React app exists. Replacing and removing it is added
  to the held part (`2026-12-05-the-rest-of-the-leafpeek-server-…`) and to the epic spec's decisions.
