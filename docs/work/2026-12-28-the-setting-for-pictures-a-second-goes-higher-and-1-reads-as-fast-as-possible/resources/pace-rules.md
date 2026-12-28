# Rules that depend on how often LeafPeek reads a picture

Read at branch `next-fps`, commit b762e9437. All paths are below `rust/`, unless they begin with `web/`.

**This was worked out by reading the code only.** Nothing was built, run or measured. The sequences and the scores show what the code would do; no test has shown it yet.

## Summary

| Group | A | B | C | D | All |
|---|---|---|---|---|---|
| 1: engine, helpers and the reader's memory | 0 | 3 | 21 | 17 | 41 |
| 2: market | 1 | 6 | 11 | 8 | 26 |
| 3: tracker, bag, Party Quester, debugger | 1 | 1 | 5 | 4 | 11 |
| 4: host, frames, the program, telling, overlay | 2 | 2 | 6 | 18 | 28 |
| 5: the reader in the browser (web/library/src/reader) | 2 | 0 | 1 | 4 | 7 |
| **All** | **6** | **12** | **44** | **51** | **113** |

Classes:

- **A** only shown; may follow every picture at once.
- **B** shown; needs a guard against flicker.
- **C** recorded, counted or decided; must stay as safe as at 5 pictures a second.
- **D** harmless.

A row is one rule, or a few of one kind in one file.

### Four facts that decide most rows

1. **Two looks only say something when time lies between them.** Most rules in class C trust a reading once the next picture agrees. At 5 a second that picture is 0.2 s later, at 20 it is 0.05 s, at 60 it is 0.017 s. Whatever disturbs one picture (the mouse, an effect, a window that opens) is then often still there in the next.
2. **The same screen frame can be read twice.** `LocalCapture` always says `again: false` (engine/src/inputs.rs:191). When LeafPeek asks faster than the game draws, one frame confirms its own misreading. On Windows the frame's time of arrival is known (windows/src/grab.rs, `picture.arrived()`), but the observation gets the time at which LeafPeek asked. On a Mac the frame has only the time at which it was handed over, so there only the pixels can tell.
3. **The plugins do not see every picture on `leafpeek run`.** The host sends them one state each 0.1 s (host/src/core/mod.rs:35), and sooner after a click. So:
   - At 20 a second they get about every second picture, at 60 about every sixth. The others are lost to them.
   - Their "two pictures in a row" are then about 0.1 s apart, not 0.05 s. That is still half of today's 0.2 s.
   - In the browser each picture makes a step of its own (host/src/in_browser.rs:190), so there the plugins get all of them.
   - The engine's helpers (gains, deaths and others) get every picture in both cases.
4. **A rule without any second look sees more pictures.** At 20 a second it sees 4 times as many as at 5, so also about 4 times as many single misreadings.

### Remedies, named in the tables

- **R1, apart:** two looks confirm each other only when at least 0.2 s lie between them, and at least the present number of looks is kept. So 1 a second goes on working as now.
- **R2, new frame:** a picture that is the same screen frame, or equal pixel for pixel to the last one, is no new look. This changes today's rule that two equal real pictures confirm each other (docs/design.md). A game that stands still would then never confirm anything, so an equal picture should count again once R1's 0.2 s are over.
- **R3, looks at 5 a second:** the rule gets only pictures at least 0.2 s apart; the ones between are for showing alone. This is what the item's present spec does for everything.

**R3 is the safest for every row in class C but two:** gain messages (helpers/src/gains.rs), of which one in six is read in one picture only, gain from more pictures; and learning (engine/src/learning.rs) only loses time by it.

### The five that matter most

1. **engine/src/state.rs:425-442 and :346-351, with inputs.rs:191.** A wrong EXP value, level or character name is confirmed 0.05 s later, or by the same frame.
2. **helpers/src/gains.rs:180-235.** A message fades less from one picture to the next than the error of measuring it, so messages are counted that never came.
3. **helpers/src/deaths.rs:10.** HP misread as 0 in 4 looks, which are 0.15 s at 20 and 0.05 s at 60, is told as a death.
4. **market/src/visits.rs:454-559, checks.rs, hovers.rs:633-691.** Sales, and the stats kept for a row, are decided by two pictures in a row. They stay in the player's records.
5. **frames/src/clips.rs:23 and :937.** The last 10 seconds are kept as raw pictures: at 1920 × 1080 about 0.25 GB at 4 a second, 1.2 GB at 20 and 3.7 GB at 60. The limit of 1 GiB does not count them.

Close behind: tracker/src/bag/look.rs:42-83, quester/src/stacks.rs:307-313 and engine/src/learning.rs:24, which writes to the disk for good.

## Group 1: engine, helpers and the reader's memory

### Rules that need a change

| Where | What it does | What it protects | At 20 and at 60 a second | By time instead | Test that shows it | Class |
|---|---|---|---|---|---|---|
| engine/src/inputs.rs:191 | Calls every local picture a new one | Two looks are two looks at the game | One misread frame, taken twice, confirms itself. At 60, or with a game that draws slower than LeafPeek asks, this is usual | R2: hand on the frame's own time; on a Mac compare the pixels | A source that gives one frame twice, with EXP misread in it: no `exp_progress` may come | C |
| engine/src/state.rs:425-442 | Holds an unusual change (EXP falls or jumps, level-up) until the next picture confirms it | EXP, level, everything counted from them | EXP 5000, 500, 500, 5000, each 0.05 s apart: a loss of 4500 is counted, then a gain. A disturbance of 0.05 s is enough at 20, 0.017 s at 60 | R1 | The same four readings at 0.05 s (nothing may change) and at 0.2 s (as today) | C |
| engine/src/state.rs:24, :427-431 | Drops a held change after 3 undecided pictures | A held change does not wait for ever | Dropped after 0.15 s (0.05 s at 60). A level-up whose EXP is covered for 0.2 s is held anew each time and comes late | Drop it after 0.6 s and at least 3 pictures | A level-up, then 4 undecided pictures 0.05 s apart, then a confirming one: `level_up` has the first time | C |
| engine/src/state.rs:408-418 | A second reading takes back a change whose values were partly worked out | A right change is not undone by one misreading | Two misreadings 0.05 s apart undo a right change | R1 | A worked-out level-up, then the old value twice 0.05 s apart | C |
| engine/src/state.rs:346-351 | Another name in two pictures ends the stint (`character_changed`) | The numbers of one character stay together | One letter of the name covered in two pictures 0.05 s apart: the stint is split and its counts begin anew | R1 | A known name, the same misread name twice at 0.05 s, the known name | C |
| engine/src/whereabouts.rs:25, :356, :378 | Rings and worlds count once two looks agree (`TWICE`) | The world and channel of a visit | Two misreadings 0.05 s apart decide it | R1 | The same wrong world twice at 0.05 s, then the right one | C |
| engine/src/whereabouts.rs:32, :272-290 | Hands the map's name on from the look just before, once | The channel stays known through an ordinary portal | A fade gives several bright looks without a name. Bright with name, bright without, bright without, dark, bright on another map: the map is None, so the channel is dropped. Safe, but visits lose their channel more often | Keep the last name read with its time, and hand it on for 0.5 s | Those five looks at 0.05 s; the channel stays | C |
| engine/src/whereabouts.rs:292 | In a browser the window "Change Channel" must read alike in two looks | The channel | Two looks 0.05 s apart, with the mouse on the window, agree on a wrong channel | R1 | A wrong channel twice at 0.05 s | C |
| engine/src/learning.rs:24, :272-276, :384-390 | Writes an item's picture to the disk once it was seen alike in 3 pictures | Wrong pictures are never learned | 3 pictures are 0.15 s (0.05 s at 60). An item covered by an effect for that long is kept for good. The 3 need not be in a row | At least 3 pictures and 0.6 s between the first and the last | An item under a cover in 3 pictures at 0.05 s: nothing is written | C |
| engine/src/learning.rs:28 | Keeps the last 3 looks of a description to match its item | The mouse may cover the picture in one look | All 3 are within 0.15 s, under the same hand, so the item is not matched | Keep looks at least 0.2 s apart | 10 covered looks after 1 free one, at 0.05 s: it is matched | C |
| engine/src/learning.rs:32, :279-287 | Records a description's name as a new item once read twice | No misread names among the seen items | The mouse covers one letter for 0.05 s: a new item with a wrong name is recorded | R1, for each name | A misread name twice at 0.05 s | C |
| engine/src/learning.rs:203, :243-250 | Ties a description's name to the item that the mouse was on in the picture before | The right name for a picture | The description lags by more than one picture. Mouse from A to B: two pictures show B with A's text, so A's name goes to B | Ask that the same pair stands for 0.2 s | Mouse on B, A's description for 2 pictures at 0.05 s | C |
| engine/src/learning.rs:527-557 | Names the slot under the mouse once two new pictures agree; Party Quester uses it | A count for the right item | As the row above | R1 | As the row above, asking for the slot's name | C |
| engine/src/samples.rs:191-213 | Keeps a sample of letters only when the picture before showed the same line | Samples with the right text (development mode only) | "One picture late" is no longer true: at 20 the lag can last several pictures, and the old text is kept with the new letters | Ask that the line stood for 0.3 s | A line that changes 3 pictures after its place, at 0.05 s | C |
| helpers/src/gains.rs:21, :180-235 | Works out from the fading how many message lines are new | Counts of EXP, mesos and items | A line fades about 0.04 in 0.2 s, but only 0.01 in 0.05 s and 0.003 at 60. The error is 0.02 (`SHAKE`). Six equal EXP messages: if the newest seems to have lost less than 0.005 and is still 0.97 strong, "nothing new" scores 5.3 and "one new line" 5.48, so a message is counted that never came | Compare with the lines as they were at least 0.2 s ago, but still read every picture | Six equal lines at 0.05 s with an error of ±0.02 in the strengths: no new message in 10 s | C |
| helpers/src/gains.rs:233-234 | Measures the speed of fading as loss / seconds | The same | An error of 0.02 in 0.05 s is 0.4 a second, twice the usual speed itself; at 60 it is 1.2 | Measure over at least 0.2 s | The speed stays within 0.1 to 0.4 in the test above | C |
| helpers/src/gains.rs:99-108 | Exactly equal lines move their time on, as if nothing had passed | A share that sends its last picture again counts nothing | At 60 the fading is below one step of brightness (1/255), so equal lines come often, and real fading time is lost | Move the time on only for a picture sent again (R2) | Lines that change by 0.003 a picture, rounded to 1/255 | C |
| helpers/src/gains.rs:133-141 | Tells an item that the table lacks once it is read twice | No events for misread names | The same misreading twice in 0.05 s | R1 | An unknown name in 2 pictures at 0.05 s, then the right one | C |
| helpers/src/deaths.rs:10, :161 | Tells a death without its EXP loss once HP was 0 in more than 3 looks (`PATIENCE`) | No false deaths; a true one waits for its EXP loss | The 4th look comes 0.15 s after the first at 20 and 0.05 s at 60, against 0.6 s at 5. HP that reads 0 in 4 looks in a row: `died`, then `revived`. A true death is told without its loss and corrected later by `death_updated` | At least 0.6 s since the first 0, and more than 3 looks | HP 0 in 4 looks at 0.05 s, then 300: no `died`. HP 0 for 1 s: `died` once | C |
| helpers/src/presence.rs | Any changed reading is a sign that the player is there | Away times | Every single misreading is a sign, and there are 4 times as many. A player who is away counts as there | A sign needs two looks 0.2 s apart | One misread picture a minute for 10 minutes: "away" stays | C |
| helpers/src/shop_slots.rs:170, :179 | One picture that differs forgets all remembered rows | No rows of another list | One misread row empties the memory, 4 times as often | Forget after two looks 0.2 s apart | One picture with a misread row: the memory stays | C |
| helpers/src/remembered.rs:546-570 | Says what is under the mouse, or moved, once two pictures show it | The slot's marks do not jump | Told after 0.05 s, also while a page turns | R1 | Page turned under a still mouse, at 0.05 s | B |
| helpers/src/remembered.rs:597 | At the picture's edge something counts once seen twice | As above | As above | R1 | As above, at the edge | B |
| reader/src/display_mode.rs:11 | Says "cannot read the game at this UI Size" after 20 pictures in a row at another scale | The notice does not come while a map loads | 20 pictures are 1 s at 20 and 0.33 s at 60, against 5 s at 4. Changing the window's size raises it, also as the event `problem` | 4 s and at least 5 pictures | 20 pictures at another scale in 1 s: no notice; for 5 s: a notice | B |

### Harmless

| Where | What it does | Why it is harmless | Class |
|---|---|---|---|
| engine/src/inputs.rs:16, :18, :20 | Usual paces 4 and 2, and "at least 8" for the channel window | Settings; above 8 the last does nothing (:174) | D |
| engine/src/inputs.rs:22-30 | Search, lost, grab, wait | In seconds | D |
| engine/src/inputs.rs:24, :368 | 4 handed-over pictures wait, the oldest is dropped | Only 0.2 s at 20: looks are lost sooner when reading is slow, but none is counted twice | D |
| engine/src/engine.rs:40, :42, :313 | Failing, kept for, wait after a failure | In seconds | D |
| engine/src/engine.rs:553, :729-737 | Refusals of a seller's name and unknown worlds in the log | The number grows faster; still one line a minute | D |
| engine/src/reading_status.rs:8 | Pictures counted over 5 s | By time | D |
| engine/src/state.rs:16-22 | Gap, in a row, away, name wait | In seconds | D |
| engine/src/before_play.rs:10; whereabouts.rs:13-23, :28, :30 | Screens before play, looks and play | In seconds | D |
| engine/src/learning.rs:342 | Leaves out what the hand hides | One picture only | D |
| engine/src/asking.rs:20-33 | What a sender of parts is asked for | Counts what was asked, and seconds (docs/displays.md) | D |
| engine/src/subscriptions.rs:15, :17 | 1,000 and 10,000 waiting events | Events come by change, not by picture | D |
| engine/src/seen.rs, samples.rs:26, helping.rs | Limits of files and calls | No count of pictures; only more load | D |
| reader/src/kept.rs | Remembers answers for equal pixels | Counts different answers, not pictures; compares with the pixels last searched, so small changes do not add up | D |
| helpers/src/deaths.rs:13-19, :73, :94 | `SHORT_CHECK` 2 s, and `SHORT_LOOKS` = 2 | The looks matter only when pictures come more than 1 s apart | D |
| helpers/src/presence.rs:12, :14 | 120 s and 5 s | In seconds | D |
| helpers/src/remembered.rs:21, :23 | Gone after 2 s and two pictures; trusted for 60 s | Time and count together: the pattern to copy | D |
| helpers/src/covered.rs, exp.rs, rates.rs, stretches.rs, shop_window.rs | Covered rows, EXP, rates | By time or by event | D |

## Group 2: market

On `leafpeek run` the two pictures of these rules are about 0.1 s apart at 20 and at 60 (fact 3). In the browser they are 0.05 s and 0.017 s apart.

### Rules that need a change

| Where | What it does | What it protects | At 20 and at 60 a second | By time instead | Test that shows it | Class |
|---|---|---|---|---|---|---|
| market/src/visits.rs:454-559, :562, pictures.rs:104 | A change at the top of a shop's list, confirmed by the next picture there, ends the part and counts sales | The record of sales | A row misread as sold out in two pictures: a sale is written, and a new part begins | R1 for each place, with the time that `Waiting` has already | A top row misread twice at 0.1 s, then as before: no sale, one part | C |
| market/src/visit.rs:47-71 | Takes a row's count once two pictures show it | Sales from counts | A digit covered for 0.1 s: "12" read as "2" twice, 10 sold | R1 | The counts 12, 2, 2, 12 at 0.1 s | C |
| market/src/visit.rs:245-275 | Uses the whole list once it is certain | Rows that are gone count as sold | Certain after 0.1 s, also while the list still loads | R1 | A list that fills over 3 pictures | C |
| market/src/checks.rs:363, :465-482; later.rs:555 | "Sold" from one picture is certain with the second | Sold pieces and their stats | Certain after 0.1 s | R1 | A row "sold" in 2 pictures at 0.1 s, then for sale | C |
| market/src/checks.rs:726-732 | Two pictures alike make a view firm; sales between visits come from it | Sales between two visits | The same misread view twice | R1 | A first view misread twice on opening | C |
| market/src/stocking.rs:77-82 | A list in the own shop's stocking window is certain once read twice | Sales and stock of the own shop | As above | R1 | Counts misread twice at 0.1 s | C |
| market/src/hovers.rs:633-656, :678-691 | Ties a description to its row once two pictures show the same sight, and keeps its stats | A piece's stats go to the right row | The old description stays for a moment. Mouse from row 1 to row 2, both the same piece with other stats: two pictures show row 2 with row 1's text, and the wrong stats are kept | The sight must stand for 0.3 s | Those two rows, the old text for 2 pictures at 0.1 s | C |
| market/src/hovers.rs:703-707 | A description at the edge counts as gone after two pictures without it | The old description is not tied to a new row | Gone after 0.1 s, though the hand only hides its dot | 0.4 s and two pictures | A dot hidden for 2 pictures at 0.1 s while a page turns | C |
| market/src/visits.rs:239-253 | The own shop's button, orange in two pictures, cuts the record | The own shop is not recorded as another's | An effect over the button for 0.1 s cuts a record | R1 | An orange button in 2 pictures at 0.1 s | C |
| market/src/visits.rs:395 | Rows alike in this and the last picture are added and matched | Only rows read for sure | As the count above | R1 | A misread price twice at 0.1 s | C |
| market/src/visits.rs:408-413 | Records every row of another player's shop that was read once | Nothing is missed | There is no second look, so 2 to 4 times as many single misreadings are recorded | A row counts once read twice 0.2 s apart, or at the end of the visit | One picture with a wrong price among 40: it is not recorded | C |
| market/src/hovers.rs:39, :784, :789 | Says "The list changed" after 3 pictures | The notice does not flash | It comes after 0.3 s (0.15 s in a browser), so it flashes while pages are turned | 0.6 s and 3 pictures | A page turned every 0.4 s: no notice | B |
| market/src/hovers.rs:493-498, :742-748, :835-846 | The last two pictures without a description decide which reason is told | The right hint | A hand that passes for 0.1 s gives a wrong reason | R1 | The hand over the scroll bar in 2 pictures | B |
| market/src/hovers.rs:780-791 | What is said is sure with the second picture | As above | As above | R1 | As above | B |
| market/src/under_mouse.rs:256, :342-349, :424 | A box of which nothing reads is told with the second picture | No notice while a box opens | Told while the box still fades in | 0.4 s and two pictures | A box that reads from its 3rd picture on | B |
| market/src/under_mouse.rs:279-291 | What is under the mouse is sure with the second picture | The marks do not jump | They jump while the mouse moves over a list | R1 | A mouse that crosses 5 rows in 0.5 s | B |
| market/src/analyzer/shop.rs:424-490 | Draws the verdict once two new pictures pair the same description with the same row; "the description follows the mouse one picture late" | No verdict beside the wrong row | The lag can last two pictures: the verdict of row 1 flashes at row 2 | The pair must stand for 0.2 s; `first` has the time already | As for hovers.rs:633, asking for the drawn lines | B |
| market/src/analyzer/shop.rs:230-238 | Moves labels with the picture before | Labels lie on their rows | Better with more pictures | None needed | None | A |

### Harmless

| Where | What it does | Why it is harmless | Class |
|---|---|---|---|
| market/src/analyzer.rs:379-395 | Takes each picture once, by its `read_at` | Holds at every pace; `again` is respected | D |
| market/src/analyzer.rs:48, :50; analyzer/shop.rs:40-46 | Writing and covered times | In seconds, or a number of rows | D |
| market/src/analyzer/shop.rs:204 | Out of sight in one picture | Nothing is recorded by it | D |
| market/src/analyzer/checking.rs:68, :72 | Each picture once; followed for a time | By time | D |
| market/src/visits.rs:42-52, :325-331 | Gone after 2 s and another picture; 500 visits | Time and count together | D |
| market/src/hovers.rs:22; under_mouse.rs:17 | 3 s and 2 s | In seconds | D |
| market/src/stocking.rs:14, :208 | At most 4 rows change between two pictures; the page as in the picture before | Safer when pictures come closer together | D |
| market/src/store/writing.rs:21; page.rs:50, :52 | The same opening within 5 s | In seconds | D |

### Added with the window "To sell" and the NPC prices

Read on 2026-12-28 at 22aea8c90, where they were merged with the faster pace. The numbers above do not count these rows.

The rules below were made and tried with recordings at 4 pictures a second. Like every plugin that counts, the Market Analyzer gets looks alone, at least 0.2 s apart, whatever number the player chose. So none of them needed a change. `rust/dev/tests/pace.rs` plays the real plugin through the host, with pictures between the looks.

| Where | What it does | What it protects | With looks 0.2 s apart, and with pictures between | Class |
|---|---|---|---|---|
| reader/src/to_sell.rs; reader/src/dragged_item.rs | Find the window and the item at the closed hand | | Each picture is read afresh: nothing is counted or remembered from the one before | D |
| the same, in pictures between | Read there too, since the Market Analyzer needs their panels | | Nothing that is shown uses them there but the Debugger. With the closed hand the dragged item took 8.5 ms at most in 95 of 100 pictures on Windows, so there may be fewer pictures between during a drag | A |
| market/src/to_sell.rs, `twice` | The NPC price waits until two pictures in a row read the item's name | No price of a misread name | 0.2 s apart; 0.05 s apart it would be one disturbance | C |
| market/src/to_sell.rs, `sure` | At the picture's edge a description counts once two pictures in a row have it, alike | The box of the item before is not taken for this one's | As above | C |
| market/src/to_sell.rs, `seen` | The first picture after the description must show the closed hand on the slot, or no other slot may fit | An item that looks alike is not named | More looks see the hand on the slot more often. Were a picture between counted, the lagging description could still be there | C |
| market/src/to_sell.rs, `LeftOver` | After a scroll or another tab a description counts for nothing until it is gone in one picture, or has another item | The same | One look without it is enough, as at 4 a second | C |
| market/src/to_sell.rs, `APART` | Two pictures more than 0.6 s apart end everything | A drag that no picture shows | In seconds. Below 2 a second no item is ever known | D |
| market/src/analyzer/to_sell.rs, `still` | The lines are drawn once the window was at one place in two pictures | They do not lie on a window that moves | They come one look, 0.2 s, after the window. They follow nothing, so when it moves or closes they stand until the next look, 0.2 s at most | B |
| market/src/analyzer/shop.rs, `to_sell_open` | No label is drawn beside the rows while the window is open | Nothing covers the window | From the first look with the window on there is none that a picture between could bring back. Until that look the labels of the last one stand, 0.2 s at most | B |
| market/src/analyzer/shop.rs, `with_npc` | The NPC price beside a row | It stands at its item | It follows its row as the other labels do | A |
| market/src/under_mouse.rs, `name`; npc.rs | The line on the card for the item under the mouse | No price of the item before | It stands on the card, so it follows no description. It changes with looks | B |

## Group 3: tracker, bag, Party Quester, debugger

| Where | What it does | What it protects | At 20 and at 60 a second | By time instead | Test that shows it | Class |
|---|---|---|---|---|---|---|
| tracker/src/bag/look.rs:42-73 | A place in the bag counts once this picture and the last agree | What was gained and used | A count covered for 0.1 s: 100, 10, 10, 100 gives 90 used and 90 gained | R1: `now[i].at` has the time | Those four counts at 0.1 s and at 0.05 s: no change | C |
| tracker/src/bag/look.rs:48-53, :86-110 | Notes what left and came to a place from one picture alone | Drops are told from use | One misread picture notes a wrong "left" or "came", more often with more pictures | A second look 0.2 s later | One misread count among 40 pictures | C |
| tracker/src/bag/look.rs:88 | Up to 5 pieces may leave a stack between two pictures and still count as used (`A_SECOND` 10 × at least `A_SHOT` 0.5 s) | A drop is told from shots | The allowance per picture stays the same, so 10 states a second let 50 a second pass as used, and in a browser at 20 it is 100 | Count over the last second | 5 pieces fewer in each of 10 pictures at 0.05 s | C |
| quester/src/stacks.rs:307-313, :333, :391-400 | Two slots that change between the same two looks were swapped, or the bag was sorted; then the names are given up | The number of the right item | A drag shows over several looks. Slot A changes between looks 4 and 5, slot B between 6 and 7: no overlap, the swap is not seen, and a look-alike's number counts as the quest's item | Widen each change to at least 0.5 s before the two are compared | A swap whose halves are 0.15 s apart, at 0.05 s and at 0.25 s | C |
| quester/src/stacks.rs:337-345, :397-401 | A number counts from one look | The number shown and sent to the party | More single misreadings, each shown until the next look | Two looks 0.2 s apart for a number that falls or jumps | One misread number among 40 | C |
| debugger/src/unread.rs | Draws what does not read with each picture | The player sees what fails | Marks flicker 10 times a second | Show a mark for at least 0.3 s | A part that fails in every other picture | B |
| debugger/src/memory.rs:84 | Compares with what is remembered | It is only shown | None | None needed | None | A |
| tracker/src/looks.rs:13, :15, :120; bag/mod.rs:28-44; tracker.rs:14-18; panel.rs:20-27; card.rs:15 | Times of the tracker and the bag; each look once | | None: in seconds, and by `read_at` | | | D |
| tracker/src/bag/compare.rs, counts.rs, stretch.rs, told.rs; session.rs | Comparing and stretches | | None: by time or event | | | D |
| quester/src/lib.rs:24-28 | 3 s and others | | None: in seconds | | | D |
| debugger/src/items.rs:27; lib.rs:29 | Old after 2 s; the last 5 events | | None: by time, or by event | | | D |

## Group 4: host, frames, the program, telling, overlay

### Rules that need a change

| Where | What it does | What it protects | At 20 and at 60 a second | By time instead | Test that shows it | Class |
|---|---|---|---|---|---|---|
| host/src/core/mod.rs:35, :402-405, :582-589 | Sends the plugins the newest state each 0.1 s | Load | Pictures above about 10 a second never reach a plugin; which ones is chance. A count shown in one picture only is missed, and a rule of two pictures compares two states 0.1 s apart. What the plugins draw is up to 0.1 s old | Either the plugins get only looks 0.2 s apart (R3), or the host is woken by each new picture | 20 pictures a second, each with another count: which counts does a plugin see? | C |
| frames/src/clips.rs:23, :932-937; put_at_once at :424, :594, :604 | Keeps the pictures of the last 10 s in memory, uncompressed | A recording can begin before its moment | 1920 × 1080: 40 pictures are 0.25 GB, 200 are 1.2 GB, 600 are 3.7 GB. 3840 × 2160 at 20: 5 GB. Nothing limits them; the 1 GiB of waiting.rs:10 leaves them out | Keep at most 5 a second of them, or give them a limit in bytes | 10 s at 20 a second: `kept` stays below a set number of bytes | C |
| frames/src/clips.rs:24, :399 and the writing | A recording holds every picture of 25 s, and with `--record` every picture | Something to look at later | 500 PNG files at 20 for one moment, 1,500 at 60. A disk that is too slow leaves gaps in it | Write at most 5 a second, unless the player asks for all | A moment at 20 a second has at most about 125 pictures | C |
| frames/src/waiting.rs:10 | 1 GiB of pictures may wait for the disk: "10 seconds of the largest windows" | Memory | 2 s of the largest windows at 20, 0.7 s at 60; a slow disk leaves gaps sooner | As the row above; correct the comment | A disk that stands still for 5 s at 20 a second: no gap | C |
| frames/src/clips.rs:29, :885 | Ends a recording that the player asked for after 20 refused pictures, "5 seconds of them" | The player hears that the disk refuses | Ends after 1 s at 20 and 0.33 s at 60: a short trouble of the disk ends a long recording | 5 s since the first refused one, and at least 5 pictures | Refusals for 2 s at 20 a second: the recording goes on with a gap | C |
| host/src/collecting/mod.rs:26 | A task's recording lasts at most 600 s, "about 3 GB" | The disk | About 15 GB at 20 and 45 GB at 60, if sizes grow with the number | As for clips.rs; or a limit in bytes | A recording of a task at 20 a second stays below its limit | C |
| telling/src/now.rs:214-225, now/words.rs:31 | Says what does not read once it failed for 1 s in two pictures; takes it back with the first picture that reads | A calm sentence | The start is safe. The end is not: one picture in 20 that happens to read takes the sentence away, and it needs 1 s again, so it seldom comes or it flickers | Take it back once it read for 0.3 s | A part that reads in every 10th picture at 0.05 s | B |
| server/src/diagnostics.rs:45-64, :86-118 | Saves a recording or a debug picture when reading fails for 5 s without a break | Pictures of what fails | By time, but one picture that reads by chance starts the 5 s anew, and there are more of them. Fewer pictures of failures are saved | Begin anew only once it read for 0.3 s | As above | B |

### Harmless, or only shown

| Where | What it does | Why it is harmless | Class |
|---|---|---|---|
| host/src/screen/pace.rs:7; overlay/src/dock.rs:83 | The number of pictures a second in the dock; at most 99 is shown | It stands for 1 s; two digits fit | A |
| leafpeek/src/run.rs:146, elsewhere.rs:38 | Draws the overlay each 0.1 s | Only shown. Labels follow at most 10 times a second, whatever the reading does: the reading alone does not make them quicker | A |
| host/src/screen/mod.rs:30-36, drawing.rs:23 | Clicks, reports, saying the text size | In seconds | D |
| host/src/plugins/running.rs:18-29, program.rs:25 | Waiting messages, crashes, stuck after 10 s | In seconds; a state replaces the one that waits | D |
| host/src/plugins/intake.rs:20-25 | At most 1,000 lines and 2 drawings between two steps | Goes by the host's steps, not by pictures | D |
| host/src/collecting/mod.rs:43, :46 | A report needs a picture at most 2 s old | In seconds | D |
| host/src/driven/mod.rs:15, :16; in_browser.rs | Usual paces; one step for each picture | A setting; no rule of its own | D |
| host/src/process.rs:36-43 | View each 0.1 s, keep alive | In seconds | D |
| frames/src/sampling.rs:8 | Chooses pictures that differ from the last one kept | Compares with the last kept, so small changes add up rightly | D |
| frames/src/gaps.rs, keeping.rs, parts.rs, replay.rs | Notes of gaps, limits of files, parts, replay | Go by time, by files, or by the recorded times | D |
| leafpeek/src/moments.rs:24-73 | Black pictures between two maps | One picture alone, from a recording | D |
| leafpeek/src/following.rs, watching.rs | Following in the terminal; saving moments | No count of their own; `rate` has the setting's limits | D |
| leafpeek/src/shared_input.rs:162, :185, :226 | Newest shared picture; `again` | Knows a picture sent again, by the page's word and equal bytes | D |
| leafpeek/src/share.rs:27, :29 | Waits 2 s; fresh for 5 s | In seconds | D |
| leafpeek/src/recordings.rs:21 | `leafpeek record` takes at most 10 a second | No fault, but it cannot make recordings to try 20 a second with. A task's recording can, since it holds what the engine gets | D |
| leafpeek/src/browser_check.rs:32 | Keeps every fifth picture | A short check with a pace of its own | D |
| leafpeek/src/development/panel.rs:20-26 | Waits of the Development plugin | In seconds | D |
| overlay/src/keep_out.rs:11-18, placement.rs | An area moves things after 0.5 s, is held for 3 s | In seconds, and drawn 10 times a second at most | D |
| overlay/src/over_the_game.rs:21, :23; own_controls.rs:33 | Search, telling again | In seconds | D |
| mac/src/capture.rs:27, :29; windows/src/grab.rs:22 | Waits for a picture; silence of 10 s | In seconds. For the same frame twice see inputs.rs:191 | D |

## Group 5: the reader in the browser (web/library/src/reader)

| Where | What it does | What it protects | At 20 and at 60 a second | By time instead | Test that shows it | Class |
|---|---|---|---|---|---|---|
| reading.ts:60, :374 (`BROKEN`) | Ends the reader after 5 looks in a row that threw an error | A broken reader does not go on for ever | 5 looks are 0.25 s at 20, against 2.5 s at 2. A trouble of a moment ends the reading for good. An error that LeafPeek caught does not count | 2 s since the first, and at least 5 looks | 5 looks that throw within 0.25 s, then good ones: the reading goes on | C |
| pace.ts:4, :45-56 (`REST`) | Rests half of a look's own time after it | The computer is not kept busy | 20 a second needs looks of at most 33 ms, 60 a second at most 11 ms. Else the wish is not met, and nobody is told | None needed; say the pace reached beside the pace wished | Looks of 60 ms at a wish of 20: about 11 a second | A |
| pace.ts:8, :60 (`FEWER`) | Says "fewer" only below 1.5 a second | A notice for slow computers | A wish of 20 with 6 reached counts as good | Compare with the wish too | Looks of 100 ms at a wish of 20 | A |
| pace.ts:5 (`RECENT`) | The middle of the last 5 looks | One slow look says nothing | None: the notice needs a minute of it besides | | | D |
| reading.ts:54-59 | Quiet, late, loaded, the window of 10 s | | None: in milliseconds | | | D |
| leafpeek/tools/browser_share.html:20 (`PACE_MS`; not in this folder) | The share page sends at most 2 pictures a second | | None, but a reader of this share stays at 2 a second, whatever it wishes | | | D |
| hold.ts, keeping.ts, store.ts, work.ts, silent.ts, covering.ts, pair.ts | Which tab reads, saving, covering | | None found: by time or by request. Of these only hold.ts was read as a whole; the others were searched for numbers and times | | | D |

## What was not settled

- How much a real message's strength is off by from picture to picture. `SHAKE` is 0.02 in the code; the scores for gains.rs rest on it. A recording at 20 a second would show it.
- How long a description really lags behind the mouse in the game. The code says "one picture late" at 2 to 5 a second, so up to 0.5 s; at 20 that could be several pictures.
- How long the usual disturbances last (mouse, effects). 0.2 s in R1 is today's spacing at 5 a second, and no measured limit.
