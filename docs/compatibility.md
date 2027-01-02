# Compatibility: what LeafPeek is known to work with

**Supported**: a test, a recording or the owner's use shows it working (linked). **Not supported**: known not to work.
**Untested**: no evidence either way.

**For players,** LeafPeek reads in the browser: ["A browser's screen sharing"](#a-browsers-screen-sharing-a-way-pictures-arrive-not-a-system) holds, and ["The overlay beside a page"](#the-overlay-beside-a-page) for the one program on their computer.
**The parts "Mac" and "Windows" are about LeafPeek's own capture,** by the program `leafpeek`. That is for developers; 0.4.0 is the last version in which it was given out.

A link to a file ending in `.py` leads to a test of version 0.3, which was written in Python. Version 0.4 reads the same: what 0.3 answered is kept in answer books, and every change is compared with them
([design.md][design], 14.4). Such a link leads to the tag `last-python`. New evidence links to tests in `rust/`.

A "Supported" reader still has its own limits (levels of one or three digits, names with I or l, and others). Each feature's full list of
limits is in its record in [capabilities/](capabilities/); this page gathers the ones that depend on your setup.

## Sizes and UI Size

Under UI Size **Ideal** the game copies its interface at 1×, or at exactly 2× from 1440 pixels tall. Under **Default** it is
smoothed to fit any window taller than 768 pixels, which no reader can read yet; at 768 or less both settings draw the same
picture, filter or not ([design.md][design], 6.2).

**Where LeafPeek says that this UI Size does not read, and to try Ideal.** It comes on the overlay and the web page after 5 seconds of a status bar drawn at
such a size ([status bar][cap-bar], [test_status_bar.py][t-bar]):

- in a window of 1920 × 1080, 1920 × 1200, 2560 × 1440, 2560 × 1600 or 3840 × 2160 under Default;
- in full screen under Default, wherever the interface is stretched to anything but its normal or exactly double size;
- in LeafPeek's own capture, and in a browser's share of the game's window or of a screen that the game fills. The share of a window may hold a title bar of up to
  48 rows (96 on a Retina screen).

It was measured on a Mac's own pictures at 1920 × 1080 in a window and at 1800 × 1168 in full screen. All else rests on made-up pictures, those from a browser too.

**Where it says nothing, though Default does not read:**

- where Default gives exactly double size: a window of 2732 × 1536, or 1280 × 720 in full screen on a screen of 2560 × 1440;
- in a browser's share of a whole screen on which the game is only a window, of a window with a higher title bar, or of one that the browser or the system
  has made larger or smaller;
- for a browser that goes on sending halved pictures after a change from Ideal at the same window size ([design.md][design], 6.2, "Limit").

A covered status bar, or a screen without one, never brings it, nor does a window of 1024 × 768, 1280 × 720 or 1366 × 768, where Default reads.

Sizes are the game's resolution, as its Resolution menu names it; in a window the captured picture is that size too (on a
Retina screen after the capture keeps one pixel of each 2 × 2 block). In full screen the picture is stretched to fill the
screen: Default's interface is stretched with it, and Ideal's step to 2× goes by the stretched picture's height, so 1024 × 768
in full screen on a screen 1440 tall is at 2× ([design.md][design], 6.2; [test_sizes_recording.py][t-sizes]).

## A browser's screen sharing (a way pictures arrive, not a system)

The game runs on a Mac or a Windows PC, and a browser on that computer shares the game's window with LeafPeek. For players the readers run in that browser too. For developers they can also run
in a program on the same computer, or with `--network` on another computer on the home network
([displays.md][displays], "From another computer on the home network"). These last two ways will be taken out.

### Browsers

| Browser | Host system | Mark | Note | Evidence |
|---|---|---|---|---|
| Chrome | Mac | Supported | Chrome 158, sharing the game's window. | [browser findings][browser-findings], [test_browser_recordings.py][t-browser] |
| Chrome | Windows | Supported | Chrome 159, sharing the game's window. Read with Windows letters with `font_set: auto`, as the share page says the browser runs on Windows. What is read there is in "Read from Chrome on Windows" below. | [double-size request][b-double], [letters from the share][b-letters], [from a browser][b-gains] |
| Chrome | Windows, read from a Mac on the home network (`--network`) | Supported | The share on Windows, `browser-app` on the Mac, and the plugins' page opened from Windows. | [home network][cap-home], [the owner's two-computer test][b-home-qa] |
| Edge | Mac or Windows | Untested | Not tried on either. | |
| Firefox | Mac | Untested | One capture of a whole screen was inconclusive. | [browser findings][browser-findings] |
| Firefox | Windows | Untested | Not tried. | |
| Safari | Mac | Untested | Not tried. | [browser findings][browser-findings] |

### Readers

Read from Chrome on a Mac. **2× interface**: the game draws its interface at double size (UI Size Ideal, 1440 pixels tall or
more). **1× interface**: the interface at its normal size.

A Retina screen makes the 2× interface of any window whose interface is at normal size: macOS draws each of the game's pixels as a 2 × 2 block, and
Chrome sends them so (1366 × 768 arrives as 2732 × 1592 with the title bar). On a screen that is not Retina and less than 1440 pixels tall, only the 1× column holds.

| Reader | 1× interface | 2× interface | Note | Evidence |
|---|---|---|---|---|
| Status bar | Supported | Supported | Name and job are read too, shown with two shares at 1× from one character. | [status bar][cap-bar], [name and job][b-namejob], [test_browser_names.py][t-browser-names] |
| Inventory | Not supported | Supported | `browser-app` also names the items that `leafpeek run` learned on the same computer. Items on cooldown are named too, as far as simulated pictures show; none was recorded from a real browser yet ([task][task-cooldown]). Items are named also when the picture starts a row or a column off the browser's blocks of colour; one real picture a row off shows it, and a column off only simulated pictures do. | [inventory][cap-inventory], [test_browser_recordings.py][t-browser], [test_inventory.py][t-inventory], [test_browser_cooldown.py][t-cooldown], [normal size][b-normal-shops] |
| NPC shops | Not supported | Supported | The row selected in the shop's own list, whose text is white, is left unread. A cover of nearly the row's own colour cannot be seen: over the beginning of a name or a price it leaves the row unread, but it can still make a 3 of an 8, or hide the end of a name; this was seen only in made pictures. | [shops][cap-shops], [normal size][b-normal-shops], [test_shop.py][t-shop] |
| Player shops | Not supported | Untested | Read in recorded windows sent as Chrome on a Mac sends them, the scroll bar also through made-up descriptions; no real picture of one from Chrome on a Mac was seen yet. Whether your own shop is open was read in made pictures only ([test_own_shop_button.py][t-shop-button]). | [player shops][cap-player-shops], [test_player_shop_browser.py][t-shop-browser] |
| A seller's name from the window "Character Info" | Not supported | Not supported | It is not looked for in a browser's pictures. | [design.md][design] (6.5) |
| The window "To sell" | Not supported | Untested | Read in the owner's recordings sent as Chrome on a Mac sends them; no real picture of it from Chrome on a Mac was seen yet. | [to_sell.rs][t-to-sell], [design.md][design] (6.5) |
| Which item "To sell" is for, and its prices beside it | Not supported | Untested | As the window above: the item known in all 6 times that it opened at 4 pictures a second, and 7 of 12 at 2. | [to_sell_recordings.rs][t-to-sell-item], [design.md][design] (6.5, 12.5) |
| Item names in descriptions | Not supported | Untested | Read in recorded descriptions sent as Chrome on a Mac sends them; no real one from Chrome on a Mac was seen yet. | [item descriptions][cap-descriptions], [test_descriptions_browser.py][t-descriptions-browser] |
| Equipment stats in descriptions | Not supported | Untested | As the names above. | [item descriptions][cap-descriptions], [test_descriptions_browser.py][t-descriptions-browser] |
| EXP, meso and item messages | Untested | Untested | | [gain messages][cap-gains] |
| Map name from the minimap | Not supported | Supported | Measured on 34 pictures from Chrome 158 with 6 maps, in both forms that show a name; two of them start a row off the browser's blocks of colour. Each read right. A start a column off rests on simulated pictures; there 3 of 371 long titles, all ending in "Shop", are not read. A map without an icon reads in simulated pictures only. Not while an announcement runs. | [minimap][cap-minimap], [map name from a browser][b-map], [test_minimap_browser.py][t-minimap-browser] |
| Where the minimap ends below | Not supported | Supported | Measured on 34 pictures from Chrome 158, full and minimized. The small form without a name was not seen from a Mac's browser. Not while an announcement runs. | [minimap][cap-minimap], [test_minimap_bottom.py][t-minimap-bottom] |

Read from Chrome on Windows, with the windows letters. Only what has been measured there is listed; every other reader is
Untested from Chrome on Windows.

| Reader | 1× interface | 2× interface | Note | Evidence |
|---|---|---|---|---|
| EXP, meso and item messages | Untested | Supported | Measured on 240 pictures from Chrome 159 at 2560 × 1440. Read: most EXP and meso lines, but none in which a digit could be another one (an 8 that looks like a 3); an item line only when its count up to 999 is clear and only one known item fits it, and none was read wrongly. The share sends about two pictures a second, and a message stays readable there for about a second; at one a second some came and went between two pictures ([picture rate][b-rate]). | [gain messages][cap-gains], [from a browser][b-gains] |
| Player shops | Not supported | Supported | Measured on 495 pictures from Chrome 159 at 2560 × 1440, all lined up with the browser's blocks of colour; a start a row or a column off rests on simulated pictures. Read: 1,833 of 2,493 rows (measured again on 2026-12-25, since when a price is read with only its "m" in sight; the rows were counted before 2026-12-26, when covered empty places still counted as rows), 490 titles and 479 sellers (2026-12-22); no wrong reading was found. Nearly all the rows left unread were under the pointer or a description. A count that an item dragged over the list can lie over is left unread, and never read short in made-up pictures of both kinds of Chrome at the four starts, nor in twelve cuts of the owner's own captures from Windows sent so ([test_player_shop_dragged.py][t-shop-dragged], 2026-12-26). All 16 sellers left unread had something over the name, mostly what the seller's own character holds or wears; such a name is not read, in LeafPeek's own capture either. A name that reaches an edge of its box is read only with 12 letters, the most that a name can have, and an empty last column; seen once, on 2026-12-23. A pale cover of nearly the row's own colour cannot be seen: over the beginning of a name or a price it leaves the row unread, but it can still make a 3 of an 8, or hide a name's last word so that another item is read; this was seen only in made pictures. The scroll bar's place was read in 365 of them, in 62 through an item's description (measured on 2026-12-25), and a list too short to scroll was known in 115 more; in the other 15 the item's own picture, its text or the hand hides too much of the thumb or of the track beside it. The thumb held by the mouse, or with the mouse on it, was seen in LeafPeek's own capture only. None of them shows an Auto HP or Auto MP Potion Skill; that such rows read while for sale rests on simulated pictures ([test_shop_in_stock_rows.py][t-in-stock]). Whether the player's own shop is open was read in one recording (2026-12-19): being stocked in all 160 pictures that show it so, and open in the one that shows it open ([test_own_shop_button.py][t-shop-button]). | [player shops][cap-player-shops], [test_player_shop_browser.py][t-shop-browser], [from a browser][b-player-shops] |
| A seller's name from the window "Character Info" | Not supported | Not supported | It is not looked for in a browser's pictures. | [design.md][design] (6.5) |
| The window "To sell" | Not supported | Supported | In 495 pictures from Chrome 159 at 2560 × 1440, found in exactly the 49 that show it. | [to_sell.rs][t-to-sell], [design.md][design] (6.5) |
| Which item "To sell" is for, and its prices beside it | Not supported | Supported | Of 22 times that the window opened in those pictures, the item was known in 7 and never taken for another. They came every 2 seconds, and were played as if they came 4 a second. In the owner's recordings sent as Chrome on Windows sends them: 6 of 6 at 4 pictures a second, and 7 of 12 at 2. No drag was followed in play. | [to_sell_recordings.rs][t-to-sell-item], [design.md][design] (6.5, 12.5) |
| Map name from the minimap | Not supported | Untested | Read in recorded titles sent as Chrome on Windows sends them. One real picture shows a name, and it was read; the other 495 show the small minimap without a name: there it is known that no name is shown, and where the minimap ends ([task][task-minimap]). Only titles whose letters are learned, as in LeafPeek's own capture. Not while an announcement runs. | [minimap][cap-minimap], [map name from a browser][b-map], [test_minimap_browser.py][t-minimap-browser] |
| Where the minimap ends below | Not supported | Supported | Measured on 495 pictures from Chrome 159, all of the small minimap without a name; the full and the minimized one were not seen there. Not while an announcement runs. | [minimap][cap-minimap], [test_minimap_bottom.py][t-minimap-bottom] |
| The world and the channel chosen at login, with the game at 1366 × 768 | Untested | Untested | Read in the owner's recordings sent as Chrome sends them; tried in no browser. At 2 pictures a second channels 3 to 6 and 11 to 14 stay unknown, and another channel is known after about half of the logins. | [test_world_channel.py][t-world-channel], [world and channel][cap-world] |
| The world chosen at login, with the game at 2560 × 1440 | Untested | Untested | Read in the owner's recordings on Windows sent as Chrome sends them; tried in no browser. Never the channel. | [test_world_channel.py][t-world-channel], [world and channel][cap-world] |
| The channel in play, from the window "Change Channel" | Untested | Untested | Read in the owner's recording on a Mac sent as Chrome sends it, where two new pictures must agree, with the mouse over no other button; tried in no browser. | [test_whereabouts.py][t-whereabouts], [test_change_channel.py][t-change-channel], [design.md][design] (7.4) |
| The channel kept over a change of map | Not supported | Untested | Only with the game at double size, and not while an announcement runs, since no map name is read otherwise: then the channel is lost at each change of map. A share that stands still for 1.25 seconds loses it too. One that stalls during the login for 1.75 seconds loses the login's channel; a shorter stall can give a wrong one. | [test_whereabouts.py][t-whereabouts], [test_change_channel.py][t-change-channel], [design.md][design] (7.4) |
| Item names in descriptions | Not supported | Supported | Measured on 338 descriptions in pictures from Chrome 159 at 2560 × 1440. 326 names read (counted again on 2026-12-22), none wrongly. An improved item's "(+N)" is read for 1, 2, 3, 4, 6 and 7, as in LeafPeek's own capture. Not read, of the first count's 28: 12, among them names with "(+10)" or a "q", and some partly under the pointer. A name on two lines is not read, and is said to have no dot (`no_dot`) since 2026-12-24. With the interface at its normal size nothing is read, and the Market Analyzer's page says so. Since 2026-12-21 the 5 and the "-" are learned too, so "(+1)" to "(+7)" read. Since 2026-12-22 also the "q", the "Z", the "Y" and the "Q": with the first two, in 2 more of the pictures the name reads, and the other readings are the same. The 0 is learned too, so "(+10)" reads (in 28 more of the pictures), and the 9; "(+8)" does not yet. | [item descriptions][cap-descriptions], [from a browser][b-descriptions], [the "(+N)" on Windows][w-plus-n], [the "(+5)"][w-plus-5], [the "-"][w-hyphen], [test_descriptions_browser.py][t-descriptions-browser] |
| Equipment stats in descriptions | Not supported | Supported | In the same pictures the stats, remaining enhancements, requirements and jobs of 200 of about 205 pieces read, none wrongly. For 22 of them the name does not read: then `equipment_numbers` gives the stats and enhancements, and `descriptions` gives nothing. Counted again on 2026-12-22, with the letters learned that day: the Type of 201 pieces reads (57 different ones, each compared with its picture), and the Attack Speed of all 14 that show one, since the same day also Very Fast. A stat with a "%" does not read. | [item descriptions][cap-descriptions], [from a browser][b-descriptions], [test_descriptions_browser.py][t-descriptions-browser] |

### Read inside the player's browser

LeafPeek's readers can also run in the browser that shares the game, in a web page ([displays.md][displays], "LeafPeek's reader in a page of your own"). The official web app reads the game this
way. They are the same readers, so the limits in the tables above hold here too.

They read 2 pictures a second until the player chooses, and 5 at most: a higher number, or no limit, gives 5 ([design.md][design], 5.5).

What such a reader keeps for the player lies there twice where the browser has storage buckets: Chrome and Edge from version 122. A browser without them has one copy, which a crash in the middle of a save can cost ([displays.md][displays], "Keeping a player's data").

| Browser | Host system | Mark | Note | Evidence |
|---|---|---|---|---|
| Chrome | Mac or Windows | Untested | Tried with made-up pictures only, in Chromium without a window: they read as on the desktop. The owner's check with the game is still to come. | [test_reader_in_browser.py][t-reader-in-browser] |
| Edge | Mac or Windows | Untested | Not tried on either. | |
| Firefox, Safari | Mac or Windows | Not supported | The page needs `MediaStreamTrackProcessor`, which they do not offer to a page. The official web app then names Chrome and Edge in the place of its button. Not tried in either. | [the share kit][share-kit] |

**Plugins from files** can be loaded on a page that offers it, such as the small page for developers. The official web app does not yet. Not in Safari at first: its engine lets all plugins share one storage ([browser-reader.md](browser-reader.md#in-which-browsers)). LeafPeek's own plugins are not concerned.

**Whether a browser shuts a plugin in** ([how][shut-in]) was tried with a hostile plugin that takes every way out that we know: to servers, to what the site keeps for the player, and to its pages. This says nothing about reading the game, for which the table above holds.

| Browser | Host system | Mark | Note | Evidence |
|---|---|---|---|---|
| Chrome, Edge | Mac | Supported | Tried in Chromium 159 without a window, on 2026-12-30: no way led out, on the library's page over http and https and on the official web app with a signed-in player. Not tried in Chrome or Edge themselves. | [on a page][t-ways-out], [on the site][t-site-ways-out] |
| Firefox | Mac | Supported | The same in Playwright's Firefox 159, on the same day. | [on a page][t-ways-out], [on the site][t-site-ways-out] |
| Safari | Mac | Supported | The same in Playwright's WebKit 27.2, on the library's page over http alone. All plugins share one storage there, as said above. Not tried in Safari itself. | [on a page][t-ways-out], [on the site][t-site-ways-out] |
| Chrome, Edge, Firefox | Windows | Untested | The test on the official web app was not run there. | |

**A plugin's database** ([guide](plugins.md#a-database)) gives the same answers in each of these, and keeps every change over a new load of the page or a new start. None of LeafPeek's own plugins has one yet.

| Where | Host system | Mark | Note | Evidence |
|---|---|---|---|---|
| Chrome, Edge | Mac, Windows | Supported | Tried in Chromium 159 without a window. On Windows the tests ran in Edge on 2027-01-01. Not tried in Chrome itself. | [in a page][t-database] |
| Firefox | Mac | Supported | The same in Playwright's Firefox 159. | [in a page][t-database] |
| Safari | Mac | Supported | The same in Playwright's WebKit 27.2, for LeafPeek's own plugins alone, since plugins from files are not loaded there. Not tried in Safari itself. | [in a page][t-database] |
| `leafpeek run`, with Node 24 | Mac | Supported | | [with Node][t-database-node] |
| `leafpeek run`, with Node 24 | Windows | Supported | The plugin's program was tried by itself on 2027-01-01, also with its file held by other programs, and not yet under `leafpeek run` with the game. | [with Node][t-database-node] |

### Learning items, the overlay and plugins

| Feature | 1× interface | 2× interface | Note | Evidence |
|---|---|---|---|---|
| Learning items' pictures | Not supported | Not supported | Items learned by `leafpeek run` on the same computer are used at 2×. | [learned items][cap-learned] |
| Overlay on the game | Untested | Untested | With the program `leafpeek-overlay` beside a page: see ["The overlay beside a page"](#the-overlay-beside-a-page). | [the program][cap-overlay-program] |
| Overlay on the game, with `browser-share` or `browser-app` | Not supported | Not supported | They draw none. | [overlay][cap-overlay], [browser share][cap-share] |
| Market Analyzer's record of player shops and their prices | Not supported | Supported | With player shops as above: measured from Chrome on Windows, from a Mac only in simulated pictures. A shop whose seller's name is covered is recorded without a seller, by its title, and counts towards the market values; its button "BUY ITEM" must be seen beside the row, as in 169 of 171 pages of the pictures from the Mac and from Chrome. Such a shop was 4 of the 64 shops, about 1 in 16, on the evening measured. That your own shop is recorded from its opening on was not tried while sharing; its button reads in one recording from Chrome. | [Market Analyzer][cap-market], [from a browser][b-player-shops] |
| Market Analyzer's marks on equipment to hover, and what a hover reads | Not supported | Untested | Marks only with an overlay beside the page (above). The checks are made in any case, and the web page shows their stats, or `not checked`: of 88 recorded hovers, 33 count with one good picture. Below a row that does not read no hover counts (2026-12-26), since the pointer's hand is found only beside the counts. | [Market Analyzer][cap-market] |
| Market Analyzer's market values of equipment, by the stats that a hover read | Not supported | Untested | On the game only with an overlay beside the page (above). Tested with made-up shops only. From a game on Windows a bow never gets one, since the "%" of its "Knockback Chance" does not read. | [Market Analyzer][cap-market] |
| Market Analyzer's verdict on a scrolled item | Not supported | Untested | It would have appeared in none of the 495 pictures from Chrome on Windows, though scrolled items' names now read for "(+1)" to "(+7)", "(+9)" and "(+10)". Mostly no one row of the shop was certain: the description or the pointer covered it, or the mouse was on no row. The mouse also has to rest on one row for two pictures. Two scrolled items did so: one's Type did not read, and the other's shop had a seller whose name did not. Expect it seldom. | [Market Analyzer][cap-market], [from a browser][b-descriptions], [the "(+N)" on Windows][w-plus-n] |
| Progression Tracker sessions | Untested | Untested | | [Progression Tracker][cap-tracker] |
| Progression Tracker's wait while the player is away | Untested | Untested | Tested with made-up play only. While the game's window stands still or is minimised, a share gives no new picture, and that counts as time without a sign. A page that the browser puts to sleep never makes the player away. | [Progression Tracker][cap-tracker], [test_progression_away.py][t-away] |
| Progression Tracker's items from the inventory | Not supported | Untested | No inventory is read at 1×, so all items count from the messages there. On a web page the tracker does not ask for the inventory there. At 2× the items that have a name count from it. | [Progression Tracker][cap-tracker], [test_progression_evening.py][t-evening] |
| Party Quester's count of a party quest's items | Not supported | Untested | At 1× no inventory and no map is read, so you type the numbers on its page. At 2× Glowing Dust is counted, in simulated pictures; Coupon and Pass only where `leafpeek run` has learned them on the same computer, so on a website you type them. The numbers of a party come from LeafPeek's own website alone; at 1× they stand on its page and not on the game, since no map is read. | [Party Quester][cap-party], [test_party_quester.py][t-party] |

## Other picture sources

| Source | Mark | Note | Evidence |
|---|---|---|---|
| Pictures pushed by a program (`Host`, `leafpeek host-process`), on a Mac or Windows | Supported | PNG of the game's window at full size. Read with Windows letters when the program says the pictures come from Windows (`pictures_from`, or the message `B` of `host-process`), otherwise with the Mac's, unless `font_set` says otherwise. On Linux untested (see Linux). | [displays.md][displays], [pushed frames][cap-push], [test_host_process_server.py][t-process-server], [tests pass on Windows][w-tests] |
| Replay of a recording | Supported | | [test_replay.py][t-replay] |
| A capture agent sending frames from another computer | Not supported | Not built yet. | [capture agent][cap-agent], [Windows capture agent][w-agent] |

## Worth testing next

1. Windows in a window (not full screen), and at 125% or 150% display scaling: the owner's checks were planned and not run.
2. Chrome, Edge and Firefox on Windows sharing the game: most players of a public server would arrive this way.
3. Firefox, Safari and Edge on a Mac, with `leafpeek browser-check`.
4. Item descriptions shared from Chrome on a Mac, and gain messages from there; map names shared from Chrome on Windows.
5. An 800 × 600 window in play, and UI Size Ideal taller than 1440.
6. macOS before 26, and Windows 10.
7. A Progression Tracker session on Windows.

### The overlay beside a page

The program `leafpeek-overlay` draws on the game what a page in Chrome or Edge on the same computer reads ([displays.md][displays], "The overlay for a page in your browser"). The page itself needs none of what stands here.

| System | Mark | Note | Evidence |
|---|---|---|---|
| macOS 27, on a Mac with an M1 processor or later | Supported | The system on which it is built and its tests run (27.3.1). There macOS gives the names of the programs that own windows without any permission, and by them the overlay finds the game: measured with small programs that had no permission. **With the running game it was not tried yet.** | [the measurement][overlay-measured], [the program's tests][t-overlay-program] |
| macOS 26 and older | Untested | They may keep the programs' names from the overlay. Then it cannot find the game's window, and says so. | [names.rs][t-overlay-names] |
| A Mac with an Intel processor | Not supported | There is no program for it. | |
| Windows 11 on an Intel or AMD processor | Supported | Its tests pass there, and the owner used it over the running game on 31 December 2026. | [the program's tests][t-overlay-program], [the owner's try][overlay-tried] |
| Windows 10, version 2004 or later; Windows 11 on Arm | Untested | | |
| Linux | Not supported | It cannot draw over the game there. | [computer.rs][t-overlay-computer] |

| Situation | Mark | Note | Evidence |
|---|---|---|---|
| Beside the official web app in Chrome or Edge, with the game in full screen | Untested | The connection was tried in Chromium without a window, with made-up pictures and a made-up overlay, and in Chrome and Edge on Windows with a stand-in page. On 31 December 2026 the owner used it on Windows with the running game and a copy of the site on the same PC, and said that it all works. Whether the game was in full screen or in a window then is not on record. On a Mac that check is still to come. | [on the site][cap-site-overlay], [overlay.test.ts][t-site-overlay], [overlay.test.mjs][t-overlay-page], [the owner's try][overlay-tried] |
| Sharing the game's window on a Mac while the overlay already runs | Untested | On 31 December 2026 the owner could not pick the game, since the overlay lay over all of it. Since then the overlay covers only its bar and its notice while no game is read. Not tried with the running game yet. Until it was, share the game first and start the overlay after it. | [design.md][design] (12.8), [covering.rs][t-covering] |
| The same with the game in a window, on a Mac | Untested | As above, but not tried in Chrome or Edge themselves. | [overlay.test.ts][t-site-overlay] |
| The same with the game in a window, on Windows | Untested | The overlay draws only when Chrome's picture has the size of the window's visible frame, within 2 pixels. Whether it has was not measured. If not, nothing is drawn on the game, and the overlay says that the picture does not fit. | [design.md][design] (12.8) |
| Exclusive full screen | Not supported | The overlay is not shown over it. The game's own full screen is borderless. | [overlay][cap-overlay], [design.md][design] (5.3a) |
| Minimized before play, at 1366 × 768 or 2560 × 1440 | Untested | Found in pictures made as Chrome sends them; tried in no browser. At any other size of the game it is not supported. | [test_before_play.py][t-before-play] |
| An overlay of 0.4.0 beside a newer page, and the other way round | Untested | Meant to draw what version 0.4.0 can draw. In the place of a newer part of a panel an older overlay shows "Needs a newer overlay". Tried on a Mac without the game, with made-up pictures and a made-up canvas (2026-12-30): both ways drew the same words as 0.4.0 with itself. A plugin from a file is not shown by an overlay of 0.4.0, and its page says so. Not tried on Windows yet. | [displays.md](displays.md#after-joined) |

## Mac

LeafPeek's own capture, for developers. For the overlay beside a page, see [above](#the-overlay-beside-a-page).

### Versions

| macOS version | Mark | Note | Evidence |
|---|---|---|---|
| 27 | Supported | LeafPeek's own tests run on 27.3.1, and the owner played on the same Mac with what became 0.4.0, on 28 December 2026, at 1366 × 768. | [the owner's trial][mac-trial] |
| 26 and older | Untested | The first measurements were made on 26.6.2, in the first days of December 2026. No version since then was tried there. | [findings-m0.md][m0] (question 2), [design.md][design] (5.3), [platform tests][contract] |

### Running the game

| Way to run the game | Mark | Note | Evidence |
|---|---|---|---|
| CrossOver | Supported | | [findings-m0.md][m0] (question 2), [design.md][design] (5.3), [platform tests][contract] |
| Whisky, or other ways | Untested | Which letters Whisky substitutes is an open question. | [design.md][design] (18, question 6) |

### Capture

| Capture | Mark | Note | Evidence |
|---|---|---|---|
| The Mac's own capture | Supported | | [design.md][design] (5.3), [local capture][cap-local] |
| More than 5 pictures a second (the usual number is 10) | Untested | The number may not be reached: version 0.3 waited 60 to 110 ms for each picture. If 0.4 waits as long, 10 a second are the most, and only 5 from about 85 to 90 ms on. Not measured in 0.4 yet. | [design.md][design] (5.5), [findings-m0.md][m0] (question 8) |
| A second program taking pictures of the game at the same time | Not supported | Only one program at a time gets pictures of the game. | [design.md][design] (5.3), [local capture][cap-local], [overlay tool][cap-overlay-tool] |

### In a window

| Window size | Ideal | Default | Note | Evidence |
|---|---|---|---|---|
| 1024 × 768, 1280 × 720 or 1366 × 768 | Supported | Supported | | [findings-m0.md][m0] (question 4), [test_sizes_recording.py][t-sizes], [test_status_bar_recordings.py][t-bar-rec] |
| 800 × 600 | Untested | Untested | Layout measured at 1×; read only in made-up pictures, never in play. | [findings-m0.md][m0] (question 4), [test_status_bar.py][t-bar] |
| Other sizes 768 tall or less | Untested | Untested | Only the sizes above were measured. | |
| 1920 × 1080 or 1920 × 1200 | Supported | Not supported | Under Default the enlarged interface is reported as unsupported, and after 5 seconds the overlay says to try UI Size Ideal. | [test_sizes_recording.py][t-sizes], [test_status_bar_recordings.py][t-bar-rec] |
| 2560 × 1440 | Supported | Not supported | Ideal draws the interface at 2×. | [test_sizes_recording.py][t-sizes], [status bar][cap-bar] |
| Taller than 1440 (2560 × 1600, 3840 × 2160) | Untested | Not supported | Default is smoothed there. At 1536 tall Ideal would draw a whole 2×, untested. | [status bar][cap-bar], [design.md][design] (6.2) |

### In full screen

| Resolution | Ideal | Default | Note | Evidence |
|---|---|---|---|---|
| 1024 × 768, 1280 × 720 or 1366 × 768 | Supported | Not supported | Ideal stays at 1× (2× on a screen 1440 tall); Default is stretched and smoothed. Shown on a screen 1440 tall, and 1366 × 768 also on one 1168 tall, where Default was reported as unsupported. | [findings-m0.md][m0] (question 4), [test_sizes_recording.py][t-sizes], [test_status_bar_recordings.py][t-bar-rec] |
| Other resolutions (800 × 600, 1920 × 1080 and up) | Untested | Not supported | Default is stretched and smoothed: 800 × 600 was measured at 1.95×, and an enlarged interface is reported as unsupported, and after 5 seconds the overlay says to try UI Size Ideal. | [findings-m0.md][m0] (question 4), [test_status_bar_recordings.py][t-bar-rec] |

### Screens

| Screen | Mark | Note | Evidence |
|---|---|---|---|
| Retina (high-density) | Supported | The capture keeps one pixel of each 2 × 2 block. | [findings-m0.md][m0] (question 3), [design.md][design] (5.1), [test_mac_capture_pixels.py][t-mac-pixels] |
| Ordinary | Supported | | [findings-m0.md][m0] (question 3) |
| Dragging the game between screens | Supported | | [findings-m0.md][m0] (question 3) |

### Readers

| Reader | Mark | Note | Evidence |
|---|---|---|---|
| Status bar | Supported | | [status bar][cap-bar] |
| Inventory | Supported | | [inventory][cap-inventory] |
| NPC shops | Supported | | [shops][cap-shops] |
| Player shops | Supported | | [player shops][cap-player-shops] |
| A seller's name from the window "Character Info" | Untested | Read right in two captures at 1366 × 768, of two shops whose names the shop shows whole too. A name that the shop cuts off was tried in made pictures alone, and other window sizes were not seen. Not used in the running game yet. The name must be whole in that window, and 3 of its letters whole in the shop. | [character_info.rs][t-character-info], [design.md][design] (6.5) |
| The window "To sell" | Supported | At 1366 × 768, in three of the owner's recordings: found in all 205 pictures that show it. | [to_sell.rs][t-to-sell], [design.md][design] (6.5) |
| Which item "To sell" is for, and its prices beside it | Supported | At 1366 × 768, in three of the owner's recordings: the item known in all 6 times that the window opened. Throwing stars were not tried. Not used in the running game yet. | [to_sell_recordings.rs][t-to-sell-item], [design.md][design] (6.5) |
| Item names in descriptions | Supported | | [item descriptions][cap-descriptions] |
| Equipment stats in descriptions | Supported | | [item descriptions][cap-descriptions] |
| EXP, meso and item messages | Supported | | [gain messages][cap-gains] |
| Map name from the minimap | Supported | Also while an announcement runs across the top of the game, but not from a minimized minimap then. Also on a map without an icon; of these only Marr's Forest was seen. | [minimap][cap-minimap] |
| Where the minimap ends below | Supported | The full, the compact and the minimized form: every one of the 6,656 minimaps found in the owner's stored pictures (2026-12-26), at both UI sizes, 82 of them while an announcement ran. Not given while something covers the frame's right border or corner. | [minimap][cap-minimap], [test_minimap_bottom.py][t-minimap-bottom] |
| The world and the channel chosen at login, at 1366 × 768 | Supported | On three of the owner's recordings. Channels 3 to 6 are mostly not known, and an older, blurred capture gave the world alone. Where the game takes more than 2.5 seconds to appear after the characters, the channel is not known. | [test_world_channel.py][t-world-channel], [world and channel][cap-world] |
| The world chosen at login, at 2560 × 1440 | Untested | It is read there on Windows; a Mac's pictures of that size were never seen. Never the channel. | [design.md][design] (6.5) |
| The world and the channel chosen at login, at any other size | Not supported | Where the channels stand there was not measured. | [design.md][design] (6.5) |
| The channel in play, at 1366 × 768, from the window "Change Channel" | Supported | On one recording with two changes, in Windia. Zenith's window was never seen and is not read. After each change the channel is unknown until the window is opened again. | [test_whereabouts.py][t-whereabouts], [test_change_channel.py][t-change-channel], [design.md][design] (7.4) |
| The channel kept over a change of map, at 1366 × 768 | Supported | On the recorded changes of map whose names read. It is lost with the minimap closed, at a portal inside one map, after the Cash Shop and after a minimized game. | [test_whereabouts.py][t-whereabouts], [test_change_channel.py][t-change-channel], [design.md][design] (7.4) |
| The channel in play, at any other size | Not supported | The window is read only at 1366 × 768 and 2560 × 1440. The second was never seen on a Mac. | [design.md][design] (6.5) |

### Learning items, the overlay and plugins

| Feature | Mark | Note | Evidence |
|---|---|---|---|
| Learning items' pictures | Supported | | [learned items][cap-learned] |
| Overlay on the game | Supported | With `leafpeek run --overlay`; a plain `leafpeek run` shows the plugins on a web page instead. | [overlay][cap-overlay] |
| Overlay minimized before play (the login, the world and channel, the characters), at 1366 × 768 | Supported | On three of the owner's recordings. | [test_before_play.py][t-before-play], [overlay][cap-overlay] |
| Overlay minimized before play, at 2560 × 1440 | Untested | Where the game draws these screens there was measured on Windows' own capture. | [design.md][design] (6.3a) |
| Overlay minimized before play, at any other size | Not supported | The overlay stays open there: where the game draws these screens was not measured. | [design.md][design] (6.3a) |
| The web page: sidebar, Overview, plugin pages, Settings and Controls | Untested | Tested without a browser; the owner's check in Chrome and Safari is the local web app item's qa, and for Controls the web controls item's. What Capture shows of a game that another window covers is not recorded for the Mac. | [plugins' web page][cap-web-page], [test_web_page.py][t-web-page] |
| Scrolling a card with the wheel | Untested | A card whose "N more" is open and whose lines still do not fit takes the wheel over it, through a window of its own; to be checked at the Development panel item's qa. Up and Down scroll it too. | [overlay][cap-overlay], [design.md][design] (cards) |
| Market Analyzer's marks on equipment to hover, and what a hover reads | Untested | The rules are tested with made-up shops only. | [Market Analyzer][cap-market] |
| Market Analyzer's market values of equipment, by the stats that a hover read | Untested | Tested with made-up shops only. | [Market Analyzer][cap-market] |
| Market Analyzer's verdict on a scrolled item | Supported | | [Market Analyzer][cap-market] |
| Progression Tracker sessions | Supported | Tested; the owner's saved sessions load (QA scenario 7); in the owner's use in the game. | [Progression Tracker][cap-tracker], [test_progression_tracker.py][t-tracker], [complete tables QA][q-tables], [plugins and host QA][q-host] |
| Progression Tracker's wait while the player is away | Untested | Tested with made-up play. While the player's own display settings were tried for 153 seconds without playing, it would wait for half a minute. | [Progression Tracker][cap-tracker], [test_progression_away.py][t-away] |
| Progression Tracker's items from the inventory | Untested | Tested with made-up evenings, and with two of the owner's recordings; it has not been tried in play. While the scroll bar of the inventory lies beyond the edge of a small window, its items do not count from it. | [Progression Tracker][cap-tracker], [test_progression_evening.py][t-evening] |
| Party Quester's count of a party quest's items | Untested | Tested with cuts of the game on Windows and with made pictures; it has not been tried in play, and no picture of Kerning City's quest exists. Coupon and Pass count once you have pointed at them. | [Party Quester][cap-party], [test_party_quester.py][t-party] |

## Windows

LeafPeek's own capture, for developers. For the overlay beside a page, see [above](#the-overlay-beside-a-page).

### Versions

| Windows version | Mark | Note | Evidence |
|---|---|---|---|
| 11 | Supported | Measured on build 26300; the whole test suite passes there. | [design.md][design] (5.3a), [tests pass on Windows][w-tests] |
| 10, version 2004 or later | Untested | The oldest LeafPeek accepts. Before build 20348 Windows may draw a yellow border around the game. | [local capture][cap-local] |
| 11 on an Arm processor | Untested | Windows would have to translate LeafPeek, which is built for Intel and AMD. | |
| Earlier versions | Not supported | `leafpeek doctor` says so. | [design.md][design] (5.3a, Permissions) |

### Capture

| Capture | Mark | Note | Evidence |
|---|---|---|---|
| Windows' own capture | Supported | It sees through covering windows. | [design.md][design] (5.3a), [local capture][cap-local], [platform layer][w-platform] |
| More than 5 pictures a second (the usual number is 10) | Untested | Taking a picture took 3.2 ms, 5.0 at the slowest, with the running game at 2560 × 1440 on one PC, 28 December 2026. That leaves time for 20 a second. Playing at that pace was not tried yet. | [design.md][design] (5.5), [the measurement][pace] |
| A window Windows hides (on another virtual desktop) | Not supported | It gives no pictures. | [design.md][design] (5.3a), [local capture][cap-local], [platform layer][w-platform] |

### In a window

| Window size | Ideal | Default | Note | Evidence |
|---|---|---|---|---|
| 768 tall or less | Untested | Untested | The owner's checks of windowed mode were planned; no result is recorded. | [platform layer][w-platform] |
| Taller than 768 | Untested | Not supported | Windowed mode is untested, as above; Default is smoothed there. | [platform layer][w-platform], [status bar][cap-bar] |

### In full screen

| Resolution | Ideal | Default | Note | Evidence |
|---|---|---|---|---|
| 2560 × 1440 | Supported | Not supported | The game's own full screen, a borderless window. Ideal draws the interface at 2×. Default is smoothed; the readers are the same on every system. | [design.md][design] (5.3a), [platform layer][w-platform], [status bar][cap-bar] |
| Other resolutions | Untested | Not supported | Default is stretched and smoothed, as on a Mac. | [status bar][cap-bar] |

### Screens

| Screen | Mark | Note | Evidence |
|---|---|---|---|
| Display scaling 100% | Supported | | [platform layer][w-platform] |
| Display scaling 125% or 150% | Untested | Handled in code and tested without the game; the owner's check was not run. | [test_win_dpi.py][t-win-dpi], [design.md][design] (5.3a), [platform layer][w-platform] |
| Monitors at different scaling | Untested | Handled in code and tested without the game; the owner's check was not run. | [test_win_dpi.py][t-win-dpi], [design.md][design] (5.3a), [platform layer][w-platform] |

### Readers

| Reader | Mark | Note | Evidence |
|---|---|---|---|
| Status bar | Supported | | [status bar][cap-bar] |
| Inventory | Supported | | [inventory][cap-inventory] |
| NPC shops | Supported | Checked on one shop. | [shops][cap-shops] |
| Player shops | Supported | A title with a sign LeafPeek has no picture of, such as "[" or "?", is not read. The count of a "Moon and Sun Cape" reads since 2026-12-26, in one real list. | [player shops][cap-player-shops], [test_cape_count.py][t-cape] |
| A seller's name from the window "Character Info" | Untested | Built from cuts of three shops at 2560 × 1440 with the interface at double size, and read right in a recording of 2,160 pictures with two clicks on SELLER INFO. Not used in the running game yet. The name must be whole in that window, and 3 of its letters whole in the shop. | [character_info.rs][t-character-info], [design.md][design] (6.5) |
| The window "To sell" | Supported | At 2560 × 1440 with the interface at double size, in eight cuts of the owner's recording: of 492 pictures, found in exactly the 158 that show it. Other sizes were not tried. | [to_sell.rs][t-to-sell], [design.md][design] (6.5) |
| Which item "To sell" is for, and its prices beside it | Supported | At 2560 × 1440 with the interface at double size, in the same eight cuts: of the 12 times that the window opened the item was known in 7, and never taken for another. The other five have no picture from before the window opened. Throwing stars, lines below the window, and the last own price were not seen there. Not used in the running game yet. | [to_sell_recordings.rs][t-to-sell-item], [design.md][design] (6.5) |
| Item names in descriptions | Supported | Only names whose letters are learned. An improved item's "(+N)" is read for 1 to 7, 9 and 10; with any other N the whole name stays unread. | [item descriptions][cap-descriptions], [the "(+N)" on Windows][w-plus-n], [the "(+5)"][w-plus-5] |
| Equipment stats in descriptions | Supported | Every Type, and every attack speed that a weapon in the item data has. 59 of the 67 different pieces in the pictures kept until 2026-12-22 read before "Very Fast" did (many daggers); it was not counted again since. Not yet: a piece whose "(+N)" is 8 or more than 10. The stats and remaining slots alone (`equipment_numbers`) need neither the name nor the words: they read in 33 of the 34 descriptions kept in the repository. Not yet: a bow's, whose "Knockback Chance" has a "%". | [item descriptions][cap-descriptions], [Windows stat letters][w-type-words] |
| EXP, meso and item messages | Supported | Shown in one recording: every EXP and meso message and 20 of 22 item messages are read. | [gain messages][cap-gains] |
| Map name from the minimap | Supported | Open minimap: only titles whose letters are learned, at most 228 of 378. Minimized: the seven titles seen so far were read. While an announcement runs: untested. | [minimap][cap-minimap] |
| Where the minimap ends below | Supported | In a sample of 633 of LeafPeek's own Windows pictures the edge was read for all 484 minimaps found, whole, without the map's name and minimized (2026-12-22): 2560 × 1440 at 2×, 1280 × 720 and 1366 × 768 at 1×. While an announcement runs: untested. The overlay itself over the game is not tried. Without the edge its cards start where they always did. | [minimap][cap-minimap] |
| The world and the channel chosen at login, at 1366 × 768 | Untested | Windows' own pictures of this screen were never seen at this size. | [design.md][design] (6.5) |
| The world chosen at login, at 2560 × 1440 | Supported | Windia, on two of the owner's recordings. In a third it stayed over two changes of character, with made-up pictures of the login before it. A status bar covered for longer than 5 seconds loses it, but not a visit to the Cash Shop, whose screen is recognised at this size (from cuts of one recorded visit). Zenith was never recorded at this size. Never the channel: where the channels stand there was not measured. | [test_world_channel.py][t-world-channel], [test_cash_shop.py][t-cash-shop], [world and channel][cap-world] |
| The world and the channel chosen at login, at any other size | Not supported | As on a Mac. | [design.md][design] (6.5) |
| The channel in play, from the window "Change Channel" | Supported | At 2560 × 1440, on one of the owner's recordings (2026-12-26): the window read as channels 27, 21 and 31, and each of the three changes ended the channel known before. At 1366 × 768 the window was never recorded on Windows. | [test_whereabouts.py][t-whereabouts], [test_change_channel.py][t-change-channel], [design.md][design] (7.4) |
| The channel kept over a change of map | Untested | Kept in the two recordings of a change of map at 2560 × 1440, with a channel filled in by hand. At 1366 × 768 it needs a map name that reads with Windows' letters: 227 of 378 titles. At the others it is lost, and at portals inside one map, which turn the screen dark too (three recorded). | [test_whereabouts.py][t-whereabouts], [test_change_channel.py][t-change-channel], [design.md][design] (7.4) |

### Learning items, the overlay and plugins

| Feature | Mark | Note | Evidence |
|---|---|---|---|
| Learning items' pictures | Untested | | [learned items][cap-learned] |
| Overlay on the game | Supported | With `leafpeek run --overlay`; a plain `leafpeek run` shows the plugins on a web page instead. | [overlay][cap-overlay] |
| Overlay minimized before play, at 1366 × 768 | Untested | Windows' own pictures of these screens were never seen at this size. | [design.md][design] (6.3a) |
| Overlay minimized before play, at 2560 × 1440 | Supported | Measured on Windows' own capture; the login screen itself and a browser's picture there are untested. On the world and channel and the character screens, 69 pictures. | [design.md][design] (6.3a), [test_before_play.py][t-before-play] |
| Overlay minimized before play, at any other size | Not supported | As on a Mac. | [design.md][design] (6.3a) |
| The web page: sidebar, Overview, plugin pages, Settings and Controls | Untested | Opened in Edge 159 on Windows without the game on 2026-12-22: Overview, the three plugin pages and Settings show as they should. Live values, changing settings and Controls were not tried. | [plugins' web page][cap-web-page] |
| Scrolling a card with the wheel | Untested | Windows gives the wheel to the window with the keyboard focus, the game; whether it ever gives the overlay's window one over a scrolling card is measured at the Development panel item's qa. Up and Down scroll the card either way. | [overlay][cap-overlay], [design.md][design] (5.3a) |
| Overlay over exclusive full screen | Not supported | The overlay is not shown over it. The game's own full screen is borderless, so this matters only if a game version offers exclusive full screen. | [overlay][cap-overlay], [design.md][design] (5.3a) |
| Market Analyzer's marks on equipment to hover, and what a hover reads | Untested | The rules are tested with made-up shops only; it has not been tried in play. | [Market Analyzer][cap-market] |
| Market Analyzer's market values of equipment, by the stats that a hover read | Untested | Tested with made-up shops only; it has not been tried in play. A bow never gets one, since the "%" of its "Knockback Chance" does not read. | [Market Analyzer][cap-market] |
| Market Analyzer's verdict on a scrolled item | Untested | The names of scrolled pieces read since 2026-12-19, for "(+1)", "(+2)", "(+3)", "(+4)", "(+6)" and "(+7)", and since 2026-12-22 for "(+9)" and "(+10)". Since 2026-12-22 they read in full too. A test gives a verdict on kept pictures of five scrolled pieces; it has not been tried in play. | [Market Analyzer][cap-market], [the "(+N)" on Windows][w-plus-n] |
| Progression Tracker sessions | Untested | | [Progression Tracker][cap-tracker] |
| Progression Tracker's wait while the player is away | Untested | The wait while the player is away is tested with made-up play, and never found somebody away in 18 short recordings of play; no absence was tried yet. | [Progression Tracker][cap-tracker], [test_progression_away.py][t-away] |
| Progression Tracker's items from the inventory | Untested | Made-up evenings only. While the scroll bar of the inventory lies beyond the edge of a small window, its items do not count from it. | [Progression Tracker][cap-tracker], [test_progression_evening.py][t-evening] |
| Party Quester's count of a party quest's items | Untested | Glowing Dust, its number and the title of its map read in cuts of the game on Windows; the rest is tested with made pictures. It has not been tried in play, and no picture of Kerning City's quest exists. There, the last stage's title is not known to read with the minimap fully open. | [Party Quester][cap-party], [test_party_quester.py][t-party] |

## Linux

### Capture

| Capture | Mark | Note | Evidence |
|---|---|---|---|
| Capturing the game | Not supported | No capture is written for Linux. | [platform/\_\_init\_\_.py][platform] |

### Pictures pushed to it

| Source | Mark | Note | Evidence |
|---|---|---|---|
| Pictures pushed by a program (`Host`, `leafpeek host-process`) | Untested | | |

## Keeping this current

Update this page in the same change when a change adds or removes a system or a way pictures arrive; changes which window sizes,
full-screen modes or UI Size settings are read; or changes a reader's or plugin's limits on one system or from a browser (a
capability's gaps that name Windows, a browser, a size or UI Size). Also update it when a test, recording or QA round first
shows an untested row working or failing. Every mark links its evidence; a mark that loses its evidence becomes untested.


[design]: design.md
[pace]: work/2026-12-28-the-setting-for-pictures-a-second-goes-higher-and-1-reads-as-fast-as-possible/spec/spec.md
[displays]: displays.md
[cap-overlay-program]: capabilities/tools/overlay-program/description.md
[overlay-measured]: work/2026-12-29-players-run-leafpeek-only-in-the-browser-the-overlay-is-the-one-program-on-their-computer/spec/spec.md
[overlay-tried]: work/2026-12-29-players-run-leafpeek-only-in-the-browser-the-overlay-is-the-one-program-on-their-computer/comments/20261231T154005Z.md
[t-overlay-program]: ../rust/overlay-program/tests/
[t-overlay-names]: ../rust/overlay-program/src/names.rs
[t-covering]: ../rust/mac/src/covering.rs
[t-overlay-computer]: ../rust/overlay-program/src/computer.rs
[mac-trial]: work/2026-12-28-the-setting-for-pictures-a-second-goes-higher-and-1-reads-as-fast-as-possible/comments/20261229T004214Z.md
[m0]: findings-m0.md
[browser-findings]: work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/spec/browser-capture-findings.md
[platform]: https://github.com/brocef/LeafPeek/blob/last-python/leafpeek/platform/__init__.py
[contract]: https://github.com/brocef/LeafPeek/blob/last-python/tests/platform_contract/test_contract.py
[t-browser]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_browser_recordings.py
[t-reader-in-browser]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_reader_in_browser.py
[share-kit]: ../web/library/src/share/share.ts
[shut-in]: browser-reader.md#how-a-plugin-is-shut-in
[t-ways-out]: ../tests/browser/plugin-ways-out.test.mjs
[t-database]: ../tests/browser/plugin-database.test.mjs
[t-database-node]: ../tests/node/plugin-in-node.test.mjs
[t-site-ways-out]: ../official-web-app/test/browser/plugin-ways-out.test.ts
[t-browser-names]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_browser_names.py
[t-before-play]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_before_play.py
[t-world-channel]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_world_channel.py
[t-whereabouts]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_whereabouts.py
[t-change-channel]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_change_channel.py
[t-character-info]: ../rust/market/tests/character_info.rs
[t-to-sell]: ../rust/reader/tests/to_sell.rs
[t-to-sell-item]: ../rust/market/tests/to_sell_recordings.rs
[t-cash-shop]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_cash_shop.py
[cap-world]: capabilities/reading/world-and-channel/tcw-capability.yaml
[t-shop]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_shop.py
[t-shop-browser]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_player_shop_browser.py
[t-shop-button]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_own_shop_button.py
[t-shop-dragged]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_player_shop_dragged.py
[t-in-stock]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_shop_in_stock_rows.py
[t-descriptions-browser]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_descriptions_browser.py
[t-minimap-browser]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_minimap_browser.py
[t-minimap-bottom]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_minimap_bottom.py
[t-inventory]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_inventory.py
[t-cooldown]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_browser_cooldown.py
[task-cooldown]: ../tasks/shop-selected-row-browser.yaml
[task-minimap]: ../tasks/shop-hovers-browser-windows.yaml
[t-replay]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_replay.py
[t-process-server]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_host_process_server.py
[t-sizes]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_sizes_recording.py
[t-bar-rec]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_status_bar_recordings.py
[t-bar]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_status_bar.py
[t-mac-pixels]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_mac_capture_pixels.py
[t-win-dpi]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_win_dpi.py
[t-tracker]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_progression_tracker.py
[t-away]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_progression_away.py
[t-evening]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_progression_evening.py
[t-party]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_party_quester.py
[q-tables]: work/2026-12-06-ship-complete-tables-of-the-game-s-items-and-maps-taken-in-bulk-from-a-comprehensive-source/qa/round-1.md
[q-host]: work/2026-12-01-milestone-3-apps-and-the-host/2026-12-03-plugins-the-host-the-bridge-to-the-core-the-debugger-and-the-progression-tracker/qa/round-1.md
[cap-local]: capabilities/frames/local-capture/tcw-capability.yaml
[cap-push]: capabilities/frames/push/tcw-capability.yaml
[cap-agent]: capabilities/frames/capture-agent/tcw-capability.yaml
[cap-overlay]: capabilities/apps/overlay/tcw-capability.yaml
[cap-site-overlay]: capabilities/official-web-app/overlay/tcw-capability.yaml
[t-site-overlay]: ../official-web-app/test/browser/overlay.test.ts
[t-overlay-page]: ../tests/browser/overlay.test.mjs
[cap-web-page]: capabilities/tools/plugins-web-page/tcw-capability.yaml
[t-web-page]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_web_page.py
[cap-overlay-tool]: capabilities/tools/overlay/tcw-capability.yaml
[cap-share]: capabilities/tools/browser-share/tcw-capability.yaml
[cap-home]: capabilities/tools/browser-share/home-network/tcw-capability.yaml
[b-home-qa]: work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-17-opt-in-home-network-listening-for-browser-share-and-browser-app-so-the-game-can-be-played-and-shared-on-one/qa/round-1.md
[cap-bar]: capabilities/reading/status-bar/tcw-capability.yaml
[cap-inventory]: capabilities/reading/inventory/tcw-capability.yaml
[cap-shops]: capabilities/reading/shops/tcw-capability.yaml
[cap-player-shops]: capabilities/reading/player-shops/tcw-capability.yaml
[t-cape]: https://github.com/brocef/LeafPeek/blob/last-python/tests/test_cape_count.py
[cap-descriptions]: capabilities/reading/item-descriptions/tcw-capability.yaml
[cap-gains]: capabilities/helpers/gain-messages/tcw-capability.yaml
[cap-minimap]: capabilities/reading/more-panels/tcw-capability.yaml
[cap-learned]: capabilities/reading/learned-items/tcw-capability.yaml
[cap-market]: capabilities/plugins/market-analyzer/tcw-capability.yaml
[cap-tracker]: capabilities/plugins/progression-tracker/tcw-capability.yaml
[cap-party]: capabilities/plugins/party-quester/tcw-capability.yaml
[w-tests]: work/2026-12-01-milestone-6-windows/2026-12-12-leafpeek-s-tests-pass-on-windows
[w-platform]: work/2026-12-01-milestone-6-windows/2026-12-12-windows-platform-layer-find-the-game-window-capture-it-with-windows-graphics-capture-and-the-rules-check-s
[w-agent]: work/2026-12-01-milestone-6-windows/2026-12-12-a-capture-agent-on-windows-feeds-an-engine-on-another-computer
[w-type-words]: work/2026-12-01-milestone-6-windows/2026-12-19-windows-learn-the-missing-words-after-type-and-attack-speed-so-that-more-equipment-descriptions-read-in-full
[w-plus-5]: work/2026-12-01-milestone-6-windows/2026-12-21-windows-descriptions-read-the-name-of-an-improved-item-whose-n-is-a-number-not-learned-yet-starting-with-5
[w-hyphen]: work/2026-12-01-milestone-6-windows/2026-12-21-windows-descriptions-read-an-item-whose-description-starts-with-the-maker-s-line-name-s-in-orange-above-its
[w-plus-n]: work/2026-12-01-milestone-6-windows/2026-12-19-windows-read-the-n-behind-an-improved-item-s-name-so-that-scrolled-pieces-get-their-name
[b-double]: work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-05-read-double-size-interface-pictures-from-a-browser-s-screen-sharing
[b-namejob]: work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-05-tell-a-covered-job-or-name-from-a-browser-s-colour-noise
[b-normal-shops]: work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-06-read-the-inventory-and-shops-from-a-browser-s-screen-sharing-at-normal-size
[b-gains]: work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-18-gain-messages-from-a-browser-s-pictures-most-exp-and-meso-lines-and-every-item-line-go-unread-so-the
[b-descriptions]: work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-19-item-descriptions-read-them-from-a-browser-s-screen-sharing-at-double-size
[b-player-shops]: work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-19-player-shops-read-them-from-a-browser-s-screen-sharing-at-double-size
[b-rate]: work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-18-the-browser-share-sends-pictures-often-enough-that-a-gain-message-is-not-missed-between-two-of-them
[b-letters]: work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-18-with-font-set-auto-pictures-shared-from-a-browser-on-windows-are-read-with-windows-letters-as-the-share
[b-map]: work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-06-read-the-map-name-from-a-browser-s-screen-sharing
