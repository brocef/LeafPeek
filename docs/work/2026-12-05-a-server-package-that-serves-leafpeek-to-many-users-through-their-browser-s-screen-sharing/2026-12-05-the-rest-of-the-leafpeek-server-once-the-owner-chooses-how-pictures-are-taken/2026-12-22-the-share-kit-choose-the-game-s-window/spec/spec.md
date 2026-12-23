# Spec: the share kit

The library's code that opens the browser's window chooser and hands the pictures of the chosen window to a worker. Child 6 of the parent; its section 6 holds.
Lines cited are those of commit `69f72076`; the trial is `resources/wasm-trial/` of the item on the reader in a browser worker, at `3015f23e`.

## Capability changes

None. Children 7 and 20 bring the kit to players, and their items change the records.

## Problem

- **Nothing in the library can take a picture in a browser.** Today's only code for it is written into one page: `leafpeek/tools/browser_share.html:223-239` opens the chooser and
  watches for the end, `:43-55` reads the pictures in a worker. The site (child 7) and that page's successor (child 20) would each write it again.
- **It is the code that a person has to review** (design section 2). Inside a page of 300 lines that also sends pictures and shows a pace, that is hard to do.
- **Three things are missing there,** which the trial had: it asks for no largest size, no number of pictures a second, and does not say which kind of share it got.

## Goals

1. One small folder, `web/library/src/share/`, that is the only code in the library touching a shared window. It uses nothing else of the library, not even React.
2. A page learns for certain when a share begins and that it has ended, whatever ended it.
3. A page and a reader learn what the browser knows of the share, as it is now, and no guess.
4. The kit can be tested in full without a share.

## Non-goals

- **Reading a picture, the pace, and turning a picture into pixels or a PNG** (children 4 and 20).
- **Where the game sits in the picture,** its title bar, and whether its interface is at normal size (section 4).
- **Sentences and buttons for players** (child 7), Privacy Mode, places, a second share beside a running one.
- **Browsers without `MediaStreamTrackProcessor` on the page** (section 5).
- **Changing `browser_share.html`.** Child 20 replaces it.

## Design

### 1. What the kit asks of the browser, and what it never does

This stands at the top of `share.ts`, in these words or fewer, and a test holds the code to it (criterion 8).

| It asks for | Why |
|---|---|
| one window, chosen by the player in the browser's own chooser (`getDisplayMedia`, `displaySurface: "window"`) | The browser only puts windows first. The player can still choose a screen or a tab; the kit says which it was. |
| no sound (`audio: false`) | |
| at most 8192 × 8192 | So the browser does not make a large window smaller. |
| 10 pictures a second | Asked for two, Chrome gave 1.5 (findings, section 4). |
| that the page stays in front after the choice (`CaptureController`, `no-focus-change`) | Else the browser may bring the game to the front, and the player does not see the check that follows. Left out where a browser does not have it. |

**It never** opens the chooser by itself, takes sound, sends anything anywhere, keeps or copies a picture, changes the share after it began, or touches the game.

**The request says "with the game staying in front".** The parent's next step is a check that the player reads on the page, and the trial, which the owner used, kept the page in front.
So the kit does that. To bring the game to the front instead is one word (`focus-captured-surface`). **For the owner to confirm.**

### 2. On the page: `share.ts`

```ts
missing(): string[]                 // the browser's functions the kit needs and does not find, by name; empty when it can share
chooseWindow(): Promise<Share>      // to be called in the player's press

interface Share {
  pictures: ReadableStream<VideoFrame>;   // to be handed to a worker, once
  browser: string;                        // "Google Chrome 159 on Win32", as `system_of` reads it (leafpeek/engine/inputs.py:39)
  source(): { surface: "window" | "monitor" | "browser" | "unknown"; scale: number | null };
  ended: Promise<"page" | "browser">;     // who ended it
  stop(): void;
}
```

- **`missing()`** looks for `getDisplayMedia` and `MediaStreamTrackProcessor` where they are used: on the page. It loads and asks nothing, so a page can call it before anything else.
  A page that is opened over plain `http` from another computer has no `getDisplayMedia` either.
- **`chooseWindow()`** opens the chooser before it returns, since the browser allows it only shortly after a press. If a function is missing it opens nothing and fails.
- **When it fails, nothing is shared.** The browser's own error is passed on: `NotAllowedError` when the player closed the chooser or the system refuses the browser. If anything fails after
  the choice, the kit ends the new share first.
- **The kit keeps no list of shares.** A page has one at a time and ends the old one itself.

### 3. When a share begins and has ended

| Moment | How the page knows |
|---|---|
| **It begins** | `chooseWindow()` gives a `Share`. A page that must lock something from the press on locks it before the call, and unlocks it when the call fails. |
| **It has ended** | `share.ended` is settled, once, and can be asked at any later time, so no page can miss it. |

- **What settles it:** `stop()`, or the browser's `ended` event: "Stop sharing", the window closed, and as an assumption (child 7) sleep. The browser does not say which. `stop()` causes no such
  event ([MDN](https://developer.mozilla.org/en-US/docs/Web/API/MediaStreamTrack/ended_event)), so the kit settles it itself.
- **A share that ended before the kit got it** is no share: Chrome refuses to give pictures of a track that has ended ("Input track cannot be ended"), so `chooseWindow()` fails.
- **The reader fails:** the share goes on, since the browser knows nothing of the reader. The page has to call `stop()`.
- **A page that closes** ends its share with it.
- **Privacy Mode unlocks on three things together,** and on none of them alone:
  1. `share.ended`: the browser takes no more pictures;
  2. the worker's `ended` (section 4): no more pictures reach the reader;
  3. the reading under way has finished. `ended` can come while a picture that was taken is still being read, and the kit cannot know when that is done: the reader says it.
- **A worker that has died sends nothing,** so waiting for 2 and 3 would never end. The page then ends the worker itself (`terminate()`), and that is the reader's end: it stands for both. It does so on the
  worker's `error` event. Not every death is told, so where the reader's end does not come, the page offers the player a button that ends it (child 7). It never does so by itself: a working
  reader in a hidden page was silent for up to 9.9 seconds.

### 4. In the worker: `newest.ts`

```ts
class NewestPicture {
  constructor(pictures: ReadableStream<VideoFrame>, on: { arrived(): void; ended(error: unknown): void });
  take(): VideoFrame | null;   // the newest picture not taken yet; whoever takes it closes it
  stop(): void;
}
```

**Why it belongs to the kit:** the stream stays the shared window's until a picture is taken from it. Both children need the same few lines, and with them every line that reads the stream is reviewed at once.

- It reads every picture as it comes, keeps the newest and closes the others. Pictures not closed soon make the browser stop giving new ones.
- **The pace is the reader's.** It takes a picture when it wants one. So `pictures_per_second` (1 to 5, branch `picture-rate`) can change during a share, and the kit need not know: it always asks for 10.
- `ended` is called once, whatever the end: the share's, `stop()`'s, or an error, which it is given (else null). After it, `take()` gives nothing.

**What the kit knows, and hands on**

| | Where | Can it change during a share? |
|---|---|---|
| **Size** of the picture | on each picture: `displayWidth`, `displayHeight` | Yes. In the trial Chrome followed the window to another screen and size, with no new share. |
| **Surface,** the kind of share | `source()`: the browser's own words, as the item `2026-12-15-the-game-s` expects them. A missing or strange word is `unknown`. | Not expected; asked anew each time all the same. |
| **Scale** of the shared screen: 2 on a Retina screen | `source()`: Chrome's `screenPixelRatio` (from 136), else null | Yes, and Chrome has no event for it. The page asks again when the picture's size has changed. |

- **Never the page's own `devicePixelRatio`:** it is that of the screen on which the page stands, not the game.
- **What it leaves:** a picture of a window holds its title bar, 56 rows on a Retina screen and 28 at scale 1 on a Mac, and nothing is known of Windows. The kit cuts nothing and says nothing of it. The item
  `2026-12-15-the-game-s` forbids guessing the place from the size, and decides it with the window's frame. The page judges the interface's size by the picture's size and what the reader found.

### 5. Browsers without `MediaStreamTrackProcessor` on the page

**The old way goes,** also for the development share: `browser_share.html:218-220` and `:240-249` draw a `<video>` on the page. The kit has no option for it.

- It was written for Firefox and Safari, which `docs/compatibility.md` ("Browsers") marks as untested.
- Pictures made on the page fell to about one a second when it was behind another window (`docs/design.md`, "A browser's pace").
- It would double the code to review. Until child 20 the old page stays and still has it; `leafpeek browser-check` has a page of its own.

### 6. Where it lies, and the plain page

- **An entry of its own,** `@leafpeek/web/share`, not in `index.ts`. So a worker or a page takes the kit without React. No package is added.
- **`web/library/try/`,** a plain page for a developer, given out by any web server on `127.0.0.1`: a button for a real window, one for a made-up picture on a canvas, the picture's size, the count, the surface,
  the scale and the end. It sends and keeps nothing, and is no part of the package.

### 7. How it is tested without a share

- **Vitest, with stand-ins** for `getDisplayMedia`, the track, `MediaStreamTrackProcessor` and the pictures, which note each call.
- **The plain page with its canvas,** by hand in a headless Chromium: a stand-in for `getDisplayMedia` gives the canvas's stream, and from there on everything is real: the stream of pictures, the worker, sizes that change.
  It is no standing test, since that would need a package for driving a browser.
- **No test calls the real `getDisplayMedia`.** What only a real share shows is in the QA plan.

### 8. Documents

- `docs/displays.md`: how a page of one's own uses the kit.
- `docs/design.md` section 2: **the owner reviews each change under `web/library/src/share/` before it is merged.** Section 12.5: the decisions above.
- `AGENTS.md` should say the same in a line. It is the agents' own instructions, which an agent does not change by itself: the line is proposed in `implement/round-1.md`, for the owner.
- No release note: a player and a plugin author notice nothing. `docs/compatibility.md` stays: no browser's mark changes.

## Acceptance criteria

1. `chooseWindow()` calls `getDisplayMedia` once, before it returns, with exactly section 1's wishes; the controller has `no-focus-change` by then. Without `CaptureController` it still shares.
2. `missing()` names each function that is not there, alone and together, and an absent `navigator.mediaDevices`. `chooseWindow()` then fails and has opened nothing.
3. `ended` gives `page` after `stop()` and `browser` after the track's event; the first counts, and calling `stop()` twice does nothing more. It is settled for whoever asks after the end.
   After any end every track is stopped.
4. The browser's refusal comes out unchanged. When the pictures cannot be had after the choice, also because the share has already ended, `chooseWindow()` fails and every track is stopped.
5. `source()` gives the browser's three words, `unknown` for none or another, the scale or null, and another scale after it changed, with no new share.
6. `browser` ends so that `system_of` tells Windows and Mac.
7. `NewestPicture`: of three pictures that came, `take()` gives the third once, and the others are closed. Every picture is closed or taken, also after `stop()`, an end and an error. `ended` is called once for each kind of end.
   Both `arrived` and `ended` are called on the object that was given, so it can be an object of a class.
8. A test finds in the kit no import from outside its folder and none of the ways to send or keep (`fetch`, `XMLHttpRequest`, `WebSocket`, `EventSource`, `sendBeacon`, `RTCPeerConnection`, `postMessage`, `localStorage`,
   `sessionStorage`, `indexedDB`, `caches`, `cookie`, `MediaRecorder`), and `getDisplayMedia` and `MediaStreamTrackProcessor` nowhere else under `web/`, but in the plain page's stand-in and in tests.
9. `@leafpeek/web/share` loads in Node without a window and in the Next.js check. `npm test`, `npm run check:next`, `tests/test_web_library.py`, `tests/test_built_app.py` and `tests/test_official_web_app_apart.py` pass.
10. By hand, in a headless Chromium with the canvas: pictures reach the worker; the canvas goes from 1366 × 796 to 2732 × 1592 and the worker reports the new size with no new share; both ends arrive on the page and in the worker.

## Risks

- **A stand-in is not a share.** The questions that only a person with the game can answer are listed in the QA plan; the owner's trial answered some of them with much the same calls.
- **`screenPixelRatio` was never seen by us.** It is taken from the standard and [Chrome's own list](https://chromestatus.com/feature/6738236535472128). Nothing rests on it: null is a normal answer.
- **The W3C thinks of dropping `no-focus-change`** ([Screen Capture](https://www.w3.org/TR/screen-capture/)). A browser that no longer knows the word would refuse the call; the kit then leaves the wish out and opens the chooser all the same.
- **The parent's spec is being revised.** The kit knows nothing of Privacy Mode, so only section 3 would have to follow.
