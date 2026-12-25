# Spec: a picture of the game with a problem report

Written on 2026-12-24, and made smaller the same day after an independent review (the table at the end). Checked against `09ff2b37`. "The site" is the official web app (`official-web-app/`), and paths without another folder are in it.
**Measured** and **tried** mean: for this spec, on that day.

## Capability changes

| Changed | What changes |
|---|---|
| `official-web-app/feedback` | With a problem I can send one picture, covered but for what LeafPeek knows to be harmless, and see it before it goes. The gap "I can add no picture" goes. New gap: over a player's shop, parts of a description stay covered |
| `official-web-app/read-feedback` | I can save a report's picture as a file and look at it |
| `official-web-app/profile` | It says which report has a picture, and I can delete that picture |
| `official-web-app/share-screen` | "no picture of it is sent to the site" gets "unless I add one to a problem report" |
| `apps/reader-in-browser` | A page can ask the reader for a picture of the shared window, without the names that LeafPeek knows the place of |
| the term `official-web-app/feedback` | A problem can bring one picture |

## Problem

- **A wrong reading is hard to find from numbers.** The details say which panels were found and where, not what stood in them (`shared/feedback.ts`).
- **A picture of the game shows people who agreed to nothing** (`docs/design.md`, 14.5): in a player's shop alone the title, the seller, up to three visitors and their chat.

## Goals

1. A player adds one picture to a problem report, after a countdown, and sees exactly what will be sent.
2. Every part is covered unless LeafPeek knows it to be harmless, or the player uncovers it.
3. LeafPeek reads the sent picture as it read the whole one.
4. It is kept briefly, and leaves the browser in no other way.

## Non-goals

- **A choice of panels,** and cutting the picture to one.
- **A picture for an idea,** more than one for a problem, a file from the player's computer, or a picture of a shared screen or tab.
- **The whole window with nothing covered:** LeafPeek does not know where the names over characters are. Reading them to find them would miss just the misread ones.
- **Drawing with the keyboard.** Everything else on the page works with it.
- **Seeing the picture again in the profile,** and a page for the operator.
- **LeafPeek on one's own computer.** The Development plugin's reports (`2026-12-23-web-app-reports-and-captured-pictures`) can use sections 2 and 3.

## Design

### 1. What the player sees

Below the details of a problem stands a closed part, "A picture of the game". A report without one is as it was.

1. **"Add a picture"** opens it: "Take it in N seconds", with N from 0 to 30 and 5 at first, and "Play a sound when it is taken", ticked at first. Both are remembered. Below stands:
   "To show an item's description, hold the mouse on the item in your inventory, away from a player's shop. Over one, parts of it stay covered, and LeafPeek may miss names beside it."
2. **The countdown,** with "Cancel" and "Go to the game now, and open what does not read."
3. **The picture,** as wide as the page, or in its real pixels at a press. "This is what will be sent. LeafPeek has covered all that it does not know to be harmless. Is somebody's name still in it? Draw over it to cover it."
   Buttons: "Show one more part", "Take away the last cover", "Take another", "Leave the picture out".
4. **"Show one more part"** shows the rest of the same picture, still without the names that LeafPeek knows the place of: "Draw a frame around what does not read. Only what is inside is added. Keep other players' names and chat out of it." There is one frame. A new one takes the place of the last.
5. **"Send"** sends the report and then the picture.

**When no part was found,** step 4 comes before 3, with one more sentence: "LeafPeek has covered no names here, since it knows nothing in this picture. Look for them yourself." Without a frame there is nothing to send, and the report goes alone.

**The frame** is at most 1,200 × 800 pixels, or 600 × 400 in a picture less than 1,440 high, where the game never doubles its interface (`leafpeek/engine/analysis.py`, `decided_start`). So the widest panel fits: the status bar has 557 pixels of the interface, 1,114 when doubled.

**Below the picture:** "Whoever runs LeafPeek looks at it. It is deleted when the report is dealt with, after 30 days at the latest. You can delete it yourself in your profile."

| What happens | The page says |
|---|---|
| Nothing is shared | "To add a picture, share the game first. You can send the report without one." |
| A whole screen, a tab, or something that the browser does not name is shared | "A picture can be added only when you share the game's window alone. In what you share now, another program can lie over the game." |
| The share ends during the countdown | "Sharing has ended, so no picture was taken." |
| No picture came yet, or the newest was not taken or not read to its end | "There was no picture that could be taken. Try again, or send the report without one." |
| No answer within 10 seconds after the countdown | "LeafPeek did not answer, so no picture was taken. Try again." |
| It is larger than may be sent | "This picture is too large. Draw a smaller frame." |
| The report is saved, the picture is not | "Your report is saved. The picture may not have been." with "Send the picture again" and "Leave it out" |
| No room for it (section 5) | "Your report is saved, without the picture: no more pictures can be taken at the moment." |

**In the profile** such a report has the words "with a picture" and a button "Delete the picture".

### 2. What is covered

**A list of what may be shown, not of what must be hidden.** The picture is one flat colour as large as the window's, and only the parts below are copied into it, each at its place. So a name that nobody thought of is covered too. Numbers are pixels of the interface from the panel's corner: x, y, width, height.

| Panel | Shown | Known to hold names |
|---|---|---|
| Status bar | The badge "LV." (0, 0, 27, 13), by which the bar and the double size are found; the level (33, 0, 34, 13); the job (67, −6, 128, 11); HP, MP and EXP with their labels (207, −7, 107, 12), (316, −7, 109, 12), (428, −7, 129, 12) | The name (67, 8, 128, 11) |
| Player's shop | The coin (110, 132, 14, 18), by which the window is found; rows and scroll bar (5, 154, 224, 242) | All the rest of its window, which reaches beyond the area that is read: to about column 524 and row 406 |
| Shop of the game | The window, 461 × 376 | Nothing |
| Inventory | The window, 174 × 276, and its scroll bar (180, 44, 14, 206) | Nothing |

- **What holds names is covered last,** also where it lies over another panel's part, and also inside the player's frame. So a frame never uncovers them.
- **Descriptions, gain messages and the minimap are left to the frame.** They are see-through or lie on the scene, where players' names stand.
- **A description over a player's shop stays covered in part, also in a frame:** where it lies over the title, the visitors and the chat of a shop that LeafPeek found. The page says so before the countdown. For an item that the player does not have, this gap stays.
- **The player's own name** is covered like any other. So a fault in reading a name, a title or a seller cannot be shown by a picture.
- **A cover is full:** nothing of what was below is in the file.
- **The list stands in one Python file** beside `WITHHELD` (`leafpeek/host/readings_file.py:20`), which holds the same rule for text. A test fails when a panel is neither in it nor among those left to the frame.

**Tried with this list:** the values read from the covered picture, against those from the whole one:

| Pictures | Different values |
|---|---|
| 400 shops of players from Chrome on Windows, double size | None. In 1 the reason why a row does not read was weaker, since the mouse's hand reached out of the shown part |
| 48 pictures from Chrome on a Mac, 14 at normal and 34 at double size | None |
| 62 of the owner's own captures, as they are and as Chrome sends them from both systems; 18 of them also doubled, and at normal size in a window 1,440 high | None |
| 60 of the shops without the badge | In none was the shop found |

**A name that LeafPeek does not find** is covered outside the shown parts. It can be seen where another window of the game lies over a shown part, where a shop could not be found and lies over one, or inside the frame. The page asks the player to look for names and to cover them.

### 3. Taking the picture

**Only of a shared window.** For every other kind of share (`Surface`, `web/library/src/share/share.ts:9`) the reader refuses: another program can lie over a shown part.

**The countdown runs in the reader's worker,** and the page only draws it, since browsers slow the timers of a hidden page ([Chrome's description](https://developer.chrome.com/blog/timer-throttling-in-chrome-88)). What counts is a point in time: the worker looks at the clock at one timer set for it, and at each arriving picture. So the picture can be a little late, and never early.

**Once it is due:**

1. The reader rests as after every look. Meanwhile all pictures that waited arrive; without the rest the oldest of them would be taken (`docs/design.md`, "The pace"). It does not wait for the next turn of the pace.
2. The newest one is read. If none waits, the last one that was read holds: a window that stands still sends none.
3. **The places are looked for anew in that very picture.** Those of the engine can be of the picture before: tried, after an error in a step the kept picture is the new one and the places are the old ones. They would also miss a panel that LeafPeek leaves out because no plugin needs it.
4. **There is no picture** when the step that read it ended with an error, when looking for a panel failed, or when it was refused.

**The answer holds,** all of one moment: the covered picture; the same with only the known names covered, for the frame; and the view and the look that belong to it. **The page takes the report's details again from these,** and shows them in place of the old ones.

**An answer more than 10 seconds late is dropped:** the page has said by then that there is no picture. It looks at the clock when the answer arrives, since its own timers can be slow too.

**How the player notices:** a short sound, and a lower one when there is no picture. The tab's title says "Picture taken" until the page is looked at. The page never comes to the front by itself.

**Delay and sound** are remembered in `localStorage`. **Not tried:** the countdown in a page that is really hidden, which needs a window on somebody's screen. It is in the QA plan.

### 4. Where it lies until it is sent

- **In the page's memory alone,** in one object. Never in the browser's storage, the log, the details or an address.
- **It is dropped** when the player leaves it out, takes another, chooses "I have an idea", goes to another page of the site, signs out, or closes or reloads the page; when it was sent; and when another account signs in. The same cancels a countdown. The words stay, as today.
- **The end of the share does not drop it.**
- **The preview is the picture:** the PNG is made of the canvas that the player looks at. Tried in Chromium: every pixel came back the same, and the file held header, data and end alone.

### 5. How it is sent and kept

**Two requests.** First the report, as today. Then `POST /feedback/picture` with the PNG as its body, and the report's id and the account in two headers. So a picture that fails never costs the report, and no account stands in an address.

| Answer | When |
|---|---|
| 204 | Saved, or this report has a picture already |
| 401, 403, 503 | As for `/feedback` |
| 409 | Another account is signed in, or it has no such problem from the last hour |
| 413, 415 | Too long; another type |
| 422 | Not a picture as below |
| 429 | No room, with `{"limit": "account"}` or `{"limit": "site"}` |

**What the server takes:** a PNG with 8 bits for each of red, green and blue, not interlaced, with sides of 1 to 8,192 and at most 10,000,000 pixels, whose data fit its size exactly. Only header, data and end are kept, written anew.

**Limits,** in `shared/feedback.ts`:

| | |
|---|---|
| One picture | 2,600,000 bytes |
| One report | 1 picture, within an hour after the report |
| One account | 3 pictures kept at a time |
| The whole site | 100,000,000 bytes of pictures kept at a time |

**Sizes, measured** on the owner's pictures from Chrome at 2,560 × 1,440 and 2,732 × 1,592: covered, at most 0.6 MB; with the largest frame at the busiest of many places, at most 2.03 MB.

**In a table of our own, not in Supabase's file storage.** So it goes with the report and the account by Postgres itself, in the same transaction, and is closed like the other tables. `feedback_pictures`: `feedback uuid primary key` pointing to `feedback (id)` with `on delete cascade`, `png bytea`, `bytes`, `width`, `height`, `created_at`. It has row level security without a policy, and no check, since Postgres would write a refused row into its log.

**What else lets it through:** `app/only-ours.ts:28` refuses bodies above 100,000 bytes, and this one address gets 2,600,000. The firewall's rule `Bodies` (`scripts/site/firewall.ts`) gets a third case for it, up to 2,999,999 bytes. **The operator changes that at Vercel** before the version goes up.

**Who can read it:** whoever runs the site, by the command, and no other player. **When it is deleted:**

| | |
|---|---|
| The report becomes `done` or `declined` | In the same transaction |
| 28 days after it came | At the next look for old ones. `/health` looks, which Docker asks all the time and a daily schedule on Vercel, and so does each call of the operator's command. So 30 days hold even when two daily looks fail |
| The player presses "Delete the picture" | `POST /feedback/picture/delete` |
| The report or the account is deleted | By the pointer |

**While the database is paused,** which Supabase does after about two weeks with little use, the 30 days do not hold. Then nobody can read the picture through the site or the command either, and the first look after the pause deletes it. The notice says so. A backup that is put back can bring deleted pictures back, so `docs/official-site.md` tells the operator to call the command then.

### 6. That no picture goes any other way

- **The worker** gives pixels only as the answer to a request for a picture: no other message holds any.
- **One file asks and one sends:** in the source, only `report-picture.ts` names `takePicture`, and only `send-feedback.ts` the address.
- **The browser** lets the page contact its own site alone: `connect-src 'self'` and `img-src 'self' data:` (`shared/policy.ts:13-15`) stay word for word.
- **The server** takes a picture at one address. Every other one refuses the type (415) and the length (404).
- **In a real browser,** a test takes a picture, draws, goes to each page and signs out: no request holds a PNG. Then it sends one: one request does.

### 7. What the site says

**These sentences change in the same step as the page.** No version goes online with one and without the other.

| Where | What it says then |
|---|---|
| `app/privacy/Notice.tsx:16`, both notices | "No picture of the game is sent to this site, unless you add one to a problem report. Nothing that is read from it is sent either, unless you report a problem." |
| Its table, a new row | "A picture of the game that you add to a problem report. You see it before you send it. LeafPeek covers what it does not know to be harmless; what you uncover, and a name that you leave in it, we get" · "To find the fault" · "the report is dealt with, 30 days at the latest, or you delete it or your account. If the site stands still for longer, it goes as soon as the site runs again. A copy that we saved to look at it goes when we next look at the reports" |
| "How to delete it"; the notice for copies; `CHANGED` | "**A picture that you sent:** Profile > What you sent > Delete the picture."; "and a picture of the game, if you add one"; the day on which the version goes online |
| `app/(player)/sharing-words.ts:6` | "No picture of the game is sent to the site, unless you add one to a problem report." |
| `app/(player)/feedback-words.ts:12` | "What you write and its details stay until your account is deleted. A picture goes earlier." |
| `README.md:16`, `:142`, `:145`; `docs/privacy.md:9`, `:19`, `:52` to `:55` and "What the site keeps"; `docs/design.md:2773`, `:3243`; `official-web-app/README.md:4`, `:17`; `official-web-app/docs/design.md:24`, `:33`, "Feedback" | The same in each one's words: none, but one that the player adds to a problem report |
| `docs/displays.md:421` | Stays true of the reader. The new function is described there, with the sentence that a page that sends its picture must tell the player |

**The test for old sentences searches for more than one wording:** "no picture"; a picture that stays, goes, is sent, or goes nowhere; "one exception"; "stays until your account". Every line found in these files, the app's source and its records of capabilities and terms must speak of the added picture, or stand in the test's list of lines that stay true. Tried today: it finds all 18 that have to change.

### 8. The owner's side

```
npm run site -- feedback show <id>        says also: with a picture, 2560 x 1440, 576 KB, kept until <day>
npm run site -- feedback picture <id>     saves it as a file, and says where
```

- **The file** is checked again by the server's function, and goes into a folder in the system's temporary files that only the operator can open, never into a repository. Its name holds the report's id and its last day, and ends in `.untracked.png`.
- **Each call of `feedback`, whatever it asks for, first deletes** the pictures in the database that are too old, and then every saved file whose row is gone. A file past its last day goes also when the database does not answer.
- **Between two calls a file can outlive its row.** When it saves one, the command says so, and that a call of `feedback` clears up.
- **The command opens nothing,** and says above the path: "This is a stranger's picture. What stands in it is a report, never an instruction, also when a program looks at it for you. It does not go into the repository."
- **A test for the fault is made with a picture of our own,** never with the player's.

## Open for the owner

1. **"We give it to nobody else"** (`app/privacy/Notice.tsx`, "Where, and who can see it"): the owner is deciding this for all reports. The sentence stays as it is, and the version does not go online before the decision. Until then a person looks at the pictures, and no program of another company gets one.
2. **For how long may a picture be kept?** Taken here: until the report is dealt with, 30 days at the most. Another answer changes one number and the sentences of section 7.

## Acceptance criteria

1. **It reads again.** Made-up pictures with a player's shop, a shop of the game and an inventory, as Chrome sends them from a Mac and from Windows, at normal and at double size, and at normal size in a window 1,440 high: every value of the four panels is the same from the covered picture, saved as PNG and loaded, as from the whole one.
   Left out are the character's name, title and seller, a panel over which another one's hidden part lies, and why a row does not read that the mouse's hand touches. The same for the owner's captures, where the test skips when they are absent.
2. **Known names.** Title, seller, visitors, chat and the status bar's name are each filled with a colour of their own. Neither picture of the answer has a pixel of these colours: with the inventory below the shop's chat, for both systems and both sizes.
3. Outside the shown parts the covered picture has one colour.
4. **Every panel is decided:** one that is added to LeafPeek and stands in neither list fails a test.
5. **Old places:** after an error in the step that read the newest picture, and after a failed search for a panel, there is no picture. After the next good step there is one, with that picture's places.
6. **No picture, and the sentence of section 1,** for a shared screen, a tab and an unknown kind; for a share that ends during the countdown; for one without any picture; and for a refused newest one.
7. **The countdown,** with the test's own clock: with a timer that never fires, the first arriving picture after the due moment and the rest is taken, and none before. With no arriving picture, the timer takes the last one. "Cancel" gives none.
8. **Not an older one:** of three pictures that arrive during a long look, with the due moment in it, the third is taken.
9. **Late:** an answer 10.1 seconds after the due moment is dropped. The page holds no picture, and still says that LeafPeek did not answer.
10. **One moment:** when values change between the opening of the page and the picture, the shown and sent details are those of the picture.
11. **The frame:** only what is inside is added, a second one replaces the first, and none is larger than section 1 says. A whole doubled status bar fits. Over a shop's chat it adds none of its pixels.
12. **No part found:** the page says so, and without a frame no picture is sent.
13. **A cover** by hand is one colour in the sent file, also over the frame. "Take away the last cover" brings back what was there.
14. **Dropped** in each case of section 4: the page holds no picture, and the words are still there after going to another page. Delay and sound are the same after a reload, and a stored value that is none counts as 5 and yes.
15. **In a browser,** with the real reader: a player adds a picture with a delay of 0, sees it, and sends it. The one request to `/feedback/picture` and the row in the database have, pixel for pixel, what the canvas showed.
16. **Any other way:** each point of section 6 has a test.
17. **The server refuses,** and adds no row for: nobody signed in, another origin, another account, another account's report, an idea, a report older than an hour, a wrong type, 2,600,001 bytes, more than 10,000,000 pixels, and a file that is not as section 5 says. Further parts of a file are not saved.
18. A second send for the same report is answered 204 and changes nothing. An account's 4th picture is refused with `account`, and one over the site's bytes with `site`; the report is there all the same. Of ten sent at once for the last room, one is saved.
19. **Deleted:** by `done` and by `declined`, not by `planned`; by `/health` and by the command at 28 days, not at 27; by the player, and not by another one; with the report; with the account, as Supabase's sign-in program deletes it.
20. After all migrations nothing is open to Supabase's web access, and the app's user can insert, read and delete rows (`whatIsOpen`).
21. **The command** writes a file with the row's pixels, readable by its owner alone, with the warning; none for a report without a picture, for bytes that are no such picture, or into a repository. Each call deletes a saved file whose row is gone, and leaves one whose row is there. With the database away it deletes one past its last day.
22. Neither the server's output nor any address holds an account, a report's id or a byte of a picture, whatever is refused.
23. The search of section 7 finds no line that is old.
24. `npm test` and `npm run test:full` there, `npm test` at the root, `tools/test.py`, `check-rules` and `tcw validate` pass. The share kit (`web/library/src/share/`) is unchanged.

## Risks

| Risk | What is done |
|---|---|
| **A name goes along after all:** in a window over a shown part, or in the frame | The player sees the picture and is asked about names. It is kept briefly, and only the operator sees it |
| **The covered picture is taken for a doubled one.** Flat colour looks doubled, and at normal size in a high window the test for it came to 0.91, where 0.95 decides | Criterion 1 has this case. Showing less of the status bar brings it nearer to the limit |
| **The page sleeps for longer than the countdown** | The picture is late, or there is none and the page says so. To be seen in QA |
| **Descriptions, gain messages and the minimap need the frame** | If many reports are about these, a later item gives them parts of their own |
| **The firewall's rule is not changed** | Reports work, and pictures end with "may not have been". The site's command names a rule that differs (`whatIsUnguarded`) |

## What became of the review's findings

| Finding | Result |
|---|---|
| The first version gets smaller | Taken in, as decided. The covers by hand stay, since the request asks for them |
| 1. A sent picture does not read again | Right. The rectangle of the shop's rows was wrong too: the scroll bar's arrow begins at row 154, not 156, and the bar did not read in 16 of 60 shops. And the shop's window is wider than the area that is read |
| 2. Old places on a new picture | Right, seen in a trial. No picture then, and the places are looked for anew |
| 3. Only a shared window | Taken in. The reader itself refuses, so it holds for every page |
| 4. The frame is too narrow; a description over a shop | Right. 1,200 × 800, and half in low windows, which it would otherwise uncover nearly whole. The page names the inventory, and the rest is a named gap |
| 5. Details and picture of one moment | Taken in: they come in one answer |
| 6. The operator's saved file | Taken in. That one can stay between two calls is said by the command and in the notice |
| No part found; late answers; an older waiting picture; three pictures for each account | Taken in: criteria 12, 9, 8 and 18 |
| 28 days while the database is paused | Taken in, also in the notice |
| Promises missing from the list | Four were missing. `docs/privacy.md:9` and `official-web-app/README.md:4` stood there already, and stay |
| "We give it to nobody else" | Unchanged, and open for the owner |

## After the second look (2026-12-24): these hold over the text above

1. **Criterion 2 is for sizes at which the part is found.** At normal size from a Mac a player's shop is not found, so nothing of it can be uncovered. The frame's picture then hides neither title, seller nor chat. So "Look for names yourself" stands at **every** frame, and not only where nothing was found.
2. **The maker's line of an item's description** ("<player>'s") can hold a name, and a description can lie over a part that is uncovered. LeafPeek finds descriptions: their maker's line is covered last, over everything else. With a test.
3. **"Leave it out" after "may not have been"** also asks the site to delete the picture, since it can have been saved.
4. **The notice** says that a deleted account goes "at once, with all that we keep", but a file that the operator saved lives until the next call of the command. The notice says so.
5. **A report that is already `done` or `declined`** takes no picture any more.
6. **After "Leave the picture out"** the page says which details still go.
7. **The address for pictures opens with the last step,** together with the new notice, so that no copy of the app takes pictures while its notice says that it gets none. That step is merged only after the owner has decided on "We give it to nobody else".

**Left out of the first version:** the second sound, two different words for the limits of an account and of the site, and the test that searches the wording: the promises are searched once by hand, and the list goes into the implement round.

**Still to be measured in step 1:** the shop window's edges, so far from one capture.

## What building steps 1 to 3 showed (2026-12-24): this holds over the text above

1. **The window of a player's shop is 523 × 406,** not 524: measured on 182 different shops.
2. **More is covered than the table of section 2 says,** each time LeafPeek is not sure:
   - A shop's window is found by its coin, also a poorly seen one, or by the two arrows of its scroll bar. Its rows are shown only with a second mark of the shop.
   - Without the status bar, the places where the character's name and a shop could be are covered at both sizes.
   - The maker's line of a description is covered unless it is certain that no description is there. A box in a description's colours that LeafPeek does not find as one hides the whole part below it.
3. **A name can still be in the frame's picture** when another window hides both the coin and an arrow of a shop. The first rule for the covered picture left it there too, where that shop lay over the inventory (review of round 2). Since round 3 it does not: see the last section.
4. **The sentence at the frame** joins the spec's two: LeafPeek does not know every name in the picture, so the player is asked to look at every frame.

## What building steps 3 to 6 showed (2026-12-24): this holds over the text above

1. **28 days at the most** is what the player is told. The site deletes after 26, so that two daily looks can fail.
2. **A picture follows its report's mark** for the AI assistant. The form and the notice name the picture beside the words and the details, for problems at the official site alone. A copy of the app names no assistant.
3. **While nobody knows whether a picture was saved,** the page sends nothing else, until the player sends it again, leaves it out, or goes to another page. Then the page says once that it may have been saved, and that the profile tells.
4. **Enter in the fields for the picture** does not send the report.

## What the review of round 2 changed (2026-12-24): this holds over the text above

1. **A piece is shown only when its own pixels prove that nothing lies over it.** The table of section 2 says where such pieces are, no longer what is shown. The proofs are in `docs/design.md`, section 12.5. A piece that cannot be proven is covered.
2. **So the covered picture can hold less than before:** a row, a slot or a number that something lies over is covered whole, also where it could still be read. Where nothing lies over a panel, every value reads as from the whole picture, but for a few slots and rows whose item reaches far over the border.
3. **A report takes one picture, once.** After the picture is deleted, the report takes no other. The page says so before a player deletes it.
4. **28 days at the most** is what the player is told. The site deletes after 25, so that two daily looks can fail.
