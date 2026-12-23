QA plan

**You need:** the app on your own computer with `npm run dev` and signing in by name (`official-web-app/README.md`, "Without Docker, for developers"). For step 5 also Docker ("Run it on your own
computer") and an application at Discord. Nothing of the game is needed.

1. **Pages change at once.** Sign in. Press Overview, Settings and your name. Each page is there without a wait, and the address changes only behind the `#`. Use Back, Forward and reload: the
   right page is there each time.
2. **Pages change without the site.** Stop `npm run dev` with Ctrl+C and leave the page open. Press all pages again, and Back: they still open. Do not reload; the browser would then say that it
   cannot reach the site. Start `npm run dev` again: within a minute the page is loaded once by itself, shows the same page as before, and does not ask you to sign in. (Only Next.js's development
   tools load it. On the real site it stays as it is, which a test checks.)
3. **Signing out.** Open the app in a second tab. Press "Sign out" in the first. Both are at the sign-in page within 5 seconds.
4. **An old address.** Open `http://localhost:3000/settings`. It says "There is no such page", with a link to LeafPeek.
5. **A new version.** With the app in Docker and a page open, change a word that the page shows, such as "Signed in as" in `official-web-app/app/(player)/Shell.tsx`, and run the README's command of
   step 6 again. Within a minute the open page says "A new version of LeafPeek is ready. Reload when it suits you.", and does not reload by itself. Go to other pages: the sentence stays. Reload: it
   is gone, and your word is there. Put the word back afterwards.

**Not tested by hand,** since programs test it: the reader's files and their headers (there is no real reader yet), two versions that start at once, a start that is cut off, a full disk, going back
to an older version, and another account in the same browser.
