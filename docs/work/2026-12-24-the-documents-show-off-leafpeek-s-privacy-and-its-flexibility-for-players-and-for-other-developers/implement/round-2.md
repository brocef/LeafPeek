# Implement round 2: pictures in the README

Branch `show-docs`, worktree `.claude/worktrees/show-docs`, with `main` and `46415cd5` (branch `host-now`) merged in.

## What was done

1. **`tools/readme_pictures.py`** makes the pictures from invented data, through a real host with LeafPeek's plugins. It captures no screen and opens no window.
2. **Two pictures** in `docs/screenshots/`, both looked at:

   | Picture | Place in the README | Size |
   |---|---|---|
   | `overlay.png` | "Features" | 1920 × 960, 186,047 bytes |
   | `market-analyzer.png` | "Plugins" | 2240 × 1700, 250,241 bytes |

3. **`docs/screenshots/README.md`** says how to make them again, and that real names and chat are covered with a full block and never blurred. So does the script.
4. **The README** has an `alt` text and a line for each, says that the data is invented, and links to both and to the banner by their full address on GitHub.
5. **`tools/browser_reading/chromium.py`:** `start` takes `more` options for the browser. Its other callers are as before.
6. **`docs/for-developers.md`** says that the view tells in words what does not read, since that is merged in now.

## Decisions

- **The overlay's picture has a sketch in the place of the game.** The made window that is read holds small pieces of the game's drawing, so it is never saved.
- **The labels stay beside the rows, and the sketch's rows keep their width.** In the game a row ends at 204, the list's scroll bar follows, and the labels lie in the chat box after it (`player_shop.py:97` and `138`, `market_analyzer/main.py:102`).
  The sketch now draws the bar and the box, so the stretch between is no longer empty.
- **The Overview is not shown,** since it is being rebuilt. The script can make its picture when it is named, and `IN_README` decides what the README shows.

## Claims that are new or have moved since round 1

| Claim | Where |
|---|---|
| Every name in the pictures is invented | `CHARACTER`, `SELLER`, `SELLERS` and `TITLE` in the script; `tests/test_readme_pictures.py` looks at what the host read and kept |
| The pictures are not in the package | `pyproject.toml:52`: only `leafpeek*` |
| The view says in words what does not read, and what to do | `docs/displays.md:181` to `183` |
| The exception for item icons | `docs/design.md:132` |
| An odd change waits for a later picture | `docs/design.md:1220` |
| `leafpeek run` loads no extension | `docs/design.md:2874` |
| A plugin that crashes is started again | `docs/plugins.md:588` |
| What LeafPeek's own logs never hold | `docs/plugins.md:649` and below |
| Whole pictures are about 5 MB | `docs/displays.md:573` |

The other places in round 1's list stand where they stood.

## Checks

- The near tests, with those that read documents: 687 passed, 7 skipped (they need Windows).
- Each new test was seen failing: a wrong place for the HP, a picture without `alt`, a picture that the README does not show.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: no errors. 227 links and anchors, none bad.

## What the plan or spec got wrong

- They had three pictures, one of them of the Overview. The spec now says two.

## Not checked, and left open

- The script on Windows.
- How the README looks on GitHub. The two new pictures show there only once they are in `main`.
- No full suite: the orchestrator runs it.
- Nothing reminds anybody to make the pictures again when a page or the overlay changes.
