# Spec: the overlay is minimized before play

Work item: `leafpeek.work/2026-12-25-hide-the-overlay-while-the-launcher-the-login-the-world-and-channel-or-the-character-select-screen-is-shown`.
Written 2026-12-25 at the spec stage, and corrected the same day after its review (`spec/review-round-1.md`) and after the first review of the code (`review/round-1.md`). What was measured, what was decided and what is only assumed are kept apart; assumptions are marked **(assumption)**.

"The book" below is the open book on a wooden table that the game draws behind the login, "Select a world/channel" and "Select a character".

## Capability changes

- **Changed: `leafpeek.capabilities/apps/overlay`.** While a screen before play is shown, only the dock's small Show button is drawn. On the launcher nothing is drawn.
- **Changed: `leafpeek.capabilities/frames/local-capture`.** The launcher's window is no longer taken for the game on the Mac.
- **Changed: `leafpeek.capabilities/apps/displays`.** The view says whether a screen before play is shown (`before_play`).
- **Changed: `leafpeek.capabilities/tools/overlay`.** Automatic recordings and debug pictures leave out the screens before play.
- **New term: `leafpeek.taxonomy/game-state/before-play`.** The time in which the game shows the book's screens, and the black pictures after them, until a character stands in the game.

## Problem

- **The overlay covers the game's own buttons** on screens where there is nothing to read. It draws the full dock and cards whatever the picture shows (`leafpeek/host/screen.py:363`).
- **The launcher is taken for the game.** `is_game` asks for the application's name and at least 800 × 600 (`leafpeek/platform/mac/windows.py:61`), and the launcher is 802 × 600. The core's log says "the game's window was found, 802×600" on 2026-12-16 and 2026-12-25. `docs/design.md` 5.3 says that the 800 × 600 limit leaves the launcher out, which is wrong.
- **Each start of the game saves whole pictures of these screens.** An unread status bar counts as a failure after 5 seconds (`leafpeek/host/diagnostics.py`, `Failures.of`). All six debug pictures named `status_bar` in the data folder show such a screen: two the launcher, one the login with part of the login ID, one character select with names. They never left the computer, but nobody needs them.
- **An automatic recording can begin with these screens.** It holds the 10 seconds before its moment (`leafpeek/frames/clips.py:35`, `:103`). `auto-new-level-digit-20261216-130102` begins with 15 pictures of the book, some with characters' names.

## Goals

1. Minimize the overlay within one picture of a book screen coming into sight, and bring it back with the first picture that shows the status bar.
2. Draw nothing on the launcher, and do not read it.
3. Never minimize it in play.
4. Leave the player a way to open it there.
5. Save no picture of these screens by itself, neither as a debug picture nor in an automatic recording, wherever they can be recognised.

## Non-goals

- Telling login, channel and character screens apart, and reading the channel: the other item, `2026-12-06-detect-the-server-and-channel-from-the-change-channel-window-and-keep-them-for-the-session`. Hiding needs only the book.
- The cash shop and other screens without a status bar in play.
- A setting to turn this off. The Show button does it for each time.
- The web pages. They do not lie over the game.

## What was measured

All on 2026-12-25, with scripts that are not kept. On the Mac, three recordings and four debug pictures hold these screens, all at 1366 × 768. (2560 × 1440 was measured on the Windows PC, below.)

| Recording | Date | Holds |
|---|---|---|
| `login-channel-2026-12-25` | 12-25 | login, channel, character select, fade, game |
| `auto-new-level-digit-20261216-130102` | 12-16 | channel, character select, fade, game (pictures 1 to 21) |
| `game-restart` | 12-02 | **the launcher**, the opening with Nexon's logo, all three book screens, game. Taken with an older, slightly blurred way of capture |

### The book stands still

56% of the pixels are the same, to the last bit, in pictures 1 to 117 of the first recording. Four pieces at the book's edge serve as **marks** (x, y, width, height at 1366 × 768): the spine's top (190, 48, 70, 34), the page's top right corner (1100, 60, 85, 70), the clasp (1085, 650, 105, 95) and the spine's foot (150, 690, 150, 60).

Each is compared in grey by correlation: 1 is the same but for brightness and contrast, 0 is unrelated.

| Pictures | The four marks |
|---|---|
| book screens, December 16 and 25, debug pictures too | 1.0 |
| book screens, December 2 (blurred) | 0.992 to 0.998 |
| fading to black, brightest pixel 92 to 120 of 255 | 0.992 to 1.0 |
| last step of the fade, brightest pixel 3 | 0.76 to 0.89: not found |
| made like Chrome's pictures (`tests/chrome_like.py`), at 1× and 2× | 0.9997 or more |

### Nothing in play looks like it

The marks were tried on every stored picture: 8,229 in recordings, browser checks, tasks, reports and notes, at 1366 × 768, 2560 × 1440 and ten other sizes. They were tried in the middle and at the bottom of the picture, and at half size too.

- Three marks at 0.9 or more were found in exactly the 163 pictures that show the book.
- In the other 8,061 that were counted, the best single mark was 0.705, and the third best mark of any picture 0.213.
- 546 of the pictures came from a browser.

### At 2560 × 1440

Measured on the Windows PC in 69 pictures of its own capture (12 and 13 December): the world and channel screen and the character screen. The login itself, and a browser's picture at that size, were not seen.

- **The same book, 1.875 times as large.** The marks, in the same order: (356, 90, 131, 64), (2062, 112, 159, 131), (2034, 1219, 197, 178), (281, 1294, 281, 112).
- **The marks enlarged to these sizes** (OpenCV's `INTER_LINEAR`) reached at least 0.997, 0.991, 0.986 and 0.991. In 4,743 other pictures of that size the best single mark was 0.646, and the third best mark of any picture 0.166.
- **From the last picture of the book to the first status bar:** 0.5 to 0.79 seconds.
- **A trial replay:** on in pictures 1 to 19, 1 to 18 and 1 to 19 of the three `auto-new-level-digit` recordings of 12 and 13 December, and 23 to 32 and 70 to 81 of the fourth. Off with the first status bar each time, and never on in 4 stretches of black pictures in play (one in the first recording, three in the third). That these are map changes was not checked.

### From play back to these screens

`character-switch-there-and-back` (2560 × 1440, Windows, 4 pictures a second) goes twice from play to the character screen:

1. Play darkens alone.
2. 5 pictures, 0.25 to 1.25 seconds after the last status bar, are wholly black.
3. The book fades in alone at 1.5 seconds, and is recognised in its first picture (marks 0.991 or more).

**No picture showed play and the book together**, so none with the login showing through play counts as play. A blend shorter than 0.25 seconds cannot be ruled out. Leaving to the login itself was not recorded; it is taken to look the same **(assumption)**.

### What stands between the screens

| Stretch | What is seen | Length |
|---|---|---|
| launcher to login | a black window, then white with Nexon's logo; 96% or more of the pixels are plain black or plain white | about 10 s |
| character select to game | a fade, then wholly black | 1.25 to 1.5 s from the last picture of the book to the first with the status bar |
| map change in play | wholly black, with no status bar | 1 or 2 pictures |

- **The status bar is there in the first picture after the black**, in all three recordings.
- With a status bar in sight, at most 60% of a picture was plain black or white.

### The launcher

- **Its window is 802 × 600 with its title bar**, in the recording and in the log of three days. The game's windows are a game size plus a title bar of 28: 800 × 628 at the smallest.
- It closes before the game's window opens, which has another number.
- Its pictures are known: `game-restart` 426 to 478 and two debug pictures. **None is needed any more**: the size is enough, so there is no collection task for it.

### Time

The marks take 0.04 to 0.05 ms. The search for the status bar, which comes first, takes 0.02 ms where the bar is.

## Design

### 1. What one picture shows

Asked in this order, so that play costs nothing more:

1. **Game**: the status bar's panel was found, or answers `covered`.
2. **Book**: at least three of the four marks reach 0.9. One can then be covered by the hand or a window.
3. **Something else**, wholly black pictures among them.

**Where the marks are looked for:** only where they were seen. The picture is 1366 wide and 768 tall, or up to 40 taller, as a browser sends a window with its title bar; the marks are placed from the bottom. The same holds at 2560 × 1440, with places of its own and the marks enlarged. In a picture of exactly twice one of these sizes, as a browser sends from a Retina screen, the pieces are halved first. 1366 × 768 doubled is 2732 wide, so it is never taken for 2560.

**At every other size the book is not recognised, and the overlay stays as it is today.** How the game draws the book there has not been seen. Each size becomes one more row in a table of places, never a search.

**What a later reader gets.** `book_at` gives the picture at the size that the game drew it: 1366 or 2560 wide. `book_known` says whether the book would be recognised at a picture's size, and `grid_known` whether what is given has the places of 1366 × 768. The channel's reader asks the second.

### 2. From pictures to "before play"

One flag, `before_play`, kept by the engine, `False` at first and for each new window:

| Picture | The flag |
|---|---|
| game | off, at once |
| book | on, at once |
| something else, while on | off after 2 seconds of such pictures, at least two of them |
| something else, while off | stays off: a map change in play does not minimize the overlay |
| no picture | stays as it is; a window that is gone or replaced begins anew |
| one sent in parts | only "game" counts; otherwise it stays as it is |
| a whole picture that is the last one sent again | "game" and "book" count as in any other; as something else it changes nothing, and is no second such picture |

- **One picture is enough for the book.** The distance between 0.9 and 0.213 leaves no room for a chance match, and a second picture would only cost a quarter of a second.
- **The 2 seconds are for a status bar that cannot be read**, such as under UI Size Default. Without them the overlay would stay minimized for the whole session. They also bridge the black before the game: 1.5 seconds at the most, in three recordings.
- **A picture sent again can be the first whole one.** A page may send the login in parts, whose book is not looked for, and then the very same picture whole, when the reader wishes for it (`host-process --less`).
  The two seconds go by the times of the new pictures alone.
- **Black pictures need no rule of their own.** On a slower computer the black could last longer than 2 seconds; the overlay would then come back that much too early, over a black picture.
- **The game's opening is not counted as before play.** For about 10 seconds the overlay lies over a black or white window with Nexon's logo, which has no buttons.

**Kept with the picture.** The flag stands in `Looked` (`leafpeek/engine/loop.py:61`), so it is always of the same picture as the areas beside it. `Looked` also says whether this window has shown a status bar yet (`played`), for section 6.

### 3. What "minimize" means

**Today** (facts): the dock's Hide sets `Screen.hidden` (`screen.py:228`). Then only a grip and a Show button are drawn, with a dot when something is wrong (`screen.py:387`). It is not kept for the next start.

**Decided:** before play the overlay looks exactly like that.

- **Not gone altogether**, since a player must be able to reach Settings and Shut down, and see the dot of a warning.
- **It is separate from the player's own Hide.** One who hid it stays hidden in play; one who did not gets it back.
- **Show opens it for this stretch before play.** It stays open until the game is in sight. The next time, it is minimized again.
- **Hide there** minimizes it again, and changes nothing for play. The same goes for "Hide all drawings" in the settings window, which sets `hidden` too (`screen.py:234`).
- **So before play only Show and Hide of this stretch count, and in play only the player's own Hide.** One who hid the overlay in play can open it at the login, and finds it hidden again in play.
- An open settings window is closed when the overlay is minimized by itself. A countdown for a capture goes on.
- The dock keeps the player's place. Without one it stands at (182, 6), above the book's sign, which begins at row 92.

**How fast:** at 4 pictures a second, and 10 drawings a second (`leafpeek/overlay.py`), at most about 0.4 seconds after the game changed. From a browser at 2 a second, about 0.6.

### 4. The view

`view()` gets `before_play`, true or false. The overlay acts on it; `leafpeek overlay`, also with `--page`, gets it with the rest of the view. A host that does not send it gives today's behaviour.

`placing.bare` keeps it: a view that still comes in is of the game as it is now, also while the window is being resized (`settling`), so the full dock does not flash up. Only an overlay whose page went silent drops it (`_without_view`, `leafpeek/tools/overlay.py:255`), since what the page last showed says nothing any more.

### 5. The launcher

- **Mac:** a window of exactly 802 × 600, title bar included, is not the game. `choose` leaves it out for the engine and the overlay alike. LeafPeek then waits for the game, as with no window at all.
- Nothing else is left out. A launcher of another size would be taken for the game as today, and its pictures are "something else", so nothing worse happens than now.
- **Windows:** only a window of the class `MapleStoryClass` counts (`leafpeek/platform/win/windows.py:25`). The launcher is assumed to have another class **(assumption: it was never seen there)**. Nothing is changed.

This touches `leafpeek/platform/`, so the merge is named to the owner.

### 6. What is saved by itself

**Debug pictures**

- While `before_play` is on, nothing counts as a failure, and no failure's 5 seconds run.
- The same holds until this window has shown a status bar (`played`). This covers the opening, and the first login at every size.
- **Why nothing at all, and not only the missing status bar:** no picture from that time may be saved. A failure that counted would be noted as saved without one, and not be saved later either.

**Automatic recordings** (a level-up, a death, a level that does not read)

- They leave out every picture from before play, and every one from before this window first showed its status bar. This holds for the 10 seconds before the moment and for the 15 after it.
- What the player asks for stays whole: Capture, a collection task's recording, and `--record`.

**What is left.** Where the book is not recognised (section 1), a player who logs **out** to the login can still have a picture of it saved: a debug picture after 5 seconds, or part of a recording whose moment was less than 15 seconds before the logout or less than 10 seconds after the next login. `docs/privacy.md` says so. It ends for each size whose places are measured.

## Acceptance criteria

1. Replaying `login-channel-2026-12-25`, `before_play` is on from picture 1 to 122 and off from 123 on.
2. Replaying `auto-new-level-digit-20261216-130102`, it is on from picture 1 to 20 and off from 21 on.
3. Replaying `game-restart`, it is off until picture 517, on from 518 (the first of the book) to 551, and off from 552 on.
4. It is never on while replaying `map-change-1` to `-4`, `gains-bright`, `gains-bright-2` and `auto-new-level-digit-20261211-113610`, which hold black pictures of map changes.
5. Made-up pictures give each row of the table in section 2, with a clock that the test moves.
6. The marks are found with any one of them painted over, and not with two.
7. They are found in `chrome_like` pictures at 1×, at 1× with 28 rows above, and at 2×; and at 2560 × 1440 in the enlarged book.
8. A picture of another size than those of section 1 never sets the flag by its book.
9. With `before_play` true, `Screen.shapes` gives the same shapes as after Hide; a click on Show gives everything; after false and true again it is minimized once more; a `Screen` that the player hid in play gives everything after Show before play, and is hidden again once `before_play` is false; "Hide all drawings" pressed before play minimizes it and leaves nothing hidden in play.
10. A view without `before_play` gives the same shapes as today. `bare` keeps the view's value, and the view of a page that went silent has none.
11. `windows.choose` gives None for an 802 × 600 window of the application, the game's when both are there, and still the game's at 800 × 628.
12. No debug picture is asked for in 60 seconds of book pictures, nor in 60 seconds of a new window that never showed a status bar. One is asked for after 5 seconds without a status bar in a window that had shown one, as today.
    An automatic recording asked for 3 seconds after the login holds no picture from before play, and one that runs on into a login ends without it. A capture, a task's recording and `--record` hold them all.
13. In play, a picture with its status bar takes no measurable time more. One without it takes at most 1 ms more at 1366 × 768, at 2560 × 1440 and at twice 1366 × 768; only the four pieces are resized, unless the book is found.
14. The committed marks are cut pieces without a name, an ID or a logo.

## Risks

- **The game redraws the book** (a season, a new version). Then the overlay stays as it is today. Version 3.1.0 is what was measured.
- **The overlay in the picture.** Sharing a whole screen puts LeafPeek's own drawings into the picture; three marks of four allow for one that is covered. Such a share gets no drawings on the game anyway.
- **A window whose status bar never reads** (such as under UI Size Default) gives no debug picture any more, of whatever does not read. A player who reports it can still use Capture.
- **At 1366 × 768 on Windows, the book was never seen,** nor the login at 2560 × 1440. The game's art is the same there elsewhere **(assumption)**; if not, nothing is recognised.
- **`leafpeek record` can no longer record the launcher,** since it uses the same choice of window. Nothing needs that now.
