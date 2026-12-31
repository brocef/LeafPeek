# Spec: the page tells a player when their overlay is out of date

Written on 30 December 2026 from commit cb5c018c2. Paths without a folder in front lie in `official-web-app/`. "The browser-only item" is `2026-12-29-players-run-leafpeek-only-in-the-browser-the-overlay-is-the-one-program-on-their-computer`.

## Capability changes

One record changes, `official-web-app/overlay`: the page about the overlay says when a newer one is out, and says it clearly on every page when the player's overlay has a fault that matters for their safety.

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
2. A player whose overlay has a known fault that matters for their safety reads it wherever they are on the site while the game is read.
3. A player whose overlay is older but works is not disturbed.

## Non-goals

- An overlay that updates itself, or asks anywhere for a newer version.
- Any change in `rust/` or `web/`, the connection with the page included.
- Refusing an overlay with a fault. The connection's number exists for that.
- A word on the overlay itself, or on LeafPeek's local page.
- Remembering what the player has read or put away.
- Telling players whose overlay never connects.

## Design

### How the page knows the newest version

**It stands in the site's own code,** in a new file `app/(player)/overlay-age.ts`:

| Name | What it is | At first |
|---|---|---|
| `newest` | the newest overlay that is given out | the last release, 0.4.0 today |
| `safeFrom` | the oldest version without a known fault that matters for safety; null while none is known | null |

It comes to the browser with the page. Nothing is asked of GitHub or of anybody else, by the page, the server or the overlay. A page that was open before learns of it as of every new version of the site: it is told to reload.

**Whoever makes a release sets it,** and then brings the site online, after the download is there. `docs/official-site.md` gets these steps. A test compares `newest` with the release notes, so that it is not forgotten.

Rejected:

- *The version of the reader that the site gives out* (`leafpeekVersion()` in `shared/version.ts`). It is that of the source, which can be ahead of the last release. The page would tell of a download that is not there.
- *A setting at Vercel.* It could change without a new version of the site, but no test could compare it, and nobody would see it in the repository.
- *A question to GitHub.* The site's rules for the browser allow no such connection, and LeafPeek asks nobody by itself.

### What is compared

A version counts only when it is three numbers with dots, such as `0.4.0`. They are compared as numbers, so 0.10.0 is newer than 0.9.0.

| The overlay's version | Result |
|---|---|
| older than `safeFrom` | unsafe |
| else older than `newest` | older |
| the same or newer | nothing |
| anything else, such as `0.5.0-dev`, or none | nothing |

The version is what the overlay says of itself, after it has proved that it knows the key.

### What the player sees

| | Page about the overlay | Strip at the top of the other pages |
|---|---|---|
| **Older** | after "Joined. …", as ordinary text: "A newer overlay is out: LeafPeek 0.5.0. Yours still works with this page." Then how to update, and the download | nothing |
| **Unsafe** | as a warning: "This overlay has a fault that matters for your safety. Close it, and get LeafPeek 0.5.0." Then the same | "Your overlay has a fault that matters for your safety." with the link "What to do" |
| **Nothing** | as today | as today |

- **"Calmly and once"** means: in one place, to which the player goes by themselves. No other page speaks of it, there is nothing to put away, and nothing is kept in the browser.
- **The strip** is the one that is there today. It stands only while the game is read, and not on the page about the overlay.
- **The overlay goes on drawing** in both cases.
- **How to update** is the passage that "This overlay is too old for this site." has today (`UPDATE_IT` and its link). It gets one more link, "Download the newest version", to `https://github.com/brocef/LeafPeek/releases/latest`. That address always leads to the newest release, so it names no number.
- **While a code waits** or a connection is being made, the page says what it says today. The sentence comes back with the plain "Joined."

### When it is built

After step 13 of the browser-only item, which rewrites the same texts for the program with the overlay alone. It can go online with that release. Then an overlay of 0.4.0 is the first of which it is said.

## Acceptance criteria

1. A test gives the table of "What is compared" with `newest` 0.10.0 and `safeFrom` 0.9.1: 0.9.0 is unsafe; 0.9.1 and 0.9.12 are older; 0.10.0 and 0.11.0 give nothing; `0.9.0-dev`, `1.0`, an empty text and null give nothing. With `safeFrom` null, 0.4.0 is older.
2. For an older overlay `overlaySays` gives the sentence with the newest number, no warning, and `updates`; `stripSays` gives null.
3. For an unsafe one `overlaySays` gives the warning and `updates`, and `stripSays` its sentence.
4. For one that gives nothing, both answer word for word as before. The tests that are there today pass unchanged; their made-up overlay is version 9.8.7.
5. In a real browser a made-up overlay of version 0.0.1 joins. The page about the overlay shows the sentence and the link with the address above. The Overview shows no word of it.
6. A test fails when `newest` is not the highest version among `docs/release-notes/v*.md`, or when `safeFrom` is neither null nor a version up to `newest`.
7. `git diff --stat` of the change names nothing in `rust/` and `web/`. `test/plain/kept.test.ts` and `test/plain/policy.test.ts` pass unchanged: nothing more is kept, and no other place is reached.

## Risks

- **The number is set, but the download is not there yet.** The release notes reach `main` shortly before the release. If the site goes online in between, it tells of a version that nobody can get. The steps say "after the download is there"; no test sees it.
- **A fault that matters for safety is not marked as one.** Whoever makes the release decides that, and no test can.
- **The sentence reaches only players who open the page about the overlay,** as long as nothing is unsafe. That is wanted.

## Open for the owner

Nothing holds up the building. To be confirmed: that an ordinary newer version is told on the page about the overlay alone.
