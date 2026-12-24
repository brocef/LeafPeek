# Implement round 4: mends after the review of the page's end

Branch `overlay-page`, on 2026-12-24, on top of `1d176d80`. Not merged. Nothing was run on Windows. `leafpeek/host/page_link.py` is unchanged.

## What was mended

| | Before | Now |
|---|---|---|
| 1 | A newer link of the page ended the older, working one as soon as it connected | The older one works on until the newer one has joined, and is ended then. With a wrong code the player loses nothing |
| 2 | After the player had taken the permission back, looks brought up the browser's question every 5 seconds | A look connects only where the browser says "granted", or said "prompt" while the page was connected. Else `why` is `ask` |
| 3 | A program that took the connection and never opened it held the page at "connecting" for minutes | It is given up after 5 seconds, which count from the player's Allow where the browser had to ask |
| 4 | In the document's example a code replaced the joined link, and a key saved by another tab was not taken up | A code changes nothing until the player presses, and the key is taken up by the event `storage` |
| 5 | The comment said that nobody reads the code from the address | It says what the browser still tells the page's own scripts |
| 6 | `end()` in a listener at "connecting" did not keep the link from connecting | Nothing is connected then. A second `connect()` in such a listener makes no second connection either |
| 7 | A test was missing for other words than `joined`, and the browser test gave `reached` itself | Both are tested; the browser test's page uses what it kept |

## Autonomous decisions

- **Which link gives way is decided by the player's presses,** not by which was made first: a code that waits for its press must outlive a key link that joins meanwhile.
- **A look never takes the overlay from another link of the same page,** and does not connect while the player connects another one.
- **`reached` is measured at each connection,** before the key is handed over, so that a page can keep both together. It can become false again.

## Open

- **A browser that asks and does not know the permission `loopback-network`** always counts as "prompt". Once a page was connected there, a look could bring the question up.
- **Where the browser says "prompt" and asks nobody** (a page at `http://localhost`), the 5 seconds count from the opened connection, since the page cannot tell this from an open question. A program that never opens it still holds the page there.
- **For step 5:** the site keeps `reached` beside the key after each change, and gives its looks to the link that waits for a press too, as the document's example does.
