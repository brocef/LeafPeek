# Spec

**The measuring led to another way than the request asks about.** The hand's last place is not used. All nine forms of the hand share the same small squares of pixels. One quick search for such a square finds every whole hand in a picture. This saves more than a look at the last place could, and no answer can depend on an earlier picture.

## Capability changes

None. What is read stays the same. `capabilities.yaml` is empty.

## Problem

### Where the time goes

`searched_exactly` (`rust/reader/src/pointer.rs:274`) marks each pixel in one of the hand's ten colours. It then tries each of the nine forms at each place where enough such pixels lie (`places_holding`, `rust/picture/src/counting.rs:193`). A shop's pale background has many such pixels, so many places are tried.

In a shop up to three areas are searched, one after the other:

1. the shop's window (`player_shop.rs:450`);
2. the inventory, if it is open (`inventory.rs:208`);
3. the whole picture, for the dragged item, which is read only in the own shop (`dragged_item.rs:93`).

Two more readers ask `finds`. They get what it gives, so they change with it:

- the shop of a computer-run seller, for its window (`shop.rs:127`);
- the descriptions of items, for the hand on the name (`descriptions/edge.rs:202`) and for the place the mouse points at (`edge.rs:221`).

Once one area shows exactly one whole hand, the others are not searched (`finds`, `pointer.rs:233`). So a hand outside the shop costs the most.

### What the recordings show

A player's shop is read in 2,311 stored pictures, from 18 recordings. The others were looked through at every third picture and show none.

- **No whole hand is in sight in 1,208**, more than half. The last place could save nothing there.
- The hand is over the shop's window in 757, and elsewhere in 346.
- Compared with the picture before (1,074 pairs with a hand in both), it stood at the same place in 461, up to 16 pixels away in 350, 17 to 64 in 170, 65 to 200 in 62, and farther in 31.

The recordings were made for other purposes, so these shares say little of ordinary play.

Cost of one search, in milliseconds, from processor cycles at 3.0 GHz, medians, for pictures of 1366 x 768. The parts are added up from left to right:

| Area | Colours marked | Packed as bits | Counted by squares | All |
| --- | --- | --- | --- | --- |
| The shop's window | 0.19 | 0.22 | 0.42 | 1.72 |
| The inventory | 0.05 | 0.06 | 0.12 | 0.60 |
| The whole picture | 0.86 | 1.04 | 1.95 | 7.6 |

Beside that, up to 0.13 ms goes into copying the pixels for the memory of answers (`kept.rs`). The memory helps in still pictures alone: 1,765 of the 2,311 searches of the window were worked out anew.

### Why the last place is not enough

`finds` takes a hand as the pointer only when it is the **only** whole one in the area. A hand found at its last place does not show that no second one is there. That needs a look at the rest of the area, and this look finds the hand by itself.

## Goals

- At least 1 ms less for each picture while the hand is over a shop, and in the own shop while it is outside both windows.
- At least 0.7 ms less while no hand is in sight.
- The same answers for each picture, whatever came before it.
- No slower in WebAssembly.

## Non-goals

- A browser's pictures (`searched_near`): their colours are only near the game's, so no square is exactly the same.
- Remembering anything new from one picture to the next.
- Making the search along the edges quicker still. It is most of what is left without a hand, 0.5 to 0.75 ms for a shop's window.
- Changing when the hand counts as found, or which windows are searched and in what order.
- `hand_hides_the_dot` (`descriptions/edge.rs`) keeps asking `search` alone. It gets quicker with it.

## Design

### Two kinds of places

A form fits a place when each of its pixels that lies inside the area has exactly the form's colour, and the hand is seen there. **Seen in an area** means: at least 8 of the pixels in the hand's own ten colours lie inside it (`seen`, `pointer.rs:249`). So the places are of two kinds:

- **Wholly inside the area.** The form is there with all its pixels, so the shared square is there too.
- **Over the area's edge.** Only a part of the form is inside.

### The shared square

Squares of 4 x 4 pixels stand in all nine forms, pixel for pixel. There are 61 with more than one colour. Nine of them stand more than once in some form, and one hand would then be listed twice. So the choice takes only squares that stand **exactly once in every form**: 52 are left.

Of those, the one with the most different colours is worked out from the forms' pictures at the first use, always the same one. Today it has seven colours. It stands at row 25, column 16 in seven forms, and at row 24, column 14 in the two that show the small mouse.

`Finder::places` finds it in one pass. At each find, every form is compared in full where the square stands in it.

If a new form had no such square, hands would be missed without a word. So a test fails when the forms share none, and the program then works as today, in `search` and in `finds`.

### What `search` does

It joins both kinds: the shared square for places wholly inside, and today's count of pixels for places over the edge. For those only four strips are looked at, each 31 pixels wide, along the area's sides. They have a loop of their own: `places_holding` stays as it is, since a browser's pictures use it too. An area less than 32 pixels high or wide has only places over its edge, and is searched as today. The list has the same places in the same order as today's.

### What `finds` does

It asks in this order, and the order must stay:

1. **A browser's picture or an empty area:** `search` gives the answer, as today.
2. **The pointer is already known** from a window read before: that hand is given if it is seen in this area, otherwise nothing. Nothing is looked for, so a second whole hand elsewhere changes nothing.
3. **The quick pass:** the shared square finds every whole hand of the **picture** that is seen in this area. The part looked at is 31 pixels wider on each side, since a whole hand can reach over the area's edge. If there is exactly one, that is the pointer. Today's answer rests on nothing else in this case, so the edges are not searched.
4. **`search`**, when there is none or more than one. Its list is then checked for exactly one whole hand, as today. With a shared square this check never finds one. Without a shared square step 3 is left out, and this check is what finds the pointer.

### No hand in sight

No memory and no comparison with an unchanged part is needed. The shared square shows that no whole hand is there, and the four strips show the rest.

### What a trial gave

A trial outside the repository, with the numbers of one search in milliseconds:

| Area | Today | One whole hand | No whole hand in it |
| --- | --- | --- | --- |
| The shop's window | 1.72 | 0.04 | 0.10 to 0.80 |
| The inventory | 0.60 | 0.02 | 0.30 |
| The whole picture | 7.6 | 0.13 | 3.0 (hand painted over) |

Reading a whole picture, in milliseconds: medians over the recordings played in order, the middle one of three rounds. The dragged item is read only in the own shop with the inventory open.

| Where the hand is | Pictures | Today | Trial |
| --- | --- | --- | --- |
| Without the dragged item: over the shop | 507 | 4.3 | 2.7 |
| Without it: elsewhere | 161 | 4.2 | 3.4 |
| Without it: not in sight | 1,208 | 4.6 | 3.7 |
| With the dragged item: over the shop | 210 | 3.9 | 2.3 |
| With it: closed hand over the shop | 40 | 4.1 | 2.5 |
| With it: over the inventory | 89 | 2.9 | 2.4 |
| With it: closed hand over the inventory | 19 | 3.1 | 2.5 |
| With it: elsewhere | 77 | 10.2 | 2.5 |

The closed hand is the form that drags an item; a closed hand without an item is counted there too. WebAssembly in Node, a picture on average: with the hand over another's shop 5.2 before and 3.3 after, own shop 5.2 and 2.7, no hand in sight 4.6 and 3.7.

The trial's answers were compared with today's for 11,545 stored pictures. No whole reading differed. Nor did any of 16,476 searches in them, or of 253,990 made-up areas whose edges cut a hand, with a second hand or a hand covered in part.

## Acceptance criteria

1. For every PNG picture of at least 40 x 40 pixels in the data folder and the repository, old and new program give equal readings, each picture read without a memory.
2. For the same pictures, `search` gives equal lists, `finds` gives equal hands, and the pointer that `finds` stores is equal, since later windows depend on it: for each area that the readers ask for, for the whole picture, and for at least 20 made-up areas a picture. In those, the edges cut a painted hand, a hand covered in part, or one of two hands.
3. The recordings with shops give the same readings with a memory, in order and in a shuffled order.
4. A test in the repository compares `search` and `finds`, with the pointer it stores, with plain ones that test each form at each place, pixel by pixel. It covers:
   - all nine forms wholly inside, over each edge and each corner, two hands, and a hand covered in part;
   - areas of 1, 31, 32, 33 and 63 pixels a side;
   - for `finds`, areas away from the picture's corner and at its edges.

   The plain ones use none of `Form::over`, `seen`, `whole`, `Shape::inside` and `places_holding`, since the old and the new way share those.
5. A test fails when a form lacks the shared square or has it more than once. Other tests show that a known pointer stays when another window shows a different whole hand, and that `finds` still finds the pointer without a shared square.
6. The answer books pass unchanged.
7. Time on the Mac. Measured is the processor time to read a whole picture: the stored pictures that show a player's shop, each recording in its order with a memory of its own, three rounds, and of these the median. Reading a picture then takes less, in the median over the pictures of a group, by at least
   - 1 ms with the hand over a shop;
   - 0.7 ms with no hand in sight;
   - 5 ms in the own shop with the hand outside both windows.
8. In WebAssembly the answers are the same, and shops take at most 2 % longer. A browser's pictures take at most 2 % longer on the Mac and in WebAssembly. If the rounds differ among themselves by more than that, more rounds are run, and the record says so.
9. The worst case is measured by hand, not in the test run: a picture tiled with the shared square, before and after. The numbers stand in the record of the building.

## Corrected after the review of 29 December 2026

The order in `finds`, squares that stand only once in a form, the way without a shared square, what "seen" means, who else asks `finds`, the stored pointer in the comparison, a plain comparison that shares no code, a loop of its own for the strips, exact terms for the times, and the worst case.

## Risks

- **A new form of the hand.** With each form added, fewer squares are shared. Criterion 5 shows it at once. Two squares would then do.
- **The loop shared with a browser's pictures.** In the trial, a first change to `places_holding` that let it look at a part of the places made every other use a fifth slower. So `places_holding` is not touched, and criterion 8 guards the rest.
- **A picture full of the shared square.** Each find is compared with nine forms, and nearly all fail at the first pixels. Nothing in the stored pictures does this. Criterion 9 measures it.
- **What the recordings do not show.** No stored shop has its interface drawn at double size, as on a Retina screen. No stored own shop with the inventory open is without a hand, so the 3.0 ms for the whole picture come from hands painted over.
