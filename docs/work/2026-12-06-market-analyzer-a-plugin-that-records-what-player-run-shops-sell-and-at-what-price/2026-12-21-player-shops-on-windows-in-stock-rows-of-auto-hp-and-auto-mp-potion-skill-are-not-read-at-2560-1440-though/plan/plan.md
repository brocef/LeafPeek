# Plan: in-stock rows of Auto HP and Auto MP Potion Skill are not read

## Steps

1. **The failing tests.**
   - Create `tests/test_shop_in_stock_rows.py`. Each crop is halved (`[::2, ::2]`) and placed at window x `ROW_PLACE[0] + 1`
     and y `ROW_PLACE[1]`, in a black window as large as `test_shop_covers.window_with`'s. It is then read with
     `player_shop.read_window` under the `windows` font set.
   - The tests:
     - the three list crops give the rows in spec criterion 1;
     - the two single-row crops each read with count 1;
     - placed so, the crops' slot/text boundary falls at the same window columns as `row-bazlud.png`'s at x 5;
     - every hand picture's hand-coloured pixels touch only black, white, `HAND`, `HAND_SHADES` or transparency;
     - `hand_hides` is False on the lined-up Auto HP slot's place after the "1".
   - Done when the thumb 124, thumb 62, single-row and `hand_hides` tests fail on the current code, and the boundary, thumb 0
     and hand-picture tests pass. Record the failing output.
   - These tests need `slots.BESIDE_HAND`. Until step 2, the hand-picture test spells out the same list inline. Step 2 then
     points it at the constant.
2. **The rule.**
   - Change `leafpeek/builtin/slots.py`:
     - add `BESIDE_HAND` (`HAND`, `HAND_SHADES`, black, white), with the measurement in its comment;
     - add `_hand_like(area)`: the `HAND` pixels whose four neighbours inside the area are all `BESIDE_HAND`;
     - in the game's own pictures, `hand_hides` counts only `_hand_like` pixels for `HIDES` and `HAND_BODY`;
     - leave the browser branch as it is.
   - Done when the new file passes in full, and so do `tests/test_shop_covers.py`, `tests/test_inventory.py` and
     `tests/test_shop.py`, with `HIDING` unchanged.
3. **The wider tests.**
   - Run the files in spec criterion 5. Done when all pass.
   - A failure there that comes from the rule goes back to step 2. No test is loosened.
   - Corrected after review round 1: that list was not the whole sweep. `in_plain_view` also decides `covered` in
     `tests/test_remembered_on_real_pictures.py` (and `tests/test_tier_icons.py`, which imports it), which round 1 did not
     run. Ten inventory crops there now read slot 11 as in plain view, which is right (spec goal 3). Run those files too.
4. **The crops' README.** In `tests/fixtures/windows/in-stock-rows/README.md`:
   - say the crops were cut one interface column right of `ROW_PLACE`, so crop column 0 is window column 6;
   - give the boundary-column evidence, and how the tests place them;
   - add that every row now reads.
5. **Documentation Sync** (below), then `leafpeek check-rules leafpeek/` and `tcw validate`.

## Documentation Sync

- `docs/design.md` [Design-Decision], line 862 ("colour checks catch other covers"):
  - in the game's own pictures, only hand-coloured pixels that touch nothing but black, white or the hand's colours count;
  - every recorded form keeps that, while an item's picture can share the hand's lightest cream (Auto HP Potion Skill);
  - this item's ID.
- The capabilities `reading/player-shops`, `reading/shops` and `reading/inventory`: the same clause in their shared gap
  sentence, following `tcw capabilities procedure create`.
- `docs/release-notes/upcoming/2026-12-21-player-shops-on-windows-in-stock-rows-of-auto-hp-and-auto-mp-potion-skill-are-not-read-at-2560-1440-though.md`
  [User-Visible], under `## Fixed`. Text: "Counts on items whose picture has the mouse pointer's light cream colour beside
  the number (such as Auto HP and Auto MP Potion Skill) are read, in shops and the inventory; such rows in player shops were
  left unread."
- These do not fire:
  - README, examples, plugins, displays, CONTRIBUTING and AGENTS: no interface or workflow change;
  - recordings, game data and items: no change to pictures or tables;
  - compatibility: no listed limit names this; the Windows rows stay "Supported".

## Verification the tests cannot do

- That the reader saw the crops one column left of how they were cut. This is inferred from the boundary column.
  - On the Windows PC, run `tools/investigate/shop_pages.py` (as the request did) with this branch on
    `shop-identical-pages-1`. Pages 2 to 4 should read 6 of 6.
- That no Mac recording has a count now read short. The recordings are not on this Mac, so this rests on the hand pictures'
  property and on the tests.
