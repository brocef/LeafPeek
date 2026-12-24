QA plan

For the project owner: the official site, two browsers (a second profile will do), a Discord account, and the game or any window for step 3.

1. **Delete the account.** Sign in in both browsers. In the first, open Profile and press "Delete my account". Read the question: does it say all that you want to know? Press "Keep my account": nothing happens. Press again, and "Delete everything". The sign-in page says that it is done. At Supabase, under Authentication > Users, the account is gone.
2. **The other browser.** Go back to its tab: it leads to the sign-in page. On the privacy page it says that data are still kept there. Delete them.
3. **While the game is read.** Sign in anew: your account number is another one. Share the game, change a setting, and delete the data in this browser. LeafPeek stops, and you are signed out. Sign in again: the setting is as at the beginning.
4. **Two tabs.** Share the game in one, delete the account in the other. The first leads to the sign-in page by itself and asks nothing.
5. **Signed out.** Share the game a little, sign out, open the privacy page from the sign-in page: it names the data of one player. Delete them.

Not tested by hand: Supabase being away in the middle, attacks, a reader that is stuck, Docker.
