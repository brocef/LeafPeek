# Implement round 3

This round answers the code review of round 2 (comment 20261218T160710Z), on branch `gain-browser` with main brought in
(d25deebc). The owner was playing, so only the affected test files were run. The full suite was not run here; the Mac's
full suite passed with round 2.

## 1. `LEAD` is 4

`LEAD` in `gain_messages.py` is now 4, and `docs/design.md` 8.4 and the `helpers/gain-messages` capability now say 4.

Measured again on the 240 pictures:
- Lines read: 283 EXP, 282 party EXP, 77 mesos and 45 items. These are the same 45 items as before, all x1, none wrong.
- Unread: 262 fainter than 0.6, and 74 others.
- EXP and party EXP pairs: (18, 4) 138, (33, 7) 47, (12, 2) 26, (6, 1) 41, and (45, 5), (30, 3) and (10, 1) once each.
  Each EXP amount always has the same bonus.
- The helper tells EXP 5550 of the status bar's 9726 rise, mesos 3966 in 76 messages, and 41 items.
- Reading the area: first picture 4 ms; median 2.4 ms, 95 % 5.6 ms, at most 8.1 ms.

## 2. Tests

- **`test_a_count_that_bright_ground_takes_most_of_the_way_to_another_is_not_read_as_it`.** It draws x32 and x380, on
  dark and grey ground. Ground then brings 4 of the 5 pixels by which the other count (82, 880) differs, each with its
  shadow pixel.
  - With `LEAD` = 4 the line is unread. All 4 cases pass.
  - With `LEAD` = 3, all 4 are read as 82 and 880, so all 4 fail.
  - A search over 4,000 made lines on noisy ground at strength 0.6 to 0.9 found no wrong count with either value. Ground
    that brings part of another digit is what makes the difference, as on the reviewer's strips.
- **`test_every_count_from_1_to_999_is_read_on_dark_ground`** now runs with the Mac's letters and with the Windows
  letters. Both read 999 of 999.

## 3. "Horny Mushroo... x12" over sky

Over sky, x12 now leads by fewer than 4 pixels. The test accepts it unread there, never with a wrong count.

## 4. Names that are never read

Every name of the table that the letters can draw was drawn whole at x1 and read. The unread ones were sorted by the step
of `_item_drawn` that stops them:

| Letters | Another name fits as well | No name fits: wider than the area | A longer name could be hidden | Not drawable |
|---|---|---|---|---|
| Mac's (`crossover`) | 81 | 71 | 26 | 67 |
| Windows | 111 | 67 | 27 | 67 |

The first column is the reviewer's "about 108". It is now in:
- the capability's gaps;
- the note of `test_every_name_in_the_table_is_read_as_itself_or_not_at_all`;
- the lists below.

Some of these are the same name whole and shortened, "Bloody Mantis" beside "Bloody Mant...", where the dots fit inside
"is". In each such case the whole name fits too, so a later change could read the whole name there. That would read about
8 more names (the Seraphis, Mantis and Capris ones); it is not done in this item.

### With the Mac's letters (crossover): 81

- **Equip** (35): Bear Huntertop; Black Amoria Skirt; Black Armine Skirt; Black Bandage; Black Bandana; Black Leather Pants; Bloody Mantis; Blue Seraphis; Brisk; Brown Hard Leather Pants; Bunny Ears; Bunny Slippers; Dark Seraphis; Felt Hat; General's Mustache (1); General's Mustache (2); Green Seraphis; Me From the Star Word Bubble Ring; Pinky Baseball; Puppy Ears; Puppy Slippers; Rainbow Tee; Rainbow Top; Red Seraphis; Sanctus Combat Veil; Soccer Uniform (No.10); Soccer Uniform (No.14); Soccer Uniform (No.4); Soccer Uniform (No.7); Summer Capris; Tinky Baseball; Umber Mantis; White Bandage; White Bandana; White Seraphis.
- **Use** (11): 10,000 Meso Pouch; 2x EXP Coupon (15 min); 3x EXP Coupon (15 min); 50,000 Meso Pouch; Adventurer's Journal - Page 2; Adventurer's Journal - Page 3; Adventurer's Journal - Page 4; Adventurer's Journal - Page 5; Adventurer's Journal - Page 6; Crossbow Attack Scroll: Intermediate; Tobi Throwing Stars.
- **Setup** (26): Green No. 0; Green No. 1; Green No. 2; Green No. 3; Green No. 4; Green No. 5; Green No. 6; Green No. 7; Green No. 8; Green No. 9; Letter E; Letter F; Letter L; Letter N; Letter P; Letter S; Red No. 0; Red No. 1; Red No. 2; Red No. 3; Red No. 4; Red No. 5; Red No. 6; Red No. 7; Red No. 8; Red No. 9.
- **Etc** (9): Jr. Sentinel Shellpiece; Old Map Piece (1/4); Old Map Piece (2/4); Old Map Piece (3/4); Old Map Piece (4/4); The Second Piece of an Ancient Scroll; Ticket to Construction Site B1; Ticket to Construction Site B2; Ticket to Construction Site B3.

### With the Windows letters: 111

- **Equip** (29): Bear Huntertop; Black Amoria Skirt; Black Armine Skirt; Black Bandage; Black Bandana; Black Duster; Black Leather Pants; Blue Guise; Brown Hard Leather Pants; Bunny Ears; Bunny Slippers; Dark Guise; Felt Hat; General's Mustache (1); General's Mustache (2); Me From the Star Word Bubble Ring; Pinky Baseball; Puppy Ears; Puppy Slippers; Rainbow Tee; Rainbow Top; Red Guise; Soccer Uniform (No.10); Soccer Uniform (No.14); Soccer Uniform (No.4); Soccer Uniform (No.7); Tinky Baseball; White Bandage; White Bandana.
- **Use** (41): 10,000 Meso Pouch; 2x EXP Coupon (15 min); 3x EXP Coupon (15 min); 50,000 Meso Pouch; Adventurer's Journal - Page 2; Adventurer's Journal - Page 3; Adventurer's Journal - Page 4; Adventurer's Journal - Page 5; Adventurer's Journal - Page 6; Bottomwear HP Scroll: Chaos; Bottomwear HP Scroll: Greater; Bottomwear HP Scroll: Intermediate; Bottomwear HP Scroll: Lesser; Bottomwear MP Scroll: Chaos; Bottomwear MP Scroll: Greater; Bottomwear MP Scroll: Intermediate; Bottomwear MP Scroll: Lesser; Crossbow Attack Scroll: Intermediate; Hat HP Scroll: Chaos; Hat HP Scroll: Greater; Hat HP Scroll: Intermediate; Hat HP Scroll: Lesser; Hat MP Scroll: Chaos; Hat MP Scroll: Greater; Hat MP Scroll: Intermediate; Hat MP Scroll: Lesser; Overall Armor DEF Scroll: Chaos; Overall Armor DEF Scroll: Greater; Overall Armor DEF Scroll: Lesser; Overall Armor DEX Scroll: Chaos; Overall Armor DEX Scroll: Greater; Overall Armor DEX Scroll: Lesser; Tobi Throwing Stars; Topwear HP Scroll: Chaos; Topwear HP Scroll: Greater; Topwear HP Scroll: Intermediate; Topwear HP Scroll: Lesser; Topwear MP Scroll: Chaos; Topwear MP Scroll: Greater; Topwear MP Scroll: Intermediate; Topwear MP Scroll: Lesser.
- **Setup** (26): Green No. 0; Green No. 1; Green No. 2; Green No. 3; Green No. 4; Green No. 5; Green No. 6; Green No. 7; Green No. 8; Green No. 9; Letter E; Letter F; Letter L; Letter N; Letter P; Letter S; Red No. 0; Red No. 1; Red No. 2; Red No. 3; Red No. 4; Red No. 5; Red No. 6; Red No. 7; Red No. 8; Red No. 9.
- **Etc** (11): Jr. Sentinel Shellpiece; Mushmom Spore; Mushroom Spore; Old Map Piece (1/4); Old Map Piece (2/4); Old Map Piece (3/4); Old Map Piece (4/4); The Second Piece of an Ancient Scroll; Ticket to Construction Site B1; Ticket to Construction Site B2; Ticket to Construction Site B3.
- **Cash** (4): AP Reset Scroll; Auto HP Potion Skill; Auto MP Potion Skill; SP Reset Scroll.

## Tests run on Windows

- `tests/test_gain_messages.py`: 226 passed.
- `tests/test_gains.py`, `test_browser_gains.py` (the 240 pictures, not skipped), `test_items.py` and
  `test_rules.py`: 184 passed, 4 skipped.
- `leafpeek check-rules leafpeek/`: clean.
- `tcw validate`: clean.
