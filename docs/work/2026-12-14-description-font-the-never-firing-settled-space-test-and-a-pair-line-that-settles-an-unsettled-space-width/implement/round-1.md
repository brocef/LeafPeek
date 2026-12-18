# Implement round 1

Branch `description-font-spacing`, commit 9a025a7b, on its own, with the predicted item after it on the same branch.

- `leafpeek/tools/description_font.py`, `_changed`: a two-line comment above the settled-space check (D1).
- `leafpeek/tools/description_font.py`, `learn`'s docstring: the parenthesis now says when a pair line may settle the space's
  width, and why it is set aside otherwise (D2).
- Checked against the real pictures: dry runs on Windows of `--font-set windows` for bold14 (52 letters, space settled at 4)
  and bold12 (18 letters, space the Mac's 3, unsettled) set no line aside for a pair. The only pair line, tt, is taken.

## Test result

`tests/test_description_font.py`: 57 passed. `leafpeek check-rules leafpeek/`: exit 0. The full suite ran with the predicted
item; see its round.

## Records changed

None.
