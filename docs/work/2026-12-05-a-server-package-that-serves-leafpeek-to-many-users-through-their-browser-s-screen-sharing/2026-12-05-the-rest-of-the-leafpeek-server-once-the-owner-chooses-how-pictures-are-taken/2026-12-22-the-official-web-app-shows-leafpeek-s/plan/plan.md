# Plan: the official web app shows LeafPeek's existing web interface after signing in

Each step begins with its tests, seen failing. Numbers in brackets are the spec's criteria.

1. **The library's state and own page.** `web/library/src/connection/connection.ts`, `src/pages/App.tsx`, `src/pages/NotShared.tsx` (new), `src/pages/Sidebar.tsx`,
   `src/pages/sentence.ts`, `src/index.ts`. Tests: `test/pages/not-shared.test.tsx` and `test/pages/own-content.test.tsx` (both new), `test/server-render.test.tsx`. [1, 2, 3, 12]
2. **The local app's built files**, with `npm run build:app`, committed alone. Pictures of the local app before and after. [3]
3. **Who is signed in, and how.** `official-web-app/shared/sign-in.ts` (`by` in `Player`; where a failed sign-out leads), `app/player.ts` (new). [6]
4. **The interface.** `app/(player)/layout.tsx`, `Shell.tsx`, `not-shared.ts`, `routes.ts`, `page.tsx`, `settings/page.tsx`, `settings/[owner]/page.tsx`, `plugins/[name]/page.tsx`,
   `profile/page.tsx` (all new); `app/page.tsx` goes; `next.config.mjs` (the development tools' sign leaves the corner where the name stands);
   `app/only-ours.ts` (added while building: a name in an address, and Next.js's own header, that it cannot read).
   Tests: `test/plain/routes.test.ts` and `test/database/pages.test.ts` (new); `sign-out`, `sign-in`, `database-away`, `attack` and `name-sign-in` in `test/database/`, `test/container/app.ts`. [4, 5, 6, 8, 11]
5. **The pages outside it.** `app/Gate.tsx`, `app/Problem.tsx`, `app/not-found.tsx`, `app/site.css` (new), `app/layout.tsx`, `app/sign-in/page.tsx`, `app/sign-in/ByName.tsx`. [9]
6. **In the browser.** `test/browser/pages.test.ts`, `test/browser/dev.test.ts`: going about, reload, Back, the keyboard, the widths, and an ended session on each page. [5, 7, 10]
7. **Look at it.** Pictures of every page beside the local app's, and mend what looks wrong.

## Documentation Sync

- `docs/displays.md` (how an app of one's own uses `App`), `docs/design.md` (12.5).
- `official-web-app/README.md`, its `docs/design.md`.
- The records: `official-web-app/plugin-pages`, `official-web-app/profile`, `official-web-app/sign-in`.
- **Release note:** none. The app and the library are not released, and the local app is unchanged.

## Verification

Whether it looks right is judged from the pictures, and by the owner.
