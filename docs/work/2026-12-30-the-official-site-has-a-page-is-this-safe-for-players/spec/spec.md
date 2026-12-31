# Spec: the official site has a page "Is this safe?" for players

Written on 30 December 2026 from commit cb5c018c2. Paths without a folder in front lie in `official-web-app/`. "The browser-only item" is `2026-12-29-players-run-leafpeek-only-in-the-browser-the-overlay-is-the-one-program-on-their-computer`; its steps are those of its plan.

## Capability changes

- **New:** `official-web-app/is-it-safe`, reading before signing in what LeafPeek sees, what it never does and what nobody knows.
- **Changed:** `official-web-app/profile`, which leads to the page too.

## Problem

**A player who wonders whether LeafPeek is safe finds no short answer on the site.** Before signing in they see a sign-in button, the Terms of Service and the Privacy Policy (`app/sign-in/page.tsx`). The policy tells what is kept, in full and at length. Neither says what LeafPeek does on the player's computer, and neither speaks of the game's rules.

The answers are in the repository: the README's Disclaimer, `docs/privacy.md` and section 2 of `docs/design.md`. Few players look there.

## Goals

1. Whoever is not signed in can read the answer in about two minutes.
2. Every sentence is true for the code that goes online with it, and this spec names what shows it.
3. The page says plainly what is not known, first of all whether Nexon allows LeafPeek.

## Non-goals

- Any change to the Terms of Service or the Privacy Policy. Both wait for the owner's specialist.
- A legal statement, or a view on what the game's rules mean.
- Letting AI agents and crawlers read the page. The Terms say that programs may read four addresses "and nothing else here", so `/robots.txt`, `/llms.txt` and the text for programs stay as they are.
- Plugins by other people. The site has none, and the item that brings them changes this page (below).
- A page for a copy that somebody else runs.

## Design

### The page

- **Address and title:** `/safe`, "Is this safe?".
- **Made like the licences' page** (`app/licences/page.tsx`): the card `TextPage`, one `Card` for each part. It asks neither Supabase nor who is signed in, and `proxy.ts` renews no sign-in for it. So it opens whatever else is away.
- **Only on the official site.** On a copy the address answers 404 and no link leads to it, as `/llms.txt` does: what a copy keeps, and whether it was changed, we do not know.
- **Where it is linked:** at the foot of the sign-in page, before anybody gives their name, and in the profile beside the Privacy Policy.
- **Its text stands in one file,** `app/safe/words.tsx`, so that the owner can change it there.

### The whole text

> # Is this safe?
>
> What LeafPeek sees, what it never does, and what we do not know, so that you can decide for yourself.
>
> ## Does Nexon allow it?
>
> **We do not know.** LeafPeek is a fan project. Nexon did not make it and does not endorse it.
>
> LeafPeek is made to only look at pictures of the game. That is no promise that the game's rules allow it, or that nothing can happen to your account. Read the game's Terms of Service, and use LeafPeek at your own risk.
>
> ## What LeafPeek sees
>
> - **Only the window that you share.** You choose it in your browser's own list. Before that, LeafPeek sees nothing of your screen.
> - **Choose the game's window, not the whole screen.** A whole screen shows more than the game.
> - **Other players' names and the chat are in these pictures too.** When you look at a player's shop, LeafPeek keeps its seller's name in your browser, with the prices.
> - **"Stop sharing" ends it.**
>
> ## What LeafPeek never does
>
> - It never reads or changes the game's memory or files, and never looks at its network traffic.
> - It never presses a key, moves your mouse or clicks in the game.
> - It never asks for your game login. You sign in with Discord, on Discord's own page.
>
> Tests search our source code for functions that could do the first two. They are an early warning and no proof. Everybody can read [the source code](https://github.com/brocef/LeafPeek).
>
> ## What stays with you, and what we get
>
> - **Your browser reads the game itself.** No picture of the game is sent to this site, unless you add one to a problem report.
> - **Your settings, your sessions and the shops that you looked at stay in this browser.** Whoever uses the same browser on your computer can read them.
> - **We keep** who you are at Discord, when and from which internet address you signed in, and what you report to us. If you join a party, we also get the name that you choose for it and how many of the quest's items you hold, and your party sees them.
> - **The browser holds our pages to this in part:** it lets them contact only this site and LeafPeek's overlay on your own computer.
>
> The [Privacy Policy](/privacy) tells the rest: who else can read it, for how long it is kept, and how you delete it.
>
> ## The overlay
>
> The overlay is a small program that draws on top of the game what this page reads. **You do not need it.** Without it there is nothing to install.
>
> - It holds no code that takes pictures, reads the game or contacts the internet. Our tests check that.
> - To find the game, it asks your computer for the list of open windows: what each belongs to, and where it is. It does not read their titles. It also asks where your mouse is.
> - It gets what it draws from your browser, on your own computer.
> - It keeps its settings, a log, and the key by which it knows your browser, in a folder on your computer.
>
> ## Plugins
>
> Plugins are the parts of LeafPeek that make something of what is read, such as your sessions or the prices in shops. This site has only LeafPeek's own. You cannot add one by somebody else here.

### What shows each sentence

"Not yet" means that the sentence becomes true with a step of the browser-only item. **The page may not go online before that.**

| Sentence | What shows it |
|---|---|
| We do not know; a fan project; Nexon did not make it and does not endorse it; no promise; at your own risk | The README's Disclaimer (`../README.md:509-515`). Not code: **the owner confirms these words** |
| Only the window that you share, in the browser's own list | `../web/library/src/share/share.ts`, `chooseWindow`; `../web/library/test/share/promises.test.ts`, "is the only code of the library that takes pictures" |
| Before that it sees nothing | `test/browser/share.test.ts:193`: before the press not even the reader is loaded |
| A whole screen shows more | The browser offers it, and LeafPeek asks for another choice (`CANNOT_SEE` in `app/(player)/sharing-words.ts`) |
| Other players' names and the chat; the seller's name is kept with the prices | `../docs/privacy.md`, "What your browser keeps"; `app/privacy/shared.tsx`, `InYourBrowser`; `test/browser/share.test.ts:1282` finds the shop visits again |
| "Stop sharing" ends it | `test/browser/share.test.ts:871-888` |
| Never memory, files, network traffic; never a key, the mouse or a click | `../rust/dev/tests/repository/rules.rs` searches all of `rust/`, from which the page's reader is built too; `../rust/windows/tests/own_only.rs` for windows. In a page the browser offers no way to do either |
| Never asks for your game login | No password field is in `app/` or in the library (searched on 30 December 2026). A new test holds it |
| Discord's own page | `shared/sign-in.ts:139`: the sign-in leads to `https://discord.com/` or nowhere |
| Tests search the source code; no proof | `rules.rs`, as above; `../docs/design.md`, section 2, "How the rules are checked" |
| No picture is sent, but for a report | `test/plain/one-way-out.test.ts`; `test/browser/share.test.ts:193`; `test/browser/feedback.test.ts:232` |
| Settings, sessions and shops stay in the browser; who can read them | `test/plain/kept.test.ts`; `test/browser/share.test.ts:1282`; the same words in the Privacy Policy |
| What we keep; the party | `test/database/kept.test.ts`; `test/database/party-store.test.ts:67`; the table in `app/privacy/official.tsx` |
| The browser lets the pages contact only two places | `test/browser/policy.test.ts:84`; `test/plain/policy.test.ts:24` |
| You do not need the overlay | `test/browser/share.test.ts:193` uses every page without one |
| Without it nothing to install | The same test. The release holds the overlay alone: **not yet**, step 12 |
| The overlay holds no such code, and tests check it | **Not yet:** steps 9 to 11, `../rust/dev/tests/repository/overlay_alone.rs` and `holdsNoCapture` in `../tools/build-program.mjs`. The program of 0.4.0 can take pictures |
| The list of windows and their owners; the mouse | `../rust/mac/src/list.rs`, `../rust/windows/src/look.rs`; `../rust/mac/src/canvas.rs:449`, `../rust/windows/src/canvas.rs:626` |
| It does not read titles | **Not yet:** step 8. Today `../rust/mac/src/list.rs` reads them |
| From your browser, on your own computer | `../rust/link/src/port.rs:8`: it listens at 127.0.0.1 alone |
| Settings, a log and a key in a folder | **Not yet:** the test of the browser-only spec's criterion 6, in step 9 |
| Only LeafPeek's own plugins | `../web/library/src/reader/work.ts:60`: a page has no other yet; the site has no button for one. The item `2026-12-29-players-load-plugins-from-files-on-the-official-site` changes it |

### Keeping it true

- **The words agree with the Privacy Policy** because they say less and lead to it. Where both say the same, the page takes the policy's own words, as in "No picture of the game is sent to this site, unless you add one to a problem report."
- **The tests that name the Privacy Policy** when something more is kept (`test/plain/kept.test.ts`, `test/database/kept.test.ts`) name this page beside it.
- **The item on plugins from files** gets a comment that this page's last part has to change with it, and must then say what such a plugin can and cannot do.

Rejected:

- *A part of the Privacy Policy.* That text is with the specialist, and is long already.
- *Only a link to the repository's documents.* They are written for whoever looks at the code.
- *Going online now, without the part on the overlay.* A player would then read nothing of the program that worries people most, and the program of 0.4.0 can still take pictures.

## Acceptance criteria

1. On the official site `/safe` answers 200 without a sign-in, with every sentence of "The whole text", word for word, in the server's HTML. A test compares.
2. It is the same for somebody who is signed in, with a pass that has run out, and not signed in. It opens within 2 seconds while Supabase never answers or refuses connections, and sets no cookie.
3. On a copy `/safe` answers 404, and neither the sign-in page nor the profile leads to it.
4. On the official site a link "Is this safe?" to `/safe` stands on the sign-in page and in the profile.
5. A test fails when the page's text holds one of these: "allowed by Nexon", "approved", "cannot be banned", "will not be banned", "100%", "guarantee", "legal", "completely safe".
6. A test fails when a field for a password stands in `app/` or in the library as the site has it.
7. `git diff` of the change is empty for `app/terms/`, `app/privacy/` and `app/programs.ts`, and `/robots.txt` and `/llms.txt` answer as before.
8. `/safe` breaks no rule of the site's policy in a real browser, and at 390 pixels it is no wider than the window.
9. Before the merge each line of "What shows each sentence" is looked at again, and none is marked "not yet" any more. The result stands in the item.

## Risks

- **A sentence becomes untrue later.** Tests guard what is kept, sent and reached, and what the overlay holds. For the rest whoever changes the code has to think of this page.
- **Players read "safe" as a promise.** Therefore the first part says "We do not know".
- **"We do not know" can frighten people off.** That is the price of an honest answer.
- **The browser-only item changes on the way.** Then the part on the overlay has to change too; criterion 9 finds it.

## For the owner

Only the owner can decide these:

1. **The text,** above all "Does Nexon allow it?". *Proposed: as it stands.* If Nexon was ever asked, or has answered, the page should say so.
2. **Whether the specialist sees it** with the Terms and the Privacy Policy, since it speaks of the game's rules and of data. *Proposed: yes, before it goes online.*
3. **When it goes online:** only with their word, as every version of the site. *Proposed: together with the release of the overlay as a program of its own.*

Can be settled without them: whether AI assistants may read the page, so that somebody who asks one gets the answer. *Proposed: not now.* It needs a change of the Terms, and can be put to the specialist with them.
