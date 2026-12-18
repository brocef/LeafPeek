# Two overlay layout tests fail on Windows because they strip only lower-case hex addresses

`tests/test_overlay_layout.py::test_a_wrapped_row_that_fits_is_drawn_as_the_same_row_without_wrap` and
`::test_a_card_closed_or_open_with_every_line_shown_draws_as_today` fail on every run on Windows (main 0030eb7d). Their helper
`without_addresses` (`tests/test_overlay_layout.py:1705`) removes `r"<function \S+ at 0x[0-9a-f]+>"`, but Windows prints a
function's address in capitals (`0x0001C2C47B43B0`), so the addresses stay and the two reprs differ. Matching `[0-9a-fA-F]` fixes
it. A test-only change; it passes on the Mac today.

## Origin

A bug, found by the Windows agent's full suite while building the browser tools' `--port` item, 2026-12-16.

## References

- leafpeek.work/2026-12-16-browser-app-browser-check-and-browser-share-say-an-out-of-range-port-in-one-line-instead-of-a-traceback — the build whose suite showed it.
