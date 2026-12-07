# Spec

Written during an unattended run (2026-12-06).

## Design

1. **Visibility during an identity check.** `GameState.observe` marks as visible only values that were judged in this
   picture. While an identity check holds the frame back (`_same_character` false), nothing is visible; the old values are
   kept, as design 7.3 says for covered areas. When the check ends, values read again are visible as before.
2. **One name per panel.** `analysis.panels_by_name(extensions)` returns the panels by name and raises `ValueError` naming
   the panel and the extension when two different panel objects share a name; the same panel object listed twice is fine.
   `analyse` uses it for every picture, and `Engine.__init__` calls it so that the mistake shows when the engine is made,
   not at the first picture. The host makes its engine without plugin extensions, so a plugin cannot cause it.

## Acceptance criteria

1. During an identity check, the snapshot keeps the old values and shows none of them as visible; after it ends with the same
   character, values read are visible again (`test_during_an_identity_check_no_old_value_is_shown_as_visible`).
2. A second panel named "shop" is refused by `analyse` and by `Engine(...)`, with a message naming it; the built-in shop
   panel listed twice is accepted (`test_two_different_panels_with_the_same_name_are_refused`).
3. Both tests fail before the change; all tests pass after it.

## Records

`state/values` and `extensions/readers` descriptions each gain a sentence; design 7.3 says values are not visible during an
identity check.
