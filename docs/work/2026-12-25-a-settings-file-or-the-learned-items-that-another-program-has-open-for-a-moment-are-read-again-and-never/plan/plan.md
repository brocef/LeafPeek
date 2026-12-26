# Plan

1. Tests for `leafpeek/held.py`, then the module.
2. Tests of `settings.File` for criteria 1 to 6 and 9, then `leafpeek/host/settings.py`.
3. Tests for `read_values`, `data_folder` and the command line, then the code (`leafpeek/cli.py` catches it).
4. Tests for `SeenItems` and the engine, then the code.
5. Measure a start, and the host's step with a held file; see that the overlay's drawing does not wait for it.
6. `docs/plugins.md` (Settings), `docs/design.md`, a release note.
7. The full suite on Windows.
