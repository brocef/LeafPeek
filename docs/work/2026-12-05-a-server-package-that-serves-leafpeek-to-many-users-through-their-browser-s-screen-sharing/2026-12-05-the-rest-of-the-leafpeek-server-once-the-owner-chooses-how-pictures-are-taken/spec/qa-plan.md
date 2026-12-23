QA plan
This replaces the QA plan of 2026-12-22.

For the project owner: the Windows PC with the game, an ordinary laptop, a Discord account. Until the site runs on a server, "the second browser" is a second profile of Chrome or Edge on the same PC, signed in with the same name: the system on your own computer answers no other computer.

**Stop 1: after child 9, with the system on your own computer.** There is no overlay and no Development plugin in the page yet.

1. **Start and play.** Run the one command, share the game, look at the check, press Start. Play 15 minutes with shops and descriptions. The values are right and the game does not stutter. Save the log.
2. **Come back.** Close the browser, open it, share again. Settings and shops are there.
3. **Two tabs, and an ordinary laptop.** The second tab offers "Use it here". Start the system on a laptop too, play a few minutes there, and save its log.

**Stop 2: after child 10**

4. **The overlay.** Connect it, allow the page, and play with the browser behind the game. Hide a group: the web page still shows it. File a report.
5. **Privacy Mode.** Visit a shop in it: the second browser does not get the visit. Refresh the page: it is still on. Turn it off: the page says what it will send, and the visit is there when you go to the second browser, about a minute after you closed the shop. With isolation nothing earlier shows, and the page says why; and 5 minutes after you stop the session is gone. Share again within the 5 minutes once, and reload once.
6. **Two browsers.** Play in one, then in the other. Both show the same shops, sessions and settings. Delete a session in one: it is gone when you go to the other. Sign out everywhere: the other leaves when you go to it, and within 5 minutes if you do not.

**Before the site opens**

7. **Your data.** Save them to a file, delete a session, and bring them back: the page asks before it sends, and the session is there again. Delete them in this browser, then delete the account: signing in makes an empty one.
8. **The notice.** Read it as a player would.
9. **The official site.** Bring it up with the command, take a new version while a page is open, and go back. Look at the overview and make a backup. Then do step 6 with two real computers, also both at the same time.
10. **Host it yourself.** Follow the README with Docker on another computer.

**After the opening**

11. **Your own plugin.** Load the example's folder, change a text, see the change.

Not tested by hand: attacks, crashes, two hours of reading.
