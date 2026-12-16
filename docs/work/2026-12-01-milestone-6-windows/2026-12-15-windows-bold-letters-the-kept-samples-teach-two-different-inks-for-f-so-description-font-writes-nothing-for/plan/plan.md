# Plan

1. `shown_forms` in `leafpeek/builtin/descriptions.py`.
2. `_settle` tries each form (`leafpeek/tools/description_font.py`).
3. Tests in `tests/test_description_font.py`.
4. The real run of `description-font --font-set windows`.
5. Commit the taken lines as crops in `tests/fixtures/windows/bold14`.
6. Update `tests/test_windows_bold.py`.
7. One sentence in `docs/recordings.md` on "(M)" and "(F)".
8. The full suite on Windows, then on the Mac after the merge.
