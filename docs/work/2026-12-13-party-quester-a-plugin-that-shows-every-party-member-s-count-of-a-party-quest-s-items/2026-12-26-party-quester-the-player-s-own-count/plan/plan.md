# Plan: Party Quester, the player's own count

Each step writes its tests first, sees them fail, and leaves the near tests passing. Numbers in brackets are the spec's acceptance criteria.

## 1. The names that a shared picture can have

- `tests/test_party_quest_reading.py` (new): the cuts laid into a whole inventory window, exact and through a browser's pictures of both systems (1, 2); made pictures in place of Coupon's and Pass's, at each place in the range (3); the slots of today's fixtures as before (4).
- `leafpeek/tables/icons.py`: `could_be(name, tab)`.
- `leafpeek/tables/pictures.json` and `leafpeek/tables/item-pictures/`: Glowing Dust, from the cut `-174140`, its number cleared.
- `leafpeek/tables/items.py`: `_clearly_nearest` takes the pictures of one name for one item; `picture_known(name)`.
- `leafpeek/builtin/inventory.py`: `Slot.could_be`, and `count` beside it.
- `leafpeek/engine/learning.py`: the same for learned pictures, in `Learner._inventory` and `name_learned`; a doubted picture gives no `could_be`.

## 2. The mouse names it

- The same test file: the hand drawn over the item, the last uncovered look, an unread slot under either point, two new pictures in a row, a picture sent again, the edge (6, 21). For LeafPeek's own pictures in `tests/test_shared_pictures.py`.
- `leafpeek/engine/learning.py`: `Pointing`, for a browser's pictures; `Learner._under_mouse` gives nothing where a slot under a point is unread.
- `leafpeek/engine/loop.py`: calls `Pointing` after `name_learned`, for a browser alone.

## 3. What the plugin remembers

- `tests/test_party_quester.py` (new), with states made by hand: 7 to 15, 22.
- `leafpeek/plugins/party_quester/stacks.py` (new): the looks at the Etc tab, the confirmed places, what ends them, and the 0.

## 4. The card, the page and what part B gets

- The same test file: 16 to 19, 23, 24, and the whole way from pictures to the card.
- `leafpeek/plugins/party_quester/main.py`, `plugin.yaml` (`on: false`), `__init__.py`.
- `tests/test_minimap.py`: the drawn titles (20).
- Tests that list the plugins that come with LeafPeek.

## 5. Records and documents

- Taxonomy: `party-quest`, `party-quest-count`. Capabilities: `plugins/party-quester` new, `reading/inventory` changed.
- **Documentation Sync:** `README.md` (plugins), `docs/bundled-plugins.md`, `docs/plugins.md` (`could_be`, the table of plugins), `docs/items.md` (shared pictures, 101 pictures), `docs/design.md`, `docs/compatibility.md`, `docs/privacy.md` if its text on plugins changes, and the release note. Not fired: the engine's exported names, the displays' messages, the look, `docs/game-data.md` (no table's columns change).
- `npm run build:app` where the built app changes.

## 6. Verification

- The near tests, `tests/test_reader_in_browser.py` with `-rs`, `leafpeek check-rules leafpeek/`, `tcw validate`.
- **Seen by eye:** the card drawn in each state.
- **Not to be tested here:** the game itself. No picture of Kerning City's quest exists, and none of the mouse on Glowing Dust with its description. The QA plan has both.
