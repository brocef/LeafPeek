# Spec: the documents show LeafPeek's privacy and its flexibility

## Capability changes

None. Only documents change. What LeafPeek can do, and the records of it, stay as they are.

## Problem

- **Privacy is not on the first page.** `README.md` says that LeafPeek reads only pictures, and nowhere that a browser can read the game itself. Its section "Where each part must run" shows only a server that gets the pictures.
- **It says something that is no longer true:** "None is available yet" and "it is not open yet" of the official web app (`README.md:132` and `138`), while `official-web-app/README.md:6` gives its address and says that it is being tried out.
- **A developer finds the ways to build on LeafPeek in three long guides,** and no page that compares them, with what each needs and cannot do.
- **Two plugins are explained to the last label on the first page** (`README.md:247` to `301`), before a developer reaches "Using LeafPeek from Python".

## Goals

1. A player sees within the first screen of the README where the game is read and what is kept, and finds the whole of it one click further.
2. A developer sees there what LeafPeek saves them, and finds one click further the ways to use it, each with a small example that runs, what it needs and its limits.
3. Every claim has a place in the code, a test or the site's privacy notice that shows it.

## Non-goals

- No change to the code, to the site's privacy notice, or to `docs/compatibility.md` and `docs/design.md`.
- Nothing about what is not in `main`: the overlay beside a page in the browser, "Explains", `now`, pictures in problem reports.
- No comparison with other projects, and none is named.
- No publishing of `@leafpeek/web` or `leafpeek`.

## Design

| Document | What changes |
|---|---|
| `README.md` | After the introduction "Your game stays with you" and "Build on it". The features become shorter. "Where each part must run" names the ways as they are today. What the two plugins' labels mean moves out. |
| `docs/privacy.md`, new | For each way to run LeafPeek: what is read, where, what is kept, where it lies, who can see it. |
| `docs/for-developers.md`, new | What is done for you, the ways to use it, moving a tool over, testing without the game, the licence, what can change. |
| `docs/bundled-plugins.md`, new | The text about the Progression Tracker and the Market Analyzer from the README, unchanged. |
| `docs/plugins.md`, `docs/displays.md`, `docs/browser-reader.md`, `CONTRIBUTING.md`, `official-web-app/README.md` | At most their first lines. |

Two sentences are held to on every page:

- What is true of pictures and of what is read is not said of the site as a whole. What the official site keeps stands beside it.
- What a page or a server of somebody else does is for its maker to say, and LeafPeek promises nothing for them.

## Acceptance criteria

1. "Your game stays with you" and "Build on it" are the first two sections of `README.md`, and each links to its page.
2. The README is no longer than before (502 lines).
3. Each way in `docs/for-developers.md` has an example or a link to one, what it needs, and its limits. Each example written there was run, without the game.
4. `docs/privacy.md` names, for the official web app, the Discord identity, the sign-ins, the reports and the two companies' logs.
5. The implement round lists each claim with where it is shown.
6. No changed document says "the only", "the first" (of its kind) or "unique", names a competing tool, or says that Nexon allows LeafPeek.
7. Every link and every anchor in the changed documents leads somewhere.
8. The tests that read documents pass, and so do `check-rules leafpeek/` and `tcw validate`.

## Risks

- **The pages age.** A change to what is kept or sent must change `docs/privacy.md` too, and nothing makes anybody think of it. An entry in the project's list of documents (`.tcw/tcw-config.yaml`) would; that is left to the orchestrator.
- **The official web app is named on the first page,** and it is not announced. The README links to the app's own README, as before, and not to the site.

## QA plan

No product changes. For qa to confirm:

- On GitHub, the README's first screen answers both readers, and its tables and links show well.
- What `docs/privacy.md` says of the official web app agrees with its page `/privacy`.

Not tested: the examples with the running game.

## Added 2026-12-24: pictures in the README

**Design.** `tools/readme_pictures.py` makes a game window out of the tests' own pieces, with an invented character, hunt, market and shop. A real host with LeafPeek's plugins reads it. It can make three pictures, of which the README shows two:

| Picture | Made by | Place in the README |
|---|---|---|
| `overlay` | the overlay's own drawing into memory, over a plain sketch | "Features" |
| `overview` | a browser without a window, from the host's web page | none for now: the Overview is being rebuilt |
| `market-analyzer` | the same | "Plugins" |

- **The made window holds small pieces of the game's drawing,** which the readers look for. So it is only read, and never saved. The overlay's picture has a sketch in its place, and says so in the picture.
- **The pictures lie in `docs/screenshots/`.** The package takes only `leafpeek*` (`pyproject.toml`, `packages.find`), so they are not in it.
- **The README links to them, and to the banner, by their full address on GitHub.** `pyproject.toml` gives the README to PyPI, where a short address leads nowhere. Until the branch is merged those addresses show nothing.

**Acceptance criteria**

9. One command makes the README's pictures, and with a picture's name that one alone. It captures no screen and opens no window.
10. Every name in them is one of the script's invented ones, and no path or address is in them.
11. Each has at most 300,000 bytes, an `alt` text, and a line on what it shows. The README says that the data is invented.
12. `docs/screenshots/README.md` and the script say how names are to be covered.

## Added later on 2026-12-24: where each part runs

13. The README's section names three ways, and for each where the engine, the plugins, the web page, the saved data and the overlay are. It says what is on the player's computer in every way, and one drawing shows the way in which the browser reads.
14. No document outside `docs/work/` tells of the server as the only other way. The design's decisions of 2026-12-03 and 2026-12-15 stay as written, with what came later after them.
