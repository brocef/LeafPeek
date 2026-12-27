# Official web app: connect the overlay for the first time from the tab that already shares the game, and keep the connection through a sign-in

The owner, on 2026-12-26, after trying the overlay beside leafpeek.app for the first time: "You should be able to connect the overlay after sharing your screen". The Windows session, who passed it on, reads it so: somebody who already shares the game on the site can connect the overlay from that tab, also the first time.

**Today**

- Once the two know each other, the tab that shares connects by itself, in either order.
- The first time, that tab's Overlay page has no button, only the line that starts the overlay. Joining happens in another tab, which the overlay opens with a one-time code.
- If nobody is signed in there, the code is dropped, and the page asks to open the printed address again after signing in (`official-web-app/app/OverlayWaits.tsx`). That needs the terminal in sight, and the code to be less than 10 minutes old.

**What should change**

1. In the tab that shares, the Overlay page offers a way to join for the first time.
2. The code outlives a sign-in in the same browser, or the page says much more plainly what to do.

**What must stay:** only the player's own page can draw on the game, only the player's own overlay learns what the page reads, the player presses a button first, and the code stands in no log and never reaches the site's server.

**To settle in the spec:** whether the tab that the overlay opens can pass the joining to the tab that shares, or the player types a short code that the overlay shows on the game. A short code is easier to guess than today's 32 random bytes, so it needs its own limits.

## Origin

The first try of 0.2.0's overlay with the real site, on Windows with Chrome. The first start did not connect. The likely cause, not proved, is that nobody was signed in on the page that it opened. The second start connected after 6 seconds, and the owner said that it works.

## References

- leafpeek.work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-05-the-rest-of-the-leafpeek-server-once-the-owner-chooses-how-pictures-are-taken/2026-12-22-the-overlay-beside-the-web-app-on-the: how the two are joined today, and why (section 3 of its spec)
- `leafpeek/host/page_link.py`: a person reviews each change to it before it is merged (design section 2)
