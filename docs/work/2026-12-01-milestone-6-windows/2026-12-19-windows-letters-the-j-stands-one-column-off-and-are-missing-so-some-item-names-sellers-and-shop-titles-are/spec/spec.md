# Spec: the place of the "j" and the missing signs in the Windows names font

Status: waiting for the orchestrator's answer. No code has changed. Measured on 2026-12-19 with scripts outside the repository, over the 2,298 own captures (795 show a player
shop, with 1,950 different lines).

## Problem

A line with a "j" does not read on Windows, or, when it is a seller beginning with "j", reads but is refused as not centred. A title with "$", "]", "~", "^" or "}" does not read.

## What the captures show

- **The "j" is wrong in the letters, not in the centring check.** Its ink is right; its `before` must be 1, not 0. All 5 different lines with a "j" say so: one item name, and 4 sellers,
  of which 3 begin with it. With 1, the place inside the words fits, and all 4 sellers are centred by the rule as it is.
- **Every other letter stands right.** In the 698 different lines that read, every letter is where the font says, as reading asks for that exactly. In no unread line does another
  letter stand off its place. `Q`, `(` and `%` are in none of these lines, and `<`, `>`, `/` and `)` in one each.
- **A second check:** Windows' own drawing (GDI, Arial, 12 pixels, not smoothed) gives the same place for all 75 other letters, also those not seen. For the "j" it gives the old place,
  so the captures decide there. Its ink is the font's for every letter but the "f", which is known.
- **The signs:** "~" is in 5 different titles. "$", "]", "^" and "}" are in one title each ("$" three times in it). "[" is in none. All five that show have exactly the ink Windows itself
  draws, and stand where it puts them.

## Trial

Every built-in reader, every value, over the 2,298 captures, before (main c6637396) and with the "j" and the five signs:

- 46 readings of `player_shop` differ, all by something newly read: 28 titles (8 different), 17 sellers (4 different, all with a "j") and 2 rows (one item, Blue Polka-Dot Pajama Pants).
- Nothing read before changed or was lost, in any value.

## Design

1. **The "j"** goes into `templates/windows/names.json` with `before` 1. The Mac's letters stay.
2. **"~"** is learned: more than two different lines show it.
3. **"$", "]", "^" and "}"**, to be decided. One title is one witness. Proposed: count Windows' own drawing as the second, when its ink and place are the same as the picture's in every
   pixel. It is right for every letter's ink but the "f", and every place but the "j", so a sign wrong in both is unlikely. Otherwise they stay out, and 4 of the 8 titles with them.
4. **"["** stays out: no picture shows it.
5. **How they are learned:** `tools/build_letters.py` draws the letters with FreeType and refuses the Windows set, and the overlay's letters were measured from pictures. So the entries are
   written by `write_letters`, and the test holds them to the pictures: single signs cut from own captures, as fixtures, with no title or seller.

## Acceptance criteria

1. The four sellers, the item and the titles above read; every other value of the 2,298 captures is the same.
2. A test with made names: a seller beginning with "j", and one with it inside, is read when centred and refused when one column off.
3. The committed sign crops equal the letters in ink. The distance a "j" keeps from the letter before it is tested on the row of Blue Polka-Dot Pajama P..., an item's name.
4. No cover makes a new sign read: the existing cover tests pass, and the pointer's hand at fixed places over a seller and a title never gives another text.
5. The Mac's letters are unchanged.
6. `docs/design.md` (the overlays so far), `docs/compatibility.md` if it names the gap, the capability's gaps and a release note are updated.

## Still not read, and not part of this

7 different seller lines and 6 row lines have something else over them (mostly the pointer's hand). They stay unread.
