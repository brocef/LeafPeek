# Spec: the world chosen at login, at 2560 x 1440

A part of what `2026-12-06-detect-the-server-and-channel-from-the-change-channel-window-and-keep-them-for-the-session` built for 1366 x 768. Its rules hold here where nothing else is said.

## Capability changes

- **Changed: `leafpeek.capabilities/reading/world-and-channel`.** The world is known at 2560 x 1440 too. The channel is not.

## What was measured

On 2026-12-25, in the 69 pictures of the book that LeafPeek captured on Windows at that size (four recordings; 18 show the channels' screen, 51 the characters'). Each was made 1366 x 768 and compared with the pieces of that size.
"Browser" is the picture as Chrome would send it (`tests/chrome_like.py`), at the game's own size.

| Score | Limit | Smooth shrinking (`INTER_LINEAR`), exact / browser | By area (`INTER_AREA`), exact / browser |
|---|---|---|---|
| the right sign, the least | 0.90 or more | 0.990 / 0.987 | 0.983 / 0.981 |
| another sign, the most | 0.15 behind | 0.702 / 0.702 | 0.703 / 0.703 |
| the name Windia, the least of 9 | 0.90 or more | 0.996 / 0.996 | 0.991 / 0.991 |
| Zenith in the same place | 0.15 behind | 0.629 / 0.629 | 0.637 / 0.637 |
| a name where none is, the most | below 0.90 | 0.153 / 0.153 | 0.153 / 0.153 |
| the scroll in sight, the least | 0.80 or more | 0.943 / 0.943 | 0.938 / 0.938 |
| the scroll gone, the most | below 0.40 | 0.228 / 0.227 | 0.234 / 0.233 |
| the box, the least | 0.90 or more | 0.989 / 0.989 | 0.982 / 0.983 |
| no box on the channels' screen, the most | below 0.90 | 0.347 / 0.347 | 0.347 / 0.347 |
| the paper beside the name | 60 at most | 30 / 29 | 31 / 30 |
| time for a whole picture | | 1.5 ms | 9.2 ms |

**The channels' labels do not reach their limit** of 0.97 in any picture made small, so the grid is not proved and no channel is given.

**Not seen at this size:** the world Zenith, the login's sign, a real browser's picture, and any computer but one.

## Decisions

1. **The picture is made small with `INTER_LINEAR`.** `book_at` halves by area, which was the first idea. The smooth way gives every right score as high or higher, every wrong one as low or lower, and takes a sixth of the time. The game enlarges these screens
   smoothly itself, so nothing finer than its 1366 x 768 is lost.
2. **The limits stay as they are.**
3. **The labels and the ring are not looked for at this size.** `grid` is False and `ring` None, whatever the picture shows: a label that should ever reach its limit there would not give a channel that nobody measured.
4. **"The size is known" has two meanings now.** The engine's rules (`Whereabouts.see`, `known`) ask for the world's: the sizes at which the book is known (`book_known`). `grid_known` stays the channel's, and only the reader asks it.
5. **Not said at this size:** the log's line that the world's name cannot be read, since it needs the grid to tell a name from an empty scroll.

## What the engine's table does when only the world's size is known

| What happens (table in section 4 of the first item) | `server` | `channel` |
|---|---|---|
| the world is chosen, and the characters come | known, when two new pictures in a row showed the name | unknown |
| the same, but only one picture showed the name, also with the box | unknown: only a sure ring made one picture enough | unknown |
| play, map changes, a covered screen, a minimized window, another character noticed | kept | unknown |
| the login's sign, or the world and channel screen | unknown at once | unknown |
| the characters' screen after play, with pictures all the while | kept: this is new, before it was lost with every picture of this size | unknown |
| every row with too long a time without pictures, or another window | as in that table | unknown |
| the size changes between 1366 x 768 and 2560 x 1440, in one window | kept | as at the new size: a picture of the game at the larger one leaves a known channel as it is |
| a picture of any other size | unknown at once | unknown |

The channel is only written to the log so far. A change of size alone does not change the channel, so a known one may stay.

## Acceptance criteria

1. Made-up screens enlarged to 2560 x 1440 give the sign, the world (Windia and Zenith), the scroll and the box, exact, as Chrome sends them, with a title bar above, and doubled. No made-up channel gives `grid` or a ring.
2. A longer name than a known one ("Windia 2"), an unknown name and an empty scroll give no world.
3. The owner's recordings at that size: the right sign in all 69 pictures; Windia in the 9 that show the name, 2 of them with the box; no world elsewhere.
4. Replayed through the engine: the two recordings that begin on the channels' screen give Windia, once, without a channel, and keep it to the end. The one that begins on the characters gives none.
5. `character-switch-there-and-back` with a world known before it: the world stays over both changes of character.
6. At every fourth and every second picture of these recordings: Windia or none, never another.
7. A picture of the channels' screen takes at most 5 ms more than at 1366 x 768. In play nothing is made small.
8. Everything at 1366 x 768 is as before.

## Risks

- **A world whose name is drawn like Windia or Zenith** is told from them as at 1366 x 768, by the lead of 0.15 and the paper beside the name; no other world's name was ever seen.
- **At 2 pictures a second, or on a quick double click,** the name may be seen only once, and then no world is known. There is no ring here to make one picture enough.

## After the first review: the game at another size inside such a picture

2560 x 1440 is also a whole screen, and a picture of it says nothing of the size at which the game draws. In full screen at 1280 x 720 or 1024 x 768, or in a shared screen with the game in a window, the
login can stand elsewhere in the picture. Its screens are not recognised then, and a player who logs out and chooses another world would keep the old one. How the game draws these screens there was never recorded.

- **Rule:** at 2560 x 1440, a picture that shows neither a screen before play nor the status bar ends a channel known from 1366 x 768. Such pictures end the world too, once more than 5 seconds have passed since one of the
  known things was last seen in play, or more than 2.5 since a screen before play. Logging out and entering again took 8.5 seconds at the quickest; "Back" from the characters is nearer, and black pictures took 1.5 at most before the game.
  The time in which the window is minimized does not count.
- **What it costs:** a status bar covered for longer than 5 seconds loses the world at this size, until the next login. In the owner's 81 recordings on Windows (3,072 pictures) the longest such time in play was
  1.25 seconds; on the way to another character it was 1.5.
- **What is left:** before play the old world can stay for a moment, for whoever goes from the game to the characters and "Back" to another world within the 5 seconds: 2 of 36,000 made-up evenings in which the game changes its
  size in play. In play a wrong world came in none of them, nor in 36,000 more in which the size changes at any moment. A browser's share that stalls has the same limit as at 1366 x 768.
- **Not changed here:** a screen can also be 1366 x 768 itself, with the game at a smaller size in full screen. The same can happen there, and could before this change. The item of the world and the channel decides it.
- **8 pictures a second** while the channels show, new since this was specified, stay off at this size: two looks at the world are enough, and each picture has 3.5 times the pixels.
