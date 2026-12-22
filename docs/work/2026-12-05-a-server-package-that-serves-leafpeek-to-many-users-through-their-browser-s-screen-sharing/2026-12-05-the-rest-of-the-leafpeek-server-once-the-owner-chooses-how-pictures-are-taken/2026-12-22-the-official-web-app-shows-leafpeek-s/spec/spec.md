# Spec: the official web app shows LeafPeek's existing web interface after signing in

"The app" is `official-web-app/`, "the library" is `web/library/`.

## Capability changes

- **New:** `official-web-app/plugin-pages` (Partial: the interface stands, nothing can be shared yet) and `official-web-app/profile`.
- **Changed:** `official-web-app/sign-in`. Signing out is on the profile page, and signed-in players now see something.

## Problem

- After signing in, a player sees a plain page with a name and two buttons (`official-web-app/app/page.tsx`). The owner wants LeafPeek's own web interface there.
- The library's `App` cannot stand there yet. While its connection holds no view it draws only the brand, the connection line and a banner, and no page
  (`web/library/src/pages/App.tsx`, the first `return`). It has no sentence for "all is well, but no game is shared".
- `App` draws only the library's three kinds of page, so an app has no place for a page of its own.

## Goals

- One interface: the same `App` as the local app, with the player's name in the side bar and a profile page.
- The sign-in page, the refusals and "the database is away" in the same look.
- What the library gains is general: any developer's app that lets people share a game can use it.

## Non-goals

- Sharing the game, a real connection, plugins that run, kept settings (parts 4 and 8).
- A picture of the player, and deleting the account.
- A light theme. LeafPeek's look has one theme, dark (`docs/look.md`), so the pages are the same in a browser set to light.
- Windows narrower than 700 pixels for the interface, as for the local app (`docs/design.md`, 12.5). The sign-in page works in any width.

## Design

### 1. The library: "no game is shared" is a state of the connection

- `ConnectionState` gets `"not_shared"`: the connection works, and there is no view because no game is shared. Nobody who uses `PollingConnection` meets it.
- `App` then draws the whole side bar and the page asked for. The connection line says "No game is shared", in the neutral tone, with no banner.
- Overview, Settings and any plugin's address each say in a sentence what they show while a game is shared. A plugin's name from the address is not repeated: it
  would let a link put words on the page.
- `App` takes `howToShare`, which the app may give: how a game is shared there. It stands under those sentences.

**Why not an empty view:** `App` would then say "Waiting for the first picture", list every panel as "not in the picture", and offer settings that nobody takes.
All of that is untrue. **Why a state and not a property of `App`:** only the connection knows when a share begins, so a real one changes the page by itself.

### 2. The library: a page of the app's own

- `App`'s `route` may be `null`. It then draws its `children` as the page, beside the side bar, with no entry marked. This works in every state of the
  connection, also while it is lost.
- The link to it goes into the foot, which `App` takes already. A foot that was given now stands also while the connection is being made.
- `Brand` is exported, for pages outside `App`.

### 3. The app's pages

| Address | What it shows |
|---|---|
| `/`, `/settings`, `/settings/<owner>`, `/plugins/<name>` | the library's page |
| `/profile` | the name, how the player signed in, "Sign out", "Sign out everywhere" with its explanation |
| `/sign-in` | what it does now, in the look |
| anything else | "There is no such page", answered with 404 |

- The first two rows share one layout, which holds `App`, its connection and `Live`. So they stay while the player goes from page to page.
- **Every page asks who is signed in, by itself.** Next.js does not draw a layout again when a player goes to another page, so a layout alone would not notice.
- The profile is drawn on the server. The browser gets the player's name and how they signed in, and neither the session's nor the account's id.
- When a sign-out fails, the player is led to `/profile?problem=still_signed_in`, where the buttons are. Before, it was `/`.
- While the database is away, all these pages show the sentence and "Try again", with no name and no interface around them.

## Acceptance criteria

1. In `App` with the state `not_shared`: the side bar holds the brand, "No game is shared", Overview, Plugins, Settings and the foot; there is no banner; each of the
   three kinds of page has its heading and sentence and `howToShare`; a name in the route is not on the page.
2. In `App` with `route` null, `children` are the page in each of the five states and with no view.
3. The library's other tests pass unchanged, and pictures of the local app before and after are the same.
4. In the app, signed in: `/` shows the interface with the player's name as a link to `/profile`.
5. `/`, `/settings`, `/settings/core`, `/plugins/anything` and `/profile` are answered with 200 to a signed-in player and 307 to `/sign-in` otherwise. The same holds for the
   requests that Next.js makes when a player goes to a page. Going there by click, reload and Back shows the same page.
6. `/profile` has the name, "Discord" or "A name, for local use", and both forms as before.
7. Ending a session takes every one of these pages to `/sign-in` within 5 seconds.
8. No answer to a page holds the session's id, its token or the account's id.
9. The sentences of `shared/problems.ts`, and that for a wrong name, stand in the look, each announced as an alert.
10. At 700 pixels no page scrolls sideways; the sign-in page not at 360 either. Every page can be used with the keyboard alone.
11. The headers and the check of `Origin` are unchanged, and their tests pass. No package is added.
    Changed while building: `app/only-ours.ts` refuses two more requests that would fill the log, a name in the address that is no text and a made-up `next-router-state-tree`.
12. No file of the library names the app, accounts or signing in.

## Risks

- **A page that forgets to ask who is signed in** would show itself to anybody. One test asks every page, and a list of all pages must be whole.
- **Every click on a page asks the server.** On a slow line the page changes late. The library's own pages could later change without asking.

## QA plan

Needs `npm run dev` with signing in by name (README, "Without Docker, for developers").

1. Open the app. The sign-in page is dark, with LeafPeek's mark. Sign in with a name.
2. You are in the interface you know from `leafpeek run`. The side bar says "No game is shared", and your name stands at its foot.
3. Press Overview and Settings, then the browser's Back button and reload. Each time the right page is there.
4. Press your name. The profile says your name and how you signed in.
5. Open the app in a second tab, and press "Sign out everywhere" in the first. Both go to the sign-in page within 5 seconds.
6. If Discord is set up: sign in with it. The profile says "Discord".

**Not tested by hand:** the database being away, which programs test.
