# Spec: joining the overlay with a short number, in the tab that shares the game

Written on 2027-01-02. "The site" is the official LeafPeek web app, at leafpeek.app or as a local copy at `http://localhost:3000`; both are the same code. "The page" is the site's open tab. "The key" is the lasting secret that the page and the overlay
keep. "The code" is today's long one-time code in an address. "The number" is new: six digits that the overlay shows. Paths without a folder in front are in `official-web-app/app/(player)/`.

## Capability changes

| | Capability | What it will say |
|---|---|---|
| changed | `official-web-app/overlay` | I type the six digits that the overlay shows into the tab in which I share the game, and the two are joined. No tab opens, and the sharing goes on |
| changed | `tools/overlay-program` | While it has nothing to draw, it shows a number with which a page is joined. It opens no browser for that |

No new capability, and no term of the taxonomy.

## Problem

### The cause of the case of 2 January 2027

**An overlay that has a key and a browser that has none, or another one, had no way to each other without `--join`.**

- **The overlay** makes a code only with `--join`, or when it has no key for that address (`rust/overlay-program/src/page.rs:227`). It had one, so it waited and named `--join`.
- **A page without a key** makes no connection at all (`overlay.ts:115`), and the strip above the page says nothing of it (`overlay-words.ts:128`). Only the page "Overlay on the game" does.
- **A page with another key** tries, and finds that the overlay's proof is wrong. The strip then says "The overlay on the game is not connected."

**Which of the two it was cannot be told any more.** `overlay.log` of that day has no line between the start and the next one with `--join`. It would have none in either case: a page that finds a wrong proof leaves without a word.

**The browser's permission was not the cause,** as far as the code and the log tell:

- At `http://localhost` the browser asks nobody, and reaches the overlay even where the permission is set to Block. Tried on 2027-01-02 in Edge 159 without a window.
- After the press in the new tab, the tab that shared was joined 0.3 seconds later by the new key, without a press in it (`overlay.log`, 10:40:50).

On leafpeek.app the permission can stand in the way as well. Design 5 covers that.

### What else stands in the way

- The overlay opens a new tab for the first joining. The owner wants none.
- The address to paste is long, and nobody knows what belongs in the field. The owner had to ask.

## Goals

1. Whoever shares the game joins the overlay in that very tab, whichever was started first. They need no address, no option, no other tab and no reload.
2. The same way helps when either side has lost its key.
3. Only the player's own page draws on the game, and only the player's own overlay learns what the page reads. The player acts first. No secret is in a log or reaches the site's server.
4. When something stands in the way, the page says what, and what to do.

## Non-goals

- **Joining without the player doing anything.** They must act.
- **Finding out whether an overlay runs before the player acts.** The browser would ask for the permission out of nowhere, and the page would greet unknown programs.
- **Safari and Firefox.** The page already says that it needs Chrome or Edge.
- **Safety from a program that runs with the player's own rights.** Nothing here can give it (Design 2).
- **A change to what is sent once the two are joined,** or to how a key proves itself.

## Design

### 1. The idea

**The overlay shows six digits, and the player types them into the page.** That one act tells each side about the other:

- **The overlay** learns that this page's player sees the overlay. Nobody else knows the digits.
- **The page** learns that what answers is the overlay that the player sees. Anything else does not know the digits either.

Each side proves to the other that it knows the number, and neither can try more than one number each time.

#### The ways that were compared

| | Way | What the player does | Why, or why not |
|---|---|---|---|
| **A** | **The overlay shows a number, the player types it** | Types 6 digits | **Chosen.** One act is enough for both sides. The overlay has to show something only, and its own window will do where the game's window is not found. Nothing that a stranger sends appears on the game |
| **B** | Both show the same number, and the player confirms the match | 3 presses: connect, "same" in the page, "same" on the overlay | It works, and is well known (Bluetooth, ZRTP). But it takes more acts, see below |
| **C** | One press in the page and one on the overlay, without a number | 2 presses | Another page or program that asks at the same moment looks the same. And a program that took the port just says "yes" to the page |
| **D** | The long code, brought by a new tab or pasted | A press in another tab, or copy and paste | This is today's way. The owner wants it gone |
| **E** | A, with a method made for short secrets (a PAKE, such as SPAKE2 or CPace) | Types 6 digits | The strongest in theory. Browsers have none, so both sides would need a new package. It adds protection only where A's rest risk lies (Design 2, "a recording") |

**One press alone cannot do it safely.** The page cannot tell the overlay on whose behalf it asks, and the other way round. Something has to pass between the two that only the player carries.

**More on B, the idea in the request.**

- **Each side has to be bound first.** The page sends a checksum of its fresh value, the overlay then sends its own value, and only then does the page show what it had. So nobody can choose a value that leads to a matching number.
- **With 6 digits** a stranger has 1 chance in 1,000,000 for each time the player compares. That is what Bluetooth's numeric comparison has. The number would hold for one connection, and about a minute.
- **Each side needs the player's own "yes".** If only the page were told, a false page would tell the overlay "the player said yes". If only the overlay were told, a false overlay would tell the page so. Hence two confirmations after the first press, on two
  windows, with a full-screen game between them.
- **It also needs** a button on the overlay that does not exist, and another way where the game's window is not found. And any program could make a question appear on the game.

### 2. Who may try to get in

| Who | What stops them | What is left |
|---|---|---|
| **Another website in the same browser** | The browser names the site in `Origin`, which no page can change. The overlay answers 403 to any but its own page, as today. It never comes as far as the number | Nothing |
| **The same site, opened by somebody else** on this computer, also in another account of it | They do not see the number. They have one guess for each number, and ten in a run of the overlay | 1 chance in 100,000 for each run of the overlay |
| **The same site, opened on another computer** | The overlay listens on 127.0.0.1 alone | Nothing |
| **A program that says it is the page** | The same as for somebody else: it can write any `Origin`, and does not know the number | The same. It can also use up the ten tries. Nobody is then joined by a number until the overlay is started again, and it says so |
| **A program that took the port first** | The overlay cannot start then, says so, and shows no number. So the player has nothing to type. If they type something all the same, the program has had to fix its answer before it learned the number: 1 chance in 1,000,000. The page then sends nothing more | It learns the number that was typed, which is worth nothing: no overlay runs that takes it |
| **A program in between,** which passes on what both say | It would need the usual port, and the overlay another one. Both sides put the port that they use themselves into their proofs, so what is passed on is wrong | If somebody starts the overlay with `--port`, a program at the usual port can learn a typed number and use it there. That option is for tests. Whoever can start the player's overlay with it has the player's rights |
| **Another account of the same computer** | It can reach 127.0.0.1, and so counts as a program of either kind above. It cannot see or draw on the player's screen | As above |
| **A program with the player's own rights** | **Nothing.** It can draw a window that looks like the overlay, with a number of its own, and so get what the page reads. It can look at the screen for the number, and then draw on the game. It can also read the files in which both sides keep the key | This is so for any program that the player starts. It needs no LeafPeek to look at the screen or to draw on it |
| **An extension of the browser that may change the site** | Nothing. It can do what the page can | The same |
| **A recording of the joining** | Recording what passes inside a computer takes the rights of its administrator | **Whoever has the recording can work out the key.** See below |

**The recording is the one thing that gets weaker.** With the long code, somebody needed the code and the recording. With a number the recording is enough, since all 1,000,000 numbers can be tried on it, and the key is made of what was sent openly.
Whoever can record there can also read both files with the key. To close this, both sides would need an exchange of public keys. The browser has it (ECDH and X25519, in WebCrypto). The overlay does not: it would take a new package with what it brings, or
unsafe calls to the system on Windows and on the Mac. **Recommended: without it.** The owner decides (Questions, 2). The messages leave room: it would be one more value from each side.

### 3. The number

| | |
|---|---|
| **How it is made** | Six digits, 000000 to 999999, each equally likely, from the system's random bytes. Shown as `482 913` |
| **When it is shown** | Whenever the overlay has nothing to draw: no page has come, or the one that is there shares nothing or has gone silent. That is when its one line with what to do stands on the game today. Also in the overlay's own window, whenever the number is a new one. Not beside a line that says to update the overlay or the page, or to start the overlay again |
| **When it is taken** | Only while it is shown |
| **How long it holds** | Until a page has joined with it, or somebody has tried a wrong one. It has no end by the clock: a guess is no easier after an hour, and a number that changes while somebody types is a nuisance |
| **How many tries** | **One for each number.** After a wrong try there is a new one, and every other joining that had begun by the old one fails too. Who begins and then goes away has not tried, and learned nothing |
| **After ten wrong tries** | No number until the overlay is started again. Together that is 1 chance in 100,000. Pages with a key still connect |
| **Where it must not be** | In `overlay.log`, in an error's text, in the page's address, in the browser's storage, or in anything sent to the site |

**Why six:** with four digits, ten tries would be 1 chance in 1,000. Eight are harder to keep in mind on the way from the game to the browser.

### 4. The messages

The building blocks are those of today: 32 random bytes from each side, and HMAC-SHA-256. The browser has both in WebCrypto, and the overlay in `rust/link/src/sha256.rs` and `getrandom`. **No new package.**

| | From | Message |
|---|---|---|
| 1 | page | `{"type": "hello", "link": 1, "by": "number", "seal": P}` |
| 2 | overlay | `{"type": "hello", "link": 1, "seal": O}` |
| 3 | page | `{"type": "open", "n": a}` |
| 4 | overlay, if P is right | `{"type": "joined", "m": b, "leafpeek": …, "elements": …}` |

- **`a` and `b`** are 32 random bytes of the page and of the overlay, new for each connection.
- **P** is an HMAC with the key `a` over five lines: `leafpeek-number-1`, `page`, the page's address, the port, the six digits.
- **O** is an HMAC with the key `b` over six lines: the same with the word `overlay`, and P as the sixth.
- **Nobody can open a seal to two numbers,** and nobody can read the number from a seal whose random bytes are still unknown. So both sides have fixed their number before either learns anything.
- **The page opens first.** If its number is wrong, the overlay ends the connection, and has shown nothing but O, which says nothing without `b`.
- **The page checks O before it sends anything else** and before it keeps a key. If O is wrong it leaves.
- **The key** is an HMAC over the lines `leafpeek-number-1`, `key`, the address and the port. Its key is the 64 bytes `a` and `b`. The overlay saves it before it says `joined`, as today.
- **Without a number to take,** because drawings are shown or ten tries were wrong, the overlay answers in the same way with an O that cannot be right. So nobody learns which it is.
- **The same as today:** 403 for any other site, 5 seconds for the whole joining, 4 unproved connections at once, `link`, and `replaced`.

**An overlay of today** does not know `"by": "number"`, and ends the connection. It shows no number either.

### 5. What the browsers allow

"Tried" means on 2027-01-02, in Edge 159.0.4402.78 without a window, with servers on 127.0.0.1 alone, and a test page that counted as one from the internet.

| Question | Answer | Source and its date | |
|---|---|---|---|
| **Mixed content:** may an https page use `ws://127.0.0.1`? | Chrome and Edge: yes, for an address in numbers | [Chrome's guide](https://developer.chrome.com/docs/modern-web-guidance/guides/security/local-network-access), no date; [Edge's guide](https://learn.microsoft.com/en-us/deployedge/ms-edge-local-network-access), 2026-10-06 | Tried in Edge |
| | Safari: no. The fault is still open | [WebKit 171934](https://bugs.webkit.org/show_bug.cgi?id=171934), last changed 2026-08-19 | Not tried |
| **Secure context** | 127.0.0.0/8 counts as trustworthy | [Secure Contexts](https://www.w3.org/TR/secure-contexts/), 2023-11-10 | Tried: the https page and `http://localhost` both have WebCrypto |
| **Permission** | A public page needs `loopback-network` for a WebSocket since Chrome 147 and Edge 147 (spring of 2026), for `fetch` since 142 and 143 | [Chrome's notes](https://support.google.com/chrome/a/answer/10314655), 2026-11-25; [Edge 147](https://learn.microsoft.com/en-us/microsoft-edge/web-platform/release-notes/147), 2026-04-09 | Tried in Edge: allowed, it opens; on Block the program sees nothing at all |
| **A page at `http://localhost`** | Is not asked. Chrome's notes leave room for this to change | [The draft](https://wicg.github.io/local-network-access/), 2026-12-30 | Tried in Edge: it opens without a question, also on Block |
| **The question's words** | "Access other apps and services on this device" | Chromium's source, no date | Not tried: without a window nobody can be asked |
| **Does it need a press?** | No source says so. Chrome's guide advises it. We ask only when the player has typed | Chrome's guide | Tried where it was allowed already: no press needed. Not tried for the question itself |
| **Closed without an answer** | Chrome's general rule blocks for 7 days after 3 times. No source names this permission | Chromium's source, no date | Not tried |
| **What the page learns of a refusal** | Close code 1006 and no reason, the same as when nobody listens. `permissions.query` tells Block from the rest | [WebSockets](https://websockets.spec.whatwg.org/), 2026-12-21 | Tried |
| **WebSocket or `fetch`** | A WebSocket stays with the program that has proved itself, and always names the page in `Origin`. `fetch` would need CORS answers and could reach another program each time | [RFC 6455](https://www.rfc-editor.org/rfc/rfc6455), 2011 | Both tried. It stays a WebSocket |
| **The Mac's own question** about the local network | Is about other devices. Apple's text does not name 127.0.0.1 | [TN3179](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy), 2026-10-06 | Not tried |
| **What changes soon** | Companies' way to turn the question off ends (sources differ: 156 or after 163). Safari is building such a question, without a date. Nothing found takes the way away that we use | Chrome's and Edge's notes; [WebKit 250607](https://bugs.webkit.org/show_bug.cgi?id=250607), 2026-07-21 | |

Chrome itself was not tried: it is not installed in the usual place on the test PC. The sources name no difference from Edge here, apart from the version in which it began.

**What the player sees when it is refused**

| Case | The page says |
|---|---|
| Block | Where to allow it, as today (`SAYS.blocked`). The number stays in the field's place, and "Connect the overlay" tries again |
| The question was closed, or nobody listens | As today (`SAYS.unanswered`), with the same button |
| They thought about it for more than 5 seconds | The overlay may have ended the connection by then. **Once the browser says "granted", the page tries once more by itself.** No number was used up |

### 6. What the player sees

**The first time, the game is shared already**

1. They start the overlay with a double click. On the game and in its window stands: "Share the game on leafpeek.app to start. If the page asks for a number: 482 913."
2. In the tab that shares, the strip at the top has the button **Connect the overlay**. It leads to the page "Overlay on the game" in the same tab, with the keyboard in the field. The sharing goes on.
3. They type the six digits. At the sixth the page connects.
4. On leafpeek.app the browser asks once. They choose Allow.
5. The page says "Joined", and the drawings appear. The number is gone from the game.

That is one press and six digits. From then on neither is needed.

**The overlay was started first:** the same. The number waits on the game until they share it, and also before the game is shared, in the overlay's window.

**They type it while this tab does not share:** the two are joined, and the page says to share the game.

**When a key is lost**

| Who has lost it | What happens |
|---|---|
| **The browser** (its data was deleted, "Forget the overlay", another browser) | The strip has the button again. The overlay shows a number, since nobody draws. The same steps |
| **The overlay** (its file was deleted, another computer's folder) | The page tries its key, and hears that it is not known. The strip has the button, and the page asks for the number |
| **Another browser shares and draws already** | The overlay shows no number while it draws. Stop sharing there first. The page says so where no number is seen |
| **Both have the right key** | Nothing to type. They connect by themselves within 5 seconds, as today |

**The field**

- Its name is "Number from the overlay". Above it: "Start the overlay. It shows six digits on the game and in its own window. Type them here."
- It takes digits, and leaves out spaces. It connects at the sixth digit, and also at Enter.
- It is empty after a try, except where the number was not used: then the page's memory has it, for the button.
- It is there in the same states as the field for the address today (26 December's spec, Design 3).
- **It also takes the address that an older overlay printed.** Below it: "Does the overlay show no number? If it draws for another browser, stop sharing there. Otherwise it is an older one: download the newest, or paste the address here that it printed."

**What went wrong**

| Why | The page says |
|---|---|
| `wrong number` (new): the overlay ended the connection after the page opened its seal | "That is not the number that the overlay shows now. Look again, and type the new one. If it shows none, close the overlay and start it again." |
| `takes no number` (new): what answers ended the connection at the greeting | "What answers on this computer takes no number. It is an older overlay, or another program. Download the newest overlay, or paste the address that yours printed." |
| `stranger`, by a number: O was wrong | "What answers on this computer is not the overlay that shows this number. Another program uses its port. Nothing was sent to it." |
| `stranger`, by a key | "The overlay on this computer does not know this browser any more. Type the number that it shows." |

**What becomes of the rest**

| | |
|---|---|
| **The new tab** | The overlay opens the browser no more, except for LeafPeek's issues page, when the player presses for that |
| **`--join`** | No longer needed. It is still taken, so that an old line or shortcut works, and prints one line: "--join is no longer needed: the page asks for the number that stands here." The line that the site shows ends without it |
| **The long code in the overlay** | Goes, with `overlay-join.html`. Less that can be reached from outside, and less to review. The owner decides (Questions, 3) |
| **The long code on the site and in the library** | Stays for overlays that players have already. It can go when none of them is supported any more |

### 7. Where it is built

| Part | What changes |
|---|---|
| `rust/link/` | The number with its rules, and the exchange by it. **A person reviews it** |
| `rust/overlay-program/` | The sentences, the number in the window, no browser opened |
| `web/library/src/overlay/` | `OverlayLink` takes `by: "number"`. The two new reasons. One more try after Allow |
| `official-web-app/` | The field, the strip's button, the sentences |
| `web/library/src/share/` | **Nothing.** The sharing is not touched |
| `web/local-app/` (the page of `leafpeek run`) | Nothing. It uses no such overlay |

## Acceptance criteria

"Link" is `rust/link/tests/link.rs`, over a real port. "Program" is `rust/overlay-program/tests/overlay.rs`, with a made-up canvas. "Library" is `web/library/test/overlay/`. "Plain" and "Browser" are the site's tests of that name, the second in Chromium without a
window with a made-up overlay. "Both" is `tests/browser/overlay.test.mjs`: the real program with a made-up canvas, and a real browser. None needs a person.

| | Criterion | Checked in |
|---|---|---|
| 1 | A page that types the number joins. Both sides have the same key, and a new connection by that key joins | Link, Both |
| 2 | The seals and the key are those of `tests/overlay_link/numbers.json`, which was made once by a third program | Link (from inside), Library, Plain |
| 3 | After one wrong number the old one joins nobody, the overlay shows another, and a joining that had begun with the old right number fails | Link |
| 4 | Two pages that greeted with the same right number: the first joins, and the second does not | Link |
| 5 | After ten wrong tries the right number joins nobody, no number is shown, and a page with a key joins. Connections that ended before `open` do not count | Link, Program |
| 6 | The number is not taken while drawings are shown, and the overlay's answer has the same form as else | Link, Program |
| 7 | What was sealed for another port or another address joins nobody. Nor does the overlay's own seal when it is sent back | Link |
| 8 | A stand-in overlay that guesses a number, answers nothing, or says `joined` with a wrong `m`: it gets the messages 1 and 3 at most, no view, and the page keeps no key | Library |
| 9 | The page sends `open` only after a seal of the right form has come | Library |
| 10 | Another site's page gets 403, and 127.0.0.1 is the only address where the overlay listens | Link, Both (there already) |
| 11 | With the game shared in a page that has no key, and an overlay that has one: typing the number joins the two. The sharing did not end, no tab was opened, and the page was not loaded again. In either order of starting | Browser |
| 12 | The same with the real overlay, started without `--join` in a folder that has another key for this address. The program was asked to open nothing | Both |
| 13 | The browser has an old key, the overlay none: the strip has the button, the page asks for the number, and it joins | Plain, Browser |
| 14 | The strip has the button "Connect the overlay" while the page reads and has no key or a refused one, and else not. It leads to the field, which has the keyboard | Plain, Browser |
| 15 | The field: 482913, 482 913 and a pasted one with a line break connect at once. Five digits and letters send nothing. An address of an older overlay joins as today | Plain, Browser |
| 16 | The number is in no address, history, `localStorage`, `sessionStorage`, cookie, IndexedDB, console line or request to the site, after success and after failure | Browser |
| 17 | The number and the key are in no line of `overlay.log`, and in no error | Link, Program |
| 18 | Permission on Block: the page says where to allow it, the overlay hears nothing, and after allowing it one press joins with the same number | Browser |
| 19 | A connection that ended before it opened, while the permission went from "prompt" to "granted", is tried once more, and only once | Library |
| 20 | Each reason in Design 6 gives its sentence. An overlay of today, in the made-up one's older form, gives `takes no number` | Library, Plain |
| 21 | Started with and without `--join`, with and without a key, the overlay opens no browser. `--join` prints its one line | Program |
| 22 | `rust/approved.toml` and the list of the overlay's packages name no new package | `git diff`, and the repository's tests |
| 23 | The player's overlay of 0.4.0 with its key goes on without a number being typed | Program (there already) |
| 24 | No file under `web/library/src/share/` is changed | `git diff`, at the review |

**Only a person can try** the browser's real question on leafpeek.app, the number on the running game, and a Mac. The QA plan has the steps.

## Risks

| Risk | What is done |
|---|---|
| **The player expects one press, and gets one press and six digits** | Design 1 says why. The owner decides first (Questions, 1) |
| **The number on the game puzzles a player whose browser is joined** | It says "If the page asks for a number", and is gone as soon as anything is drawn |
| **Viewers of a stream see the number** | They cannot use it: the overlay can be reached from this computer alone |
| **A new overlay beside another maker's page with an older library** | It cannot be joined anew until that page is updated. One that is joined stays so. `docs/displays.md` and the release notes say it |
| **A tab of the site that was open since before the release** does not know the number | It has to be loaded again, once. The site goes online first, and the overlay is released after it |
| **A program uses up the ten tries again and again** | Such a program could also take the port. The overlay says what to do |
| **The browsers change their rules** | `docs/compatibility.md` gets a line with the versions tried |

## Questions for the owner

1. **Is typing six digits fine, in the place of one press?** Recommended: yes. Without typing it takes three presses, two of them to confirm that two numbers are the same.
2. **Is it fine that a recording of the joining, which only an administrator of the computer can make, is enough to work out the key?** Recommended: yes. Otherwise the overlay needs a new package for exchanging keys.
3. **May the new overlay drop the long address, and its opening of the browser, altogether?** Recommended: yes. Other makers' pages with an older library then need an update before they can be joined anew.
