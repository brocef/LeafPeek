# Round 1: the official web app shows LeafPeek's existing web interface after signing in

Branch `site-shell`, worktree `.claude/worktrees/site-shell`.

## What was done

1. **The library** (`web/library/`): the connection's state `not_shared`, with a sentence on each page and the app's `howToShare`; a page of the app's own (`route={null}` with
   children); a given foot stands while connecting too; `Brand` is exported.
2. **The local app** was built again. Its pictures before and after are the same, byte for byte: four pages, at 1280 and 700 pixels.
3. **The interface** (`official-web-app/app/(player)/`): one layout with `App`, a connection that says nothing is shared, and five pages, each of which asks who is signed in.
4. **The profile**, with how the player signed in. A sign-out that fails now leads there and not to `/`.
5. **Signing in, the refusals, the database being away and an unknown address** stand in one card in the same look.
6. **`app/only-ours.ts`** refuses two more requests; see below.
7. **Records:** new `official-web-app/plugin-pages` and `official-web-app/profile`, both Partial; changed `official-web-app/sign-in`. Its gap about the real Discord is gone, since the
   owner signed in with it on 2026-12-22.
8. **Documents:** the app's README and `docs/design.md`; `docs/displays.md` and `docs/design.md` of the library.

## Tests

- Root: `npm test` 564 and 6 passed, with the type check; `npm run check:next` passed.
- The app: `npm test` 168 passed, with the type check; `npm run test:full` 350 and 19 passed; `npm run test:container` 48 passed.
- `test_built_app`, `test_web_library`, `test_official_web_app_apart`: 28 passed. `check-rules`: nothing found. `tcw validate`: 0 errors.

**Broken once, and a test failed each time:** the pages not asking who is signed in; the player's ids given to the browser; `Live` left out; each of the two new refusals; the sign-in card
at a fixed width and without its focus ring. The library's new tests were seen failing before the code was there.

## What the plan and the spec got wrong

- **They said that `app/only-ours.ts` stays as it is.** A page with a name in its address made Next.js write its error, 3.5 KB, into the log for an address such as `/plugins/%E0`.
  Any stranger could do that. Looking further showed the same with a made-up `next-router-state-tree` header, which was possible before this item too. Both now get 404.
  The second check uses a file inside Next.js that it offers to nobody. The version is written exactly, and a test fails if the check stops working.
- `npm run dev` puts the sign of Next.js's development tools at the bottom left, over the player's name. It now stands at the bottom right.

## Not done

- Nobody has tried it with a real Discord account, a screen reader, or a browser other than Chromium.
- Going from page to page asks the server each time, so on a slow line the page changes late.
