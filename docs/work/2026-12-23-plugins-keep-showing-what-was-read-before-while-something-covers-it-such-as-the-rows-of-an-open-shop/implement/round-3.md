# Implement round 3: the Debugger goes by the same rule

Branch `debugger-parts`, from 4dbe990b. Not merged. The first of the later steps: the Debugger asks `RememberedShop` for a player's shop.

## What was built

- **`leafpeek/plugins/debugger/main.py`:** the rows of a player's shop come from `RememberedShop`, which is told of every state. Covered rows are violet with their age, as before.
- **A place past the list's end** says `covered, but the list ends before it`. A cover over empty places looks like more rows.
- **Not changed:** the inventory and an NPC's shop, which keep the Debugger's own memory, and the numbers of the rows, which come from `ShopSlots`.

## The tests that said the opposite

The plan spoke of three. Without the change to the tests, these failed:

| What the old test wanted | Now | Why |
|---|---|---|
| Rows that are alike hide a covered one, since the list could have moved by a row | It is shown | A player's shop turns whole pages (the owner, 2026-12-22). The old rule was made for lists that move by rows |
| With neither title nor seller read, the rows decide | Nothing old is shown | Two shops can have the same rows ("In doubt, hide") |
| A shop whose area is not read once, with its value in the same picture, is forgotten | It is forgotten after 2 seconds out of sight | A shop is closed by the rule of a visit. The old state cannot happen, so the test has a possible one now |
| The end of the list comes into sight, or the bar stands at 93, while the first row is in sight: the page has changed | Dropped, and another page stands in its place | The first cannot tell of another page: the first row in sight is page 1. The second cannot happen |

- **Two passed for another reason and were turned round:** a list of one row, and rows of which none was read both times. The bar read each time, so the page stayed, and they are shown. They passed only because 3 seconds lay
  between the two pictures. After such a gap a row must agree, and the test asks for that too.
- **The real pictures** (`tests/test_remembered_on_real_pictures.py`) are cut without title and seller. They get a made-up title now, with and without a seller and the bar, and keep the same rows as before in every case. Without a title a
  test asks for nothing.

## Autonomous decisions

- **The numbers stay `ShopSlots`',** since they are there to show what the checks go by. Where it does not know the page and `RememberedShop` does, a row says `?+3` and is still shown.
- **`left` is not said.** The Debugger marks each remembered row at once, which is what `left` asks for.

## Checked

- **Seen failing:** 13 tests fail with the Debugger as it was.
- **10 rules broken one after another** in a copy: a test failed for nine, and the tenth got one.
- The tests near the change and the time are in round 5 of the item `2026-12-23-leafpeek-says-what-it-is-reading-now-…`, which was built on the same branch.

## Open

- The inventory and an NPC's shop for every plugin, and the overlay's labels only if a count speaks for them.
