# Implement round 1

Branch `party-quester`, worktree `.claude/worktrees/party-quester`. Not merged. The branch has main and `minimap-wreath` in it.

## What was done

1. **Names that a shared picture can have.** `Slot.could_be`, with the slot's number beside it, for shipped and learned pictures. Glowing Dust's picture comes from the owner's cut. Several pictures of one name count as one item in a browser's pictures.
2. **The mouse names such an item,** in LeafPeek's own pictures and in a browser's (`Pointing` in `leafpeek/engine/learning.py`).
3. **What the plugin remembers:** `leafpeek/plugins/party_quester/stacks.py`.
4. **Card, page, Overview and `data`:** `main.py`. `plugin.yaml` has `on: false`.
5. **Records and documents,** as the plan lists them. `docs/privacy.md` needed no change: nothing is kept or sent.

No file under `web/` or `leafpeek/host/web/app/` changed, so the app was not built again.

## Tests

- **Near tests, on the Mac:** 3534 passed, 2 skipped (both can run only on Windows). `tests/test_reader_in_browser.py` ran. Another run of the host's, the pages' and the build's tests: 1088 passed, 1 skipped.
- **Each rule was broken on purpose,** in `Pointing`, `stacks.py` and `main.py`, to see a test fail. Rules that no test noticed got a test, were made simpler or were taken out, but for one left as it is: that pointing in another part of the tab takes the name from the places of the part before (`stacks.py`, `_name`). The rule on coming back into sight ends those in the cases that were tried.
- **208 recorded pictures** read as before, but for `could_be` and the number beside it (criterion 4).
- `leafpeek check-rules leafpeek/` exits 0. `tcw validate`: no errors.
- **Not run:** the whole suite, anything on Windows, and the website's own tests. One of those, `official-web-app/test/browser/share.test.ts`, lists the plugins and was changed for the fourth one without being run.

## What the spec or the plan got wrong

- **"Covered" cannot be asked in a browser's pictures** for an item whose outline touches its slot's frame. So only a slot that the hand hides counts as unread. The spec says so now.
- **Under the hand the number often does not read.** Then the card says to move the mouse off the item. The spec has no such line.
- **For Coupon and Pass the card also says that the number can be typed,** since pointing at them names them only where `leafpeek run` can learn them.
- **The kit asks a plugin for its `data` before it draws.** The numbers would have been those of the state before, so they are filled in at the drawing.
- **New risks in the spec:** sorting among unknown items goes unnoticed, and with a look-alike right above or below the mouse has to be at the slot's lower edge.

## Open

- **Coupon's and Pass's own pictures** wait for the owner's answer. The code for several pictures of one item is there and is tested with made pictures.
- **Kerning City rests on guesses,** as the spec says. That includes the last stage's title on Windows, which no test covers.
