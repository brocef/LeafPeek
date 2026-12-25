## New

- LeafPeek's web site can now show LeafPeek on top of the game. Install LeafPeek on the same computer and run `leafpeek overlay --page https://leafpeek.app`. Your browser opens the site: press **Connect the overlay**, and allow it
  when the browser asks. This is needed once. From then on, share the game on the site and run that line, in any order.
- What the overlay draws goes from your browser to the overlay on your computer, and not over the internet. It needs Chrome or Edge, and was not tried with the running game yet.
- The site has a page about it, **Overlay on the game**, at the foot of the side bar. It shows the line to start the overlay, and says what helps when the two do not find each other. **Forget the overlay** there ends it for this browser.
- For developers of web pages: a page of your own can do the same with `@leafpeek/web/overlay` (docs/displays.md).

## Changed

- LeafPeek's web site: deleting your data in this browser also deletes the key by which the browser and the overlay know each other. Join them again afterwards, with `--join` at the end of the line.
