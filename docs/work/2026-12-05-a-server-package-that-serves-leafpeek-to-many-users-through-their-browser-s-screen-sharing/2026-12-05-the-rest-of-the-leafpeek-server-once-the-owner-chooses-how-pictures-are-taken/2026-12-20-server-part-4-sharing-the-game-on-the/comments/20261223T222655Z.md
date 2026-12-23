QA plan

**You need:** Chrome (once also Edge), the game, and the repository. Start the site with `npm run dev` in `official-web-app/` as its README says ("Without Docker, for developers"), and sign in with any name.

1. **Share and start.** Press "Share the game" and choose the game's window. The page stays in front and shows your level, your map and the interface's size. Press Start. Overview, Settings and each plugin's page work.
2. **Play** for 15 minutes with a shop and a few descriptions. The values are right, and the game does not stutter.
3. **Behind another tab** for 10 minutes. Then press "Save the log" and hand the file on: it shows the speed.
4. **A wrong window.** Share again after a reload, and choose another program. Start stays off, and after 5 seconds the page says what to do. "Choose another window" leads to the game.
5. **Nothing chosen.** Close the chooser. The page says that no window was shared.
6. **Normal size.** With the interface at normal size, the page says what cannot be read, and how to get double size.
7. **The end.** Press "Stop sharing", once on the page and once in the browser's own bar. The values stay. "Share again" goes on without a check, with the same session.
8. **Leave.** Reload during a share: the browser asks first. Sign out during a share: the profile says that reading ends.
9. **Another browser.** Safari or Firefox says that Chrome or Edge is needed.

**Known:** nothing is kept after a reload. **Not tested here:** the overlay, two tabs, a slow computer, the site in Docker, which has no reader yet.
