# After the two reviews: what the spec has to become

Two independent reviewers read the spec and the plan of fd3f28a7 on 2026-12-24. Both said NOT DONE and met in A to C. The orchestrator settled the points as below; the spec and the plan are to be written anew from them, and this file goes when they are.

## Settled

A. **Things only collected (etc, equipment): the inventory alone says it, up or down,** as the owner decided. Gained = the newest settled sight less the first one of the stretch, never below 0, plus the messages since that sight. A later sight so mends each earlier mistake. The price, said openly: things handed in for a quest or thrown away lower it.
B. **Use things:** gained is the larger of the messages and the difference, shown as "at least"; used is gained less the difference, "at least" too.
C. **A stretch** runs from a first sight to what makes comparing impossible: a shop, a pause, a restart. After it a new one begins.
   - The tracker asks for the inventory again after a shop, and says beforehand to show the bag before selling.
   - A row says "checked in your bag" only when everything since Start lies between sights. A first sight alone earns no mark.
D. **The first sight** settles like any other, 2 seconds after its tab was first whole, also while the tab stays open. Newer ones are compared with it.
E. **A name that is new to a tab** which had unnamed slots at the last sight begins its comparison there. LeafPeek learns names while the player points at things, and 87 owned pieces would else count as 87 drops.
F. **A message is compared with the time at which its own item's place was read,** not with the tab's oldest place. No real gain may fall between a sight and a shop.
G. **A place that keeps its item:** the memory of a covered or unnamed place ends when its item shows up elsewhere in the tab, or when another place changes other than by scrolling.
H. **Unread:** a named slot without a count is unread. An unnamed slot whose `covered` is None, in a window that nothing covers, must not keep its tab from being whole for ever.
I. **Items without a name** (equipment scrolls always; many more in a browser's pictures) rest on messages, and the player is told that some things in the tab cannot be counted.
J. **Words:** "Blue Potion: at least 12 gained, at least 50 used", "Horny Mushroom Cap: 20 (checked in your bag)", "Show equip, use and etc once more, or click Finish". No `+` and no ✓.
K. **The wait at End:** drops made after End do not count. A crash in the wait leaves an ended session, with the time of the click. Finish needs no tab that was never shown.
L. **The EXP hint becomes an item of its own.** It corrects no count.
M. **A message's shortened name** ("Black Crystal...") and the bag's whole name are one row where only one item in the bag fits.
N. **The tab of an item** is saved with it. Older sessions have none, and six names are in two tabs ("Leaf"): such an item keeps its count and is compared only once its tab is certain. An event without a category counts as today.
O. **How long showing takes from a browser:** each view needs two pictures that agree, so about a second, and the owner's three tabs need five views. The asking line waits calmly for that. Before the joining of views is built, count in the recordings how many tabs were ever seen whole.

## Tests that were missing

A first sight after messages; a gain in the gap followed by a shop; a slot that gains its name; a stack that is moved under the hand; and made-up grinds with scrolling, moves, new names, messages told twice and shops, compared with the truth.

## What comes before it

Naming the items by their icons (2026-12-06-name-every-inventory-item-by-its-picture-…). LeafPeek brings the pictures of about 100 items, and nothing is learned from a browser's pictures. So on the official site few slots have a name, and the counting would rest on messages there.
