# Game situations handled by the reference project

Milestone 0, question 10. The reference is Maple-Classic-Exp-Overlay (MIT licence) at commit 97049b7. File paths are relative to its folder. Its tests are single `check(...)` lines, so a test is named by its line and the start of its text ("..." stands for a value filled in when it runs). None of its code was run.

Terms: a **design pixel** is one pixel of the game's own 1024 x 768 interface area, before enlargement. The **badge** is the orange level number on the status bar. **Scale** is how many times the interface is enlarged.

The last column names the section of `docs/design.md` that covers the situation. "no" means no section says what to do, even if section 16 mentions it.

## EXP and level

| Situation | How the reference handles it | Where | Mark | In the design? |
|---|---|---|---|---|
| The bar shows the EXP number and a percentage, for example "38,849 [61.02%]". | Finds the brackets, reads the digits, and trusts only a pair that fits the table of EXP needed per level. | maple_exp.py:672, maple_exp.py:1079, maple_exp.py:1166 | framework | 6.5, 6.6 |
| From about level 57 the bar shows only the percentage, for example "[58.47%]". | Recognises that layout by the dot of the "EXP." label and works EXP out from the level and the table. | maple_exp.py:709-720, maple_exp.py:3071; tests/test_logic.py:1319 (test "finds the bar with only a percentage at") | framework | 6.6 |
| When only the percentage is shown, the level has to come from the orange LV badge. | Compares the badge with drawn digits; two looks must agree. | maple_exp.py:2301, level_ocr.py:185; tests/test_screen.py:1143 (test "a second capture that agrees makes it the level") | framework | 6.5, 6.6 |
| HP and MP have bracketed numbers too, and could be taken for EXP. | Requires a "%" before the closing bracket, or the dot of the "EXP." label. | maple_exp.py:651, maple_exp.py:825; tests/test_screen.py:1820 (test "a bar with a % but the label ... instead of EXP. is not the EXP bar"), tests/test_screen.py:1824 (test "with the EXP block wiped out, HP and MP are not taken for it") | framework | 6.3 |
| Something covers the first digits, so a shorter number is left ("1 [71.68%]" instead of "68,601 [71.68%]"). | The label and the opening bracket must be where a complete line would put them, and the pair must fit the table. | digits_v2.py:149, digits_v2.py:165, maple_exp.py:1166; tests/test_logic.py:1336 (test "'1 [71.68%]' (digits cut off) fits no level, so it isn't trusted"), tests/test_screen.py:2363 (test "a %-only bar with a strip over the first percentage digit is never read as another number") | framework | 6.3, 6.6 |
| The text moves with its length: more digits start further left, and the badge digits are centred. | Searches a generous area, works from the closing bracket, and expects a different gap for each number of badge digits. | digits_v2.py:103-112, exp_font.py:43-52, level_ocr.py:23-24 | framework | no |
| At a level-up, EXP and the percentage start again near zero. | Needs two readings that fit the EXP needed for the next level. | maple_exp.py:3248-3281; tests/test_logic.py:1042 (test "the real number coming back after a misread isn't taken for a level-up"), tests/test_logic.py:1047 (test "a real level-up counts, and the new level's EXP is known right away") | framework | 7.2 |
| EXP gained across a level-up has to be added up over two levels. | Adds the rest of the old level and the EXP in the new one. | maple_exp.py:3283-3297 | helper | 8.2 |
| Percentage only: the percentage falls back to near zero, but the badge still reads as the old level. | Waits about 40 readings for the new level and does not count the fall as a loss. | maple_exp.py:3087-3114; tests/test_logic.py:1152 (test "a % that wraps with the same level still showing waits for the new level (note ...)"), tests/test_logic.py:1188 (test "a wrap the badge never explains doesn't stop tracking for good: it becomes the new start (note ..., EXP ...)") | framework | no |
| Percentage only: a misread badge level cannot be checked against the EXP number. | Accepts a new level only if it is exactly one higher, the percentage fell, and it was seen twice. | maple_exp.py:3089-3105; tests/test_logic.py:1165 (test "a new level seen only once isn't a level-up"), tests/test_logic.py:1169 (test "a level that jumps by two without the % wrapping is no level-up") | framework | no |
| The bar switches between number with percentage and percentage only. | Starts from a new comparison point, so rounding is not counted as EXP. | maple_exp.py:3061-3069; tests/test_logic.py:1136 (test "when the number goes, the level it showed carries on, with no jump"), tests/test_logic.py:1140 (test "and when the number comes back, its rounding isn't EXP either") | framework | 6.6 |
| Just after a level-up the percentage is so small that it says little about the level. | Does not treat a failed table check there as a misread. | maple_exp.py:1166-1169, maple_exp.py:6149 | framework | 6.6 |
| Dying costs up to about 10% of the level's EXP. | A fall of 1% to 15%, seen twice, counts as a death; the loss is kept apart from the EXP gained. | maple_exp.py:3191-3206; tests/test_logic.py:1077 (test "dying isn't taken off the EXP gained") | helper | 8.3 |
| A player dies with less EXP than a death costs, so EXP goes to 0. | A fall to exactly 0 counts as a death whatever its size. | maple_exp.py:3191; tests/test_logic.py:1084 (test "dying with less EXP than it costs (down to 0) isn't counted either") | helper | 8.3 |
| EXP seems to fall by far more than any death costs. | Treats it as a misread even when repeated; if it lasts, starts again from there without counting the fall. | maple_exp.py:3216-3231; tests/test_logic.py:1061 (test "EXP never drops by more than a death costs: a big drop is ignored") | framework | no |
| EXP rises or falls a lot in one single reading. | Waits for the next reading to agree. | maple_exp.py:3216-3222; tests/test_logic.py:1089 (test "a single low reading is ignored") | framework | 7.2 |
| A wrong EXP value is repeated long enough to be accepted, and then the right one comes back. | Remembers the last 40 readings and takes the false gain or death back out. | maple_exp.py:3207-3215, maple_exp.py:3238-3246; tests/test_logic.py:1093 (test "a misread that looks like dying, then the real number: no EXP made up"), tests/test_logic.py:1098 (test "a misread a bit too high and the real number after it cancel out") | helper | no |
| The level is outside the known EXP table. | Says so and does not estimate. | maple_exp.py:3077-3078; tests/test_logic.py:1123 (test "a level out of the EXP table isn't guessed") | framework | 11 |
| The EXP needed for the current level is not known yet. | Works it out from several pairs of EXP number and percentage. | maple_exp.py:2995-3030, maple_exp.py:3032-3042 | framework | 11 |
| The player stops gaining EXP for a while (15 seconds by default). | Pauses and leaves the idle time out. | maple_exp.py:3674, maple_exp.py:3600; tests/test_logic.py:1393 (test "no EXP for 15 s pauses by itself, without counting the idle time") | example program | no |

## The status bar and the character

| Situation | How the reference handles it | Where | Mark | In the design? |
|---|---|---|---|---|
| The player switches to another character. | Compares a small picture of the name; a different name on two looks starts everything again. | maple_exp.py:6208-6242, level_ocr.py:232, level_ocr.py:267; tests/test_screen.py:1066 (test "the same name is the same and any other (even one letter off) isn't, digits ... px") | framework | 7.4 |
| The character name is partly or wholly covered. | A partial match keeps the character; if too little shows, it draws no conclusion. | level_ocr.py:267-301; tests/test_screen.py:1084 (test "the same name with part of it covered is never 'different' (alike, or hidden when little shows)"), tests/test_screen.py:1091 (test "and so is another name in full") | framework | 7.4 |
| A reading started before a character switch finishes after it. | Drops readings started before the reset and ignores the old level for a few seconds. | maple_exp.py:2334-2335, maple_exp.py:6194-6195, maple_exp.py:6239 | framework | no |
| A window or the cursor covers one digit of the level badge, so "32" looks like "3". | Checks the gap to the "LV" letters and that the panel beside the badge is plain. | level_ocr.py:147-156; tests/test_screen.py:975 (test "is no level, and it says why") | framework | 6.3 |
| Another orange icon is near the level badge. | Uses only the one with "LV" beside it. | level_ocr.py:118-119, level_ocr.py:141; tests/test_screen.py:1055 (test "a second orange icon in reach: the badge with the LV label is the one read") | framework | 6.3 |
| The job is written on the status bar and changes when the character advances. | Reads it now and then and matches it to a list of jobs. | maple_exp.py:1174-1183, maple_exp.py:1203-1267, maple_exp.py:2248 | framework | 6.5 |
| A dialog covers the status bar. | Keeps trying, then searches the window again. | maple_exp.py:2416-2437 | framework | 6.3 |
| Login, loading and menu screens have no status bar. | Reports it as not seen and looks less often. | maple_exp.py:2753-2754; tests/test_screen.py:492 (test "and so does a flat dark screen (login, loading)"), tests/test_screen.py:648 (test "a screen with no bar is a look with no bar, and the next one waits longer (login, loading)") | framework | 7.4 |
| The screen's colours are changed, for example by a warm night tint or greyscale. | Finds text by brightness and shape, not by colour; with inverted colours it reads nothing. | maple_exp.py:733-744; tests/test_screen.py:1807 (test "a greyscale screen is still read, ... (the colour finder gives up)"), tests/test_screen.py:1809 (test "a warm night-light tint is still read"), tests/test_v2.py:291 (test "mesos v2: the Windows inverted-colours filter reads nothing, never a wrong number (decision #9)") | framework | no |

## Display settings and scaling

| Situation | How the reference handles it | Where | Mark | In the design? |
|---|---|---|---|---|
| The interface is enlarged differently under UI Size "Default" and "Ideal". | Tries the possible scales; the height of the EXP digits shows which one applies. | ui_layout.py:33-48, ui_layout.py:79; tests/test_v2.py:57 (test "gh 11 at 1080p: Default"), tests/test_v2.py:65 (test "gh 14 at 5K fullscreen: Ideal 2x") | framework | 6.2 |
| "Ideal" was reported at 1x on a window 1440 tall, where the rule says 2x. | Also tries the other whole-number scale. | ui_layout.py:43-48, ui_layout.py:84-91; tests/test_v2.py:60 (test "gh 7 at 1440p: Ideal 1x (Send report #5; the rule says 2x, the other step still fits)") | framework | 6.2 |
| "Default Ratio (Filter Applied)", an extra sharpening, can be on or be switched during play. | Looks at part of the status bar regularly and changes its mind only after 3 looks agree. | filter_ui.py:83-146, maple_exp.py:2190; tests/test_filter.py:94 (test "filtered looks in a row: on"), tests/test_filter.py:101 (test "Default looks in a row: off") | framework | 6.2 |
| The filter changes nothing at 1x and does not exist under "Ideal". | Settles those cases without looking at a picture. | filter_ui.py:108-123; tests/test_filter.py:130 (test "x...: the UI is drawn 1:1, so the state is no_effect without any picture"), tests/test_filter.py:136 (test "a known Ideal UI is off at once (the filter has no Ideal version), never on") | framework | 6.2 |
| It is not yet known whether the filter is on. | Calls a party list that matches only the filtered way "unclear", not "playing alone". | maple_exp.py:2703-2708; tests/test_screen.py:811 (test "party v3 while the filter is unknown: a list that only shows the filtered way is unclear (never alone)") | framework | 6.2 |
| A whole-number enlargement under "Default" may be smoothed instead of copied pixel by pixel. | Tries both. | glyphs.py:164-169; tests/test_v2.py:175 (test "a whole step smoothed (UI Size Default at 1536 tall) reads too, not only block for block") | framework | 6.2 |
| The filter makes characters reach closer together and leaves bright edges beside the badge. | Uses looser "is it covered" limits while the filter is on. | maple_exp.py:771-772, level_ocr.py:31, level_ocr.py:156; tests/test_screen.py:1849 (test "a digit that close fills the middle in the 2 px look (Default, as before): no feet"), tests/test_screen.py:1855 (test "and is found and read with the filter on, 14,503 [6.03%]") | framework | no |
| Digits seen with the filter on look different and would spoil stored templates. | Learns digits only while the filter is off or has no effect. | maple_exp.py:2777-2781; tests/test_screen.py:345 (test "mesos digits are learned while the filter is off or has no effect"), tests/test_screen.py:346 (test "and not while it is on or not known yet") | framework | 10 |
| Windows less than 768 tall are still drawn at 1x. | Never goes below 1x. | ui_layout.py:33-35; tests/test_v2.py:48 (test "Default is 1x below 768 (800x600, 1280x720)") | framework | 6.2 |
| At scales just above 1x (about 1.01 to 1.35), one-pixel lines are badly smeared. | The party reader says "unclear" where it cannot be sure. | party_v3.py:66, party_v3.py:527-531, maple_exp.py:2720-2722; tests/test_v2.py:660 (test "party v3: just above 1x a picture is read right or called unclear, never a wrong number, and 'no list' is not ") | framework | no |
| The player resizes the game window. | Forgets every remembered position and finds everything again. | maple_exp.py:2352-2360; tests/test_filter.py:146 (test "a new window size starts over (unknown)") | framework | 5.1, 6.2 |

## The window and taking pictures

| Situation | How the reference handles it | Where | Mark | In the design? |
|---|---|---|---|---|
| The launcher, or no game at all, is running. | Ignores very small windows and takes the largest match. | platforms/macos.py:178-197 | framework | 5.3 |
| The game is minimized. | Takes no reading. | maple_exp.py:2157-2158, platforms/macos.py:194 | framework | 5.2 |
| Another program's window has "MapleStory" in its title. | Keeps a list of programs to leave out. | platforms/macos.py:62-66, platforms/macos.py:104-112; tests/test_logic.py:283 (test "on macOS the game is told apart from browsers and the overlay itself") | framework | 5.3 |
| Nexon's Mac app places its window above the usual window layer. | Accepts windows on higher layers, up to pop-up menus. | platforms/macos.py:108-110; tests/test_logic.py:289 (test "Nexon's own Mac app is found above the menu bar's layer, but not as high as pop-up menus") | framework | 5.3 |
| The window is found, but Screen Recording permission is missing. | Names the permission instead of saying the game is covered. | maple_exp.py:2165-2167, platforms/macos.py:169; tests/test_screen.py:1740 (test "a game window found without the Screen Recording permission says to allow it (not 'is something covering it?')") | framework | 5.2 |
| The bottom of the game window is below the edge of the screen. | Tells the player, and rejects a picture cut short by the screen edge. | maple_exp.py:1916-1928, maple_exp.py:2161-2164, platforms/macos.py:208-210; tests/test_screen.py:2816 (test "off-screen hint: a 1920x1228 window on a 1920x1080 screen") | framework | no |
| Another window lies on top of the game. | On Mac, pictures the game window alone; otherwise blacks out its own window in the picture. | capture.py:65-99, maple_exp.py:2363-2379; tests/test_screen.py:1718 (test "pictured alone, the game's EXP bar is read with this app's window on top of it") | framework | 5.2, 5.3 |
| A Retina screen has more real pixels than the game draws. | Asks for the picture at the game's own size. | platforms/macos.py:56, platforms/macos.py:202 | framework | 5.1 |
| Windows enlarges programs on high-resolution screens. | Declares itself aware of that scaling, to get true sizes. | platforms/windows.py:149-158 | framework | 5.4 |
| A monitor is connected or removed during play. | Opens the screen again every 60 seconds. | maple_exp.py:98; tests/test_screen.py:2483 (test "the screen is opened again now and then (a monitor plugged in or out while reading is seen), the reading goes ") | framework | no |
| The game window is closed and opened again. | Looks for the new window. | maple_exp.py:2349-2350 | framework | 7.4 |
| EXP changes between two pictures taken for one comparison. | Checks again before calling it a disagreement. | maple_exp.py:2462-2469; tests/test_screen.py:2060 (test "shadow: a difference only because EXP ticked between today's picture and v2's own is 'agree' (counted as a tic") | framework | 6.1 |

Note: on Windows the reference opens the game process to learn its program name (platforms/windows.py:52-64). LeafPeek must not do this: section 2 of the design forbids asking the operating system anything about the game process other than its windows.

## Map

| Situation | How the reference handles it | Where | Mark | In the design? |
|---|---|---|---|---|
| The player moves to another map. | Compares a small picture of the name each time and reads the name again when it changes. | maple_exp.py:2901-2914 | framework | 6.4 |
| The minimap's name box changes size from map to map. | Finds the box again after a change. | maple_exp.py:1293-1303, maple_exp.py:2902-2905 | framework | no |
| The minimap is closed or covered. | Says so after 3 seconds and pauses later. | maple_exp.py:110-111, maple_exp.py:2876-2890, maple_exp.py:3639; tests/test_logic.py:1510 (test "when the minimap's name has been out of sight, it pauses") | framework | 7.3 |
| EXP gained while the map name is hidden may belong to another map. | Saves nothing until the name returns, and drops it if the map is different. | maple_exp.py:4085, maple_exp.py:4146; tests/test_logic.py:61 (test "a stretch that comes due while the name is hidden isn't saved under the old map"), tests/test_logic.py:84 (test "but on the same map it is saved once the name is back") | example program | 7.3 |
| Map names differ only in their last numeral ("Rocky Road I" and "Rocky Road II"), which text recognition often gets wrong. | Repairs the numeral, requires numbers to match exactly, and takes a vote over several tries. | maple_exp.py:1309-1318, maple_exp.py:1374, maple_exp.py:1409-1438; tests/test_logic.py:359 (test "Rocky Road I and II stay different maps"), tests/test_logic.py:1539 (test "a different Roman numeral is a different map (not snapped)"), tests/test_screen.py:2846 (test "map name: a name not on the list with a split vote is unknown, not a wrong name") | framework | no |
| A map is not in the list, for example an event map. | Keeps the name only if every try reads the same. | maple_exp.py:1412-1414, maple_exp.py:1436; tests/test_screen.py:2851 (test "map name: a name not on the list that every try gives is kept (an event map)") | framework | 6.4 |
| The player is in a town. | Does not log it. | maple_exp.py:1403, maple_exp.py:6128, maple_exp.py:6329; tests/test_logic.py:1540 (test "towns are known") | example program | no |
| The player leaves the map or enters a shop. | Pauses; a different map starts new numbers. | maple_exp.py:3622-3631, maple_exp.py:3651-3672; tests/test_logic.py:1400 (test "leaving the map pauses by itself"), tests/test_logic.py:1452 (test "entering a shop room pauses and makes the count stale") | example program | no |

## Mesos

| Situation | How the reference handles it | Where | Mark | In the design? |
|---|---|---|---|---|
| Mesos are visible only while the inventory is open. | Keeps the last count and works out the rate up to the last look. | maple_exp.py:3310-3323, maple_exp.py:3530; tests/test_logic.py:762 (test "a look half an hour later adds all that was earned, even a big gain"), tests/test_logic.py:765 (test "mesos/hr stays put while the inventory stays closed") | framework | 7.3 |
| The inventory turns see-through during fights. | Reads how much darker the digits are than what surrounds them. | mesos_v2.py:132-155, maple_exp.py:1616, maple_exp.py:2763; tests/test_screen.py:89 (test "mesos read on a see-through inventory"), tests/test_v2.py:272 (test "mesos v2: the see-through box over scenery reads or says nothing at ...x") | framework | no |
| The inventory can be anywhere, and scenery can look like its mesos box. | Finds the box by its frame and the gold coin beside it. | mesos_v2.py:54-116; tests/test_v2.py:275 (test "mesos v2: a frame without the coin isn't the mesos box at ...x") | framework | 6.3 |
| A storage or trade window shows a second mesos box. | In storage, reads the right-hand box as the player's; if it cannot tell, reads neither. | maple_exp.py:1498-1508, maple_exp.py:2596-2609; tests/test_screen.py:119 (test "an inventory beside a storage / trade window shows two"), tests/test_screen.py:215 (test "in a storage window the right-hand box is read as yours"), tests/test_v2.py:282 (test "mesos v2: two boxes = the player's can't be told: no value") | framework | no |
| A shop has its own, narrower mesos box. | Knows a second box width. | mesos_v2.py:30, maple_exp.py:2610-2612 | framework | no |
| The chat panel of a trade window covers the coin. | Finds the box by its size alone. | maple_exp.py:1481-1495; tests/test_screen.py:324 (test "a trade window's covered mesos box is found and the offer boxes aren't, EXP digits ... px") | framework | no |
| Buying, selling, storing and trading change mesos without any being earned. | Recognises those windows by their buttons and leaves the changes out. | maple_exp.py:1517-1547, maple_exp.py:3384-3405, maple_exp.py:3465-3490; tests/test_logic.py:819 (test "isn't counted"), tests/test_logic.py:834 (test "and a sale in the window right after doesn't") | helper | no |
| The cursor or a pop-up hides some digits and leaves a believable shorter number. | Requires blank space where the number ends, and is stricter if the number just lost a digit. | maple_exp.py:1626-1627, maple_exp.py:1688-1691, maple_exp.py:2803-2806, mesos_v2.py:237-240; tests/test_screen.py:302 (test "a covered leading digit (...) is never read as the shorter number") | framework | no |
| One single reading of mesos has an extra or a missing digit. | Needs 2, 3 or 8 readings that agree, depending on the size of the change. | maple_exp.py:3415-3447; tests/test_logic.py:676 (test "a one-off reading isn't counted yet"), tests/test_logic.py:685 (test "an extra digit (10x) needs 8 readings in a row, not 3") | framework | no |

## Party

| Situation | How the reference handles it | Where | Mark | In the design? |
|---|---|---|---|---|
| The party size is the number of HP bars in the party list, up to 6. | Looks for the exact bar shape in an evenly spaced column. | party_v3.py:307-325, party_v3.py:420-436; tests/test_v2.py:532 (test "party v3: lists of 2 to 6 rows are counted exactly at 1x, 1.406x, 1.875x, 2x and 2.8125x, over light, dark and") | framework | 6.5, 6.6 |
| There is no party list on screen when playing alone. | Reports a party of 1 after 5 looks without a list. | party_v3.py:46, party_v3.py:560-563; tests/test_v2.py:670 (test "party v3: after a party of 4, no list at all keeps the 4 ('held') for ... looks, then you are alone") | framework | no |
| The party list is covered for a while. | Keeps the last count. | party_v3.py:556-562; tests/test_v2.py:676 (test "party v3: a list that can't be read (covered) keeps the count for as long as it lasts, however many looks") | framework | 7.3 |
| A party member on another map or far away is greyed out. | Still counts them, because it never uses the bar's fill colour. | party_v3.py:22-23, party_shapes.py:4-6 | framework | no |
| One row of the list is hidden, or the list is dragged partly off the window. | Says "unclear", never a smaller number. | party_v3.py:429-436, party_v3.py:464-489; tests/test_v2.py:576 (test "party v3: a row covered (first, last or middle), a pure-black block over the column, seven rows, a lone bar, a"), tests/test_v2.py:603 (test "party v3: a list partly off the picture (the owner can drag it there) is unclear, or the party count held; nev") | framework | no |
| HP bars in the game world look like those in the party list. | Tells them apart by size and by the missing panel around them. | party_v3.py:340-365; tests/test_v2.py:422 (test "party shapes: a world HP bar (same frame, rim and dark inside, 76 x 14) is far from matching at any spot"), tests/test_v2.py:620 (test "party v3: a black block far from the list and a world HP bar (same frame and rim, another shape) change nothin") | framework | 6.3 |
| One single reading of the party size is wrong. | Believes a new size once it is seen twice. | maple_exp.py:6113-6118 | framework | no |
| The party size changes while farming. | Starts a new stretch in its log. | maple_exp.py:4076-4078; tests/test_logic.py:103 (test "changing party size restarts the clock") | example program | no |

## Potions and the quick-slot bar

| Situation | How the reference handles it | Where | Mark | In the design? |
|---|---|---|---|---|
| The quick-slot bar has a keyboard form and controller forms, and can be switched during play. | Recognises which one is shown. | potion_bar.py:18, potion_bar.py:50-57, potion_bar.py:196-236; tests/test_screen.py:560 (test "the UI flips to the keyboard bar: read right with the cluster's hint (the cluster's counts' Runs are not used)") | not needed | no |
| The bar shows 2 or 3 rows. | Reads only the rows that are there. | potion_bar.py:234; tests/test_screen.py:486 (test "a 2-row bar is read: only its two rows") | not needed | no |
| Skills share the bar, with yellow countdown numbers that look like potion counts. | Tells skills apart by icon and ignores yellow numbers. | potion_bar.py:240, potion_bar.py:256-257; tests/test_v2.py:199 (test "a yellow skill cooldown, same shapes, is never taken for a count (every size)") | not needed | no |
| The cursor hides the last digits of a count, so "224" reads as "22". | Does not count a drop to the number's own first digits as use. | potions.py:296-301, glyphs.py:376-386; tests/test_logic.py:1817 (test "224 read as 22 and 2 while the cursor rests there is never use") | not needed | no |
| Counts change by buying, looting or trading. | Does not count these as potions used. | potions.py:237-238, potions.py:293-311; tests/test_logic.py:1587 (test "a count going up (buying, looting) isn't a use, and the slot starts from the new count") | not needed | no |
| A stack of potions is moved or is out of sight. | Finds it again by item and count. | potions.py:266-285; tests/test_logic.py:1686 (test "a flip to the other layout finds each stack by item and count: one Red used"), tests/test_logic.py:1711 (test "a stack out of sight keeps its count: the drop is counted when it returns") | not needed | no |
| A count drops faster than anyone can drink. | Ignores it. | potions.py:181-189; tests/test_logic.py:1785 (test "10 gone in one second isn't drinking") | not needed | no |

These are marked "not needed" because the design has no built-in potion reader. An extension (section 12.6) could add one.

## Not yet in the design

Most important first. The order is a judgement: wrong values come before missing ones.

1. **The cursor or a pop-up hides some digits and leaves a believable shorter number.** (framework) A wrong number is accepted at once. The box around it is intact, so the check in section 6.3 can pass, and mesos, HP and MP have no table to be checked against.
2. **Percentage only: a misread badge level cannot be checked against the EXP number.** (framework) A level misread too high twice would be accepted, and the true level would then be refused for the rest of the session, because section 7.2 never accepts a lower level.
3. **EXP seems to fall by far more than any death costs.** (framework) Section 7.2 confirms a fall of any size once a second reading is also lower, so a repeated misread becomes a false death and a large false loss. Percentage-only bars are most exposed, as they have no table check.
4. **There is no party list on screen when playing alone.** (framework) A missing panel keeps its last value (section 7.3), so after leaving a party the old size would stay for ever.
5. **A storage or trade window shows a second mesos box.** (framework) The stored mesos, or a trade offer, would be reported as the player's own.
6. **One single reading of mesos has an extra or a missing digit.** (framework) Section 7.2 accepts every change of mesos at once, so one misread becomes a change of about ten times.
7. **One single reading of the party size is wrong.** (framework) Section 7.2 accepts a new party size at once, so programs are told about changes that did not happen.
8. **A wrong EXP value is repeated long enough to be accepted, and then the right one comes back.** (helper) The return to the right value counts as EXP gained (or lost), and the totals stay wrong for the session.
9. **Percentage only: the percentage falls back to near zero, but the badge still reads as the old level.** (framework) A level-up would be confirmed as an EXP loss, and so announced as a death. Reading badge and bar from the same frame makes this rarer, but whether the game always updates both together is not known.
10. **A reading started before a character switch finishes after it.** (framework) A slow reader's result for the old character could become the new session's first value, since no newer value exists there to outrank it.
11. **Map names differ only in their last numeral ("Rocky Road I" and "Rocky Road II"), which text recognition often gets wrong.** (framework) The wrong name is also in the list of known maps, so the list check in section 6.4 cannot catch it.
12. **At scales just above 1x (about 1.01 to 1.35), one-pixel lines are badly smeared.** (framework) Small templates match poorly or match the wrong thing at these scales, which full screen on a display 900 or 1024 tall would produce.
13. **The bottom of the game window is below the edge of the screen.** (framework) The status bar is missing from the picture with no explanation; section 5.2 covers only a window entirely off screen, and section 16 only mentions this case.
14. **The inventory turns see-through during fights.** (framework) Mesos cannot be read, or scenery is taken for digits, for much of normal play; section 16 only mentions it.
15. **Buying, selling, storing and trading change mesos without any being earned.** (helper) Mesos per hour would count a sale or a withdrawal from storage as earnings.
16. **The filter makes characters reach closer together and leaves bright edges beside the badge.** (framework) The check that an area is uncovered can fail with nothing in the way, so values go unread in filtered mode.
17. **The minimap's name box changes size from map to map.** (framework) An area of fixed size would cut off long map names.
18. **A shop has its own, narrower mesos box.** (framework) Mesos are not read while a shop is open.
19. **The chat panel of a trade window covers the coin.** (framework) Mesos are not read during trades.
20. **The text moves with its length: more digits start further left, and the badge digits are centred.** (framework) A reader that expects the first digit at one fixed spot stops working when the number gets longer or shorter.
21. **The screen's colours are changed, for example by a warm night tint or greyscale.** (framework) Templates compared by colour would stop matching for these players, with no explanation.
22. **A monitor is connected or removed during play.** (framework) A capture method that remembers the list of screens could keep failing until restarted.
23. **One row of the list is hidden, or the list is dragged partly off the window.** (framework) The party would be counted too small.
24. **A party member on another map or far away is greyed out.** (framework) The party would be counted too small.

## Constants and rules for questions 4 to 7

These are the reference's figures. They have not been measured again here.

### How the game lays out and enlarges its interface

- The interface area is 1024 x 768, centred left to right, on the window's bottom edge: ui_layout.py:3-15.
- Position in the window: `x = window_width / 2 + (design_x - 512) * scale`, `y = window_height - (768 - design_y) * scale`: ui_layout.py:94-96.
- UI Size "Default": scale = the larger of 1 and window height / 768: ui_layout.py:33-35.
- UI Size "Ideal": 1x below 1440 tall, 2x from 1440, never 3x: ui_layout.py:7-9, ui_layout.py:21-22, ui_layout.py:38-40.
- Window sizes the game offers: 800x600, 1024x768, 1280x720, 1366x768, 1920x1080, 1920x1200, 2560x1440, 2560x1600, 2732x1536, 3840x2160. Full screen uses the desktop's size: ui_layout.py:17-19.
- Height of the EXP digits under "Default", as window height: digit height. 600: 7, 768: 7, 1080: 11, 1200: 11, 1440: 14, 1536: 14, 1600: 15, 2160: 20, 2880: 26: ui_layout.py:25-28. Under "Ideal" it is 7 times the scale: ui_layout.py:29.
- 1x and whole-number "Ideal" scales copy pixels. Other scales use bilinear smoothing (each screen pixel is a weighted mix of the nearest game pixels). A whole-number scale under "Default" may be either: glyphs.py:126-144, glyphs.py:164-169.
- The scales fitted to real pictures are 1.406 to 1.408 at 1080 tall, 1.874 at 1440 and 2.811 at 2160: assets/exp_font.json:1 (under "scale").
- First EXP digit at design position (577.95, 740.0): assets/exp_font.json:1.
- Level badge: each digit's tile is 11 x 15 design pixels, and the next starts 12 further right: level_ocr.py:18.
- Mesos box, inside its frame: 143 x 14 design pixels, or 91 x 14 in a shop: mesos_v2.py:3-5, mesos_v2.py:28-30. The two boxes of a storage window are 208 apart: maple_exp.py:1498.
- Party HP bar: 67 x 11 design pixels, rows 17 apart: party_shapes.py:4-6, party_v3.py:48.

### EXP display formats

- Two formats were found: a number with commas followed by `[dd.dd%]`, and `[dd.dd%]` alone: maple_exp.py:562, maple_exp.py:709-711.
- The second appears from about level 57, where a level needs a million EXP or more: CHANGELOG.md:94; table of EXP per level at maple_exp.py:248-261.
- The percentage always has two decimals: maple_exp.py:1088.
- Digits are white and brackets green: maple_exp.py:562.

### Fonts for each kind of text

- EXP bar: a 5 x 7 pixel font: exp_font.py:3-6; shapes in assets/exp_font.json:1.
- Level badge: white digits on orange tiles: level_ocr.py:18-19; shapes in assets/fonts_v2/badge.json.
- Mesos: a pixel font with one-pixel strokes: mesos_v2.py:3-6; shapes in assets/fonts_v2/mesos.json.
- Potion counts: digits 9 rows high with a white to light blue fill and a black outline; "1" is narrower: tools/make_font.py:3-6, tests/test_v2.py:223 (test "the count font has the ten digits, 9 rows each, and only 1 is narrower than the others").
- Map name and job: read with Tesseract (a general text-recognition program), so the reference does not say which font they use: maple_exp.py:1409-1438, maple_exp.py:1203-1267.
- Character name: compared only as a picture: level_ocr.py:232.
- The HP and MP numbers and chat are not read in any code I read.

### The sharpening filter

- `SHARP_SIGMA, SHARP_AMOUNT = 0.55, 1.1`: glyphs.py:173 and level_ocr.py:30.
- How they are applied: blur the enlarged picture with a Gaussian blur (a soft blur whose width is called sigma) of sigma = 0.55 x scale screen pixels. Then result = picture + 1.1 x (picture - blurred picture), limited to the valid range: level_ocr.py:64-68, glyphs.py:183-193.
- The figures were fitted on 1920x1080, 2560x1440 and 5120x2880: level_ocr.py:27-29.
- The filter is described as sharpening plus a contrast change, applied only where the interface is enlarged: filter_ui.py:3-5. Pure black and white stay as they are, and greys between them are pushed apart: party_shapes.py:21-25. So the formula alone may not reproduce the whole effect.
- It has no effect below scale 1.05: filter_ui.py:32.
- Telling whether it is on: it looks at design area x 80 to 900, y 722 to 768 and measures the share of very bright pixels, about 6.4 to 7.5% unfiltered and 10.1 to 10.8% filtered: filter_ui.py:13-19, filter_ui.py:30-38.
- Potion icons have separate stored measurements for the filtered picture: potions.py:126-133.

## What was read only in part, or not at all

- maple_exp.py: lines 276-620 and 3700-7133 only in parts.
- shadow.py after line 110, and platforms/base.py before line 60, were not read.
- docs/guide.md: lines 24-59 not read. README.md: only searched for a few words. tools/*.py: only the first 32 lines or fewer of each.
- Tests: mostly the check names, not the code behind them. In tests/test_logic.py, nothing after line 1824.
- assets: potion_table.json, the .npz files and most of maps.txt were not read.
- Not read at all: ocr.py, healthlog.py, report.py, ui_*.py except ui_layout.py, the build files, server/, the tests for the window, health, reports and releases, docs/developers.md, docs/privacy.md and docs/download.md.
