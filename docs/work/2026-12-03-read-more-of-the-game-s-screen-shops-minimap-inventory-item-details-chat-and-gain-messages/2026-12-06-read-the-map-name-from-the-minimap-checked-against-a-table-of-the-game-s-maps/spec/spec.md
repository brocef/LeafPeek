# Spec: read the map name from the minimap

## Capability changes

- **Changed `reading/more-panels`** ("Read the minimap and party list"), from Missing to Partial. The map name is read;
  the party size is not.
  - New gaps: the compact minimap shows no name; the `*` character is not yet learned; a browser's pictures are not
    read.
  - The full minimap's lettering covers only the characters recorded so far, until the owner's recording session.

## Problem

- LeafPeek does not know which map the player is on.
  - Design 6.5 lists "Minimap: map name" as a built-in reader, and 6.4 describes it; neither exists.
  - `leafpeek/engine/loop.py:25` lists the built-in extensions: status bar, gain messages, shop, inventory and
    descriptions.
- The complete map table now exists: `leafpeek/tables/maps.py`, whose `titled(street, name)` gives every map with a title.
- The recordings show three states of the minimap (the request's amendment):
  - **Minimized:** a one-line bar, "Street: Name", in the pixel lettering of shops and gain messages, dark on light
    grey. `gain_messages.font()` reads it once the gap after the colon is allowed for. On `sweatbottom-shop`, "Dungeon:"
    and "Regular Sauna" each read exactly. The font has every character of 284 of the 364 titles; the rest need `<`, `>`
    or `*`.
  - **Full:** the street over the name, in smoothed white lettering with a dark shadow, on a see-through light blue
    panel.
    - The panel's colour differs from frame to frame with the scene behind it: 142 in one recording, near 150 in
      another.
    - The letters' edges are in-between shades (`m0-smoke-2026-12-01`: 255 at the centre, 149 to 220 at the edges).
    - The recordings show 11 titles, 34 of the 62 characters the titles use.
  - **Compact:** "MINI MAP" and the map, with no name.
  - In every state, the three buttons ("–", "+", "WORLD") end the top row.

## Goals

1. **A built-in minimap panel**, `minimap`. It finds the minimap by its buttons in any of the three states, tells which
   state it is in, and gives the title area.
2. **The map name as a value, `map`**, holding the `Map` from the table (`id`, `name`, `street`, `region`, `town`), or
   None with a reason:
   - `"not_open"`: no minimap;
   - `"no_name_shown"`: the compact state;
   - `"unreadable"`: the text cannot be read for certain;
   - `"not_in_table"`: the text read is no title in the table.
   When several maps share the title (Hidden Street's "Coconut Harvest" has 3), the value is a `MapTitle(street, name,
   ids)` with `id` None. `value_changed` is sent when it changes, like other values (design 7).
3. **Minimized state:** the bar is read with `gain_messages.font()`. A capital I is told from a lowercase l by the table,
   since only one reading of a title can be in it.
4. **Full state:** both lines are read with a new font of the minimap's lettering, `minimap`, kept with the other
   templates (design 10). The font is made from labelled recordings by a tool, as the level digits are, and works
   whatever the panel's colour.
5. **The owner's recording session** covers the characters the full state lacks: the route in the request's amendment.
   This item ships the reader, and its font grows from that session to 61 of 62 characters (all but `*`).
   *(Amended 2026-12-08: 60 characters, all but `*` and Y. Y is used only by the two Yellow Mushroom House titles, and
   the owner found that map's minimap cannot be expanded, so the game never shows them in the full state.)*
6. **Strict:** a title is given only when it is read exactly and is in the table. No guessing and no "nearest title"
   (design 6.4).

## Non-goals

- **Reading only when the title area changes** (design 6.4's `changed` check). No reader has it yet, and the minimap's
  reading costs little (Acceptance criterion 8). To be filed as a follow-up.
- **A browser's pictures** (`from_browser`). Reading through screen sharing, whose colours are near the game's but not
  exact, is a follow-up.
- **The party list**, and the minimap's map and the player's position on it.
- **The `*` character**, seen only in an event map.

## Design

**Files.**
- `leafpeek/builtin/minimap.py`: the panel, the reader and the `map` value, added to `BUILT_IN_EXTENSIONS`.
- `leafpeek/templates/minimap/`, the buttons' picture, saved as the other panels' title pictures are.
- The full state's font is saved where `Font.load` finds fonts (`leafpeek/engine/glyphs.py`).

**Finding the panel.**
- The "WORLD" button, the same in every state, is found exactly, like the inventory's title.
- The state is told from the two buttons beside it (measured at plan): "–" blue and "+" grey is full; both blue is
  compact; both grey is minimized.
- The minimap is movable, but the game keeps it at the top left. The search covers the whole picture, which the
  panel finder already allows.

**Minimized reader.** The ink is the dark pixels of the bar, ending before the buttons. It is read with `font()`.
- The text is split at the colon. The gap after a colon is narrower than a space, so the street and the name are read
  separately, each with `font()`.
- A `I`/`l` difference that `with_capital_i` cannot settle is settled by the table: the reading is kept only if exactly
  one way of writing it is a title.

**Full reader.**
- The panel's colour is taken from the title area's most common pixel. Each pixel's "ink" is how far it is towards
  white from that colour, so the same letter gives the same ink on any panel. The shadow is left out.
- The two lines are found by their rows of ink, and each is read with the `minimap` font by the same exact matching
  as `glyphs.Font`. Ink above half brightness counts as ink, which gives the same on/off letters on any panel
  (measured at plan: at most 0.01 apart between panels of 142 and 153).
- *(Assumption, checked at plan by measuring the recordings:)* each letter is drawn the same wherever it appears.
  If letters change with their neighbours (kerning), the plan must say so before building the reader.

**Making the font:** `tools/learn_minimap_font.py RECORDING "Street" "Name"`.
- It takes the frames of one full-state title that a person names, cuts each line into letters by its empty columns,
  and adds any new letter's ink.
- It refuses a title the table does not have, or a cut into a different number of letters than the title has.

**Tests.**
- Minimized: every title the font covers is drawn with `font().draw` and read back, as `tests/test_shop.py` draws
  names.
- Full: every title whose characters the font has is drawn with the `minimap` font and read back.
- Recording tests on the frames named in the acceptance criteria.

## Acceptance criteria

1. **Minimized, all titles.**
   - Each of the 284 titles whose characters `font()` has is drawn into a minimized bar and read back as its map.
   - After the Free Market recording adds `<` and `>`, the 358 titles without `*` (359 in all) are.
2. **Minimized, recorded:** every frame of `sweatbottom-shop`, `sizes-lg-2026-12-03` and `auto-session-20261204-105026`
   that shows the bar unhidden reads "Dungeon: Regular Sauna", map 10005002. No frame
   gives another map.
3. **Full, recorded:** each recording below reads its title, and no frame gives a wrong map. *(Corrected at implement: the
   list that is tested is `RECORDED` in `tests/test_minimap.py`, 11 titles in 20 stretches. `m0-smoke-2026-12-01`, whose
   colours are a little off, and the faded minimaps of `m0-kill-2026-12-02` and `map-change-1` to `-4` give `not_open`.)*
   - `m0-smoke-2026-12-01`, `gains-2560`, `m0-kill-2026-12-02`, `m0-doctor-save-2026-12-02` and
     `auto-new-level-digit-20261204-102427`: Ant Tunnel IV;
   - `auto-level-up-20261206-012118`: Monkey Swamp I;
   - `gains-bright`: Deep Valley I;
   - `gains-bright-2`: Deep Forest;
   - `level-up-41-to-42`: Land of Wild Boar;
   - `m0-p2-sizes-2026-12-03`: Free Market <3>;
   - `map-change-1` to `map-change-4`: the titles each shows, before and after the change.
   A frame whose minimap is see-through or changing may give None, but never a wrong map.
4. **Full, all titles:** after the owner's session, each of the 358 titles without `*` (359 in all) is drawn with the `minimap`
   font and read back as its map. *(Amended 2026-12-08: the 356 the game can show in the full state; the two Yellow
   Mushroom House titles never are, as above.)*
5. **Compact:** `gameplay-2026-12-03` gives None with `"no_name_shown"`.
6. **Absent:** a picture with no minimap gives `"not_open"`. A title the table lacks, drawn in either state, gives
   `"not_in_table"`.
7. **Shared titles:** a drawn "Hidden Street: Coconut Harvest" gives a `MapTitle` with its 3 IDs and `id` None.
8. **Speed:** finding the panel and reading the title take under 5 ms per frame on a 1366 × 768 picture, averaged over a
   recording.
9. `pytest` passes, `check-rules` exits 0, and `tcw validate` gives no errors.

## Risks

- **The full state's letters may change with the scene**, since the panel is see-through. The ink measure assumes the
  text itself is not see-through. To be measured at plan, across the recordings listed in criterion 3.
- **The recording session is the owner's time**, about 15 stops. Until then the full state reads only titles made of the
  34 characters seen. That is the gap stated in the capability.
- **"I" against "l" and "II" against "ll"** in the pixel font are settled by the table. In the smoothed font they may
  differ; the font tool records what it sees.
- **The minimap may be moved** away from the top left. The panel search covers the whole picture.
