# Spec: the official site has a page "Is this safe?" for players

Written on 30 December 2026 from commit cb5c018c2, and corrected the same day after two reviews. Paths without a folder in front lie in `official-web-app/`. "The browser-only item" is `2026-12-29-players-run-leafpeek-only-in-the-browser-the-overlay-is-the-one-program-on-their-computer`; its steps are those of its plan.

## Capability changes

- **New:** `official-web-app/is-it-safe`, reading before signing in what LeafPeek sees, what it never does and what nobody knows.
- **Changed:** `official-web-app/profile`, which leads to the page too.

## Problem

**A player who wonders whether LeafPeek is safe finds no short answer on the site.** Before signing in they see a sign-in button, the Terms of Service and the Privacy Policy (`app/sign-in/page.tsx`). The policy tells what is kept, in full and at length. Neither says what LeafPeek does on the player's computer, and neither speaks of the game's rules.

The answers are in the repository: the README's Disclaimer, `docs/privacy.md` and section 2 of `docs/design.md`. Few players look there.

## Goals

1. Whoever is not signed in can read the answer in under three minutes.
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
> So that you can decide for yourself.
>
> ## Does Nexon allow it?
>
> **We do not know.** LeafPeek is a fan project, not made or endorsed by Nexon. It is made to only look at pictures of the game, but we cannot promise that the game's rules allow that, or that nothing happens to your account. This goes for the overlay too. Read the game's Terms of Service, and use LeafPeek at your own risk.
>
> ## What LeafPeek sees
>
> - **Only what you choose to share,** in your browser's own list. Before that, this site sees nothing of your screen. "Stop sharing" ends it. Choose the game's window: a whole screen shows more.
> - **Other players' names and the chat are in these pictures.** LeafPeek does not read the chat. Of a player's shop that you open it keeps the title, the prices and, when it can be read, the seller's name.
>
> ## What LeafPeek never does
>
> - It never reads or changes the game's memory or files, and never looks at its network traffic.
> - It never presses a key, moves your mouse or clicks in the game.
> - It never asks for your game login. You sign in on Discord's own page.
>
> A test searches the code of our reader and overlay for known functions that reach another program's memory or network traffic, or send it keys and clicks. That is a warning and no proof, but everybody can read [the source code](https://github.com/brocef/LeafPeek).
>
> ## What stays with you, and what we get
>
> - **Your browser reads the game itself,** and keeps your settings, sessions and shops. Whoever uses the same browser on your computer can read them.
> - **Only two things send something of it over the internet.** A problem report takes along your settings, your character's level, job, EXP, HP, MP and map, technical details, and a picture if you add one. You see it all first. A party gets the name that you choose and how many of the quest's items you hold.
> - **An AI assistant from Anthropic may read your problem reports,** pictures included.
> - **We also keep** who you are at Discord, and when and from which internet address you signed in.
> - **Your browser enforces a part of this:** scripts in our pages, plugins included, can connect only to this site and the overlay. Signing in also leads through Discord and Supabase, which keeps our accounts.
>
> The [Privacy Policy](/privacy) tells the rest, such as logs, who can read what, and how you delete it.
>
> ## The overlay
>
> The overlay is a program that draws on the game what this site's page reads. **You do not need it,** and without it there is nothing to install. The following is true from version 0.5.0 on. Before, the overlay was part of a larger program that can take pictures of your screen.
>
> - It holds no code that takes pictures, reads the game or contacts the internet, and our tests check that. Your browser gives it what it draws.
> - To find the game, it asks your computer where windows are, and which program (Mac) or kind of window (Windows) each one is. It does not read their titles. It also asks where your mouse is.
> - It opens your browser to connect with this site, and when you press "Report issue".
> - It keeps its settings, a log and its key to your browser in a folder on your computer.
> - Your system warns you at the first start, because the program is not signed: neither Apple nor Microsoft can say who made it. Take it only from [our release page](https://github.com/brocef/LeafPeek/releases/latest).
>
> ## Plugins
>
> Plugins make something of what is read, such as your sessions or shop prices. This site has only LeafPeek's own, and you cannot add others.

**The version's number:** 0.5.0 is the working number of the first release that gives out the overlay as a program of its own. If the owner chooses another, it is changed here and on the page.

### What shows each sentence

"Not yet" means that the sentence becomes true with a step of the browser-only item. **The page may not go online before that.**

| Sentence | What shows it |
|---|---|
| We do not know; not made or endorsed by Nexon; no promise, for the overlay too; at your own risk | The README's Disclaimer (`../README.md:509-515`), which speaks of all of LeafPeek. Not code: **the owner confirms these words** |
| Only what you choose to share, in the browser's own list | `../web/library/src/share/share.ts`, `chooseWindow`; `../web/library/test/share/promises.test.ts`, "is the only code of the library that takes pictures" |
| Before that, this site sees nothing of your screen | The same two; `test/browser/share.test.ts:193`: before the press not even the reader is loaded. It says "this site", since the program of 0.4.0 takes pictures by itself |
| A whole screen shows more | The browser offers it, and LeafPeek asks for another choice (`CANNOT_SEE` in `app/(player)/sharing-words.ts`) |
| "Stop sharing" ends it | `test/browser/share.test.ts:871-888` |
| Names and the chat are in the pictures; LeafPeek does not read the chat | `../docs/privacy.md`, its beginning. No reader for the chat is in `../rust/reader/src/`: searched on 30 December 2026, the word stands nowhere there. `../docs/design.md`, section 18, number 5, leaves it to a design of its own. The gain messages, which are read, are another area. No test holds this, so it is looked at again before going online |
| A shop's title, prices, and the seller's name when it can be read | `../docs/privacy.md`, "What your browser keeps"; `test/browser/share.test.ts:1282` finds the visits again |
| Never the game's memory or network traffic; never a key, the mouse or a click | In a page the browser offers no way to do it. For the overlay `../rust/dev/tests/repository/rules.rs`, with the names in `../rust/leafpeek/src/rules/rules.txt`, and `../rust/windows/tests/own_only.rs`. The list has a function that moves the mouse on Windows, and none for a Mac; there `CGWarpMouseCursorPosition` and its like were searched for by hand in `../rust/`, and are not there |
| Never the game's files | The rules' list does **not** cover files. In a page the browser gives none that the player has not chosen. For the overlay **not yet:** the test of the browser-only spec's criterion 6, in step 9, which fails when anything outside its folder is read or written |
| Never asks for your game login; Discord's own page | The fields of `app/` and the library were looked through on 30 December 2026: a name for local use, the overlay's address, the words of a report, a party's name and code, and settings. None asks for a login. `shared/sign-in.ts:139`: the sign-in leads to `https://discord.com/` or nowhere |
| A test searches the code of our reader and overlay | `rules.rs` reads the Rust files of `../rust/`, of which both are made, by a list of names. It does not read the pages' own scripts in `../web/` and `app/`, nor packages by others. The sentence says no more than that; `../docs/design.md`, section 2, calls it an early warning |
| Your browser reads the game, and keeps settings, sessions and shops; who can read them | `test/plain/kept.test.ts`; `test/browser/share.test.ts:193` and `:1282`; the same in the Privacy Policy |
| Only two things send something of it: a report and a party | `test/browser/share.test.ts:193`; `test/plain/one-way-out.test.ts` for pictures; `../docs/privacy.md`, "How your browser reads the game". What the overlay gets stays on the computer, hence "over the internet" |
| What a report takes along; you see it before | `shared/feedback.ts`, `Details` and `detailsOf`; `DETAILS` in `app/(player)/feedback-words.ts`; `test/browser/feedback.test.ts:195` for the picture |
| What a party gets | `test/database/party-store.test.ts:67`; `test/browser/party.test.ts:121` |
| An AI assistant from Anthropic | `AI_READS` in `app/(player)/feedback-words.ts`; `../docs/privacy.md`, "What the site keeps" |
| We also keep | `test/database/kept.test.ts`; the table in `app/privacy/official.tsx` |
| What scripts can connect to, plugins included | `test/plain/policy.test.ts:24` and `test/browser/policy.test.ts:84` for the pages. Plugins run in the reader's worker, which may reach its own files alone: `policyOf` in `shared/reader-files.ts`, `test/browser/reader.test.ts:58` |
| Signing in leads through Discord and Supabase | `form-action` in `shared/policy.ts`; `shared/sign-in.ts:129-143` |
| You do not need the overlay | `test/browser/share.test.ts:193` uses every page without one |
| Nothing to install without it; from version 0.5.0 on; part of a larger program before | **Not yet:** step 12, and the release itself. The program of 0.4.0 can take pictures: the browser-only spec, "Problem" |
| It holds no such code, and tests check it | **Not yet:** steps 9 to 11, `../rust/dev/tests/repository/overlay_alone.rs` and `holdsNoCapture` in `../tools/build-program.mjs`. For the internet: the source test there lets one place connect, and only to 127.0.0.1, and the finished program may not name the functions that look up another computer |
| Your browser gives it what it draws | `../rust/link/src/port.rs:8`: it listens at 127.0.0.1 alone |
| The list of windows; the mouse | Mac: `../rust/mac/src/list.rs`, `info`: the program's name and the place of every window. Windows: `../rust/windows/src/look.rs`: the class of every window, which is its kind, and the place of the game's and of those above it. `../rust/mac/src/canvas.rs:449`, `../rust/windows/src/canvas.rs:626` |
| It does not read titles | **Not yet:** step 8. Today both systems' files read them |
| It opens your browser | **Not yet** as one place: step 9, `src/opens.rs`. The button is called "Report issue" (`../rust/overlay/src/settings_window.rs:295`) |
| Settings, a log and a key in a folder | **Not yet:** the same test as for files, in step 9 |
| The system warns, because it is not signed | `../README.md:195`; signing is a non-goal of the browser-only spec. Its check 8 writes down the warnings that really come |
| Only LeafPeek's own plugins | `../web/library/src/reader/work.ts:60`: a page has no other yet; the site has no button for one. The item `2026-12-29-players-load-plugins-from-files-on-the-official-site` changes it |

### When it may go online

Only when all of these are true:

1. The release with the overlay as a program of its own is out, and its download answers.
2. The table above was looked through once more, and nothing in it is "not yet".
3. The owner's specialist has seen the text, beside the Terms and the Privacy Policy.
4. The owner has said yes.

### Keeping it true

- **The words agree with the Privacy Policy** because they say less and lead to it.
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
5. As a help only, a test fails when the page's text holds one of these: "allowed by Nexon", "approved", "cannot be banned", "will not be banned", "100%", "guarantee", "legal", "completely safe".
6. As a help only, a test fails when a field for a password stands in `app/` or in the library as the site has it. A text field could ask for a login too, so the fields are looked through with the table.
7. `git diff` of the change is empty for `app/terms/`, `app/privacy/` and `app/programs.ts`, and `/robots.txt` and `/llms.txt` answer as before.
8. `/safe` breaks no rule of the site's policy in a real browser, and at 390 pixels it is no wider than the window.
9. **What decides whether the page is true is the table "What shows each sentence", and no test of its words.** Before the merge, and again before the page goes online, each line is looked at. None may be "not yet" any more when it goes online. Both results stand in the item.

## Risks

- **A sentence becomes untrue later.** Tests guard what is kept, sent and reached, and what the overlay holds. For the rest whoever changes the code has to think of this page.
- **Players read "safe" as a promise.** Therefore the first part says "We do not know".
- **"We do not know" can frighten people off.** That is the price of an honest answer.
- **A player has an older overlay.** The page names the version from which its words hold, and what was before.
- **The browser-only item changes on the way.** Then the part on the overlay has to change too; criterion 9 finds it.

## For the owner

1. **What do the game's Terms of Service say on programs like this one, and was Nexon ever asked?** The team lead puts this question to the owner. Until it is answered the page says "We do not know."
2. **The text** as a whole.
3. **The yes to going online,** once the other conditions are met.

Settled without the owner: AI assistants may not read the page for now, since the Terms name what programs may read. It can be put to the specialist with them.
