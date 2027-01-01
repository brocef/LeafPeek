# How the official web app is built

This describes the app alone. The library that it uses is described in [LeafPeek's design](../../docs/design.md).

"The spec" in the code's comments is the spec of the work item that built the app's first part: `spec/spec.md` in the folder
`2026-12-20-server-part-2-the-server-s-skeleton` under `docs/work/`. It was written when the app was called the LeafPeek server and its folder was `server/`.
In the files about sharing the game it is the spec of `2026-12-20-server-part-4-sharing-the-game-on-the`.

## Apart from the library

Decided by the owner on 2026-12-22.

- LeafPeek is a general library for developers. This app is LeafPeek's own live site, which others may host or run on their own computer. It is nothing to
  build on.
- **The app uses the library through what the library offers everyone**: the package `@leafpeek/web`. It imports no other file of the repository (`test/plain/imports.test.ts`).
- **The library never uses or names the app's code.** A test of the library fails when it does, and when the root's npm files hold the app.
- **It serves few players.** One modest computer, later with a limit and a queue. What pays off only for many players is left out.

## What it may do

- LeafPeek's rules about the game (section 2 of LeafPeek's design) hold here unchanged.
- It talks to Supabase, to Discord and to players' browsers, and to nothing else. A player's page also talks to LeafPeek's overlay on the player's own computer ("The overlay on the game").
- **It receives no picture of the game, and nothing of what is read,** but the details that a player sends along with a problem, one picture if they add it ("Feedback"), and in a party a name and how many of the quest's items a player holds ("Parties"). The player's own browser reads the window that the player chose.

## The server

- **One program, Postgres, and Supabase for signing in.** Next.js serves the pages and the news, and stands between the page and Supabase.
  Nothing stays open between a page and the server: a page asks, and gets an answer. So the
  app can also run where no standing connection is possible.
- **What Next.js handles badly never reaches it** (`app/only-ours.ts`): requests that would fill the log or keep a connection for ever.
- **A request may bring 100,000 bytes at most, and must say how many it brings.** Any other is answered 404. Since there is a `proxy.ts`, Next.js reads the whole of a body into its memory before
  a route is asked, and writes to the log about one of more than 10 MB. The largest form of ours, that of feedback, has 60,000 bytes, those of a party 2,000; every other one 1,000. One address takes 2,600,000: the picture of a problem.
  On Vercel a body may come without its length, since nothing says whether Vercel hands the length on. `app/form.ts` reads a form only up to its own limit, whatever its length is said to be.

## The pages

Decided by the owner on 2026-12-22: a signed-in player sees LeafPeek's existing web interface, with signing in and a profile added. There is no second design.

- **There is one page, `/`.** The server says who is signed in and draws the side bar. What stands beside it, the script draws.
- **The interface is the library's `App`,** in `app/(player)/Shell.tsx`. Overview, Settings and each plugin's page are the library's.
- **Three pages are our own,** drawn beside the side bar: the profile, to which the player's name at the side bar's foot leads, and the pages for problems and suggestions and about the overlay on the game, by the links below it.
- **What the pages show comes from `app/(player)/sharing.ts`;** see "Sharing the game".

**Which page is shown stands behind `#`** (`app/(player)/pages.ts`), as in the local app: `#/settings`, `#/plugin/<name>`, and `#/profile`, `#/feedback` and `#/overlay`, which are ours.

- A browser never sends that part. So going to a page asks the server for nothing, works while the site cannot be reached, and tells the server nothing.
- **All of the script is loaded with the page,** and no part of it later, so an open page needs none of its old files after an update. `test/plain/imports.test.ts` refuses
  `next/link`, `next/navigation`, `next/dynamic` and `import()` in `app/(player)/` and in every file of ours that `Shell.tsx` takes in, by however many steps.
- Back and Forward need nothing around Next.js, which leaves history entries that it did not write alone. `test/browser/without-server.test.ts` would show a version that does not.
- The old addresses, such as `/settings`, are unknown pages.

**An open page shows the account that this browser is signed in with** (`app/(player)/follow-news.ts`). It goes to `/sign-in` when nobody is signed in any more, or another account. That page
leads on to `/` when somebody is signed in. How the page learns of it stands below, in "The news".

- **The account is named by its id at Supabase,** which opens nothing. The page gets it when it is drawn, and compares it with the one in the news.
- **Both sign-out forms hold it.** When the cookie is another account's, no session ends and no cookie changes, and the browser gets that account's profile.
- **"Sign out everywhere" without a session ends nothing,** since the cookie alone says which account is meant. The sign-in page then says that other devices may still be signed in.
- **Not promised:** a page on another computer may show the account for 5 minutes after "Sign out everywhere", and longer while that computer sleeps. The server refuses what it asks at once.
- **The browser gets the player's name, how they sign in and the account's id and part ("Two tabs", below), and nothing else of the account:** what `Shell` is given is sent to it.

**Around them**

- **Pages outside the interface** (signing in, Supabase being away, an unknown address) are one card, `app/Gate.tsx`. One that is read, as the Privacy Policy and the licences, is wider: `app/TextPage.tsx`.
- **`app/site.css` holds the few styles of our own.** It takes every colour and size from the library's look, which has one theme, dark.

## Sharing the game

Decided by the owner on 2026-12-22: the player's browser reads the game. LeafPeek's reader runs in a worker of the page (`@leafpeek/web/reader`), and the library's share kit opens the browser's chooser.

**The way of the player** is one state, the class `Sharing` in `app/(player)/sharing.ts`, without React. Its texts are in `sharing-words.ts`.

| Where the player is | What stands there |
|---|---|
| Before sharing, and while the reader loads | The card (`ShareCard.tsx`), on each of the library's pages |
| Looking up prices without the game | A short card, above the Market Analyzer's page, and on every other page of the library |
| The check | The card says what LeafPeek sees in the window, and offers Start |
| Reading, and after the share has ended | The strip (`ShareStrip.tsx`), above every page, the profile too |

- **Nothing of a window reaches a plugin or a page before Start.** The reader of a share is made with `checking`, and `Sharing` tells the pages that no game is shared until then. While no window is chosen, the player can have the Market Analyzer show what this browser keeps. That is another reader, which gets no picture. The reader of a share gets the data only after that one has saved and let go.
- **Start is off until a status bar was seen** in this share, and off again when none has been seen for 5 seconds. In the check a value counts only when it is of the newest picture.
- **The reader of a share is made in the press, and the chooser opens in the same moment,** with no wait in between: a browser opens it only within a press. Whoever does not press loads nothing of the reader.
- **"Choose another window" ends the old share only when a new one was chosen,** so closing the chooser changes nothing.
- **"Share again" has no check,** since the plugins run already and keep what they hold.
- **After a failure the next press makes a new reader,** and the window is checked anew.
- **A slow computer is told** in the strip what it misses, for as long as the reader says so. Nothing is stopped.
- **A reader that says nothing for 20 seconds is told too** (`quiet.ts`), and only the player ends it. A plugin that never returns stops the whole reader, and the page cannot tell which one it was. After a sleep of the computer the page waits 3 more seconds first.
  "Start the reader again" ends the old reader and makes a new one, with a window chosen anew, since the old share was handed to the reader that hangs. "Start it without plugins" does the same, and Start then starts no plugin.
  Any of them can be turned off in Settings before "Start the plugins".
- **A closed chooser and a refusal by macOS are the same error for a page.** So on a Mac one text covers both.

**Looking up prices without the game** (since 2027-01-01). "Look up prices without the game" makes a reader with `looking` (the repository's `docs/design.md`, "An app in which a game first has to be shared") and goes to the Market Analyzer's page. Only that plugin runs in it.

- **Only a press begins it,** also after a reload. A player with very many records needs over 800 MB for it, and another tab is kept from the data meanwhile.
- **The stage stays `before`,** so the overlay draws nothing, and nobody asks about a party.
- **"Share the game" from there** makes the reader of the share with `waits` and opens the chooser at once. With the chooser closed only that reader ends. With a window chosen, the one that looks saves, lets go and ends, and then the check begins. For that time `Sharing` has two readers.
- **The last save is asked about** as when the page is left, with "Go on without saving". Nothing ends the reader that looks without a press, as long as it holds something that is not saved: also not when the share ends meanwhile, or its reader fails. The question stays then, and after it comes the first card.
- **Another tab is not spoken of,** though the two readers change places as two tabs do. Only when the share's reader still waits 3 seconds after the one that looked has gone, another tab has the data, and the page says so.
- **The question about damaged or newer data is the same as for a share.** "Try again" opens no chooser then. What the player chose is saved by the reader that looks, so a share after it does not ask again.

**Two tabs.** Only one tab of a browser reads the game for a player. What is read is kept in the browser, and two readers would write over each other's data.

- **The reader's worker holds a lock,** which the library asks the browser for under the name of the player's part (`keep`, the repository's `docs/design.md`, 12.5). It is held until that reader ends, so also after "Stop sharing".
- **Another tab says so, and its button is "Use it here".** `Sharing.watch()` looks when the page is drawn, and again whenever a reader of this browser gets the lock. "Share the game" comes back by itself when the lock is free. It looks once more when the player comes back to the page, and 3 seconds after a reader of its own failed: what another tab said meanwhile can be lost.
- **"Use it here" opens the chooser at once,** since each tab needs a share of its own, and loads a reader meanwhile. The other tab notices nothing before a window was chosen. A closed chooser ends that reader, and so does a share that ends before the reader has the lock: it must not get the data later, without a window.
- **The other tab saves and lets go by itself** (the repository's `docs/design.md`, 12.5), and then says that LeafPeek runs in another tab now. Until that save is confirmed the browser asks before that tab is closed.
- **When it cannot save, it keeps its data, the lock and the last values,** and shows why, with "Try again" and "End it here without saving". It does not know whether the tab that asked is still there, so its words are true in both cases. The tab that asked says after 10 seconds that the other one does not answer. It sends the player there first, and only then says to close it, since closing it loses what could not be saved.
  It goes on by itself once the lock is free.
- **When the tab that asked is gone,** or its share has ended, the one that let go says that LeafPeek does not run there now, beside "Share the game". It says so until it has a reader again.
- **Two presses in the same moment:** the browser gives the lock to one. The other one's reader says so after 5 seconds, and ends with its share. It has loaded nothing until then.
- **The part** (`shared/part.ts`) is a checksum of the player's id at Discord, or of the name where one signs in with a name. A deleted account that is made anew has the same part. The id is taken from the identity that Supabase holds, since the player can change what stands in `user_metadata`.

**What the browser keeps.** The reader saves settings, shop visits and sessions in the browser's database, under the player's part (the repository's `docs/design.md`, 12.5). The site gets nothing of it.

- **Each account of a browser has its own part,** and signing out keeps it. The part never leaves the browser again, and whoever can read it there can read the data too. So it is no secret, and has no key.
- **What is wrong is told** in the card and the strip, in words of `sharing-words.ts`: that a save fails, that it is too much, that nothing is kept. For damaged or newer data the card asks the player, and LeafPeek does not run before the answer. Where the browser has an older copy of which LeafPeek can read every file, the card offers it, and where the second copy did not open, it warns. Each button then has beside it what the player loses by it (since 2027-01-01; the sentences are the library's, `otherCopyWords`).
- **A mark in `localStorage`** (`mark-of-data.ts`) says that something was once kept. When the data are gone and the mark is not, the browser deleted them by itself, and the page says so. It is no cookie, since that would go to the server each time.
  The reader asks for it when the first copy of the data is gone. When the mark is gone too and only the second copy of the data is left, a page of the first version has deleted them, which knew one copy only, and the reader deletes the second one too (`docs/design.md` of LeafPeek, 12.5).
- **After the first save the page asks the browser not to delete it** (`navigator.storage.persist()`). Chrome decides without a question to the player.

**Leaving,** by the button "Sign out", or because the account changed or was signed out elsewhere:

- **At once the pages draw nothing of the game any more.** The reader saves for the last time (`finish()`), and then the page goes. That takes well under a second.
- **After 10 seconds without an answer, or when the save failed,** the page offers "Leave without saving", and after a failure "Try again". Nothing ends a reader without that press. A page that was covered for another account is shown for it, without anything of the game, and a page that asks is not covered (`mustBeSeen` in `sharing.ts`).
  A page that hands over to another tab still draws the last values, so it is covered like any other, also while it asks.
- **The browser asks before the page is closed or loaded again only while something is not kept.** Otherwise that costs seconds, and a question each time teaches players to press it away. The page listens only then, since a listener that always stands keeps browsers
  from storing the page.
- Reading needs neither the server nor the database once the page is open, and it goes on when the site has a new version.

**The log** is saved as a file on the player's computer and sent nowhere. It holds the browser's name, how long the start took, and the reader's last 2,000 lines.

## The overlay on the game

Decided by the owner on 2026-12-23: LeafPeek's overlay, a program on the player's computer (`leafpeek-overlay`, `rust/overlay-program/` in the repository), draws on the game what the page reads. The spec is that of `2026-12-22-the-overlay-beside-the-web-app-on-the` under `docs/work/`.

**The library has the connection** (`@leafpeek/web/overlay`; the messages and the proofs are in the repository's `docs/displays.md`, "The overlay for a page in your browser"). The class `Overlay` in `app/(player)/overlay.ts`, without React, says when it is used.

- **By itself only while the page reads the game,** with the key, and where the browser need not ask the player. Else at the press of "Connect the overlay": with a new code at any time, and by the key only while the page reads. The overlay goes to whoever connected last, and the tab that reads would not get it back.
- **The overlay hears of each new look of the reader at the game, and of nothing else** (`lastLook()` in `sharing.ts`). It takes that as the sign that its drawings hold. `Sharing` tells its listeners much more, also each second that a reader hangs.
- **When the share ends the page says so,** and the drawings go. The connection stays.
- **After another page got the overlay, it comes back with the next share here,** and not by itself. After the first joining this is the usual end: the tab that reads gets the overlay, and the one in which the player joined says that it can be closed.
- **A code never hides a connection that works.** The player can put it away, whether it waits or has failed.
- **It may send a click on a plugin's button, the start and stop of a plugin, and the text size.** The library drops all else.

**The joining code** comes in the address, as `#/overlay/<code>`, once, or the player pastes the address that the overlay printed into the field on the page `#/overlay`.

- **The first script of each page that `app/layout.tsx` draws takes it out** (`app/early.ts`), before the page is drawn. A script of the build would be too late: Next.js reads the address as it starts and writes it back.
- **A code that comes into the address of an open page** is taken by the library's `takeCodes` (`app/overlay-code.ts`), on each of these pages.
- **It lies in the page's memory alone,** until the overlay has taken it.
- **Whoever is not signed in** is sent to the sign-in page, and the browser takes what stands behind `#` along. So the code is taken out there too, and dropped, and the page says to paste the address in the browser that shares the game, or here after signing in. The overlay's code is not used up by that. The page that asks a new account to agree says the same.
  There is no button to join on these pages: tabs of one browser share the sign-in, so this is most likely not the browser that shares.
- **While the sign-in is away** the code is dropped as well, and the page says to paste the address when the site works again (`app/OverlayWaits.tsx`).
- **A browser that cannot share the game** drops it too, and the page names Chrome and Edge.

**The field for the address** (`Address` in `OverlayPage.tsx`, `connectWith` in `overlay.ts`) is for whoever shares the game in another browser than the one that the overlay opens, which is the computer's usual one.

- **It is there whenever this page is not joined** and a new address could help. Its button connects in the same press, so that the browser may ask.
- **Only this site's own address with a code is taken.** Spaces and line breaks are left out, since a narrow window can break the line. All else is refused in the page.
- **The browser alone holds what stands in it,** and it is emptied at the press. React does not know the text, since it would write it into the page's HTML. The field has no name, so no form can send it, and spelling check
  and the memory for forms are off.
- **A short code was decided against:** the overlay sends its proof first, so another program on the computer could try every short code against it.

**The key** (`overlay-key.ts`) lies in `localStorage` as `leafpeek-overlay`.

- It belongs to the browser and not to an account, since the overlay belongs to the computer. Signing out leaves it.
- Beside it stands whether this browser asks before a page reaches the overlay (`asks`). At `http://localhost` it does not, though it says that it would.
- Another tab hears of a new key, or that it was deleted, by the event `storage`.
- "Forget the overlay", on the page about it, takes away the key alone and ends the connection. Deleting the account, one's own data, or all data on `/privacy` takes it away too.

**The page `#/overlay`** says where the overlay is found, how it is started, how it stands with it, and what helps. The texts are in `overlay-words.ts`, and most of what went wrong is told in the library's words.

- **On the official site a double click comes first,** and a line to type second. The program that LeafPeek gives out is built for that site, so on any other the page names the line alone. The line always holds this site's own address, so it is right for every copy of the program.
- **A browser without a key also reads where the download is** and what the system says at the first start. The download is the newest release, and the page names no number.
- **On a Mac it says how to take back the Terminal's permission to record the screen.** LeafPeek up to 0.4.0 needed that, and the overlay does not.
- **The line ends in `--join` as long as this browser has no key,** and from when the overlay has refused the key until it takes one: only then does an overlay that has a key of its own make a new code. `refused` in `overlay.ts` remembers it, since the player closes the overlay in between.
- **It names the program by its place in the overlay's folder,** since a new window does not know `leafpeek-overlay` alone. A test compares the line with the program's own source.
- **The strip has one line,** only while the page reads, when this browser is joined and something is wrong that the player can mend. An overlay that does not run is nothing wrong.

## The pages' policy

**The browser itself holds a page to its own site** (`shared/policy.ts`, the header `Content-Security-Policy`). A script that came in from elsewhere could otherwise send away what is read.

- **Scripts, styles, workers and connections come from the site alone,** but for one address: `ws://127.0.0.1:8773`, where the overlay listens on the player's own computer. No other port and no other address of it is open. Pictures may also stand in the page itself (`data:`).
- **One file may stand in a frame,** the one in which a plugin runs shut in: `frame-src <host>/reader/<version>/plugin-frame.html`, with the version that the page is told to load. A page shows no other frame, and nobody shows ours.
  - **It is not `'self'`:** a frame could then lead itself to any address of the site, with something in it.
  - **What stands behind a `?` does not count for the browser.** So the frame's document could load its own file again with something there, and that request would reach the site. Only the script in that document could do it, which is ours: a plugin runs in a worker, and a worker can lead nothing to another address. `test/browser/plugin-ways-out.test.ts` shows that it is possible.
  - **The host is that of `LEAFPEEK_ADDRESS`,** and never the one that a request names. A site without a reader allows no frame at all.
  - **Every page has it,** since the policy is the same for all of them. It gives nothing to a page that makes no frame.
- **An inline script runs only with the random text of that one answer.** So the policy cannot stand in `next.config.mjs`, and `proxy.ts` puts it on each answer. Next.js writes the text on its own scripts.
- **The page for unknown addresses is drawn for each request,** since one made at the build could not have that text.
- **`npm run dev` also allows `'unsafe-eval'` and inline styles,** which Next.js's development tools need. A build never does.
- **`Permissions-Policy`** (`next.config.mjs`) lets the site alone ask for a window and for programs on the player's computer (`loopback-network`), and nobody for camera, microphone, place or the home network.
- **`Cross-Origin-Opener-Policy: same-origin`** goes with every answer that has the pages' headers. The way over Discord stays in one tab, so it is not touched by that.
- **Not covered by it:** the build's own files, and the reader's, which have a policy of their own ("The reader's files").

## The news

Decided by the owner on 2026-12-23: a page asks the server only when there is a reason. Before that it held a WebSocket, for which a second program ran.

**The news** (`shared/news.ts`) say which account the browser's cookie is of, by its id, or that nobody is signed in, and which version the site has.

- **They are a header, `leafpeek-news`, that any answer can hold.** So each request that a page makes for something else can bring them along.
- **No header means that nothing was learned,** and not that nobody is signed in. So a page stays while Supabase is away, or while the proxy answers for a server that is down.
- **One address answers with the news alone,** `/news` (`app/news/route.ts`).
- **It is a `POST`,** so that a browser names the page that asks in `Origin`, and no cache keeps the answer.
- **Pages of the version before can read them:** a field never changes its meaning, new ones are only added, and a page passes over what it does not know. `test/plain/news.test.ts` holds
  the header word for word. A line may go only two versions after the server stopped sending it.

**When a page asks**

- When it opens.
- When the player comes back to its tab, when the browser is online again, and when another tab was drawn for somebody else.
- Otherwise 5 minutes after the last answer.
- Without news it stays, and asks again after 1 second, then after twice as long each time, up to a minute. After 10 seconds it no longer waits for an answer.
- **A page that stood still for more than 5 minutes** (the browser froze the tab, or the computer slept) is hidden when the player comes back, until that question has ended. By then the browser can be another
  account's.

**Tabs of one browser** (`app/tabs.ts`) tell each other when they open for whom the server drew them, over a `BroadcastChannel`. A tab that hears of somebody else asks the server, since what
another tab says may be old.

**Any answer can bring a new cookie, once an hour** ("Signing in", below). One that comes late does not touch a newer sign-in.

## The reader's files

LeafPeek's reader runs in the player's browser, as a worker. The site gives out its files under `/reader/<version>/<file>`. LeafPeek's own tool `tools/build-reader.mjs` makes them.

- **Up to LeafPeek 0.3 the reader was in Python,** and what it kept in a player's browser is opened as before: the same database, the same files in it, the same number of their form (`KEPT_FORMAT`). `tests/browser/as-python.test.mjs` at the
  repository's root goes on with files that it kept.
- **When the reader breaks** it starts again by itself, up to three times within 5 minutes, and the library shows the player a sentence for 5 minutes ([browser-reader.md](../../docs/browser-reader.md#when-it-breaks)). A report of a problem then names the file and the line of the break (`errorsIn` in `shared/feedback.ts`): only of
  a line that has the exact form, and only for a file in `src/` of one of LeafPeek's own packages. No other word of the line is taken.
- **Both have the same policy.** The browser compiles either program only with `'wasm-unsafe-eval'`, and the program is fetched from its own version's folder. No program is run out of text.
- **An old reader never stands beside a new page:** the page names the version that the server gave it, each version has addresses of its own, and there is no service worker that could keep one.

- **`npm run dev` runs that tool at each start** (`scripts/reader.ts`). **The Docker image holds no reader yet,** so its rules below were tried with made-up files.
- **The server tells the page which version it has** (`LEAFPEEK_READER_VERSION`, set by `scripts/dev.ts`, `container/start.ts` and `scripts/site/deploy.ts`). Without one the card says that no game can be shared there.

- **A version is a folder with plain files in it,** and `worker.js` is the worker. A changed file needs a new version, since a browser keeps every other file for a year.
- **For players the proxy gives them out** (`Caddyfile`), compressed beforehand (`container/compress.mjs`). With `npm run dev` a route does it, from the folder `reader/`. No build holds that route.
- **With `npm run dev` that route also takes in what LeafPeek for development wants saved,** at `/reader/<version>/development-results` (`shared/results.ts`, `shared/keeper.ts`). `app/only-ours.ts` looks at each request before a byte of its body is read: it has to come from this computer, by the
  app's own address, from our own page, with the secret of this run, and with a length of at most 60 MB; one is saved at a time and one waits. The program `leafpeek-keeper` of the repository saves it, and ends with the site. Every request that was let in gets an answer. A browser sends one again by
  itself when its connection ends without one, so each has a name, and one of a name that was done gets the answer of then.
- **The rules stand twice,** in the `Caddyfile` and in `shared/reader-files.ts`. `test/container/compose.test.ts` asks both for the same addresses and compares the answers.

**On Vercel there is no Caddy**

- **The files lie in `public/reader/`** of the clone that `npm run site` builds, and Vercel gives them out. No program of ours runs for them.
- **Their headers are rules of `next.config.mjs`,** made by `rulesFor` in `shared/reader-files.ts`: one for each file by its name. A rule for the whole folder would also let a browser keep a 404 for a year.
- The host in the policy is that of `LEAFPEEK_ADDRESS` at the build, which fails without it.
- **`proxy.ts` refuses the odd addresses.** Only an address with the exact form of a file passes it by. Next.js itself sends an address with a slash too much on to the one without it.
- `test/two-builds/site.test.ts` compares such a build with `shared/reader-files.ts`.

**What the worker may do**

- Its policy lets it load and run its own version's files, and nothing else: no page, no session, no other version, no other site and no WebSocket.
- **The policy comes with `worker.js`,** so the browser asks for that file each time. The same holds for `plugin-frame.html`. A tighter policy then reaches it without a new version. No other file may be started as a worker.
- **`plugin-frame.html` has another policy in the place of that one** (`policyOf` in `shared/reader-files.ts`, and the `Caddyfile`): it runs the script that stands in it and what it is handed as text, and connects to nothing. With both policies its script would not run. [How a plugin is shut in](../../docs/browser-reader.md#how-a-plugin-is-shut-in) says the rest.
  - **The checksum of its script stands in the file and not in our header.** Caddy cannot work one out, and its volume can hold two versions with different ones. The browser holds to both, so no other script runs there.
  - **`test/browser/plugin-ways-out.test.ts`** has a hostile plugin try every known way out on a signed-in player's page, and makes the policies too open on purpose, to show that it would notice.
- **An address with `%2f` or `%5c` in it is refused on the whole site.** Caddy reads `%2f` as a slash and the browser's policy does not, so the worker could else reach `/sign-out`.
- Under `/reader/`, all that is not exactly the address of a file gets a 404 that no browser keeps, and never reaches Next.js.

**The image takes the files from a build stage of its own,** `reader` in the `Dockerfile`, which is empty so far. Without a version the app runs, and gives out no reader.

## The volume with the reader's files

An open page needs the files of its own version, also after an update. So a Docker volume keeps the files of **the two versions that started last**. The server writes to it, and the proxy
can only read it.

**Each start of the server** (`container/reader.ts`), before a page is given out:

1. It takes the volume's lock, and waits at most a minute for it.
2. It puts each file of its own version that is missing or differs into its place, by renaming. Whoever reads gets the old file or the new one, and never none.
   Each file is written through to the disk before it is renamed.
3. It changes the database.
4. It notes in the file `.started` that its version has started, and only then removes the versions that the file does not name.

**Why it is so**

- **A start can end at any step.** The next one puts right what is left. Tests end one at each step, by force, while a program reads the files.
- **An update that fails at the database never counts as started,** and removes nothing.
- **"Newest" means started last,** since an operator can go back. The time of a folder cannot say it: repairing a file changes that.
- **The lock is not in Postgres,** since a lost connection would free it while the start goes on. Node has no lock for files, so it is the one that SQLite, a part of Node, takes on an empty
  file. The system frees it when the program ends in any way. The volume must be on the computer's own disk, as Compose makes it.
- **The server's user has a fixed number,** 10001. With another one, a later image could not write to the volume.
- **A file is on the disk before it has its name,** since a browser keeps a file for a year. Else a power cut could leave a damaged one, which the proxy gives out until the next start.
- **The disk needs room for three versions,** and for one more while an update that failed at the database is still there. When it is full, the start ends with a sentence that says what to do.
- **A start that finds no room leaves none of its files behind.** Postgres is usually on the same disk, and going back needs room too. It removes the version that it brought and, when `.started`
  names two, every other one that is not named there. When `.started` names fewer, a version that was there before stays, since an open page may use it.

## Signing in

Decided by the owner on 2026-12-23: Supabase signs players in. The more that Supabase and Vercel do, the better; a part of our own stays only where it prevents a real harm.

- **With Discord, through [Supabase Auth](https://supabase.com/docs/guides/auth).** The official site uses the one that Supabase runs. In Docker, with `npm run dev` and in the tests the same
  program runs beside Postgres ([`supabase/auth`](https://github.com/supabase/auth)). So nobody needs an account at Supabase for a copy.
- **Only the server talks to it,** in `shared/sign-in.ts`, the one file that imports Supabase's packages. No page loads its library or gets a key.
- **Of a player Supabase keeps** the Discord id, the name and the picture's address, twice, and for each signed-in browser when its sign-in was last renewed and, on the official site, from which internet address. Signing out deletes that. A sign-in that is broken off after Discord leaves a row with Discord's passes
  for a day or somewhat longer. No table of ours holds a player. `test/database/kept.test.ts` has the whole list.
- **No e-mail address:** the server sets what Discord is asked for to `identify`. Supabase must allow players without an address, and "Confirm email" must stay on: else whoever types another player's
  address at Discord gets into that account, if it has one stored.
- **A sign-in lasts until signing out, or for 400 days.** Its pass, a signed text that names the player, counts for an hour. `proxy.ts` runs before our pages and addresses, renews the pass when it runs out, and sets
  the new cookie.
- **Every request asks Supabase who is signed in,** since a pass alone does not tell that its sign-in has ended. So an ended one, or a deleted account, is refused at once.
- **A failure of Supabase means "away", and never "nobody".** Pages then say that the sign-in is not answering, and nobody is signed out. "Sign out" works all the same in this browser.
- **Only a refusal that is about the player means "nobody",** by its code (`ENDED` in `shared/sign-in.ts`). Any other counts as a failure, as when our key is wrong or there were too many questions. The library
  alone would remove the cookies then, and so sign out everybody whose pass has run out.
- **A question to Supabase may take 10 seconds, and all of them for one request 15.** `proxy.ts` tells the page behind it in a header when that time is over.
- **Each sign-in has cookies with names of its own** (`shared/names-of-cookies.ts`), made of a random text, and the cookie `-now1` says which sign-in counts. An answer sets and clears cookies by their names as soon as it arrives. So a late renewal, sign-out or deletion of the
  player before touches only what counts no more.
    - **Only the end of a sign-in writes `-now1`, as the first of its cookies,** and nothing clears or renews it: such an answer could be the late one. So it stays after signing out, and runs out 400 days after signing in, which is the longest that browsers keep a cookie.
    - **Whatever counts no more is cleared** with the next answer. A sign-in of which only some pieces have arrived is cleared by nobody.
    - **The cookies of an attempt** (`…-code-verifier`) are cleared only by the end of a sign-in that went well. So after "Cancel" at Discord they stay, for up to 400 days. Their names are the same for every attempt.
    - **Without `-now1` the name from before counts,** so nobody was signed out by the change.
    - **The number in the names is raised before the site goes forward again after it went back** to a version that does not know them (`docs/official-site.md`).
    - **The end of an earlier sign-in that arrives late still counts,** since it is a new sign-in too.
- **The cookies** begin with `__Host-leafpeek`, which keeps out those of neighbouring hosts, and no script can read them. A script on our page could else take the sign-in away with it.
- **The player's address goes along to Supabase** in a header, on the official site alone. Else all players would share the limits of our server's address.
- **Outside Supabase's cloud the server takes `/auth/v1` off each address,** which their gateway does there.
- **Supabase's library writes into the log by itself** when a sign-in has ended or a cookie is none: an error with its stack. It holds nothing of a player.

## Deleting an account

`POST /delete-account` (`app/delete-account/route.ts`, `deleteAccount` in `shared/sign-in.ts`). The profile has the button, and another one for the data in this browser alone (`deleting.ts`, a state without React; `YourData.tsx`).

- **Whose account it is, Supabase says, and never the page.** The app asks who the cookies are of, and deletes that account with its own key. A player's pass opens no such address at Supabase.
- **The form names the account that the page shows,** which can only stop a deletion. When the browser's cookie is another account's by now, both stay, and the answer is 409.
- **Only a POST from our own pages counts,** as for signing out. No link and no other site can delete anything.
- **204 means that the account is gone,** also when it was gone before: an answer can get lost, and the player presses again. Only a pass that had run out before a press whose answer was lost cannot be told from a sign-in that has ended: 401. **401** means that nobody is signed in, and **503** that nobody can say. With 401 and 409 this press deleted nothing. With 503 and 409 the sign-in's cookies stay, so that the next press can find out. `proxy.ts` may renew them, and clears those of earlier sign-ins.
- **Everything that names a player must hang on the account,** so that it goes with it. `test/database/delete-account.test.ts` looks for the player in every table of both databases afterwards. The note of a sign-in that was broken off is the one exception.

**On the page:**

- **The account goes first, and nothing in this browser is touched before the 204.** Whoever closes the tab in between finds the data still there, and `/privacy` has a button that deletes them, also signed out.
- **Then the other tabs hear that nobody is signed in, the page's reader ends without a save, and the data go, then the mark** (`delete-part.ts`). A reader that stood in line for the data can get them just then and make a new, empty database. So the page deletes twice, half a second apart.
- **No lock is needed:** a reader lets its database go as soon as somebody deletes it, and writes nothing back. A tab that hangs keeps it. After 10 seconds the page says so, and it goes on waiting. It goes by the clock and not by the browser's `blocked` event, which nobody promises for a worker that hangs.
- **Any other answer than 204, 401 and 409, or none within 30 seconds, means that nobody knows.** The page says that and nothing else, and deletes nothing here. It stops following the news, which would send it to the sign-in page in the middle. If it turns out later that nobody is signed in, the sign-in page says that it could not be found out.
- **When the browser refuses,** the page says what is gone and what is not, tries again, or goes on without.
- **The page that asks to agree deletes an account too** ("Agreeing to the terms"), and touches nothing in this browser, since it needs no script. The sign-in page then names the button on `/privacy`.
- **`/privacy` deletes the data of every player of this browser** (`DataHere.tsx`), and cannot say whose they are. That gives nobody a new power: the browser's own settings do the same.

## Feedback

What a player reports or suggests. The page is `app/(player)/Feedback.tsx` with `send-feedback.ts`, the addresses are in `app/feedback/`, the rules for both sides in `shared/feedback.ts`.

- **The details of a problem are built from a list of known fields,** and nothing is searched for names: a name that LeafPeek misread could not be found. Whatever is not on the list is not taken: no text of the log, no sentence of a plugin, nothing of a shop. Whether the character's name was read goes along, and never the name.
- **The server runs the same function over what arrives** and saves only its result, since anybody can send anything.
- **The page shows the details before they go,** and sends exactly those. They are taken when the page is opened, and not again while the player writes.
- **The page makes the id.** The same words of the same kind keep it until the server has confirmed them, whatever the details are by then. So a second press after a lost answer saves nothing twice. A page that is loaded anew has forgotten it.
- **Limits:** 5 in 24 hours for an account and 200 for the site, counted behind a lock of Postgres's own (`shared/feedback-store.ts`).
- **The table has no check on a player's text.** Postgres would write a row that it refuses into its log, so all of it is looked at before.
- **The profile's list waits for a button,** since going to a page asks the server for nothing.
- **Whoever runs the site reads it by a command** (`npm run site -- feedback`), which shows a player's text as text only.
- **Whoever runs the site is told in a Discord channel of their own** that something new has come (`shared/feedback-telling.ts`), when `LEAFPEEK_DISCORD_WEBHOOK` holds the address of that channel's webhook: an address that takes messages for this one channel. Without the setting nothing is sent.
  - **The message holds numbers and fixed words alone:** how many problems and ideas came since the last one. The question to the database asks for nothing else of a report, so nothing of a player can get into the message or the log.
  - **Sending a report has no part in it.** `/health` answers first, and then looks whether there is news. At the official site Vercel asks for it once an hour, so the message comes within about an hour and a quarter.
  - **At most one message in 40 minutes,** and none for 6 hours after one that failed, since Discord asks not to go on calling a webhook that is gone. A process asks the database at most once a minute.
  - **The table `feedback_telling` has one row:** when the last message was begun, and up to when all is told. Whoever begins one notes it in the same statement that finds the news, so of several calls at once one sends.
  - **A report counts once it is a minute old,** so that one which is just being saved is not passed over.
  - **Told is only what Discord confirms.** When its answer is lost, the same news can come twice. The operator's command says for a day that the last message was not confirmed.
  - **Why not another way:** mail needs an account at one more company. A webhook of Supabase's would hand on the player's words. Vercel tells of its own events only. The operator's computer sleeps at times, and nobody would notice.
- **An AI assistant from Anthropic may read problems** (decided by the owner, 2026-12-24), at the official site only. Ideas were no part of that decision, so the Privacy Policy leaves them out. The form says so beside a problem, and the Privacy Policy says what it gets.
- **Whether it may read this one stands in the details, as `ai_may_read`.** The page adds it when its form has said so. A date could not tell: a tab opened before the Privacy Policy changed still shows the old form, and sends without it.
  The command says it of each, and `feedback for-assistant` lists no other.
- **A problem can bring one picture of the game** (`app/(player)/report-picture.ts`, `ReportPicture.tsx`). The library's reader takes it, only of a window that is shared alone, and covers all that LeafPeek does not know to be harmless (LeafPeek's `docs/design.md`, 12.5).
  - **The player sees what would be sent,** can add one frame out of the rest of the picture, and cover what they like. The file is made of the very pixels that the page shows. While the player chooses the frame they see more than would be sent, so the report waits until they have.
  - **"Look for names yourself" stands at every frame,** since a shop that LeafPeek does not find can lie there.
  - **The report's details are taken again at the picture's moment,** so that both say the same.
  - **It lies in the page's memory alone,** and is gone when the player goes to another page of the site. Delay and sound are remembered in `localStorage`, for each player, and go with their data.
  - **It goes after its report, in a request of its own,** so a picture that fails never costs the report. Account and report stand in two headers and not in the address, which would go into the logs. When no answer comes, the page can send it again for the same report; whoever leaves it out then has it deleted, since it can have been saved.
  - **Whose report it is, and whether it may have a picture,** is asked of the database before the file is unpacked.
  - **A file is read before it is kept** (`shared/png.ts`): a PNG as a canvas writes it, unpacked no further than its size says. Only its header, its pixels and its end are written anew, so no text or second picture goes along.
  - **The table `feedback_pictures`** (`shared/picture-store.ts`) holds the pictures. A report takes one, within an hour, and no other after that was deleted: `feedback.had_picture` remembers it. It goes with its report and so with the account, by Postgres itself. It also goes when the report becomes `done` or `declined`, in the same transaction, and 25 days after it came: the Privacy Policy promises 28 at the most, so nothing is late when the looks fail for two days.
  - **`/health` looks for old ones.** Docker asks it all the time, and Vercel once an hour (`vercel.json`). Anybody may ask it, and it can delete nothing before its day.
  - **Limits:** 3 pictures of an account and 100 MB for the site, kept at a time, counted behind the same lock as the reports.
  - **A picture goes by its report's mark** `ai_may_read`: the operator's command gives no path of any other unless a person says that they look themselves.

## Parties

Up to 4 players see how many of a party quest's items each of them holds. The page's state is `app/(player)/party.ts`, with `Party.tsx` and `party-words.ts`; the addresses are in `app/party/`, the rules for both sides in `shared/party.ts`, and the tables' questions in `shared/party-store.ts`.

- **Nothing that was read is sent before a press.** The page asks once at Start whether the account is in a party, with the account's number alone. "Make a party" and "Join" send the name in the field and the three numbers, and both say so above them.
- **The server takes each field by name** and refuses a form with anything else in its numbers. It looks at everything before the database is asked, which would write a row that it refuses into its log.
- **The site draws no member itself.** It hands the party to Party Quester (`reader.hand`), which draws it on its page and on the game. The name is cleaned on the server, and once more in the plugin.
- **The code opens the party, so it is told once:** to whoever makes it. Whoever joins has typed it. No other answer holds it, so a page that is loaded anew does not know it, nor one to which that answer got lost. The page then says whom to ask, or, when nobody else is in the party, to make a new one. It stands in a form and never in an address, which would go into the logs.
- **A wrong code, a party that is over and a closed one are answered alike,** so guessing teaches nothing.
- **What has ended counts as gone at once,** since each question looks at the times itself. The rows go at the next making or joining, and by `/health`. That is done before the work and committed by itself: two who each cleaned the party that the other joins would else wait for each other. That one deletes pictures and parties each by itself, so that one that fails leaves the other done.
- **A party goes with its last member,** by a trigger in Postgres. At Supabase the sign-in program deletes accounts, and no code of ours runs then. The trigger locks the party first, so two who leave at the same moment do not leave it behind.
- **Joining locks the party before it counts the members,** and both parties of whoever changes, always in the same order.
- **Two tabs of one player are kept apart by a lock on the account's number** and not by one on the row in `players`, which the app's user may not lock at Supabase.
- **Signing out leaves on the server,** and each "Stop sharing" on LeafPeek's page by the page, also before Start. When the database or the sign-in does not answer, the player stays in until 15 silent minutes are over. A share that ends by itself, or by the browser's own button, does not leave: the page is silent then, and after 15 minutes the player is out. "Choose another window", and LeafPeek going on in another tab, do not leave either.
- **The player's page says when it is drawn whether there is a party** (`partyEndsIn`), so that a page that is loaded anew offers at once to leave it. That is one question to our database and no request of a party. The page waits 1.5 seconds for it at most.
- **Whoever has never heard of a party is told of no failure of one:** neither that the site's budget is used up, nor that leaving failed when they press "Stop sharing" before Start.
- **After 15 minutes without a word to the site the page says itself that the player is out,** also when it was refused (403, 429) and asks no more.
- **The looks at the game are the page's clock,** since browsers slow the timers of a page behind the game.

**The budget** is 100,000 requests in 30 days for all, 1,000 a day for an account. Vercel's free plan pauses the whole site past a limit, so this feature must stop before it does.

- **One statement checks and counts,** for the account and for the site. Of many at the same moment it lets no more through than are left. The count stays when the request is then refused for what stands in it. Not counted is what is refused before it is looked at (403, 409, 413, 415), and "Leave" of an account that has still to agree to the terms, of which no row may stay.
- **What an account sends beyond its day is not counted,** else one account could close the feature for all. When the site has none left, the account's own count still goes up by one.
- **From 90,000 on no party is made,** so that those going on can end. "Leave" is never refused. No other address looks at the budget.
- **A request gives up after 1.5 seconds,** the renewal of the sign-in in `proxy.ts` included, since a run costs memory for as long as it waits. Postgres gets the same limit for every question, the counting one too, so that none goes on and holds the process's only connection. A renewal that is cut off is made up for by the next request.
- **After a 429 the page asks nothing until a press.** After a failure it waits 15, 30, then 60 seconds.

## The Privacy Policy

- **`/privacy` asks nothing but the settings:** neither Supabase nor who is signed in, and `proxy.ts` renews no sign-in for it. So it opens while Supabase is away, and sets no cookie.
- **There are two texts:** that of the official site (`app/privacy/official.tsx`), chosen by its address alone, and a short one (`Copy.tsx` there) for a copy that somebody else runs, whose logs and backups we do not know.
- **Whoever gets something new to read is named there first,** and what was sent before stays under the words of its time: see `ai_may_read` under "Feedback".
- **It says nothing of agreeing to the terms while nobody is asked,** and a test holds it to that. [official-site.md](official-site.md), "Asking players to agree", says what number 1 must add.
- **Whom to write to is a setting,** `LEAFPEEK_CONTACT`. The official site is not brought online without it. The repository never holds that address.
- **It must be true for the code that it goes online with.** Tests fail when something more is kept, and name the Privacy Policy: `test/plain/kept.test.ts` for the browser's storage and cookies, and `test/database/kept.test.ts` for our own
  tables and for what Supabase's program keeps. No test sees what Vercel and Supabase write into their logs. That was taken from their documentation and Supabase's source on 2026-12-23.
- Every page outside the interface links to it, the sign-in page with a sentence, before anything is sent to Discord.

## The Terms of Service

Decided by the owner on 2026-12-26: the official site is for people, by hand in a browser. It is no place for bots, scraping or other programs; whoever wants to build on LeafPeek runs a server of their own.

- **`/terms` is made like the Privacy Policy:** it asks nothing but the settings, `proxy.ts` renews no sign-in for it, and the site's address alone chooses between two texts. On a copy it says that whoever runs it sets the rules.
- **Each official text is one file,** `app/terms/official.tsx` and `app/privacy/official.tsx`, with its day at the top. From number 1 on each version gets a file of its own ("Agreeing to the terms", below). `app/Agreement.tsx` draws both: what stands above, a list of the parts with a link to each, and the
  parts. The part that stands third is at `#section-3`. A table in such a text is its `Table`, whose rows become blocks in a narrow window.
- **It must be true for how the site is run.** The limit on how often an address may ask is the firewall's, and holds for the reader's files alone, so the page says "for some of what this site gives out". Addresses are blocked and accounts closed by hand ([official-site.md](official-site.md), "When somebody breaks the terms").
- **Where it is linked:** the sign-in page names it before the button, and so do the foot of every other page in `app/Gate.tsx`, the profile and the Privacy Policy.
- **It is called "Terms of Service", and the other text "Privacy Policy", everywhere,** also on a copy (`test/plain/titles.test.ts`).

## Agreeing to the terms

Asked for by the owner on 2026-12-26: whoever makes an account at the official site agrees to the Terms of Service before they get anything of it. **It is off** until the texts are approved and a time is set ([official-site.md](official-site.md), "Asking players to agree"). The spec is that of
`2026-12-26-the-official-site-asks-new-accounts-to-agree-to-the-terms-and-to-read-the-privacy-notice` under `docs/work/`.

**Who is asked** (`shared/agreement-store.ts`), looked at in this order:

1. The site is the official one, and `LEAFPEEK_AGREEMENT_SINCE` holds a time.
2. The account was made at that time or later. A time before the first account asks everybody.
3. It has no row in the table `agreements`. Only this needs our database, so an older account never waits for it.

**The page** (`app/AgreementPage.tsx`) is drawn at `/` in the place of the interface, and needs no script. We cannot ask earlier, since nobody knows that somebody is new before Discord has sent them back.

- **Until there is a row,** `/feedback` and `/feedback/picture` answer 403 (`fromPlayer` in `app/feedback/answer.ts`). What was sent before can still be seen, and its picture deleted.
- **Both boxes are `required`,** so the browser itself points at a missing tick and the other one stays. The server looks too. It does not draw a box ticked after a refusal: the address alone would say so, and a link could then tick it for somebody.
- **No clock deletes an account without an answer.** Two reviews showed that this could reach players. It stays, can use nothing, and is asked at its next visit.
- **When our database is away,** whoever is to be asked gets the page for "Supabase is away".

**What the two buttons lead to** (`app/agreement/answers.ts`). The first row that fits counts, and only "none of these" stores or deletes.

| What happened | "Continue" | "No, delete my account" |
|---|---|---|
| Another origin, or none | 403 | 403 |
| An earlier press deleted the account | the sign-in page | the sign-in page: it is deleted |
| Nobody is signed in | the sign-in page | the sign-in page: this press deleted nothing |
| Supabase is away | not known whether the answer was saved | this press deleted nothing |
| Another account is signed in here | its page | its page |
| The account is not to be asked, which needs no database | LeafPeek | LeafPeek |
| Our database is away | not known whether the answer was saved | not deleted |
| The account has a row | LeafPeek | LeafPeek |
| A box is missing, and the browser let it pass | which one | the box must be ticked first |
| A number is not the current one | the text has changed | – |
| None of these | stores one row, and opens LeafPeek | deletes, and says so on the sign-in page |
| Supabase does not answer the deletion itself | – | not known whether it is deleted |

- **"No" does not delete an account that has agreed,** and one that has sent something only with a tick for that. Both are looked at inside `deleteAccount`, between learning whose account it is and deleting it. Two tabs can still cross: if a player presses "No" in one and "Continue" in another at the same moment, the account can be deleted although it has just agreed, with a report that it sent in between. It takes a "No" of their own, so this is accepted.
- **It looks for an earlier deletion before it asks our database,** since "was not deleted" could else be false.
- **"We do not know whether your account is deleted" goes along to the sign-in page,** where the player lands if it is.

**A number stands for exact words** (`shared/agreement.ts`). The table holds only numbers, so what they stand for must never change once somebody can have agreed to it.

- **Number 0 is the makers' own wording.** It may change freely, and `npm run site -- deploy` asks nobody to agree to it. The lawyer's texts are number 1.
- **Each text from 1 on has a file of its own,** `app/terms/versions/1.tsx` and `app/privacy/versions/1.tsx`, named in `versions.ts` beside that folder. It stays when a newer one follows, and shares no words with another file.
- **Each has a checksum,** over the number, the words of its box and all that is read, without how it looks (`test/checksum.ts`). `npm test` works it out again and names the right one. Until a number is online with the agreement on, its words may change, and the checksum with them.
- **The numbers of sections are written as words.** The checksum refuses `<ol>`, which would draw them where nothing counts them.
- **Somebody can change a text and its checksum in one commit.** Whoever reviews a change of `shared/agreement.ts` looks for that.

**The table `agreements`** holds the account, both numbers and the time. The number of the Privacy Policy says that it was ticked as read, and is no consent. The first answer of an account stays as it is.

**Not yet:** asking again after a change of a text. Any row lets an account in, so that has to be built before the first change that matters (`2026-12-26-the-official-site-asks-everybody-again-after-a-change-of-its-terms-or-privacy-policy-that-matters`).

## What programs are told

Decided by the owner on 2026-12-26: AI agents get to know the same thing on every page. Programs may read the two agreements, so that people who use an agent learn the rules from it, and nothing else.

- **At the end of every page of the official site** stands a small text for AI agents and other programs (`app/ForPrograms.tsx`, drawn by `app/layout.tsx`). It is in the server's HTML and in the text of the page, since tools often drop comments and `<meta>`.
- **It is hidden from nobody.** Hidden text (`aria-hidden`, `display: none`, or moved out of sight) would be lost to some agents, and could look like a trick to people. It is the page's `<footer>`, which a screen reader reaches last and can pass over.
  In the player's interface it lies below everything else. A short page does not scroll for it.
- **It says what the terms say and gives no other instructions.**
- **`/llms.txt`** says the same as plain text, with links to both agreements. It is a place where some agents look.
- **`/robots.txt`** lets crawlers read `/terms`, `/privacy`, `/llms.txt` and itself, and nothing else. `$` ends each address, since `Allow` matches by the beginning. The text of both agreements is whole in the server's HTML, so a crawler needs no script and no style.
- **All of it is a request, and no barrier.** The one thing that holds a program off is the limit on requests for the reader's files ([official-site.md](official-site.md), "Limits on requests"). Vercel's Bot Protection only writes down what it sees, and stops nobody (since 2026-12-23).
- **A copy has none of it,** since its rules are not ours to set: no text at the end, and `/llms.txt` and `/robots.txt` answer 404.
- **Both files are routes and no files in `public/`,** so they know whose site it is, and have the headers and the policy of every other address.
- **`npm run site -- deploy` asks the new version for `/terms` and both files,** and stops when one is wrong. Of an agreement it reads no words, only two marks in the HTML: the text's number, and the link to whom to write to.

## The licences

- **`/licences` says what the site gives out that others made.** As the Privacy Policy, it asks nobody anything, and `proxy.ts` renews no sign-in for it. `/privacy` and the profile lead to it.
- **What a licence asks to be shown stands on the page itself:** the credit to OSMS Data Explorer, and that the game's names are Nexon's.
- **The list of the reader's parts is asked for by the page's script** (`app/licences/Parts.tsx`), from `packages.json` beside the very files that the site gives out. So it cannot name another version. The texts are in
  `licences.txt` there, which LeafPeek's tool makes ([browser-reader.md](../../docs/browser-reader.md)). When the list does not come, the two links stand there alone; without a reader the whole passage is left out.
- **The programs in the pages' own scripts** are in `app/licences/web.ts` with their texts, since the build takes the notices out: React, Next.js, and what Next.js adds, also in its file for older browsers. They were found by a
  build with `productionBrowserSourceMaps`, which names the packages behind each script.
- **`test/plain/licences.test.ts` compares** those texts with the installed packages, and FFmpeg's facts with the reader's list. It also fails when Next.js's file for older browsers is another one than was looked at, and says where its versions
  stand. **It does not see a new package in the other scripts.** Whoever takes a new version of Next.js, or a new package for the pages, builds once with those source maps and looks.

## Signing in with a name alone

Decided by the owner on 2026-12-22: only in local development, and off by default, so that nobody needs an application at Discord to try the app.
There is no password, so it must never be on for a real site.

**What keeps it off**

- **Its setting, `LEAFPEEK_NAME_SIGN_IN=yes`, stops every program** unless `npm run dev` started it, it is not production mode, and the app's address, its
  database and the sign-in program are on `localhost`. It is never ignored without a word.
- **How a program knows that `npm run dev` started it** (`shared/development.ts`): `scripts/dev.ts` answers on a port of this computer with a random text
  of this one run, and each program asks at its start. A value kept in a settings file names a run that is over. Only a value copied from a run that is
  going on, on the same computer, would pass.
- **A build is always production mode:** `next build` writes that into the code. The route's file ends in `.dev.ts`, which `next.config.mjs` takes for a route only
  in development with the setting on, so no build holds it.
- **Compose stops** when `.env.production.local` or the environment holds the setting, and gives it to no container.

**While it is on**

- Next.js listens on `localhost`, and ends connections from elsewhere (`app/only-ours.ts`).
- Another web site in the same browser meets the check of `Origin` at every `POST` and at the WebSocket of Next.js's development tools, and the check of `Host` at every request. The second is against a
  site that has its own name lead to this computer.
- **Never forward this port or put a tunnel in front of it.** Whoever asks without a browser writes any `Origin`, and what is forwarded comes from this computer. So a plain forward of
  the port, and a proxy that writes `Host` anew, let strangers sign in as anybody.
- Requests with a header that tunnels and proxies add, such as `X-Forwarded-For`, are answered as an unknown page. That refuses many of them, but no plain forward
  and no proxy that adds nothing.
- It does not protect against other programs or people on the same computer.

**The accounts**

- **A name account is one of e-mail and password** at the sign-in program, both made up by the server: `<name>@name.invalid` and the same password for all. A Discord account has no address, so neither is
  ever taken for the other.
- With the setting off, only players who came by Discord count, as the sign-in program itself notes it. Sign-in by e-mail is switched off there too, but with `npm run dev`.
- A name is 1 to 20 of the letters a to z, digits, `-` and `_`; capitals become small letters. No other alphabet is let in, so no two names look alike.
- Supabase's own sign-in for guests does not fit: it makes a new account each time.

## Settings files

Decided by the owner on 2026-12-22.

| File | In Git | What it holds |
|---|---|---|
| `.env.development`, `.env.production` | yes | what is the same for everybody, and never a secret |
| `.env.development.local`, `.env.production.local` | no, ignored | this computer's own values and secrets |
| `.env.site.local` | no, ignored | what `npm run site` needs ("The official site"). Only who runs that site has it |

- **`.env.example`, also tracked, lists every setting:** what it is for, how to get a value, who uses it and in which file it belongs. It is a list to read; no program
  reads it, and nobody copies it. The patterns in `settings/` are kept apart from it, so that each shows only what a person must fill in.
- **development is `npm run dev`, production is Docker.** The environment wins over both files, and the local file over the tracked one.
  In Docker, the two secrets and Discord's two values may come from the local file alone.
- **An empty setting counts as missing.** It never hides a value of the tracked file.
- **The local files are made from patterns** in `settings/`, by `npm run settings`, `npm run library` or `npm run dev`, and for Docker, where nobody needs Node, by a `cp -n` in
  the README. None of these touches a file that is there.
- **Next.js reads the files too**, by rules of its own and at each change. `scripts/dev.ts` puts every setting into the environment first, also the empty ones, which Next.js then
  leaves alone. So Next.js and the migration have the same values, and a change counts from the next start.
  A `$` in a value is refused, since Next.js would put other text in its place.
- **No settings file gets into the image** (`Dockerfile.dockerignore`), so Next.js finds none there.
- A plain `.env` or `.env.local` is not used. `npm run dev` stops when one is there, and says where its content belongs. Compose reads a plain `.env` by
  itself and takes it for the environment, so an old secret there would win over a new one. It cannot tell the two apart, so `compose.yaml` stops when a secret or one of Discord's
  values comes from either.

**How Compose gets two files.** `compose.yaml` holds nothing but the app's file, `compose.app.yaml`, and the names of both settings files (`include` with `env_file`).

- So the README's commands need no option, and none can be forgotten: a missing file, or an empty secret, ends the start with its name.
- `--env-file` twice would stand in every command. `COMPOSE_ENV_FILES` would have to be set again in each new terminal.
- A service's own `env_file` reaches only the container, and not what Compose fills in: the proxy's domain, the network, the database's address.

## The database

- The files in `database/migrations/` are applied in order, all in one transaction. Next.js starts only when the database is not behind the number it expects.
- **A migration leaves the version before it working.** At the official site the database changes first and the site moves a minute later, and a way back to the version before needs no way back of the
  database. So a migration may add, and a column or a table goes only in a version after the last one that uses it. `migrate()` itself refuses a database that is ahead, so in Docker an older version
  still stops at its start.
- The files are numbered 1, 2, 3 and so on with no gap, which a test checks: a number left out and merged later would never be applied. A file is
  never edited once it is merged.
- **Supabase's sign-in program makes its own tables,** in the schema `auth`. Of these only the id of a player, `auth.users.id`, is promised to stay, so a table of ours may point to that alone.
- **Only `players` points there,** and every table with something of a player points to `players`, with `on delete cascade`: so a deleted account takes all of it along. At Supabase the app's user may point to nothing in `auth`. So there the operator makes `players` once in the SQL Editor (`npm run site -- players`), and the migration looks whether it is right.
- A backup holds that schema too. Without it the same player would get a new id.
- **Each new table gets row level security in the file that makes it,** with no policy and no grant. Supabase has a web access of its own to every table in the schema `public`, and it must give nothing of
  ours. The app owns its tables, and an owner is not held back. `test/database/supabase-postgres.test.ts` fails for a table without it.
- **A program ends when the database is behind its number, and not when the database does not answer** (`instrumentation.ts`). Else every page would fail while only the database is away.

## The container

- **Four containers, started by Compose:** the proxy (Caddy), which also gives out the reader's files; the server (Next.js); Supabase's sign-in program; and the database of both (Postgres).
- **Before them, a fifth looks at the settings and ends** (`container/settings.ts`), also at those of the sign-in program. Postgres keeps the password it is first started with, so a bad one must
  be refused before the database is made.
- **Caddy's rules are inside the proxy's image**, and Caddy looks at them during the build. So every start with `--build` brings in changed rules, and rules
  that Caddy refuses stop an update while the site still runs.
- **Only the proxy's ports 80 and 443 are open to the outside.** It holds the certificate, and gives all but the reader's files to Next.js.
- **Of the sign-in program one address is open to the outside,** `/auth/v1/callback`, to which Discord sends a player back. The proxy answers every other one under `/auth/` with 404.
- **Two networks.** The proxy shares one with the server and the sign-in program. These two share the other with the database, and it has no way out. The proxy cannot reach the database.
- **`LEAFPEEK_SECRET` signs the passes** of the sign-in program. The app itself gets the database's password, and a key with which it deletes accounts: `container/start.ts` makes that out of `LEAFPEEK_SECRET`, and Next.js's
  own environment holds the key alone. In the log of the sign-in program a deletion that fails inside it names the account's id.
- **Its database user is `postgres`,** as at Supabase, since the program's own steps ask for that. `database/sign-in-program.sql` prepares a new database for it.
- **The proxy has a fixed address**, 172.31.250.2, so that the app will know whose word about a player's address to take. No part reads it yet. A person whose
  computer uses these addresses for something else changes them with `LEAFPEEK_NETWORK`.
- **Caddy writes no player's address and nothing Discord sent into its log.** By itself it would, for each request that fails.
- **`container/start.ts`** puts the reader's files into their volume, brings the database to this version's number and then runs Next.js. When that ends, the container
  starts again. If it has not stopped after 7 seconds it is ended by force: it would wait for each request, and one can
  take 15 seconds while the sign-in program is away.
- **All containers stop within 10 seconds.** So the proxy and the server stop side by side, and `compose.app.yaml` names the time each one has.
- **The server's image** holds the built app and the packages it runs on: no test, no setting, no secret. Only root can change its files. The server runs as a user of its own, `leafpeek-app`, and
  another user in the container cannot read its settings.

## The official site

It runs at Vercel and Supabase, and none of the containers is there. [official-site.md](official-site.md) says how it is set up and how a new version comes. This section says why it is so.

**Built on the operator's computer, and sent ready-made** (`scripts/site/deploy.ts`)

- What was looked at is what goes up, byte for byte. Vercel gets none of our source, and need not know of the library outside the app's folder.
- **The build is made in a fresh clone of a commit on `main`.** Vercel's build program puts every file whose name begins with `.env` into the result, and a clone holds none of this computer's own.
- **The result is looked at before it is sent,** also the files outside its folder that it only names: no settings file of this computer, and no program part made for a Mac. `sharp`, Next.js's program for resizing pictures, is such a part. The app does not use it, so the clone loses it before the build.

**The database is reached through Supabase's pooler,** a program that lends out its connections (`shared/database.ts`)

- The app knows it by its name, `….pooler.supabase.com`, and needs no setting for it.
- **A process has one connection, and closes it after each use.** Vercel can freeze a process, which would later ask over a connection that has died.
- **The certificate must be signed by Supabase's own root,** which stands in `shared/supabase-root.ts`, since no system knows it. It ends in April 2031.
- **Time limits belong to the database's user,** since a pooler keeps no setting of a connection. A migration takes them off for itself, and uses port 5432, where it has a connection to itself.

**The app has a user of its own there,** `leafpeek_app` (`scripts/site/user.ts`)

- It owns our tables, and cannot read players' sign-ins or make users.
- The same user changes the tables. A second one would protect little: whoever has the app's rights can read and delete every row anyway.
- The text that makes it holds only a checksum of its password, since Supabase keeps what is run in its SQL Editor.

**The domain moves last**

- Until then a failure leaves the domain at the version before. A migration that went through stays, though, and that version may not work with it.
- **Whether strangers get in is asked before the database is touched,** and again after the switch. Vercel's own sign-in stands before each version's own address, and before the domain too while `LEAFPEEK_SITE_CLOSED` is not `no`. A switch at Vercel could take it away.
- After each migration `scripts/site/closed.ts` looks in the real database for a table that is open to Supabase's web access. One stops the command.
- After the switch, ending the command undoes nothing. So it says that the new version is live, and prints the line that goes back.

**The limits on requests are rules of Vercel's firewall** (`scripts/site/firewall.ts`; [official-site.md](official-site.md) says how they are set)

- They are there so that one visitor cannot use up what is meant for all.
- **They are not in our code,** since Vercel gives the reader's files out with no program of ours. They stay from one version to the next, and change without a new one.
- The repository has them word for word. The command compares Vercel's with these, and tests hold them against the requests of our pages and of the command.
- One that is missing does not stop a new version, since the version is not to blame.

**Secrets**

- `prepare` gives them to Vercel through standard input. They stand in no argument, where other programs of the computer could read them, and in no output.
- What `vercel` answers can hold secrets too. So the command shows nothing of such an answer, not even when it cannot be read.

## New versions

**An open page says when the site has another version than the page itself,** and goes on. It never loads itself anew.

- **The version** (`shared/version.ts`) is 12 characters of a checksum over the script and styles that a browser gets, the pages' headers, and the reader's version and
  policy. `container/start.ts` works it out and gives it to Next.js, and for the official site `scripts/site/deploy.ts`. With `npm run dev` it is `development`.
- So building the same source again announces nothing. Neither does a text that only the server draws, such as that of the sign-in page.
- **The news tell it** with each answer.

**For the person who hosts the app**

- **The app never asks for one by itself.** That would tell GitHub of everybody who hosts it. A person who hosts it hears from GitHub, by e-mail or feed.
- **An update makes a backup first**, and all migrations of an update are one step: all of them or none.
- **Going back** puts the backup in the place of the database in one step, and signs everybody out: else a sign-in that was ended after the backup would be good
  again. A backup that is not whole is refused, and so is one of which only a part reached the database.
- **We hear of new versions from GitHub's Dependabot**, once a week; see [development.md](development.md).

## Not yet

- A limit on requests in Docker, so such a copy must not be open to the internet.
- The reader in the Docker image.
- What the browser keeps on another computer, as a file, or removed by a button.
- Help with a slow computer, and with a reader that says nothing.

## What reviews changed

- **Agreeing to the terms (2026-12-26).** Four reviews of the spec found that deleting accounts without an answer after some days could reach players, that one press could take a player's reports along, that "was not deleted" could be false after an earlier press, and that a later time in the setting would let accounts slip through.

- **The overlay on the game (2026-12-25).** Building it showed that a code taken out of the address by the page's own script came back: Next.js had read the address before. Hence the first script of each page. Two reviews of the code then found that a tab that did not read could take the overlay from the one that did, and that the tab in which a player joined ended with the wrong advice.

- **Telling whoever runs the site (2026-12-24).** The review of the spec found that Discord takes the message only when it says that it is JSON, and that every test could have passed without that. So the tests' server refuses anything else too. It also
  found that the command would have gone on naming a failure that nobody can do anything about any more.
- **The official site (2026-12-23).** The reviews found that strangers were asked for only after the database had been changed, that a failure after the switch was told as if the site were as before, and that `prepare`
  went on without Supabase's key.
- **Supabase in place of Better Auth (2026-12-23).** The owner decided that as much as possible is done by Vercel and Supabase. The reviews of the spec found that Supabase asks Discord for the
  e-mail address and keeps it, that with "Confirm email" off a stranger gets into an account by typing its address, and that all players would share the limits of our server's address.

- **The reader's files (2026-12-22).** The reviews of the spec found that a changed policy would not reach a browser for a year, that an encoded slash passes both the policy and a rule for
  `/reader/` alone, and that a lock in Postgres lets two starts work on the volume at once.
- **The volume (2026-12-23).** The review of the code found that a full disk stayed full after the start that failed, and that a power cut could leave a damaged file that browsers then keep.

- **Pages behind `#` (2026-12-22).** The reviews of the spec found that a page can stay open under the name of one account while the browser's cookie is another's, and then renews and signs out
  that one. Hence the mark of the account.

- **The interface (2026-12-22).** Its tests found two more ways for a stranger to fill the log, by about 3.5 KB a request: a name in the address that is no text, and a made-up
  `next-router-state-tree`, the header in which a page says what it shows already. `app/only-ours.ts` now refuses both. For the second it asks a function of Next.js's own.

- **The first part (2026-12-22).** A review asked for sign-in code of our own in place of Better Auth; the owner chose Better Auth.
- Another found that a connection listening for Postgres's notices can hang without a sign, so the program that held the WebSockets asked every 2 seconds instead. It is gone since 2026-12-23.
- A security review found that Better Auth reads a cookie's name more loosely than a browser does, so a neighbouring host could sign a visitor in to its
  own account. The app now picks its cookies out itself.
- An attacker's reading found that Next.js writes a stranger's words into the log, which the app now prevents.
- The review of the code found that a migration merged late would be skipped without a word; hence the test of the files' numbers.
- **The container (2026-12-22).** The tests of going back found that a backup cut off after its rows was put back without its keys and rules, and called good.
  The block now looks for the line that ends every whole backup.
- **The review of the container (2026-12-22)** found that an update of Caddy's rules alone had no effect, that a bad first password stayed in the database, and
  that a clone which only its owner can read gave an image that could not start. Its suspicion was right that a going back whose terminal is closed midway
  kept half a backup.
