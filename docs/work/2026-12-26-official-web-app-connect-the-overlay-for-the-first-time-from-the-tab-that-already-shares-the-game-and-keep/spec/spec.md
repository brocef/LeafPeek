# Spec: joining the overlay for the first time from the browser that shares the game

Written on 2026-12-26, and revised after a review: the button on the sign-in page is gone. "The site" is the official LeafPeek web app. "The code" is the overlay's one-time code: 32 random bytes, for one use and 10 minutes.
"The key" is what both sides work out from it and keep. Paths without a folder are in `official-web-app/app/`.

## Capability changes

| | Capability | What it will say |
|---|---|---|
| changed | `official-web-app/overlay` | In the browser that shares the game, I can paste the address that the overlay printed. When it opens the site where I am not signed in, the page says where to paste it. |

No other capability changes, and no term of the taxonomy.

## Problem

- **In the tab that shares, nothing can be pressed the first time.** Its page "Overlay on the game" shows the line that starts the overlay, and says that the two are joined in another tab (`(player)/overlay-words.ts:29`).
- **The overlay opens the computer's usual browser.** If the player shares in another one, the new page belongs to the wrong browser, and nothing on it says so.
- **Whoever is signed out loses the code** (`OverlayWaits.tsx:16-22`), and is told only to sign in and open the address again. Tabs of one browser share the sign-in. So a signed-out page most likely is in another browser than the one that shares.

**What works already:** an open page takes a code that comes into its address, without being loaded again. The test at `test/browser/overlay.test.ts:196` shows it by setting `location.href`; it pastes nothing. The site tells nobody of this way.

## Goals

1. Whoever shares the game can join from that very tab, whichever browser the overlay opened.
2. A page in the wrong browser, signed in or not, says what to do.
3. All limits stay: only the player's own page draws, only their own overlay learns what the page reads, a press comes first, and the code reaches no server, no log and no storage.

## Non-goals

- A change to the overlay program, `leafpeek/host/page_link.py`, the messages between the two, or the library's part (`web/library/src/overlay/`).
- Joining before the player has signed in and agreed to the terms. It would join the wrong browser, use the code up, and let a new account join before it agreed.
- Keeping the code across a sign-in, a code that lasts longer, or starting the overlay without its line.

## Design

### 1. Why a field for the address

| Other way | Why not |
|---|---|
| The new tab passes the code to the tab that shares | It does not help between two browsers. In one browser, the tab that shares connects by itself already (`test/browser/overlay.test.ts:245`) |
| The code is kept across the sign-in | It would lie in the browser's storage, and most likely in the wrong browser |
| A short code, shown on the game | The overlay sends its proof first (`page_link.py:429-432`). Another program on the computer could try every short code against it |
| The page finds the overlay by itself | Any program at that port could say that it is the overlay |

### 2. The field

It stands on the page "Overlay on the game", in the part "This browser", with a button of its own: **Connect with this address**. The button of today keeps its name, **Connect the overlay**, and its meaning: it uses the code that came, or the key.

- **One press, or Enter,** hands the code to the page's memory (`overlay-code.ts`) and connects at once, so that Chrome may ask. A code that waited or failed before is replaced.
- **It takes** this site's own address with a code, as the overlay prints it. Spaces and line breaks are left out, since a narrow window can break the line. All else is refused with a sentence, and nothing is sent.
- **The code is not kept.** The field is emptied at the press. Spelling check and the memory for forms are off, since some browsers send text away to check it. The browser never sends the field as a form, and the code never comes into the page's address.
- **A failed try changes nothing else.** The share goes on, and the player can paste again.

### 3. When the field and the buttons show

The field is there whenever this page is not joined and a new address could help. It does not depend on `--join` in the line, because a browser with an old key learns only while it reads that the key is no longer good.

| State of the page | Field | "Connect the overlay" |
|---|---|---|
| No key and no code | yes | no |
| A code came and waits for the press | no | yes, with "Not now" |
| Connecting | no | yes, without effect |
| Joined, also when another code waits or has failed | no | only for a code that waits |
| **A code failed:** `blocked`, `unanswered`, `none`, `lost` | yes | yes: the code is still in memory, and is tried again |
| **A code failed:** `stranger` | yes | yes. Not when this browser's key may still be good |
| **A code failed:** `not taken`, `overlay too old`, `page too old` | yes | no |
| **By the key:** not tried yet, `none`, `lost` | yes | no |
| **By the key:** `ask`, `blocked`, `unanswered`, `stranger` | yes | only while this page reads |
| **By the key:** `not taken`, `overlay too old`, `page too old` | yes | no |
| **By the key:** `replaced` | only while this page reads | no: otherwise the page says that it can be closed |
| A browser that cannot share the game | no | no |

`ask` never comes from a code. The column for the button is what `overlaySays` does today.

**One correction to the line:** it also ends in `--join` while the overlay has refused this browser's key, whatever a pasted code did afterwards. Today a code that fails with `none` takes `--join` away again, and an overlay started so would make no new code.

### 4. The cases

| Case | What happens |
|---|---|
| **The new tab is in the browser that shares** | The player presses there. The tab that shares then takes the overlay over. It says "Joined", and the new tab says that it can be closed |
| **The wrong browser is signed in, and the player has not pressed** | The page says to paste the address in the other browser |
| **They pressed there** | The code is used up. The page says how to start anew for the other browser |
| **Pasted in one browser, while another still shows its button** | The first is joined. A press in the other gets `stranger`, and does not disturb the first |
| **A code that was used or is too old** | `stranger`: the overlay does not say which. The page says to close it and start it with `--join` |
| **The browser that shares has an old key** | If the overlay still knows it, the page connects by itself. If not, it gets `stranger`, and the field joins it anew |
| **An address made for another copy of the site** | Refused in the page. Its overlay would refuse this site too |

### 5. The sentences

**On the page "Overlay on the game"**

| Where | Sentence |
|---|---|
| Not joined, in place of `NOT_JOINED` | "This browser and the overlay are not joined. Start the overlay with the line above. It opens this site in a new tab: press Connect the overlay there. If you share the game in this tab, this tab then connects by itself." |
| Above the field | "Did the overlay open another browser, or did you close the new tab? Paste the address here that it printed where you started it. It works once, and for 10 minutes." |
| The same, on Windows | "To copy it, mark it and press the right mouse button. Ctrl+C can close the overlay." |
| The field's name | "Address from the overlay" |
| Something else was pasted | "This is not the address that the overlay printed. It begins with https://leafpeek.app/#/overlay/ and is followed by 43 letters, digits and signs." (with this site's own address) |
| An overlay's address for another site | "This address is for another site. Start the overlay with the line above, and paste the address that it prints then." |
| A code waits, and this page does not read | Added: "If you share the game in another browser, do not press here. Paste the address there, under Overlay on the game." |
| Joined, and this page does not read | Added: "If you share the game in another browser, close the overlay and start it again with --join at the end of the line. Then paste the new address there, under Overlay on the game." |
| A code failed with `stranger`, and there is no key | Added: "If the overlay works with another browser already, you need nothing here." |
| `CODE_FAILED` | "The code in the address did not work." It may have been pasted, not opened |

All other sentences stay, also the library's (`SAYS`).

**Where the code cannot be used** (`OverlayWaits.tsx`). It is dropped as today, and there is no button.

| Page | Sentence |
|---|---|
| Signed out | "LeafPeek's overlay wants to join this site. Do you share the game in another browser? Paste the address there that the overlay printed, under Overlay on the game. Otherwise sign in here, then paste it here, under Overlay on the game." |
| To agree | The same, with "Otherwise answer here first, then paste it here, under Overlay on the game." |
| The site cannot say who is signed in | The same, with "Otherwise wait until this site works again, then paste it here, under Overlay on the game. After more than 10 minutes, close the overlay and start it again instead." |

### 6. Documents

- **`official-web-app/docs/design.md`,** "The overlay on the game": the lines on who is not signed in and on the sign-in being away change, and the field gets a line.
- **`README.md`,** "Beside the official web app": step 2 names the field.
- **The Privacy Policy, `docs/privacy.md`, `docs/displays.md` and `docs/design.md`** stay true.

## Acceptance criteria

"Browser" is `test/browser/overlay.test.ts`, with the made-up overlay and Chromium. "Plain" is `test/plain/overlay.test.ts`.

| | Criterion | Checked in |
|---|---|---|
| 1 | In a tab that reads the game, without a key: the printed address is pasted and the button pressed once. The page says "Joined", the overlay gets a view, and the share did not end | Browser |
| 2 | The same address with a space and a line break inside joins too | Plain |
| 3 | Another text, an empty field and a code of 42 letters give the first sentence, and another site's overlay address the second. The overlay hears nothing | Plain |
| 4 | Field and button are as in the table of Design 3, for each row | Plain |
| 5 | While the page reads, a wrong code is pasted: `stranger`, and the share goes on. The right address, pasted next, joins | Browser |
| 6 | A used code and one that is too old, pasted: `stranger`, with the sentence that names `--join` | Plain |
| 7 | With an old key that the overlay refuses, while the page reads: the field is there, the line ends in `--join`, also after a paste that failed with `none`, and the right address joins | Plain |
| 8 | Two browsers: the address waits in the first and is pasted in the second, which joins. A press in the first gives `stranger` and the added sentence, and the second stays joined | Browser |
| 9 | Two tabs of one browser, as in the test at `:245`: after the press in the new tab it says that it can be closed, and the tab that reads says "Joined. The overlay is connected" | Browser |
| 10 | The two sentences on another browser are there while the page does not read, and not while it does | Plain |
| 11 | After the press the field is empty. The code is in no address, history, `localStorage`, `sessionStorage` or request to the site, also after Enter. The field has `spellcheck="false"` and `autocomplete="off"` | Browser |
| 12 | Signed out, and while the site cannot say who is signed in: the new sentence, no button, and the overlay hears nothing. After signing in, the pasted address joins | Browser, in place of the tests at `:218` and `:232` |
| 13 | The page that asks to agree has its new sentence and no button | `test/browser/agreement.test.ts` |
| 14 | `git diff` against `main` names no file under `leafpeek/` or `web/` | by hand, at the review |

**Only the owner can try** Chrome's real question, copying from PowerShell, and the game itself. The steps are in the QA plan, a comment on this item.

## Risks

| Risk | What is done |
|---|---|
| **The player joins the wrong browser** | The page says so before and after the press. It costs one new start of the overlay |
| **Ctrl+C in PowerShell closes the overlay in place of copying.** That the right mouse button copies is untried | The sentence beside the field, and a QA step |
| **A stranger talks the player into pasting an address** | It works only with a program at that port on the player's own computer, which knows the code |
| **The field is also there on days when the overlay just does not run** | It is on this one page alone, and its sentence says when it is needed |

## Question for the owner

In the first try, which browser did the overlay open, and was it the one that shared the game? The design does not wait for the answer. It would show whether the wrong browser was the cause.
