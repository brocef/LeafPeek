# Plan: Stop the Mac's tinted-digit check losing counts beside one item picture

The spec decides to change no code: the reported losses are the remains of a count recorded in the kept picture, and
`_tinted` changes no reading in any recorded frame or in the pointer sweep. So this plan has no code steps. It says how the
item is checked and closed, and how it sits beside the other item that touches `slots.count`.

## Steps

1. **Implement records that nothing was changed.** Write the implement round saying that, per the spec's decision, no file
   under `leafpeek/`, `tests/` or `docs/` outside this item's folder changes. Done when `git show --stat` of the round's
   commit lists only files under
   `docs/work/2026-12-06-stop-the-mac-s-tinted-digit-check-losing-counts-beside-one-item-picture/` (spec criterion 5).
2. **Review re-runs the spec's measurements** against `main` at that time, rebuilding the scratch scripts from the spec's
   descriptions if they have been cleared (`artloss.py`, `sound2.py`, `replay.py`, `sweep.py`, `variants.py` in
   `/private/tmp/claude-501/s/756149184907/scratchpad/tinted/`):
   - criterion 1: Aquamarine Ore's kept picture reads 13, and the tinted pixels found at column 8 are the six listed;
   - criterion 2: with each recorded count cleared, no refusal through `_tinted` beside the 99 pictures whose count is found;
   - criterion 3: every recorded frame, no `slots.count` call differs with `_tinted` always saying no (read only in the
     owner's data folder; the script writes nothing there);
   - criterion 4: the every-place sweep, 0 read wrong.
   If any of these fails (for example, a new recording shows real art with tinted colours beside a count), the review sends
   the item back to spec, where sketch 1 ("some", spec Design) is the change to measure.
3. **Close.** With review accepted, the item goes to completed through qa as the project's stages say. QA is batched with the
   owner's other QA at the end of the run; the QA plan comment says only that counts read as before.

The orchestrator may instead discard the item at this point (`tcw work advance <slug> --to discarded --reason ...`), since
there is nothing to implement; the spec then stands as the record. That is the orchestrator's choice; this plan does not
make it.

## Order beside the player shop rows item

`2026-12-13-player-shop-rows-read-rows-covered-only-beyond-their-text-and-counts-beside-icons-that-share-the-pointer-s`
changes `slots.py:21` (adds `HAND_BODY`) and `:132` (the hand check, through a new `_hand_hides`). This item changes no line
of `slots.py`, so there is no conflict and either may land first. The spec's measurements were made with and without that
item's hand check in place (the sweep and the recordings gave the same numbers both ways). If review of this item runs after
the shop item has landed, criterion 4 then measures the combined code directly.

## Documentation Sync

- `docs/design.md`: checked. Its inventory entry ("a count that the mouse hides ... part of a further digit shows",
  line 738) stays true; no change.
- `docs/items.md`: checked. Lines 22-26 already say the kept pictures are cropped slots. Whether to add "they hold the
  count that was on screen; clear it before drawing a new one" belongs with the test-helper change the spec's Risks
  mention, not here.
- Capabilities and taxonomy: no change (`capabilities.yaml` declares nothing).
- README and changelog: nothing a user sees changes.

## Verification

The spec's criteria 1 to 4 are measurements, not tests in the repository; step 2 is how they are checked. No test is added:
a test of "nothing changed" would only repeat the existing ones (`tests/test_inventory.py`, `tests/test_shop.py`), which
pass with and without `_tinted`.
