QA plan

**You need:** Chrome (once also Edge), the game, and the site started with `npm run dev` in `official-web-app/`, signed in with any name.

1. **Come back after a reload.** Share the game, change a setting, look at a shop, start a session. Wait 15 seconds and reload: the browser does not ask. Share again: the setting and the shop are there, and the session waits for "Resume".
2. **Come back after closing.** Close the whole browser during a share, open it, sign in, share: the same.
3. **Sign out during a share.** The profile says that reading ends and that the data stay. Sign in with the same name: they are there. Sign in with another name: nothing of the first shows.
4. **Play an hour with many shops.** The game and the page stay as quick as before.
5. **Cleared by hand.** In the browser's settings, delete the data of `localhost`, and sign in again: LeafPeek begins with nothing.

**Known:** a second tab only says that LeafPeek runs elsewhere, until the rest of the item on two tabs. What is kept stays in this one browser.

**Not tested here:** a full disk, a killed browser in the middle of a save, damaged files, a newer format (tests do these), and a power cut (nobody has tried it).
