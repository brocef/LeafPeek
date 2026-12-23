QA plan

There is no product change: LeafPeek's pages and commands stay as they were. `leafpeek browser-share` still shares as before.

**You need:** Chrome, the game, and the plain page `web/library/try/share.html`. `docs/displays.md` ("Choosing the game's window in a page of your own") says how to open it. It sends and keeps nothing.

1. **Choose the window.** Press "Choose a window". The chooser opens with windows first and offers no sound. Choose the game's window. The page stays in front, and shows the kind `window` and the picture's size.
2. **Another size.** Make the game's window larger, then drag it to a screen of another kind. The size follows, with no new share. On a Retina screen the scale says 2, on another 1.
3. **Every way to end.** Share anew each time, then: the page's "Stop"; the browser's "Stop sharing"; close the game. Each time the page and the reader both say that it ended.
4. **Sleep.** Share, let the computer sleep for a minute, wake it. Either pictures go on, or both say that it ended.
5. **No choice.** Close the chooser. The page says that nothing was shared.
6. **A screen, a tab.** Choose each. The page says `monitor` and `browser`.
7. **Behind the game.** Share, and play for five minutes with the page hidden. Come back: the count went on.
8. **On Windows:** steps 1 to 3, in a window and in full screen. Note the picture's size beside the game's own: nobody has seen the title bar there yet.
9. **Safari or Firefox:** the page says what the browser lacks, and opens no chooser.

**Not tested:** reading the game, and the official web app, which does not use the kit yet.
