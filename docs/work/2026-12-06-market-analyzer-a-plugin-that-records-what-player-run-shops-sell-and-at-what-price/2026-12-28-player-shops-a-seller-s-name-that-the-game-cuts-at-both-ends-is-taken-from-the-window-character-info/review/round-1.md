---
verdict: accepted
judges: 1
---

# Review round 1 (29 December 2026)

Reviewed by an agent and by Codex (two rounds). What was right in it is mended up to ccf7fe8ca, each with a test that failed before.

- **Tests at ccf7fe8ca:** Mac 1,299 passed, 0 failed. Windows 1,267 passed, 0 failed.
- **Gate 3 is answered: the shop stays in sight** from the click until Character Info stands open. A new recording on Windows, 2,160 pictures, 18 a second, holds two clicks. The shop is found in every picture of both, and the window stands there after about 0.2 seconds.
- **Gate 1:** title, frame and letters read in the three shops of that recording too.
- **Gate 12:** in no picture with a shop is the window open and not found. The 38 pictures with a shop and without the window were all looked at. No picture of it shows the window covered in part; only made pictures test that.
- **No wrong name** in any picture. A window left open from the shop before never gave "same" beside the next shop.
- **Gates 4 and 5:** the window stays open when the shop closes and while the next one opens. A new click takes the old one away for about 0.17 seconds and puts the new one at the same place.
- **Gate 7:** the button is lit under the mouse and darker while pressed. The reader knows the plain look alone. Once seen, it stays known for that shop.
- **The hand over the coin** gives `coin_hidden` in 3 pictures in a row, by the mark SELLER INFO, and a closed shop never does.

Known limits, accepted: the next shop with the same title and an identical row, with its title and name hidden, can keep the name; a visit pauses if the title is covered for more than 2 seconds while new rows come.

Not measured: the owner's own use in the game. The Mac (`seller-info-mac`) and the browser stay off.
