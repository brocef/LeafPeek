# Spec: the page tells a player when their overlay is out of date

Written on 30 December 2026 from commit cb5c018c2, and corrected the same day after two reviews. Paths without a folder in front lie in `official-web-app/`. "The browser-only item" is `2026-12-29-players-run-leafpeek-only-in-the-browser-the-overlay-is-the-one-program-on-their-computer`.

## Capability changes

One record changes, `official-web-app/overlay`: the page about the overlay says when a newer one is out, and leads to it.

## Problem

**A player does not learn of a newer overlay.** The page speaks of an old one in two cases only:

- The connection's number differs. Then the two do not join: "This overlay is too old for this site." (`app/(player)/overlay-words.ts:90`).
- The overlay does not know a drawing. Then "Needs a newer overlay" stands in its place (`docs/displays.md` of the repository, "What an older overlay gets").

A version that only mends faults changes neither number.

**The page has the overlay's version already.** The overlay says it in `joined`, as `leafpeek` (`../rust/link/src/page_link.rs:459`). The library gives it on as `OverlayState.overlay` (`../web/library/src/overlay/link.ts:49` and `:264`), and the page shows it: "Joined. The overlay is connected, LeafPeek 0.4.0."

**A correction of the request:** it says that an overlay of 0.4.0 says no version. It does say it (tag `v0.4.0`, `rust/server/src/page_link.rs:458`), and so do 0.2.0 and 0.3.0 (`leafpeek/host/page_link.py` at their tags). What 0.4.0 leaves out is the number `elements`. So no overlay needs a rule of its own here.

**What is missing** is only that the page knows which version is the newest.

## Goals

1. On the page about the overlay, a player reads that a newer one is out, and gets to the download.
2. A player whose overlay is older but connects is not disturbed anywhere else.

**A part of the request is answered later:** the clear word for a version that mends something about safety. Why stands under "Rejected".

## Non-goals

- An overlay that updates itself, or asks anywhere for a newer version.
- Any change in `rust/` or `web/`, the connection with the page included.
- A warning about a fault that matters for safety, and refusing an overlay for one.
- A word on the overlay itself, or on LeafPeek's local page.
- Remembering what the player has read or put away.
- Telling players whose overlay never connects.

## Design

### How the page knows the newest version

**It stands in the site's own code,** as `NEWEST` in a new file `app/(player)/overlay-age.ts`: the newest overlay that is given out, 0.4.0 today.

It comes to the browser with the page. Nothing is asked of GitHub or of anybody else, by the page, the server or the overlay. A page that was open before learns of it as of every new version of the site: it is told to reload.

**It is set in the same commit as the release notes** (`../CONTRIBUTING.md`, "Making a version", step 2). A test compares the two, so that it is not forgotten, and would fail on `main` in between.

**The site goes online only once the release is there.** Until then `main` names a version that nobody can get. So step 10 there gets two lines at its end: look that the release page of this version answers to somebody who is not signed in, and only then bring the site online. `docs/official-site.md`, "Bringing a new version", says the same.

**A release that is withdrawn** (`../CONTRIBUTING.md`, end of step 10) gets a line in its notes that begins with `**Withdrawn`. The test passes over notes with such a line, and `NEWEST` goes back to the version before. No list of such versions is needed, and whoever reads the notes sees it too. An overlay of the withdrawn version is then newer than `NEWEST`, and nothing is said of it.

Rejected:

- *The version of the reader that the site gives out* (`leafpeekVersion()` in `shared/version.ts`). It is that of the source, which can be ahead of the last release. The page would tell of a download that is not there.
- *A setting at Vercel.* It could change without a new version of the site, but no test could compare it, and nobody would see it in the repository.
- *A second value for faults that matter for safety, with a warning on every page.* The first version of this spec had it (`safeFrom`). No such fault is known. On the day that one is, the site needs a new version anyway, and the warning can then name the real fault and the versions that have it. One threshold cannot: it would accuse versions from before the fault came in, and pass over a fault in the newest one. Nothing has to be prepared in the overlay for that day, since it says its version already.
- *A question to GitHub.* The site's rules for the browser allow no such connection, and LeafPeek asks nobody by itself.

### What is compared

A version counts only when it is three numbers with dots, such as `0.4.0`. They are compared as numbers, so 0.10.0 is newer than 0.9.0.

| The overlay's version | Result |
|---|---|
| older than `NEWEST` | older |
| the same or newer | nothing |
| anything else, such as `0.5.0-dev`, or none | nothing |

**Why nothing is said of a missing or odd version:** every overlay that was given out and can join says three numbers. Whoever has another built it themselves. The sentence is only a help, and no word on safety hangs on it, so a needless one would be the worse mistake.

The version is what the overlay says of itself, after it has proved that it knows the key.

### What the player sees

**For an older overlay,** after "Joined. …" on the page about the overlay, as ordinary text: "A newer overlay is out: LeafPeek 0.5.0. Yours still connects, but it may not show everything." Then how to update, and the download. The overlay goes on drawing.

**For every other,** the page is as today.

- **"Calmly and once"** means: in one place, to which the player goes by themselves. No other page speaks of it, there is nothing to put away, and nothing is kept in the browser.
- **How to update** is the passage that "This overlay is too old for this site." has today (`UPDATE_IT` and its link). It gets one more link, "Download the newest version", to `https://github.com/brocef/LeafPeek/releases/latest`. That address always leads to the newest release, so it names no number.
- **While a code waits** or a connection is being made, the page says what it says today. The sentence comes back with the plain "Joined."

### When it is built

After step 13 of the browser-only item, which rewrites the same texts for the program with the overlay alone. It can go online with that release. Then an overlay of 0.4.0 is the first of which it is said.

## Acceptance criteria

1. A test gives the table of "What is compared" with 0.10.0 as the newest: 0.9.0, 0.9.12 and 0.4.0 are older; 0.10.0, 0.10.1 and 0.11.0 give nothing; `0.9.0-dev`, `1.0`, an empty text and null give nothing.
2. For an older overlay `overlaySays` gives the sentence with the newest number, no warning, and `updates`. `stripSays` is not changed.
3. For every other `overlaySays` answers word for word as before. The tests that are there today pass unchanged; their made-up overlay is version 9.8.7.
4. In a real browser a made-up overlay of version 0.0.1 joins. The page about the overlay shows the sentence, and the link with the address above. The Overview shows no word of it.
5. A test fails when `NEWEST` is not the highest version among `../docs/release-notes/v*.md` whose notes have no line that begins with `**Withdrawn`. It is tried on made-up notes too, of which the highest is withdrawn.
6. `../CONTRIBUTING.md` and `docs/official-site.md` say when `NEWEST` is set, that the release page is looked at before the site goes online, and what is done when a release is withdrawn.
7. `git diff --stat` of the change names nothing in `rust/` and `web/`. `test/plain/kept.test.ts` and `test/plain/policy.test.ts` pass unchanged: nothing more is kept, and no other place is reached.

## Risks

- **The site goes online between the release notes and the release.** Then it tells of a version that nobody can get. The steps forbid it, and no test sees it. A repair of the site that is urgent on that day has to wait, or be made without the release's commit.
- **The sentence reaches only players who open the page about the overlay.** That is wanted.
- **A fault that matters for safety is found.** Then a warning has to be written that day (above).

## Open for the owner

Nothing.
