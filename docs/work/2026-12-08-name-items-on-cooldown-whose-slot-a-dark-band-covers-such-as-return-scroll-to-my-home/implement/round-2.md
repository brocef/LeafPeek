# Implement, round 2

Review round 1's finding: under the band, `count` now takes any pixel of the pointer's hand in the next digit's place as
hiding a digit (`hand_pixels(after) > 0`), in place of `_partly_hidden`, whose checks look for the digits' own colours.
A check for darkened digit colours there was tried and dropped: under the band, items' own light colours darken to the
same few colours, and it hid real counts (Mithril War Boots, Scimitar). Test:
`test_a_count_whose_next_digit_the_pointer_partly_covers_is_not_shortened_under_the_band`.

Checks: full suite on round 1's code: 1071 passed, 4 skipped in 237.31s (0:03:57). After round 2, tests of cooldown, learning, inventory and items: 66 passed.
