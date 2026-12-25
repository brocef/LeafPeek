QA plan

**You need:** the Windows PC with the game in full screen at 2560 × 1440, Chrome (once also Edge), LeafPeek brought up to date there, and the site with this change online. You are signed in on the site.

1. **Join once.** In PowerShell, in LeafPeek's folder: `.venv\Scripts\leafpeek overlay --page https://leafpeek.app`. Your browser opens the site and asks whether to go on. Press **Connect the overlay**, and allow what the browser asks. The page says "Joined".
2. **Play.** Share the game's window on the site and press Start. LeafPeek's dock and cards appear on the game. Open a player shop: the marks lie on its rows.
3. **Clicks.** Fold a card, press a plugin's button, open Settings on the overlay. Keys and all other clicks still go to the game.
4. **A long evening.** Play for an hour with the browser behind the game. The cards keep up with your EXP. Note when they fall behind.
5. **Load the page again.** The drawings go at once. Share the game again: they come back, and nobody asks you anything.
6. **Close the overlay** (Settings, Close overlay) and start it again with the same line. It connects by itself.
7. **A lost key.** Delete the site's data in the browser and sign in again. The page's Overlay page shows the line with `--join`; with it, step 1 works once more. **Forget the overlay** on that page leads to the same.
8. **Start it twice.** The second one says that the port is taken, and ends.
9. **Close the page.** The drawings go, and the overlay says that the page says nothing.
10. **Configure and Open logs** on the overlay say where to look on the page.
11. **Edge.** `leafpeek overlay --page https://leafpeek.app --join`, and open the printed address in Edge. Steps 1 and 2 work there.
12. **In a window,** and the other shares: the QA plan of "The game's place in a browser's picture".

**With the next release, on a computer without LeafPeek:** the two commands of the README are enough, then step 1.

**Not tested here:** another site or program that tries to get in (tests do this), a Mac, the overlay on another computer than the browser.
