# Spec: the overlay is minimized before play

Work item: `leafpeek.work/2026-12-25-hide-the-overlay-while-the-launcher-the-login-the-world-and-channel-or-the-character-select-screen-is-shown`.
Written 2026-12-25 at the spec stage. What was measured, what was decided and what is only assumed are kept apart; assumptions are marked **(assumption)**.

"The book" below is the open book on a wooden table that the game draws behind the login, "Select a world/channel" and "Select a character".

## Capability changes

- **Changed: `leafpeek.capabilities/apps/overlay`.** While a screen before play is shown, only the dock's small Show button is drawn. On the launcher nothing is drawn.
- **Changed: `leafpeek.capabilities/frames/local-capture`.** The launcher's window is no longer taken for the game on the Mac.
- **Changed: `leafpeek.capabilities/apps/displays`.** The view says whether a screen before play is shown (`before_play`).
- **New term: `leafpeek.taxonomy/game-state/before-play`.** The time from the game's start until a character stands in the game: its opening, the book's screens, and the black pictures after them.

## Problem

- **The overlay covers the game's own buttons** on screens where there is nothing to read. It draws the full dock and cards whatever the picture shows (`leafpeek/host/screen.py:363`).
- **The launcher is taken for the game.** `is_game` asks for the application's name and at least 800 × 600 (`leafpeek/platform/mac/windows.py:61`), and the launcher is 802 × 600. The core's log says "the game's window was found, 802×600" on 2026-12-16 and 2026-12-25. `docs/design.md` 5.3 says that the 800 × 600 limit leaves the launcher out, which is wrong.
- **Each start of the game saves whole pictures of these screens.** An unread status bar counts as a failure after 5 seconds (`leafpeek/host/diagnostics.py`, `Failures.of`). All six debug pictures named `status_bar` in the data folder show such a screen: two the launcher, one the login with part of the login ID, one character select with names. They never left the computer, but nobody needs them.

## Goals

1. Minimize the overlay within one picture of a book screen coming into sight, and bring it back with the first picture that shows the status bar.
2. Draw nothing on the launcher, and do not read it.
3. Never minimize it in play.
4. Leave the player a way to open it there.
5. Save no debug picture for the missing status bar before play.

## Non-goals

- Telling login, channel and character screens apart, and reading the channel: the other item, `2026-12-06-detect-the-server-and-channel-from-the-change-channel-window-and-keep-them-for-the-session`. Hiding needs only the book.
- The cash shop and other screens without a status bar in play.
- A setting to turn this off. The Show button does it for each time.
- The web pages. They do not lie over the game.

## What was measured

All on 2026-12-25, with scripts that are not kept. Three recordings and four debug pictures hold these screens, all at 1366 × 768 from the Mac:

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

### What stands between the screens

| Stretch | What is seen | Length |
|---|---|---|
| launcher to login | a black window, then white with Nexon's logo; 96% or more of the pixels are plain black or plain white | about 10 s |
| character select to game | a fade, then wholly black | 1 to 1.25 s |
| map change in play | wholly black, with no status bar | 1 or 2 pictures |

- **The status bar is there in the first picture after the black**, in all three recordings.
- With a status bar in sight, at most 60% of a picture was plain black or white.

### The launcher

- **Its window is 802 × 600 with its title bar**, in the recording and in the log of three days. The game's windows are a game size plus a title bar of 28: 800 × 628 at the smallest.
- It closes before the game's window opens, which has another number.
- Its pictures are known: `game-restart` 426 to 478 and two debug pictures. **None is needed any more**: the size is enough, so there is no collection task for it.

### Time

The marks take 0.04 to 0.05 ms, and the test for a plain picture 0.4 ms (one pixel in 16, at 1366 × 768). The search for the status bar, which comes first, takes 0.02 ms where the bar is.

## Design

### 1. What one picture shows

Asked in this order, so that play costs nothing more:

1. **Game**: the status bar's panel was found, or answers `covered`.
2. **Book**: at least three of the four marks reach 0.9. One can then be covered by the hand or a window.
3. **Plain**: at least 90% of the pixels are within 2 of black, or within 2 of white.
4. **Something else.**

**Where the marks are looked for:** only where they were seen. The picture is 1366 wide and 768 tall, or up to 40 taller, as a browser sends a window with its title bar; the marks are placed from the bottom. A picture of exactly twice that, as a browser sends from a Retina screen, is halved first.

**At every other size the book is not recognised, and the overlay stays as it is today.** How the game draws the book there has not been seen. A collection task asks for it at 2560 × 1440, `tasks/before-play-2560.yaml`. Each size becomes one more row in a table of places, never a search.

### 2. From pictures to "before play"

One flag, kept by the engine, `False` at first and for each new window:

| Picture | The flag |
|---|---|
| game | off, at once |
| book | on, at once |
| plain, as the first pictures of a window | on: the game's opening |
| plain, later | stays as it is: a map change in play does not minimize the overlay, and the black before the game does not bring it back |
| something else, while on | off after 2 seconds of such pictures, at least two of them |
| something else, while off | stays off |
| no picture | stays as it is; a window that is gone or replaced begins anew |
| the last picture sent again, or one sent in parts | only "game" counts; otherwise it stays as it is |

- **One picture is enough for the book.** The distance between 0.9 and 0.213 leaves no room for a chance match, and a second picture would only cost a quarter of a second.
- **The 2 seconds are for a status bar that cannot be read**, such as under UI Size Default. Without them the overlay would stay minimized for the whole session. They also bridge the one nearly black picture of the fade, which is neither book nor plain.

### 3. What "minimize" means

**Today** (facts): the dock's Hide sets `Screen.hidden` (`screen.py:228`). Then only a grip and a Show button are drawn, with a dot when something is wrong (`screen.py:387`). It is not kept for the next start.

**Decided:** before play the overlay looks exactly like that.

- **Not gone altogether**, since a player must be able to reach Settings and Shut down, and see the dot of a warning.
- **It is separate from the player's own Hide.** One who hid it stays hidden in play; one who did not gets it back.
- **Show opens it for this stretch before play.** It stays open until the game is in sight. The next time, it is minimized again.
- **Hide there** minimizes it again, and changes nothing for play.
- An open settings window is closed when the overlay is minimized by itself. A countdown for a capture goes on.
- The dock keeps the player's place. Without one it stands at (182, 6), above the book's sign, which begins at row 92.

**How fast:** at 4 pictures a second, and 10 drawings a second (`leafpeek/overlay.py`), at most about 0.4 seconds after the game changed. From a browser at 2 a second, about 0.6.

### 4. The view

`view()` gets `before_play`, true or false. The overlay acts on it; `leafpeek overlay`, also with `--page`, gets it with the rest of the view. A host that does not send it gives today's behaviour. `placing.bare` drops it, since what the page last showed says nothing once it stopped.

### 5. The launcher

- **Mac:** a window of exactly 802 × 600, title bar included, is not the game. `choose` leaves it out for the engine and the overlay alike. LeafPeek then waits for the game, as with no window at all.
- Nothing else is left out. A launcher of another size would be taken for the game as today, and its pictures are "something else", so nothing worse happens than now.
- **Windows:** only a window of the class `MapleStoryClass` counts (`leafpeek/platform/win/windows.py:25`). The launcher is assumed to have another class **(assumption: it was never seen there)**. Nothing is changed.

This touches `leafpeek/platform/`, so the merge is named to the owner.

### 6. Debug pictures

While `before_play` is on, a missing status bar is no failure, and its 5 seconds do not run.

## Acceptance criteria

1. Replaying `login-channel-2026-12-25`, `before_play` is on from picture 1 to 122 and off from 123 on.
2. Replaying `auto-new-level-digit-20261216-130102`, it is on from picture 1 to 20 and off from 21 on.
3. Replaying `game-restart`, it is on from picture 479 (the new window's first) to 551, and off from 552 on.
4. It is never on while replaying `map-change-1` to `-4`, `gains-bright`, `gains-bright-2` and `auto-new-level-digit-20261211-113610`, which hold black pictures of map changes.
5. Made-up pictures give each row of the table in section 2, with a clock that the test moves.
6. The marks are found with any one of them painted over, and not with two.
7. They are found in `chrome_like` pictures at 1×, at 1× with 28 rows above, and at 2×.
8. A picture of another size than those of section 1 never sets the flag by its book.
9. With `before_play` true, `Screen.shapes` gives the same shapes as after Hide; a click on Show gives everything; after false and true again it is minimized once more; a `Screen` that the player hid before stays hidden after it.
10. A view without `before_play` gives the same shapes as today.
11. `windows.choose` gives None for an 802 × 600 window of the application, the game's when both are there, and still the game's at 800 × 628.
12. No debug picture is asked for in 60 seconds of book pictures; one is asked for after 5 seconds of play without a status bar, as today.
13. In play, a picture with its status bar takes no measurable time more. One without it takes at most 1 ms more at 1366 × 768.
14. The committed marks are cut pieces without a name, an ID or a logo.

## Risks

- **The game redraws the book** (a season, a new version). Then the overlay stays as it is today. Version 3.1.0 is what was measured.
- **The overlay in the picture.** Sharing a whole screen puts LeafPeek's own drawings into the picture; three marks of four allow for one that is covered. Such a share gets no drawings on the game anyway.
- **Started in a black moment of a map change,** LeafPeek begins minimized, for the second until the status bar is seen.
- **Windows' own pictures of the book were never seen.** The game's art is the same there elsewhere **(assumption)**; if not, nothing is recognised.
- **`leafpeek record` can no longer record the launcher,** since it uses the same choice of window. Nothing needs that now.
