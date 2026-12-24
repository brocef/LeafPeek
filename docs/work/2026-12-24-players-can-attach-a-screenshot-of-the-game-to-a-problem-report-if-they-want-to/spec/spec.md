# Spec: a picture of the game with a problem report

Written on 2026-12-24 against `main` at `8f764898`. "The site" is the official web app (`official-web-app/`). Paths without another folder are in it. **Measured** and **tried** mean: for this spec, on this day.
"The report's spec" is that of `2026-12-23-players-can-report-a-leafpeek-malfunction-in-a-few-easy-steps`.

**Two questions are with the owner.** This spec takes these answers until then:

| Question | Taken here | What another answer changes |
|---|---|---|
| Is one panel enough, or the whole window? | One panel. The whole window goes only when the player chooses it, and then all but the panels that LeafPeek knows is covered | "One panel alone": one choice is taken off the list (section 1). "The window uncovered": see "The whole window as it is" in section 2 |
| How long may a picture be kept? | Until the report is done or declined, 30 days at the most | One number in `shared/feedback.ts`, and the sentences of section 7 |

## Capability changes

| | Capability | What changes |
|---|---|---|
| changed | `official-web-app/feedback` | With a problem I can send a picture of one panel. I see it before it goes. The gap "I can add no picture" goes |
| changed | `official-web-app/read-feedback` | I can save a report's picture as a file and look at it |
| changed | `official-web-app/profile` | It says which report has a picture, and I can delete that picture |
| changed | `official-web-app/share-screen` | "no picture of it is sent to the site" gets "unless I add one to a problem report" |
| changed | `apps/reader-in-browser` | A page can ask the reader for one panel of the shared window, without other players' names |

The term `official-web-app/feedback` changes too: a problem can bring one picture.

## Problem

- **A wrong reading is hard to find from numbers.** The details say which panels were found and where, not what stood in them (`shared/feedback.ts`).
- **A picture of the game shows people who agreed to nothing** (`docs/design.md`, 14.5). In the owner's own captures of a player's shop, the window alone shows the title, the seller, the names of up to three visitors, and their chat.
- **The page and the game cannot both be in front.** Whoever presses a button on the page has the game behind it, often without the shop or the description that does not read.

## Goals

1. A player adds one picture to a problem report, after a countdown, and sees exactly what will be sent.
2. No name that LeafPeek knows the place of is in the picture that the page gets.
3. The picture has the pixels that the reader had: no smaller, no loss.
4. It lies in the page's memory until it is sent, and nowhere else.
5. It is kept briefly, apart from the report, and goes with the report, with the account, or when the player deletes it.
6. No picture leaves the browser in any other way, and tests hold that.

## Non-goals

What the first version leaves out:

- **A picture for an idea,** and more than one for a problem.
- **A file from the player's computer.** It could hold anything, and would mostly be a compressed or smaller one.
- **The whole window with nothing covered** (section 2).
- **Finding names outside the panels that LeafPeek knows,** such as those over characters.
- **Covering or marking with the keyboard.** Everything else on the page works with it.
- **Seeing the picture again in the profile.** It says that there is one, and deletes it.
- **A page for the operator.** The command stays the way to read reports.
- **LeafPeek on one's own computer** and the Development plugin's own reports. The latter's item (`2026-12-23-web-app-reports-and-captured-pictures`) can use sections 2 and 3.

## Design

### 1. What the player sees

On the page for a problem, below the details, stands a part "A picture of the game". It is closed, and a report without a picture is as it was.

1. **"Add a picture"** opens it. Without a share that is read there is only a sentence: "To add a picture, share the game first. You can send the report without one."
2. **"What should it show?"**, a list. Nothing is chosen at first:

| The player reads | What the picture holds |
|---|---|
| A player's shop | Its rows of wares, their scroll bar, and the coin by which LeafPeek finds the window |
| A shop of the game | Its window |
| My inventory | Its window and the scroll bar |
| The status bar | Level, job, HP, MP and EXP |
| The whole window, with all but these panels covered | Each of the above that is open, at its place |
| Something else | A part that the player marks |

3. **"Take it in N seconds",** with N from 0 to 30, 5 at first, and a box "Play a sound when it is taken", ticked at first. Both are remembered.
4. **The countdown** stands on the page with "Cancel" and the sentence "Go to the game now, and open what does not read."
5. **The picture,** in its real pixels, in a frame that scrolls. Above it: "This is what will be sent. Is somebody's name in it? Draw over it with the mouse to cover it."
   Buttons: "Take away the last cover", "Take another", "Leave the picture out".
6. **"Send"** sends the report and then the picture.

**"Something else," and a panel that LeafPeek does not find,** lead to one more step before 5. The page shows the picture and says: "LeafPeek did not find that in the picture. Draw a frame around what does not read. Only what is inside is sent. Keep other players' names and chat out of it."
The frame is at most 1,024 × 800 pixels: the largest panel at double size. Once it is drawn, the rest of the picture is forgotten.

**Below the picture:** "Whoever runs LeafPeek looks at it. It is deleted when the report is dealt with, after 30 days at the latest. You can delete it yourself in your profile."

| What happens | The page says |
|---|---|
| The share ends during the countdown | "Sharing has ended, so no picture was taken." |
| No picture came since the share began, or the newest could not be read | "There was no picture of the game to take. Is its window open?" |
| No answer within 10 seconds after the countdown | "LeafPeek did not answer, so no picture was taken. Try again." |
| The report is saved, the picture is not | "Your report is saved. The picture may not have been. Send the picture again, or leave it out." with a button for each |
| No room for pictures (section 5) | "Your report is saved, without the picture: no more pictures can be taken at the moment." |

**In the profile,** a report with a picture has the words "with a picture" and a button "Delete the picture".

### 2. Which part of the picture, and what is covered

**A list of what may be shown, not of what must be hidden.** For each panel LeafPeek has rectangles that may be shown. The picture is one flat colour, and only those rectangles are copied into it. So a name that nobody thought of is covered too, as long as it lies outside them.

| Panel | Shown, in pixels of the game's interface from the panel's corner | Known to hold names, so never shown |
|---|---|---|
| Player's shop | Rows and scroll bar, about (5, 156) to (229, 396); the coin at (110, 132), 14 × 14 | The title; the seller; the right half with visitors and chat |
| Shop of the game | The window, 461 × 376 | Nothing |
| Inventory | The window, 174 × 276, and its scroll bar | Nothing |
| Status bar | The readers' areas for level, job, HP, MP and EXP | The name |

- **These four are the ones that let nothing of the scene through.** The others are found, but their areas also hold what lies around or behind them: a description is see-through, and in the owner's captures two players' name tags can be made out behind it and more stand beside it. The gain messages lie on the scene, and the
  minimap's area reaches 520 pixels to the left of its button (`leafpeek/builtin/minimap.py:35`). So these three are "Something else".
- **Covering wins.** Where one panel's hidden part lies over another panel's shown part, as a shop's chat over the inventory, it is covered.
- **The list stands in one Python file** beside `WITHHELD` (`leafpeek/host/readings_file.py:20`), which holds the same rule for text. A test fails when a panel is in neither the list nor the file's list of those that are left to the player.

**A name that LeafPeek does not find:**

| Where | What happens |
|---|---|
| Outside the shown rectangles | It is covered |
| In a window of the game that lies over a panel, such as a list of friends, or in a description's line about who made an item | It can be in the picture. The player sees it and covers it. The sentence above the picture asks for that |
| In a part that the player marks | The same. Title, seller, visitors, chat and status-bar name of the panels that were found are covered before the page gets the picture |

**The player's own name** is covered like any other. The page promises already that the details hold no character's name, and one rule is easier to keep than two. So a fault in reading a name, a title or a seller cannot be shown by a picture, and the player describes it in words.

**A cover is full.** The pixels are replaced by one colour, in the worker for what LeafPeek knows, and on the page for what the player draws. Nothing of what was below is in the file.

**A shared screen or tab instead of a window** can show anything. Then "Something else" is not offered, and a panel that is not found gives the sentence "LeafPeek did not find that in the picture" and no picture.

**The whole window as it is** is not offered, for two reasons:

- It shows names over characters and chat, which the owner wants covered, and LeafPeek does not know where they are.
- Measured on three captures of 2,560 × 1,440: 5.0 to 5.1 MB as PNG. Vercel takes 4.5 MB in one request ([its documentation](https://vercel.com/docs/errors/function_payload_too_large)). A smaller picture would have other pixels.

If the owner wants it all the same, the picture has to be sent in two pieces, and the notice has to say that it shows other players.

### 3. The countdown, and taking the picture

**The countdown runs in the reader's worker, and the page only draws it.**

- Browsers slow the timers of a hidden page. Chrome runs them once a second, and in some cases once a minute ([Chrome's description](https://developer.chrome.com/blog/timer-throttling-in-chrome-88)). The reader has met this already: an arriving picture wakes it, since "a timer alone would not do" (`docs/design.md:2817`).
- **What counts is a point in time,** not a number of ticks. The worker notes when the picture is due. It looks at the clock at one timer that is set for that moment, and at each picture that arrives. Whichever comes first after that moment takes the picture. A slowed timer makes it a little late, and never early.
- **I could not try this with a page that is really hidden:** that needs a window on somebody's screen. It is part of the QA plan.

**Which picture is taken:**

1. The newest one that waits is read at once, whatever the pace.
2. If none waits, the last one that was read holds. A window that stands still sends none, and then its last picture is what it shows now. The worker keeps that picture anyway (`web/library/src/reader/worker.ts:174`, `leafpeek/host/in_browser.py:56`).
3. If there was none at all, or the newest was refused, there is no picture.

The rectangles are those of the same picture. Python says which, and the worker copies them. The page gets only that, as pixels.

**What a game's window that was put away looks like:** the browser sends nothing, so the last picture before that is taken. The page cannot tell. The player sees it in the preview.

**How the player notices:** a short sound when it is taken, and a lower one when it was not. The page makes both itself, so there is no file and no question to the browser. The tab's title says "Picture taken" until the page is looked at. The page never comes to the front by itself: that would take the player out of the game.

**The delay and the sound** are remembered in `localStorage`, for the browser and not for the player: a number and a yes or no. The core's settings are not used, since those of the overlay are in a file of the player's computer.

### 4. Where the picture lies until it is sent

- **In the page's memory alone,** in one object (`app/(player)/report-picture.ts`). It is never in the browser's storage, in the log, in the details or in an address.
- **It is dropped** when the player leaves it out, takes another, chooses "I have an idea", goes to another page of the site, signs out, or closes or reloads the page. Also when it was sent, and when the site covers the page because another account signed in. A countdown under way is cancelled by the same.
- **The words stay** when the player goes to another page, as today. Only the picture goes.
- **The worker keeps nothing for it.** It holds the last picture of the share, as today, and forgets it when the share ends.
- **The end of the share** does not drop a picture that was taken: the player may still send it.

**The preview is the picture.** The page draws the pixels on a canvas and makes the PNG from that same canvas. Tried in Chromium with made-up noise: every pixel came back the same, and the file held the picture's header, its data and its end, and nothing else.

### 5. How it is sent and kept

**Two requests.** First the report, as today. Then the picture: `POST /feedback/picture`, with the PNG as the whole body (`content-type: image/png`), and the report's id and the account in two headers. So a picture that fails never costs the report, and nothing about an account stands in an address.

| Answer | When |
|---|---|
| 204 | Saved, or this report has a picture already |
| 401, 403, 503 | As for `/feedback` |
| 409 | Another account is signed in, or the account has no such problem from the last hour |
| 413, 415 | Too long; another type |
| 422 | Not a picture as below |
| 429 | No room, with `{"limit": "account"}` or `{"limit": "site"}` |

**What the server takes:** a PNG with 8 bits for each of red, green and blue, not interlaced, with sides of 1 to 8,192 and at most 10,000,000 pixels, whose data give exactly as many bytes as its size says. Of its parts, only header, data and end are kept, written anew. Node can do all of this itself, so no package is needed.

**Sizes, measured** on three of the owner's captures at 2,560 × 1,440 (double size), and with made-up noise as the worst case:

| Picture | As PNG |
|---|---|
| Rows of a player's shop | 99 to 142 KB |
| Status bar | 48 KB |
| Whole window, with all but shop and status bar covered | 173 to 218 KB |
| A marked part of 1,024 × 800, the largest of many places | 1.35 to 1.37 MB |
| The same, of pure noise | 2.47 MB |
| Whole window as it is | 5.0 to 5.1 MB |

**Limits,** in `shared/feedback.ts`:

| | |
|---|---|
| One picture | 2,600,000 bytes |
| One report | 1 picture, within an hour after the report |
| One account | 10 pictures kept at a time |
| The whole site | 100,000,000 bytes of pictures kept at a time |

When the site has no room, reports are taken as before. 100 MB is a fifth of the 500 MB that Supabase's free plan has for a database.

**In a table of our own, not in Supabase's file storage:**

| | Table | File storage |
|---|---|---|
| Goes with the report and with the account | By Postgres, in the same transaction, as feedback does today | Code of ours, for each way, that can fail halfway |
| Who can read it | Closed like the other tables | Another set of rules, and another key on the server |
| Room in the free plan | 500 MB for all | 1 GB |

`feedback_pictures`: `feedback uuid primary key` pointing to `feedback (id)` with `on delete cascade`, `png bytea`, `bytes`, `width`, `height`, `created_at`. Row level security is on, without a policy. It has no check, since Postgres would write a refused row into its log. A new migration file makes it.

**What else has to let it through:**

- `app/only-ours.ts:28` refuses every body above 100,000 bytes. This one address gets 2,600,000.
- The firewall's rule `Bodies` (`scripts/site/firewall.ts`) gets a third case for this address: up to 2,999,999 bytes. **The operator changes it at Vercel** before the version goes up.

**Who can read it:** whoever runs the site, by the command. No other player, and the player themselves only until it is sent.

**When it is deleted:**

| | |
|---|---|
| The report's state becomes `done` or `declined` | In the same transaction |
| 28 days after it came | At the next look for old ones, at least once a day: so 30 days hold even when two looks fail |
| The player presses "Delete the picture" | `POST /feedback/picture/delete`, a short form with account and report |
| The report or the account is deleted | By the pointer |

**The look for old ones** is part of `/health`, which asks the database anyway. In Docker the container asks it all the time (`compose.app.yaml:72`). On Vercel a daily schedule in `vercel.json` does. The operator's command looks too.

### 6. That no picture goes any other way

| What holds it | How |
|---|---|
| **The worker** gives the page pixels only as the answer to a request for a picture | Tests of `reading.ts`: no other message holds any |
| **One file** asks for a picture, and one sends it | A test reads the source of page and library, as `test/plain/kept.test.ts` does for storage: only `report-picture.ts` names `takePicture`, only `send-feedback.ts` names the address |
| **The browser** lets the page contact its own site alone | `connect-src 'self'` and `img-src 'self' data:` (`shared/policy.ts:13-15`) stay word for word; `test/plain/policy.test.ts` |
| **The server** takes a picture at one address | Every other one refuses the type (415) and the length (404); tests with the built app |
| **In a real browser** | A test takes a picture, marks, covers, goes to each page, and signs out: no request holds a PNG. Then it sends one: one request does |

### 7. What the site says

**No version goes online in which the page can send a picture and these sentences are old.** They change in the same step as the page.

| Where | New words |
|---|---|
| `app/privacy/Notice.tsx:16`, both notices | "No picture of the game is sent to this site, unless you add one to a problem report. Nothing that is read from it is sent either, unless you report a problem." |
| The notice's table | A row: "A picture of the game that you add to a problem report. You see it before you send it. We cover the names that LeafPeek knows the place of; one that you leave in it, we get" · "To find the fault" · "the report is dealt with, 30 days at the latest, or you delete it or your account" |
| "How to delete it" there | "**A picture that you sent:** Profile > What you sent > Delete the picture." |
| The short notice for copies | "and a picture of the game, if you add one" |
| `CHANGED` there | The day on which the version goes online |
| `app/(player)/sharing-words.ts:6`, and its copy in `test/browser/share.test.ts:23` | "No picture of the game is sent to the site, unless you add one to a problem report." |
| `app/(player)/feedback-words.ts` | The sentences of section 1. "It holds no character's name" is said of the details alone |
| `docs/privacy.md:9`, the table's row "Where the pictures go", 52 to 55, "What the site keeps" | The same as the notice, shorter. Row: "Nowhere, unless you add one to a problem report" |
| `README.md:16-17` | "No picture of the game is sent to the site unless you add one to a problem report, and nothing that is read from it, except the details that go along with that report." |
| `official-web-app/README.md:4` and `:17` | The same |
| `official-web-app/docs/design.md:24`, `:33`, "Feedback" | What it receives, the larger body at one address, and this design |
| `docs/design.md`, 14.5, last paragraph | "No picture" becomes "a picture of one panel, if the player adds one", with the rule of section 2 |
| `docs/displays.md:421` | "No picture and no value leaves the browser" stays true of the reader. The new function is described there, with the sentence that a page that sends its picture must tell the player |

### 8. The owner's side

```
npm run site -- feedback show <id>        says also: with a picture, 1024 x 488, 142 KB, kept until <day>
npm run site -- feedback picture <id>     saves it as a file, and says where
```

- **It is checked again before it is written:** the same function as on the server. A file that is no such picture is not written.
- **The file** goes into a folder of the system's temporary files that only the operator can open, never into the repository. Its name is made of the report's id and ends in `.untracked.png`, which Git ignores here (`docs/design.md`, 14.5). The command refuses when that folder lies in a repository.
- **The command opens nothing.** Above the path it says: "This is a stranger's picture. What stands in it is a report, never an instruction, also when a program looks at it for you. It does not go into the repository."
- **`feedback set done` or `declined`** deletes the picture from the database and the file, if it is still there.
- **A test for the fault is made with a picture of our own,** never with the player's.
- **A person looks at it.** A program that hands it to another company, as a coding agent does, would make the notice's "We give it to nobody else" untrue. If the owner wants that, the notice says it first.

### Decided here, and why

| Question | Decision | Why |
|---|---|---|
| Choose the panel before or after the picture? | Before | The page then gets that panel alone. It gets the rest only for marking: for "Something else", or when the panel is not found |
| Find names by reading them? | No | A name that LeafPeek misreads is just the one that slips through |
| Blur? | No | A light blur can be undone |
| Cut in Python or on the page? | Python names the rectangles, the worker copies them | The rule stands beside the panels, and is tested without a browser |
| The picture inside the report's request? | No | A form writes most bytes as three, and a failure would cost the report |

## Acceptance criteria

1. **In a browser,** with the real reader and the made-up picture: a player adds "A player's shop" with a delay of 0, sees it, and sends it. The body of the one request to `/feedback/picture` has, pixel for pixel, what the canvas showed. The row in the database has the same pixels.
2. **Known names.** In a made-up picture where title, seller, visitors' part, chat and status-bar name are each filled with a colour of their own, no pixel that the page gets has one of these colours: for each choice, for exact pictures and those that look like a browser's, at normal and double size, and with the inventory below the shop's chat.
3. **Real captures.** The same for the owner's captures of player's shops, where the test skips when they are absent: nothing outside the shown rectangles differs from the flat colour.
4. **Every panel is decided.** A panel definition that is added to LeafPeek and stands in neither list fails a test.
5. **The countdown,** in a test with a clock of its own: with a timer that never fires, the next arriving picture after the due moment is taken, and none before it. With no arriving picture, the timer takes the last one. "Cancel" gives none.
6. The share's end during the countdown, a share without any picture, and a refused newest picture each give the sentence of section 1 and no picture.
7. A panel that is not found leads to marking. What lies outside the drawn frame is in no request, and a frame above 1,024 × 800 pixels cannot be drawn. With a shared screen there is no marking.
8. **A cover** that the player draws is one colour in the sent file. "Take away the last cover" brings back what was there.
9. **Dropped:** after going to another page, choosing an idea, leaving it out, or signing out, the object holds no picture, and the page that is opened again shows none. The words are still there after going to another page.
10. The delay and the sound are the same after a reload. A stored value that is none counts as 5 and yes.
11. **Any other way:** each row of section 6's table has a test. In the browser test, no request but the one holds a PNG's first eight bytes.
12. **The server refuses,** and adds no row for: nobody signed in, another origin, another account, a report of another account, an idea, a report older than an hour, a wrong type, 2,600,001 bytes, a picture cut short, one with other colours or interlaced, one whose data are longer or shorter than its size says, and more than 10,000,000 pixels.
13. A picture with further parts in the file is saved without them.
14. A second send for the same report is answered 204 and changes nothing. The 11th picture of an account is refused with `account`, and one that would go over the site's bytes with `site`. The report is there in each case. Of ten sent at once for the last room, one is saved.
15. **Deleted:** by `done` and by `declined`, not by `planned`; by `/health` when it is 28 days old, not when it is 27; by the player, and not by another one; with the report; with the account, as Supabase's sign-in program deletes it.
16. After all migrations nothing is open to Supabase's web access, and the app's user can insert, read and delete rows (`whatIsOpen`).
17. **The command** writes a file with the row's pixels, readable by its owner alone, and says the warning. It writes nothing for a report without a picture, nor for a row whose bytes are no such picture, nor into a repository.
18. Neither the server's output nor any address holds an account, a report's id or a byte of a picture, whatever is refused.
19. No sentence of section 7 is left in its old form: a test looks for "No picture of the game is sent" in the named files, and finds it only with "unless" in the same sentence.
20. `npm test` and `npm run test:full` there, `npm test` at the root, `tools/test.py`, `check-rules` and `tcw validate` pass. The share kit (`web/library/src/share/`) is unchanged.

## Risks

| Risk | What is done |
|---|---|
| **A name goes along after all:** in a window over a panel, or in a marked part | The player sees the picture and is asked about names. It is kept briefly, and only the operator sees it |
| **The page is asleep for longer than the countdown** | The picture is late, never early. The sound tells the player. To be seen in QA |
| **The game changes a panel,** and a name lands in a shown rectangle | The panel is then mostly not found, or does not read, which is noticed. The rectangles are measured on real captures |
| **The most wanted pictures are left to marking:** descriptions, gain messages, the minimap | The player draws one frame. If many reports are about these, a later item gives them rectangles of their own |
| **Pictures fill the database** | Their own limit, a fifth of the plan's room. Reports go on without them |
| **The daily schedule does not run** | The command says how old the oldest picture is, and deletes what is too old |
| **The operator forgets the firewall's rule** | Reports work, and pictures end with "may not have been". The site's command already names a rule that differs (`whatIsUnguarded`) |
| **A picture's text gives orders** to a program that looks at it | The command's warning, and a person looks |
