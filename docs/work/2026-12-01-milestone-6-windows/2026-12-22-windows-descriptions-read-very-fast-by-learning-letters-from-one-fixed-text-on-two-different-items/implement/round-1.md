# Implement round 1: "Very Fast" read by letters from one fixed text

The first round; there is no earlier rejection. The change is commit be5fae40 of 2026-12-22, in main since then and in version 0.2.0. This round, the spec and the QA plan were written on 2026-12-26 on branch `very-fast-records`, which holds records only.

## What was done, by plan step

1. **The item of an Attack Speed's line:** `value_boxes` in `leafpeek/builtin/descriptions.py`.
2. **The rule:** `_agreed` and `_one_speed` in `leafpeek/tools/description_font.py`.
3. **The output:** `learn(one_text=...)`; the tool prints the letters, the text and the number of items.
4. **The lines:** `tests/fixtures/windows/bold12/216.png` and `217.png`; "V" and "y" in `leafpeek/builtin/templates/windows/bold12.json`.
5. **The tests** in `tests/test_windows_bold12.py`, from "Very Fast also fits Fast" on.
6. **The comparison** over the kept pictures was made with the change; its numbers were not kept in these records.
7. **Documents:** design section 9, `docs/recordings.md`, `docs/compatibility.md`, the capability, and `tasks/win-item-descriptions.yaml`.

## Tests, run just now

`pytest tests/test_windows_bold12.py` on Windows at main 3b51b9b1: 50 passed, 1 skipped.
