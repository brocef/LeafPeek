# Implement round 4: what two reviews found

Branch `next-port-hand`, with `next-040` merged into it. No Python changed.

## What was wrong, and the mends

- **A picture could get a wrong name for good.** The slot showed another item before, nearly the same, and the described one came under the hand. The older item's picture was then learned with the new one's name. Now this rule teaches nothing.
- **A list scrolled in the look in which the description came** was not always seen, since all right of and below the mouse was left out. Now only what the box can cover is left out.
- **A slot was compared with itself.** What it showed before the hand came is the measure now, and all that the hand leaves free must be the same, also beside the item.
- **The box's word was too easily had.** Orange must lie as a name does: in rows 2 to 7 of the line, not below row 10, and in the middle of the box. With any orange but no whole line the answer is "not certain".
- **An old description that comes after the change.** One that comes in the look of the change, or in the two after it, counts for nothing.

## Why not one more look

In a random trial with old descriptions up to one look after the change, waiting one more look took 405 right names and 5 wrong ones. Not trusting a description that comes one look after a change took 149 right and 10 wrong. So the second was taken, for two looks.

## Random looks, a wider trial

38,400 looks. New: items that look nearly the same, scrolls that change every other slot and the bar, the list's first row, descriptions that come up to two looks after the change, and the names kept for good.

| | Right | Wrong | Kept, right | Kept, wrong |
|---|---|---|---|---|
| without the hand | 6,413 | 878 | 130 | 2 |
| round 3 | 7,629 | 929 | 122 | 2 |
| **now** | **7,226** | **878** | **130** | **2** |

**The hand adds 813 right names and no wrong one, and keeps none for good.**

**One case is left out of this table.** An item gives way to a look-alike under the mouse while its old description still shows, and nothing else changes. With that in the trial the rule adds 763 right names and 7 wrong ones (915, without the hand 908). No picture tells it. In the game an item is taken up before another is laid there, and its description goes.

## The sweep: 231 places of the hand, in each of its four forms

| The mouse is on an item | Without the hand | Now |
|---|---|---|
| with the line, another item below | 374 of 924 | 853 |
| with the line, a look-alike below | 308 | 826 |
| without the line, another item above | 891 | 903 |
| without the line, a look-alike above | 264 | 721 |

As in round 3. The other slot was never named.

## What the player has of it

- **The name shows while the mouse rests on the item,** from the third look on.
- **When the mouse goes away** the name stays only where the picture alone tells the item. That was so before: such a picture gets its name by the description, without this rule.

## The recordings

- **The 1,853 pictures with an open inventory** read the same with the hand's place and without it, each given once and three times.
- **They do not show that the rule helps.** It was asked in 5 of the 675 with a description, and gave no name there: no slot there had shown what the description shows. Its use in the running game is not tried.
- **The maker's line:** 10 boxes had one, with their orange in the middle to within one pixel. None of the other 1,189 has more than 0.29 of the box's colours there. 15 of them have some orange there, and are "not certain" now.
- **Other places of the recorded pictures** that are dark and have something orange: of those tried, every eighth picture in steps of 24 columns and 4 rows, 770 passed the old test for a line. 1 passes now.

## Cost of `Learner::complete`

Median 0.56 ms with a description and 0.49 without one, 95% below 1.7 and 1.3 ms. The list is compared in every look now, also without a description.

## Open

- **The older rule, where no slot is in doubt, can learn a wrong name for good:** it takes the picture kept from before the hand too. The 2 pictures in the table that keep a wrong name do so without this rule too. Not changed here.
- **The two ways to a wrong name that are left** stand in the spec under "Risks".
- **A name in small letters without a high one,** or in another colour than orange, is "not certain", so the hand names nothing.
