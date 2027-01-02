# Spec: joining the overlay with a short number, in the tab that shares the game

Written on 2027-01-02, and mended the same day after a review. "The site" is the official LeafPeek web app, at leafpeek.app or as a local copy at `http://localhost:3000`; both are the same code. "The page" is the site's open tab. "The key" is the lasting secret that the page and the overlay
keep. "The code" is today's long one-time code in an address. "The number" is new: six digits that the overlay shows. Paths without a folder in front are in `official-web-app/app/(player)/`.

## Capability changes

| | Capability | What it will say |
|---|---|---|
| changed | `official-web-app/overlay` | While I share the game and the overlay is not joined, a field stands above the page. I type the six digits that the overlay shows, and the two are joined. No tab opens, and the sharing goes on. Without an overlay I put that line away in this browser, and bring it back on the page "Overlay on the game" |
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

- At `http://localhost` the browser asks nobody, and reaches the overlay even where the permission is set to Block. Tried on 2027-01-02 in Chrome 159 and Edge 159 without a window.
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

Each side proves to the other that it knows the number. For each number that the overlay shows, one guess is compared, however many try at once.

#### The ways that were compared

| | Way | What the player does | Why, or why not |
|---|---|---|---|
| **A** | **The overlay shows a number, the player types it** | Types 6 digits | **Chosen.** One act is enough for both sides, and no button comes before it. The overlay has to show something only, and its own window will do where the game cannot be seen. Nothing that a stranger sends appears on the game |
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
| **The same site, opened by somebody else** on this computer, also in another account of it | They do not see the number. One guess for each number, and ten in a run of the overlay | 1 chance in 100,000 for each run of the overlay |
| **The same site, opened on another computer** | The overlay listens on 127.0.0.1 alone | Nothing |
| **A program that says it is the page** | The same as for somebody else: it can write any `Origin`, and does not know the number. Four connections at once may have proved nothing. **When a fifth comes, the one that has waited longest goes,** so none keeps its place by staying | The same chance. It can use up the ten tries: then nobody is joined by a number until the overlay is started again, and the overlay says so. One that comes again fast enough can still be in the way. It learns nothing by either |
| **A program that took the port first** | The overlay cannot start then, says so, and shows no number. So the player has nothing to type. If they type something all the same, the program has had to fix its answer before it learned the number: 1 chance in 1,000,000. After `open` the page then sends nothing more | It learns the number that was typed, which is worth nothing: no overlay runs that takes it |
| **A program that takes the same port beside the overlay** | The system refuses it at 127.0.0.1, see below | See below |
| **A program in between,** which passes on what both say | It would need the usual port, and the overlay another one. Both sides put the port that they use themselves into their proofs, so what is passed on is wrong | If somebody starts the overlay with `--port`, a program at the usual port can learn a typed number and use it there. That option is for tests. Whoever can start the player's overlay with it has the player's rights |
| **Another account of the same computer** | It can reach 127.0.0.1, and so counts as a program of either kind above. It cannot see or draw on the player's screen | As above |
| **A program with the player's own rights** | **Nothing.** It can draw a window that looks like the overlay, with a number of its own, and so get what the page reads. It can look at the screen for the number, and then draw on the game. It can also read the files in which both sides keep the key | This is so for any program that the player starts. It needs no LeafPeek to look at the screen or to draw on it |
| **An extension of the browser that may change the site** | Nothing. It can do what the page can | The same |
| **A recording of the joining** | Recording what passes inside a computer takes the rights of its administrator | **Whoever has the recording has the key.** See below |

**One port, one program.**

- **On Windows** the overlay takes its port with `SO_EXCLUSIVEADDRUSE` (`listen_alone` in `rust/windows/src/ports.rs`). **On a Mac** it asks first whether somebody serves the port (`listen` in `rust/link/src/port.rs`), and Rust's library sets `SO_REUSEADDR` alone, which there does not let two programs have the
  same address.
- **Tried on 2027-01-02** on Windows 11 and macOS (Darwin 27.3), one account each: while one program listens at 127.0.0.1, a second gets the same address with no option. One can be bound to all addresses (0.0.0.0) beside it. On Windows the one at 127.0.0.1 still got 10 of 10 connections; the other was bound
  and did not listen.
- **Not tried:** another account, and on a Mac who gets the connections.
- **It stays so by tests** (criterion 26): no option that lets others in beside it may be set.

**The recording is the one thing that gets weaker.** The key is made of `a` and `b` alone, and both are sent openly. So a recording gives the key at once, and nobody need try any number. With the long code, somebody needed the code as well.
Whoever can record there can also read both files with the key. To close this, both sides would need an exchange of public keys. The browser has it (ECDH and X25519, in WebCrypto). The overlay does not: it would take a new package with what it brings, or
unsafe calls to the system on Windows and on the Mac. **It is built without it. The owner has accepted this risk** on 2 January 2027: "Yes, acceptable risk" (Questions, 2). The messages leave room: it would be one more value from each side.

### 3. The number

| | |
|---|---|
| **How it is made** | Six digits, 000000 to 999999, each equally likely, from the system's random bytes. Shown as `482 913` |
| **When it is shown and taken** | Whenever no page draws: none has come, or the one that is there shares nothing or has gone silent. **It does not depend on the game's window:** the same holds before the game runs, after it was closed, and where the system does not tell which window is the game's |
| **Where it is shown** | In the overlay's own window, as soon as it is a new one. And on the game, whenever that can be seen, behind the line that says what to do, whatever that line says. Not once the overlay cannot be reached any more: the line then says to start it again |
| **How long it holds** | Until a page has opened with it, or somebody has opened with a wrong one. It has no end by the clock: a guess is no easier after an hour, and a number that changes while somebody types is a nuisance. Drawings hide it and do not change it |
| **How many tries** | **One for each number.** Whoever begins and then goes away has not tried, and learned nothing |
| **After ten wrong tries** | No number until the overlay is started again. Together that is 1 chance in 100,000. Pages with a key still connect |
| **Where it must not be** | In `overlay.log`, in an error's text, in the page's address, in the browser's storage, or in anything sent to the site |

**The state is set in each turn of the overlay's loop,** in `tidy`, which `ends` calls with and without the game's window. `newest` would be the wrong place: it is called only where there is a window to draw on.

**Comparing, counting and making a new number are one step,** under one lock:

1. Is the number still the one with which this connection began, and is it taken now? If not, the connection ends. Nothing is compared, and nothing counted.
2. Is the page's seal right for it? If not, the try is counted, there is a new number, and the connection ends.
3. If it is, the page has proved itself. There is a new number in any case, and the key is saved.

So of four who open at the same moment with the same number, one is compared. The others find another number, whichever came first.

**A connection that was greeted while no number was taken never joins by one,** also when the number is taken again before it opens. It keeps that from its greeting.

**Why six:** with four digits, ten tries would be 1 chance in 1,000. Eight are harder to keep in mind on the way from the game to the browser.

**Why an end and not a pause that grows:** a pause that doubles would keep the chance about as small, but the player would then wait for minutes behind a program's tries, and starting the overlay again would be the way out all the same.

### 4. The messages

The building blocks are those of today: 32 random bytes from each side, and HMAC-SHA-256. The browser has both in WebCrypto, and the overlay in `rust/link/src/sha256.rs` and `getrandom`. **No new package.**

| | From | Message |
|---|---|---|
| 1 | page | `{"type": "hello", "link": 1, "by": "number", "seal": P}` |
| 2 | overlay | `{"type": "hello", "link": 1, "seal": O}` |
| 3 | page | `{"type": "open", "n": a}` |
| 4 | overlay, if P is right | `{"type": "joined", "m": b, "leafpeek": …, "elements": …}` |
| or | overlay, if P is right and it cannot join all the same | `{"type": "refused", "m": b, "why": "not saved" or "link"}`, and it ends the connection |
| or | overlay, in any other case | It ends the connection, without a word |

- **`a` and `b`** are 32 random bytes of the page and of the overlay, new for each connection.
- **`P`, `O`, `a` and `b` are sent as 43 letters,** as all such values today (`written` and `is_written` in `secrets.rs`, `proof.ts`).
- **P** is an HMAC-SHA-256. Its key is the 32 bytes `a`. Its text is five lines, joined by line feeds with none at the end: `leafpeek-number-1`, `page`, the page's address as in `Origin`, the port, the six digits without the space.
- **O** is the same with the key `b`, the word `overlay`, and P's 43 letters as the sixth line.
- **The key** is an HMAC-SHA-256 whose key is the 64 bytes `a` and then `b`, over four lines: `leafpeek-number-1`, `key`, the address, the port. The overlay saves it before it says `joined`, as today.
- **Nobody can open a seal to two numbers,** and nobody can read the number from a seal whose random bytes are still unknown. So both sides have fixed their number before either learns anything.
- **The page opens first.** If its number is wrong it gets nothing but O, which says nothing without `b`.
- **Before `open` the page sends P alone,** and `open` only after an O of the right form. **After `open` it sends nothing until it has found O right** with the `m` of the overlay's answer. Only then does it keep the key, believe a `refused`, or send a view. If O is wrong it leaves.
- **What has not the right form ends the connection:** a `seal` or an `n` that is not 43 letters of that kind, another type of message, or a second `hello`. It is compared with nothing and not counted.
- **Without a number to take,** because a page draws or ten tries were wrong, the overlay greets in the same way with an O that cannot be right, and ends at `open`. So nobody learns which it is.
- **Another `link`:** the greetings, the seals and `open` stay the same for every number of the connection. The page opens also when the overlay's `link` is another one. If P is right, the overlay answers `refused` with `link`, tells its player which of the two is too old, and saves no key. The page
  knows it from both numbers, once O is right. A wrong P counts as always.
- **The key cannot be saved:** the overlay answers `refused` with `not saved`. The right number is used up, and is no wrong try.
- **The same as today:** 403 for any other site, 5 seconds for the whole joining, `joined` after the key was saved, and `replaced`.

**An overlay of today** does not know `"by": "number"`, and ends the connection at the greeting. It shows no number either.

### 5. What the browsers allow

"Tried" means on 2027-01-02, in Chrome 159.0.8154.113 and Edge 159.0.4402.78 on Windows 11, without a window, with an empty profile, servers on 127.0.0.1 alone, and a test page that counted as one from the internet. Both gave the same answers.

| Question | Answer | Source and its date | |
|---|---|---|---|
| **Mixed content:** may an https page use `ws://127.0.0.1`? | Chrome and Edge: yes, for an address in numbers | [Chrome's guide](https://developer.chrome.com/docs/modern-web-guidance/guides/security/local-network-access), no date; [Edge's guide](https://learn.microsoft.com/en-us/deployedge/ms-edge-local-network-access), 2026-10-06 | Tried |
| | Safari: no. The fault is still open | [WebKit 171934](https://bugs.webkit.org/show_bug.cgi?id=171934), last changed 2026-08-19 | Not tried |
| **Secure context** | 127.0.0.0/8 counts as trustworthy | [Secure Contexts](https://www.w3.org/TR/secure-contexts/), 2023-11-10 | Tried: the https page and `http://localhost` both have WebCrypto |
| **Permission** | A public page needs `loopback-network` for a WebSocket since Chrome 147 and Edge 147 (spring of 2026), for `fetch` since 142 and 143 | [Chrome's notes](https://support.google.com/chrome/a/answer/10314655), 2026-11-25; [Edge 147](https://learn.microsoft.com/en-us/microsoft-edge/web-platform/release-notes/147), 2026-04-09 | Tried: allowed, it opens; on Block the program sees nothing at all |
| **A page at `http://localhost`** | Is not asked. Chrome's notes leave room for this to change | [The draft](https://wicg.github.io/local-network-access/), 2026-12-30 | Tried: it opens without a question, also on Block |
| **The question's words** | "Access other apps and services on this device" | Chromium's source, no date | Not tried: without a window nobody can be asked |
| **Does it need a press?** | No source says so. Chrome's guide advises it. We ask only when the player has typed | Chrome's guide | Tried where it was allowed already: no press needed. Not tried for the question itself |
| **Closed without an answer** | Chrome's general rule blocks for 7 days after 3 times. No source names this permission | Chromium's source, no date | Not tried |
| **What the page learns of a refusal** | Close code 1006 and no reason, the same as when nobody listens. `permissions.query` tells Block from the rest | [WebSockets](https://websockets.spec.whatwg.org/), 2026-12-21 | Tried |
| **WebSocket or `fetch`** | A WebSocket stays with the program that has proved itself, and always names the page in `Origin`. `fetch` would need CORS answers and could reach another program each time | [RFC 6455](https://www.rfc-editor.org/rfc/rfc6455), 2011 | Both tried. It stays a WebSocket |
| **The Mac's own question** about the local network | Is about other devices. Apple's text does not name 127.0.0.1 | [TN3179](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy), 2026-10-06 | Not tried |
| **What changes soon** | Companies' way to turn the question off ends (sources differ: 156 or after 163). Safari is building such a question, without a date. Nothing found takes the way away that we use | Chrome's and Edge's notes; [WebKit 250607](https://bugs.webkit.org/show_bug.cgi?id=250607), 2026-07-21 | |

**What the player sees when it is refused**

| Case | The page says |
|---|---|
| Block | Where to allow it, as today (`SAYS.blocked`). The number is kept, and "Connect the overlay" tries again |
| The question was closed, or nobody listens | As today (`SAYS.unanswered`), with the same button. At `http://localhost` nobody is asked, so there it says: "No overlay for this address answers. One that is started with a double click draws for leafpeek.app alone. Start it with the line under Overlay on the game." |
| They thought about it for more than 5 seconds | The overlay has ended the connection by then. **As soon as the browser says "granted", the page tries once more by itself** |

**The second try.** Nobody knows which the browser tells first, the end of the connection or the player's answer, so both orders have to work:

- The page goes on listening for the permission after the connection has ended, if it ended before it opened and the permission was "prompt" as the try began.
- It tries once more, and never a third time without a press. No number was used up, since nothing was opened.
- It stops listening when the player presses or types something, when the link or the share is ended, and when the page goes.

### 6. What the player sees

**The first time, the game is shared already**

1. They start the overlay with a double click. In its window stands: "Share the game on leafpeek.app to start. If the page asks for a number: 482 913." The same stands on the game.
2. In the tab that shares, the strip at the top has the field **Number from the overlay**. They type the six digits. At the sixth the page connects.
3. On leafpeek.app the browser asks once. They choose Allow.
4. The strip says "Joined", and the drawings appear. The number is gone from the game.

**That is six digits and no press,** apart from the browser's own question. From then on nothing is needed.

**The overlay was started first:** the same. The number waits in the overlay's window, and on the game once that runs.

**The game fills the screen, or the browser lies over it:** the number is in the overlay's own window too, and the page says so. They can switch to that window in place of the game.

**They type it while this tab does not share,** on the page "Overlay on the game": the two are joined, and the page says to share the game. Until then the overlay shows a number, which is a new one.

**When a key is lost**

| Who has lost it | What happens |
|---|---|
| **The browser** (its data was deleted, "Forget the overlay", another browser) | The strip has the field. The overlay shows a number, since nobody draws. The same steps |
| **The overlay** (its file was deleted, another computer's folder) | The page tries its key, and hears that it is not known. The strip says so, and has the field |
| **Another tab or browser draws already** | The overlay shows no number while it draws. Stop sharing there first. The help says so |
| **Both have the right key** | Nothing to type. They connect by themselves within 5 seconds, as today |

**The strip** is there while the page reads the game, on every page but "Overlay on the game", which has the same field itself.

| State | What stands in the strip |
|---|---|
| This browser has no key, or the overlay has refused it | "Overlay on the game: type the six digits that it shows there and in its own window." Then the field, and the link **No digits?** to the page "Overlay on the game", in the same tab. In a browser without a key also the small button **I do not use the overlay** ("Putting the line away", below) |
| The player has put the line away | Nothing |
| Connecting | "Connecting." and that the browser may ask |
| It went wrong | The sentence for it, and the field again. With Block and with a closed question also the button "Connect the overlay". Without a key also "I do not use the overlay" |
| Joined just now | "Joined. The overlay is connected." until the player goes to another page |
| Joined, and something else is wrong | One line with a link, as today |

- **Nothing in the code speaks against the field in the strip.** The strip is drawn by `Shell.tsx` above each page, so the field keeps what stands in it when the player goes elsewhere in the site, and the sharing is not touched.
- **It costs one line** above each page for players who have no overlay, while they share, until they put it away.
- **It never takes the keyboard by itself.** After a joining, the keyboard's place is at the strip's sentence and not at the page's beginning.

**Putting the line away**

- **"I do not use the overlay" puts the line away in this browser,** on every page and in every tab, from then on. In its place stands "Put away. The page "Overlay on the game" still has the field.", with a link to it, until the player goes to another page. The keyboard's place is at that sentence.
- **Only a browser without a key has the button.** One that has a key uses the overlay. So the line about a refused key, and the line that says what is wrong with a joined overlay, are never put away.
- **The page "Overlay on the game" keeps its field.** While the line is put away it also says "You have put away the line about the overlay that stands above each page while you share.", with the button **Show it again**.
- **It comes back by itself** as soon as the player types six digits or an older overlay's address on that page, whether the two are joined then or not, and whenever this browser is joined. After "Forget the overlay" the line is there, as in a browser that never had a key.
- **It is kept as the overlay's key is:** in `localStorage`, under a name of its own (`leafpeek-overlay-put-away`), for the browser and not for an account. It says nothing but that. Other tabs hear of it by the event `storage`. When the browser refuses to keep it, the line is away until the page is loaded again.
- **It goes with the key:** deleting the account, one's own data, or all data on `/privacy` takes it away too. `/privacy` names it among what lies in the browser, and offers its button also where nothing but this is kept. The site's server never gets it.

**The field**

- It takes digits, and leaves out spaces and line breaks. It connects at the sixth digit, and also at Enter. Typing is an act of the player's, so the browser may ask.
- It is empty after a try, except where nothing was opened (Block, a closed question): then the page's memory has the number, for the button and for the second try.
- On the page "Overlay on the game" it is there in the same states as the field for the address today (26 December's spec, Design 3).
- **It also takes the address that an older overlay printed.**

**The help on the page "Overlay on the game",** under "No digits?":

| | Sentence |
|---|---|
| Always | "If the overlay draws for another tab or browser, stop sharing there. If it still shows no digits, its own window says why." |
| Until the overlay with numbers is out | "An older overlay shows none. Close it, and start it again with the line above, with --join at its end. Paste the address that it prints into the same field." |
| From then on, in its place | "An older overlay shows none. Download the newest." |

**What went wrong.** Each cause that can be told apart without telling a stranger more than now has its own reason (`Why`) and sentence:

| Cause | Reason | The site says |
|---|---|---|
| What answers ended the connection at the greeting | `takes no number` (new) | "What answers on this computer takes no number. It is an older overlay, or another program." With the help's sentence on an older overlay |
| O was wrong | `stranger` | "What answers on this computer is not the overlay that shows this number. Another program uses its port. It got nothing of what this page reads." |
| The key could not be saved | `not saved` (new) | "The number was right, but the overlay could not save the key, so the two are not joined. Its log says why." |
| Another `link`, with a right number | `overlay too old`, `page too old` | As today |
| **All the rest** | `number not taken` (new) | "The overlay did not take this number. If it shows six digits now, type those. If it shows none, it may draw for another tab or browser: stop sharing there. Else its own window says what to do." |
| The overlay does not know this browser's key | `stranger`, by a key | "The overlay on this computer does not know this browser any more. Type the six digits that it shows." |

"All the rest" is a wrong number, one that was used or replaced meanwhile, drawings for another page, ten wrong tries, and a joining that took too long. To tell a page which of these it was would tell a stranger whether somebody is joined. The sentence is true for each of them.

**The library's own sentences (`SAYS`) name no field,** since another maker's page may have none. They say "Join the page and the overlay anew." in place of `--join`. Those for the three new reasons are only ever given to a page that joins by a number, and so has asked for one. The site has its own
sentences for what stands in the table.

**What becomes of the rest**

| | |
|---|---|
| **The new tab** | The overlay with numbers opens the browser no more, except for LeafPeek's issues page, when the player presses for that |
| **`--join`** | The overlay with numbers still takes it and does nothing with it, so that an old line works. `--help` says that it is not needed any more |
| **The long code in the overlay** | Goes, with `overlay-join.html`. Less that can be reached from outside, and less to review. The owner agrees (Questions, 3) |
| **The long code on the site and in the library** | Stays for overlays that players have already |

**What goes when.** The program `leafpeek-overlay` is not out yet (README, "The overlay"). Players have version 0.4.0, whose overlay is joined by the long code and needs `--join` when it has a key.

| When | What |
|---|---|
| **1. The site goes online with this change** | It takes numbers and addresses. Its line ends in `--join` in the same states as today, and the help names it |
| **2. The overlay with numbers is released,** on the same day | It takes numbers. Started with the site's line, `--join` included, it works |
| **3. The site goes online once more,** when the download is there | The line ends without `--join`, and the help names the download |
| **4. When overlays without numbers are not supported any more** | The long code goes from the site and the library. Not a part of this item |

### 7. Where it is built

| Part | What changes |
|---|---|
| `rust/link/` | The number with its rules, the exchange by it, and which unproved connection goes when a fifth comes. **A person reviews it** |
| `rust/overlay-program/` | The sentences, the number in the window, no browser opened |
| `web/library/src/overlay/` | `OverlayLink` takes `by: "number"`. The three new reasons. One more try after Allow |
| `official-web-app/` | The field in the strip and on the page, the sentences. Putting the line away, and what `/privacy` says and deletes |
| `web/library/src/share/` | **Nothing.** The sharing is not touched |
| `web/local-app/` (the page of `leafpeek run`) | Nothing. It uses no such overlay |

## Acceptance criteria

"Link" is `rust/link/tests/link.rs`, over a real port, and `rust/link/src/page_link/tests.rs`, from inside. "Program" is `rust/overlay-program/tests/`, with a made-up canvas. "Library" is `web/library/test/overlay/`. "Plain" and "Browser" are the site's tests of that name, the second in Chromium without a
window with a made-up overlay. "Both" is `tests/browser/overlay.test.mjs`: the real program with a made-up canvas, and a real browser. None needs a person.

| | Criterion | Checked in |
|---|---|---|
| 1 | A page that types the number joins. Both sides have the same key, and a new connection by that key joins | Link, Both |
| 2 | The seals and the key are those of `tests/overlay_link/numbers.json`, which was made once by a third program | Link, Library, Plain |
| 3 | After one wrong number the old one joins nobody, the overlay shows another, and a joining that had begun with the old right number fails | Link |
| 4 | **Four connections that were greeted for the same number open at the same moment.** With four wrong numbers: one is counted, and there is one new number. With three wrong and one right: either it joins and none is counted, or it does not and one is counted. Repeated 200 times | Link |
| 5 | After ten wrong tries the right number joins nobody, no number is shown, and a page with a key joins. Connections that ended before `open`, had a wrong form or began with an older number do not count | Link, Program |
| 6 | The number is not taken while drawings are shown, and the greeting has the same form as else. **A connection that was greeted meanwhile does not join after the drawings have gone,** also with the right number, and no key is saved | Link |
| 7 | What was sealed for another port or another address joins nobody. Nor does the overlay's own seal when it is sent back | Link |
| 8 | A stand-in overlay that guesses a number, answers nothing, or says `joined` or `refused` with a wrong `m`: it gets the messages 1 and 3 at most and no view, and the page keeps no key and gives `stranger` | Library |
| 9 | The page sends `open` only after a seal of the right form has come | Library |
| 10 | Another site's page gets 403, and 127.0.0.1 is the only address where the overlay listens | Link, Both (there already) |
| 11 | With the game shared in a page that has no key: typing the number into the strip joins the two, without a press. The sharing did not end, no tab was opened, and the page was not loaded again. Once with the overlay started after the sharing began, and once before | Browser |
| 12 | The same with the real overlay, in both orders, in a folder that has another key for this address. The program was asked to open nothing | Both |
| 13 | The browser has an old key and the overlay none: the strip says so and has the field, and the number joins | Plain, Browser |
| 14 | The strip has the field while the page reads and this browser has a refused key, or none and the line is not put away, and else not. It is not there beside the page "Overlay on the game", which has its own. It does not take the keyboard | Plain, Browser |
| 15 | The field: 482913, 482 913 and a pasted one with a line break connect at once. Five digits and letters send nothing. An address of an older overlay joins as today | Plain, Browser |
| 16 | The number is in no address, history, `localStorage`, `sessionStorage`, cookie, IndexedDB, console line or request to the site, after success and after failure | Browser |
| 17 | The number and the key are in no line of `overlay.log`, and in no error | Link, Program |
| 18 | Permission on Block: the page says where to allow it, the overlay hears nothing, and after allowing it one press joins with the same number | Browser |
| 19 | The second try, with the permission at "prompt" as the try began: **(a)** the browser says "granted", and then the connection ends; **(b)** the connection ends, and then the browser says "granted". Each gives one more try with the same number, and not a third. After (b) with the player's own press, or the link's end, in between there is none | Library |
| 20 | Each cause in Design 6's table gives its reason and its sentence. The causes are played at the real overlay's end for `number not taken` (a wrong number, an old one, drawings for another page, ten tries) and `not saved` | Link, Library, Plain |
| 21 | Started with and without `--join`, with and without a key, the overlay opens no browser | Program |
| 22 | `rust/approved.toml` and the list of the overlay's packages name no new package | `git diff`, and the repository's tests |
| 23 | The player's overlay of 0.4.0 with its key goes on without a number being typed | Program (there already) |
| 24 | No file under `web/library/src/share/` is changed | `git diff`, at the review |
| 25 | **Without the game's window** the number stands in the overlay's window and is taken. So it is before the game is there, and after the game was there, was drawn on and was closed | Program |
| 26 | While the overlay listens, a second program does not get 127.0.0.1 at its port, by any option that Rust's library or `rust/windows/tests/here.rs` can set. No source of the overlay names `SO_REUSEPORT`, nor on Windows `SO_REUSEADDR` | Link, `rust/windows/tests/here.rs`, `rust/dev/tests/repository/` |
| 27 | A `seal` or an `n` of 42 or 44 letters, with a letter that is not of that kind, or that is no text; `open` before `hello`; a second `hello`: the connection ends, nothing is counted, and the number stays | Link |
| 28 | Another `link` with the right number: `refused`, no key saved, and the overlay and the page each say which is too old. With a wrong number it is counted, and nothing is said | Link, Library |
| 29 | The key cannot be saved, with the right number: `refused` with `not saved`, no wrong try is counted, and there is a new number | Link, Library |
| 30 | When a fifth unproved connection comes, the oldest of the four ends, and the fifth joins with the right number | Link |
| 31 | At `http://localhost`, where no overlay for that address answers, the page says so with the sentence of Design 5 and speaks of no question of the browser's | Plain |
| 32 | No sentence of `SAYS` names a field or `--join` | Library |
| 33 | While the overlay with numbers is not out, the line that the site shows ends in `--join` in the same states as today, and the help names it. A made-up overlay of today that has a key for another browser is joined by following that help | Plain, Browser |
| 34 | **Putting the line away.** "I do not use the overlay" takes the line from every page and from a second tab, and it is away after loading the page again too. The sharing goes on. A browser with a key has no such button, and with a mark that was left beside a key the lines about a refused key and about a joined overlay's trouble are there all the same. "Overlay on the game" has the field and "Show it again", which brings the line back. So do typing a wrong number there, and joining. Deleting one's own data, and all data on `/privacy`, takes the mark away; `/privacy` names it, and offers its button where only the mark is kept | Plain, Browser |

**Only a person can try** the browser's real question on leafpeek.app, the number on the running game, and a Mac. The QA plan has the steps.

## Risks

| Risk | What is done |
|---|---|
| **The player expects one press, and gets six digits** | Design 1 says why. The owner agrees (Questions, 1) |
| **The field stands in the strip of players who have no overlay** | It is one line, never takes the keyboard, and one press puts it away for good (Questions, 4) |
| **Somebody puts the line away and gets an overlay later** | "Overlay on the game" stays in the side bar, with the field and "Show it again" |
| **The number on the game puzzles a player whose browser is joined** | It says "If the page asks for a number", and is gone as soon as anything is drawn |
| **Viewers of a stream see the number** | They cannot use it: the overlay can be reached from this computer alone |
| **A new overlay beside another maker's page with an older library** | It cannot be joined anew until that page is updated. One that is joined stays so. `docs/displays.md` and the release notes say it |
| **A tab of the site that was open since before the release** does not know the number | It has to be loaded again, once |
| **Between the site and the overlay's release** the strip asks for digits that no overlay shows yet | Both come on one day. "No digits?" leads to the help, which serves the older overlay |
| **A program uses up the ten tries again and again** | Such a program could also take the port. The overlay says what to do |
| **The browsers change their rules** | `docs/compatibility.md` gets a line with the versions tried |

## Questions for the owner

The first three were answered on 2 January 2027, in the owner's words below.

1. **Is typing six digits fine, in the place of one press?** The field stands above the page while the game is shared, and nothing has to be pressed. Recommended: yes. Without typing it takes three presses, two of them to confirm that two numbers are the same. **Answer:** "Sure thats fine".
2. **Is it fine that a recording of the joining, which only an administrator of the computer can make, gives the key?** Recommended: yes. Otherwise the overlay needs a new package for exchanging keys. **Answer:** "Yes, acceptable risk".
3. **May the new overlay drop the long address, and its opening of the browser, altogether?** Recommended: yes. Other makers' pages with an older library then need an update before they can be joined anew. **Answer:** "Yes".
4. **Is it fine that players without an overlay see that one line too while they share, until they press "I do not use the overlay"?** Assumed: yes. It stands in the owner's list as assumed, and the work does not wait for it.
