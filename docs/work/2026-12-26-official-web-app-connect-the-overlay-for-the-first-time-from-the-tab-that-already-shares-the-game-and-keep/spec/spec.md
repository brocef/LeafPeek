# Spec: joining the overlay for the first time, also from the tab that shares, and before signing in

Written on 2026-12-26. "The earlier spec" is that of `2026-12-22-the-overlay-beside-the-web-app-on-the`. "The site" is the official LeafPeek web app. "The code" is the overlay's one-time code: 32 random bytes, for one use and 10 minutes.
"The key" is what both sides work out from it and keep. Paths without a folder are in `official-web-app/app/`.

## Capability changes

| | Capability | What it will say |
|---|---|---|
| changed | `official-web-app/overlay` | I can join the overlay before I have signed in. In the tab that shares the game, I can paste the address that the overlay printed. |

No other capability changes, and no term of the taxonomy.

## Problem

**In the tab that shares, nothing can be pressed.** Its Overlay page shows the line that starts the overlay, and says that the two are joined in another tab (`(player)/overlay-words.ts:29`). It does not say that this tab then connects by itself, though it does
(`(player)/overlay.ts:55-58`).

**Whoever is signed out loses the code.** `OverlayWaits.tsx:16-22` drops it. The player has to find the printed address again, within 10 minutes.

**A likely third cause, not proved:** the overlay opens the computer's usual browser. If the player shares in another one, the new page is signed out, and nothing on it says that it is the wrong browser. The tab that shares cannot hear of the code then, since browsers share nothing.

**What already works:** pasting the address into the address bar of the tab that shares. The code is taken without loading the page again (`test/browser/overlay.test.ts:196`). The site tells nobody.

## Goals

1. Whoever shares the game can join from that very tab, whichever browser the overlay opened.
2. Whoever is signed out when the overlay opens the site can join there and then, and needs the address no second time.
3. All four limits stay: only the player's own page draws, only their own overlay learns what the page reads, a press comes first, and the code reaches no server, no log and no storage.

## Non-goals

- A change to the overlay program, `leafpeek/host/page_link.py`, the messages between the two, or the library's part (`web/library/src/overlay/`).
- Joining without the line in PowerShell or Terminal. Starting the overlay stays as it is.
- Joining on the page that asks a new account to agree. Its sentence gets plainer (Design, 3).
- Joining a browser that cannot share the game, such as Firefox.
- A code that lasts longer than 10 minutes.

## Design

### 1. The ways compared

**How each looks to the player**

| Way | Steps after the line is typed | Another browser or profile | Terminal not in sight |
|---|---|---|---|
| **A. The new tab passes the code to the tab that shares** | A new tab opens in front. The player goes back to the first tab and presses Connect | Does not work: the two browsers share nothing | Works in the same browser |
| **B. The code is kept across the sign-in** | Sign in, then press Connect | The browser that opened is joined, perhaps the wrong one | Works in the same browser |
| **C. A short code on the game, typed on the site** | Read the code on the game, type it, press Connect | Works | Works |
| **D. The tab finds the overlay, and the player confirms on both sides** | Press on the site, compare a number, press on the game | Works | Works |
| **E. Join where the code arrives, or paste the address in the tab that shares** (recommended) | Press Connect in the tab that opened. Or paste the address in the tab that shares, and press Connect there | Works by pasting | Works in the same browser. Pasting needs the terminal |

**What happens when something is in the way**

| Way | Signed out | Agreement not answered | Chrome asks for access | Code too old |
|---|---|---|---|---|
| **A** | No tab shares then, so it does not help | The same | At the press, in the tab that shares | Start the overlay again |
| **B** | Works, if the sign-in takes less than 10 minutes | The code must be kept over this page too | At the press, after the sign-in | The time runs during the sign-in. Then start again |
| **C** | Nothing is lost. Type the code after the sign-in | Type it afterwards | At the press | The overlay can show a new one |
| **D** | Nothing is lost | Nothing is lost | Before the overlay is found, so also when none runs | There is none |
| **E** | Press Connect before signing in | Paste the address afterwards | At the press, also on the sign-in page | Start the overlay again |

**What each costs**

| Way | Safety | Change |
|---|---|---|
| **A** | The code goes to every open tab of the site in this browser, in memory alone | Small, in the site. Two tabs then hold one code, and the second must drop it |
| **B** | The code lies in the browser's storage for up to 10 minutes. It breaks the library's own rule (`web/library/src/overlay/code.ts:14`) | Small. The Privacy Policy must name the code (`app/privacy/shared.tsx`) |
| **C** | Weaker, or much more work (below) | `page_link.py`, the library, the overlay's drawing, and their documents |
| **D** | Without a secret at the start, the player's eyes are the only check on both sides | The same as C, and new buttons on the game |
| **E** | As today. The code stays in the memory of one page | The site alone |

**Why not a short code (C).** The overlay sends its proof first, to whoever names the right page in `Origin` (`leafpeek/host/page_link.py:429-432`). A browser does not let another site do that, but another program on the computer can.
It could then try every short code against that proof, by itself and without asking the overlay again. A limit on wrong tries would not stop it. Only another method of proof would, one made for short passwords. That is new cryptography in the file that a person must review.

**Why not finding it by itself (D).** The overlay would have to speak with a page that has proved nothing, and any program at that port could say that it is the overlay. That gives up what the earlier spec's section 3 is built on.

**Why not A or B.** In the same browser the new tab lies in front and has the button already. After the press the tab that shares gets the key and the overlay by itself, and a test shows it (`test/browser/overlay.test.ts:245`). So A would add a walk to another tab.
B solves what E avoids: the key belongs to the browser and not to an account (`(player)/overlay-key.ts:1`), so nothing about joining needs a sign-in. Whether the browser's storage for one tab outlives the way over Discord and back is untried.

**Recommended: E.** It changes least, leaves `page_link.py` alone, and is the only way without a new risk that also helps in another browser. It meets the request's second point in another form: the *connection* outlives the sign-in, and the code need not.

### 2. In the tab that shares: a field for the address

The Overlay page gets a field and the button **Connect the overlay**, in the part "This browser".

- **When it is there:** when the line above ends in `--join`, no code waits, and the two are not connecting. So also after a code has failed, and also while no game is shared.
- **One press** takes the code from the field and connects. That press is the one in which Chrome may ask.
- **What it takes:** this site's own address with a code, as the overlay prints it. Spaces and line breaks in it are left out, since a narrow terminal can break the line. All else is refused with a sentence, and nothing is sent.
- **The code is not kept:** the field is emptied at the press. It has the browser's spelling check and its memory for forms turned off, since some browsers send text away to check it. It is never put into the page's address.

Afterwards all is as today: the page says "Joined", and an overlay that another tab had goes to this one.

### 3. Before signing in: the button where the code arrives

**On the sign-in page, and on the page shown while the site cannot say who is signed in,** the sentence of today gives way to the question and the buttons **Connect the overlay** and **Not now**. They appear only when a code came. The form for signing in stays below them.

- **It is the same class as on the player's page** (`Overlay` in `(player)/overlay.ts`), with a stand-in for the share that never reads. So no view can be sent from there, and what the overlay sends has nowhere to go.
- **After joining** the key lies in the browser. The player signs in and shares, and the page connects by itself, as it does today after a reload.
- **"Joined" stays there** also when the overlay is closed before the sign-in, since the key is kept.
- **The browser's rules allow it already:** `proxy.ts` puts the same policy on every page, and `next.config.mjs` the same permissions. That Chrome asks on the sign-in page as it does on the player's is expected, and untried.
- **The wrong browser** is named in the question, since a press there would use the code up.

**On the page that asks to agree** there is no button. The owner decided that a new account gets nothing of the site before it agrees. The code is dropped as today, and the sentence names the field. A new player rarely gets there with a code: they joined on the sign-in page before.

**If the sign-in page loads itself again,** because somebody has just signed in in another tab (`sign-in/Tabs.tsx`), a code that waits is lost. The player then stands on the Overlay page, which has the field.

### 4. Every sentence that the player reads

**On the Overlay page, not joined**

| Where | Sentence |
|---|---|
| In place of `NOT_JOINED` | "This browser and the overlay are not joined. Start the overlay with the line above. It opens this site in a new tab: press Connect the overlay there. If you share the game in this tab, this tab then connects by itself." |
| `RUNS_ALREADY`, unchanged | "If the overlay runs already, close it first: press Ctrl+C where you started it." |
| Above the field | "Did it open another browser, or did you close the new tab? Paste the address here that the overlay printed where you started it. It works once, and for 10 minutes." |
| The same, on Windows only | "To copy it, mark it and press the right mouse button. Ctrl+C can close the overlay." |
| The field's name | "Address from the overlay" |
| Under it | `ALLOW`, unchanged: "If your browser asks whether this site may access other apps on this device, choose Allow." |
| Something else was pasted | "This is not the address that the overlay printed. It begins with https://leafpeek.app/#/overlay/ and is followed by 43 letters, digits and signs." (with the site's own address) |

**On the sign-in page and while the site is away**

| When | Sentence |
|---|---|
| A code came | `ASKS`, unchanged: "LeafPeek's overlay on this computer wants to draw what this page reads. Go on only if you have just started it yourself." |
| The same | "Do you share the game in another browser? Then do not connect here. Open Overlay on the game there, at the foot of the side bar, and paste the address that the overlay printed." |
| The same | `ALLOW`, unchanged |
| After the press | "Connecting." and `ALLOW` |
| Joined | "Joined. The overlay draws once you are signed in and share the game in this browser." |
| Joined, and another tab has the overlay | `JOINED_ELSEWHERE`, unchanged: "Joined. Another tab or browser has the overlay now, so you can close this one." |
| It failed | the library's sentence for the reason (`SAYS` in `web/library/src/overlay/link.ts:31`), unchanged. A code that is too old gets the one that begins "What answers on this computer does not know this page." |
| A browser that cannot share | `NOT_HERE`, unchanged: "The overlay works together with Chrome and Edge. If it has opened this page, open the address that it printed in one of them." |

**On the page that asks to agree:** "LeafPeek's overlay wants to join this site. Answer here first. Then open Overlay on the game, at the foot of the side bar, and paste the address that the overlay printed. After more than 10 minutes, close the overlay and start it again instead."

What the overlay says on the game and in the terminal stays as it is, and stays true.

### 5. Documents

| Document | What happens |
|---|---|
| **Privacy Policy** (`privacy/shared.tsx`) and `docs/privacy.md` | They stay true: the same key, in the same place, which the site never gets. The key can now be there before the first sign-in, and the text ties it to using the overlay, not to an account. **It would become untrue** if the code were stored (way B) |
| **The site's design** (`official-web-app/docs/design.md`, "The overlay on the game") | Two lines become untrue and change: "Whoever is not signed in" and "While the sign-in is away". The page that asks to agree and the field get a line each. "It lies in the page's memory alone" stays true |
| **`README.md`,** "Beside the official web app" | Step 2 also names the field |
| **`docs/displays.md`, `docs/design.md`** | They stay true: the messages and the program do not change |

## Acceptance criteria

The browser tests use the made-up overlay and Chromium, as the ones of today do.

| | Criterion | Checked in |
|---|---|---|
| 1 | In a tab that reads the game, in a browser without a key: the printed address is pasted into the field and the button pressed once. The page says "Joined", and the overlay gets a view from that tab. The share does not end | `test/browser/overlay.test.ts` |
| 2 | The same with a space and a line break inside the address | `test/plain/overlay.test.ts` |
| 3 | Another site's address, an address without a code, a code of 42 letters, and an empty field each give the sentence. The overlay hears nothing | the same |
| 4 | The field is there exactly when the line ends in `--join`, no code waits and nothing is connecting. After a wrong code it is there again, and a right one then joins | the same |
| 5 | After the press the field is empty. The code is in no address, history, `localStorage`, `sessionStorage` or request to the site. The field has `spellcheck="false"` and `autocomplete="off"` | `test/browser/overlay.test.ts` |
| 6 | Signed out, with the overlay's address: the page asks, and the overlay has heard nothing. After the press it says "Joined". The player signs in and shares, and the overlay gets a view without another press and without the address | the same |
| 7 | The same while the site cannot say who is signed in, up to "Joined" | the same |
| 8 | From the sign-in page the overlay gets `hello`, `proof` and `nothing`, and no other kind of message | the same |
| 9 | "Not now" on the sign-in page takes the question away, and the overlay's code still works afterwards | the same |
| 10 | Signed out, with the permission refused: the page says where to change it, and a press after it was allowed joins | the same |
| 11 | Signed out, in a browser that cannot share: `NOT_HERE`, no button, and the overlay hears nothing | the same |
| 12 | Without a code the sign-in page shows nothing about the overlay, also in a browser that has a key | the same |
| 13 | The page that asks to agree has its new sentence and no button, and the overlay hears nothing | `test/browser/agreement.test.ts` |
| 14 | The list of what keeps something in the browser, and the pages' policy, are the same as before | `test/plain/kept.test.ts`, `test/plain/policy.test.ts`, both unchanged |
| 15 | `git diff` against `main` names no file under `leafpeek/` or `web/` | by hand, at the review |

The test of today that says "Sign in first" (`test/browser/overlay.test.ts:218`) gives way to criterion 6, and the one after it (`:232`) to criterion 7.

**Only the owner can try** Chrome's question on the sign-in page, copying from PowerShell, and the game itself. The steps are in the QA plan, a comment on this item.

## Risks

| Risk | What is done |
|---|---|
| **The player joins the wrong browser on the sign-in page** | The question names the case. If it happens, the Overlay page of the right browser shows the line with `--join`, which joins anew |
| **Ctrl+C in PowerShell closes the overlay in place of copying.** Microsoft's page on Windows Terminal says that Ctrl+C copies when something is marked, and else goes to the program [1]. That the right mouse button copies is untried here | The sentence beside the field, and QA step 3 |
| **A program on the computer opens the sign-in page with a code of its own** | As today on the player's page: the question is the guard. Nothing is read or sent from the sign-in page, but a press there would join that program to this browser |
| **A stranger talks the player into pasting an address** | It works only with a program at that port on the player's own computer, which knows the code |
| **The browser keeps nothing,** as with storage switched off | The joining then ends with the sign-in, and the Overlay page shows the line again |

[1] https://learn.microsoft.com/en-us/windows/terminal/customize-settings/actions, seen in a search engine's summary on 2026-12-26.
