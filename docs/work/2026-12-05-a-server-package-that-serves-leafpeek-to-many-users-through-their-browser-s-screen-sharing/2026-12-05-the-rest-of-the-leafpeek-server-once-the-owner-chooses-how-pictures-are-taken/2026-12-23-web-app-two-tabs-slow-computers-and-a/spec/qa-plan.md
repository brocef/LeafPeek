QA plan

**You need:** Chrome (once also Edge), the game, an ordinary laptop, and the site started with `npm run dev` in `official-web-app/`, signed in with any name.

1. **A second tab.** While one tab reads the game, open the site in another. It says that LeafPeek runs in another tab, with "Use it here".
2. **Bring it over.** Change a setting in the first tab, press "Use it here" in the second and choose the game's window. The second reads, with the changed setting. The first says that LeafPeek runs elsewhere.
3. **Change your mind.** Press "Use it here" and close the window chooser: the other tab reads on.
4. **Close the first tab** while the second shows its sentence: "Share the game" is offered there by itself.
5. **An ordinary laptop.** Share the game there for a few minutes. If it is slow, the page says what can be missed. Save the log.
6. **After sleep.** Let the computer sleep for a few minutes during a share, and wake it. The page does not claim that the reader is stuck.

**Not tested here:** a plugin that hangs, a tab that does not answer, two presses in the same moment (tests do these). If the page ever says that LeafPeek has not answered, press "Save the log" and hand the file on.
