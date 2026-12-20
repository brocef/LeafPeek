# Spec: read the map's name from a browser's screen sharing at double size

"Own capture" is LeafPeek's own picture of the game, with exact colours. "Made pictures" are own captures, or titles drawn with the game's
letters, changed the way Chrome changes a shared picture. "Unread" means that no map is given.

## Capability changes

- **Changed:** `leafpeek.capabilities/reading/more-panels`: the map's name and the minimap's edge are read from a browser at double size too.

## Problem

Before this change no map was read from any browser picture. The WORLD button was looked for in its exact colours, and the bar's grey and the
full title's panel were compared exactly (`leafpeek/builtin/minimap.py`). A browser sends brightness for each pixel, but one colour for four.

A wrong map is worse than none, since plugins keep records by map.

### What the real pictures hold

All 546 pictures in `browser-check/` in the data folder were looked at.

| Pictures | Minimap | Maps |
|---|---|---|
| 495 from Chrome 159 on Windows (2026-12-19) | always the compact one, which shows no name | none |
| 34 from Chrome 158 on a Mac, at double size (2026-12-05 and 06) | the full title or the bar | 6 |
| 2 from the same days | none to be found | none |
| 14 at normal size | not to be read | |
| 1 own capture, kept to compare with | the full title | 1, read before too |

The six maps, each checked by eye:

| Map | Form | Pictures |
|---|---|---|
| Dungeon: Ant Tunnel I | full | 5, one of them starting a row off |
| Dungeon: Ant Tunnel IV | full | 2 |
| Hidden Street: Monkey Swamp I | full | 9 |
| Victoria Road: Kerning City | full | 2 |
| Dungeon: Regular Sauna | bar | 9 |
| Victoria Road: Perion Weapon Store | bar | 7, one of them starting a row off |

- There is no own capture of the same moment. Own captures of four of the maps exist from other times.
- **No title from Chrome on Windows was ever seen**, and none that starts a column off. Both rest on made pictures. The collection task
  `tasks/minimap-browser-windows.yaml` asks for the first.

## Goals

1. From a browser's pictures at double size, `map` and `minimap_edge` are read, in the same form as today.
2. Never another map's name. A title that is not certain is not given.
3. Own capture reads exactly as today.

## Non-goals

- The interface at normal size.
- New letters. A title reads only where its letters are already learned, as in own capture.
- A cover of exactly the panel's or the bar's own colour, which own capture does not notice either (see Risks).

## Design

Everything here applies only while `from_browser()` is true.

### Why near colours are safe here

The title's panel and the bar let nothing of the scene through. So the brightness of each pixel is the game's to a step or two, on any map.

### What is compared

"Off by" is the most that was measured, in real and made pictures at all four starts.

| Part | Off by | Limit | Nearest wrong thing |
|---|---|---|---|
| WORLD button, mean squared difference | 351 real, 602 made | 800 | 983 at normal size; 4,500 for any other place |
| "-" and "+" buttons, brightness | 1.3 | 4 | a grey 25 away is refused in a test |
| Bar after the name, every channel | 1 | 1 | the windows' grey 219, 2 away |
| Bare panel, brightness | 2.4 | 3 | see below |
| Bare panel, colour | 3 (4 in the last column, 19 beside the icon) | 5 (24 in those columns) | (202,186,160), 7 away |

Colours are written blue, green, red. "Nearest" means among the even areas found in 120 own captures.

### The button and the bar

- `Finder.near` finds the button, with a limit for each channel: its orange is up to 92 off in blue, and hardly at all in green.
- The bar is copied in exact colours with `in_inks`, as the descriptions are, and today's rules read the copy.

### The full title needs one new rule

`in_inks` does not fit its letters. They are stored as ink or not, with no shades, and some soft edges lie just at that line. In brightness,
ink goes down to 215.7 and other pixels go up to 219.2, so the two overlap.

- A pixel above 219.8 **is** ink, one below 215.2 **is not**, and one between **may be**.
- A letter fits when all certain ink in its columns is its own and all its ink may be ink.
- At least two thirds of a letter's ink must be certain, since a cover can be as bright as a soft edge. The lowest in a right reading is 0.78.
- No certain ink may stand between letters.
- Only the bare panel may show before the first letter and after the last one's shadow. This keeps a covered end from giving a shorter name.

Today's rules for the table, the gaps between letters and too many readings then apply unchanged.

### The other questions

- **A start a row or a column off** gives the right name or nothing.
- **The pointer's hand, or a window, over the title** gives the whole name or nothing, with the exception under Risks.
- **Both letter sets** work as in own capture; `font_set` chooses.
- **What comes with it:** the region and whether it is a town, from the table, and `minimap_edge`. With the compact minimap the edge is known and the
  map is "no_name_shown".

### Options

| | For | Against |
|---|---|---|
| **Three kinds of pixel (chosen)** | Uses the letters there are | One new rule |
| Learn the letters with their shades | Could use `in_inks` | Needs new pictures of every letter on both systems |
| Read only the bar | Smaller | The full title is what most players show |

## Acceptance criteria

1. The 34 real pictures give the map checked by eye. Skipped where they are absent; eight crops of them are in the repository.
2. The 495 from Windows give "no_name_shown" and the edge 141.
3. Every title of the table, drawn as a browser shows it, reads as itself or not at all, on the bar and in full.
4. The nine forms of the hand, at places that cut letters, give no wrong map.
5. Covers over the end, the beginning or the inside of a name, in the colours listed in the test, give no other map.
6. At normal size nothing is read.
7. On the pictures compared, no other value of any built-in reader changes, and no value at all in own capture.

## QA plan

You need the game at double size (UI Size Ideal, 1440 pixels tall or more), Chrome, and the Debugger plugin turned on.

1. **The full minimap.** Share the game from Chrome. Open the minimap fully. The Debugger shows the same street and map as the game.
2. **The bar.** Press the minimap's minus button until it is one grey bar with the name. The same name shows.
3. **A map change.** Walk into another map. The new name shows, and at no time the name of a third map.
4. **The pointer.** Move the mouse slowly over the name. The right name stays or goes away. It never becomes another one.
5. **A window.** Drag a game window so that it covers the end of the name. Again the right name or none.
6. **The small minimap.** Make it show only the map's picture. No new name is read.

On a Mac all six can be tried today. On Windows, names whose letters are not learned stay unread, as they do without sharing.

**Not tested:** normal size, Edge, Firefox and Safari.

## Risks

- **A cover of the panel's or the bar's own colour** over the last letters gives a shorter name that may be another map. Own capture does the same.
- **The browser is a little worse here.** A cover within about 2 of the panel's colour, such as (206,189,155), also gave a shorter name in 86 of 363
  tries, where own capture gave nothing. No even area of such a colour was found in the 120 own captures looked at.
- **Titles on a Windows browser were never seen.** The panel itself was not either, only the button.
- **The limits were chosen on the pictures they were tested on.**
