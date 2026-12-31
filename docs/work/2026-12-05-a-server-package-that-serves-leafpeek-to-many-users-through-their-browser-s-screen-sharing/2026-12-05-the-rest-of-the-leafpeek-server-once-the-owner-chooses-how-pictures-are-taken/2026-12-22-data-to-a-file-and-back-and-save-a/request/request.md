# Data to a file and back, and save a picture

## What and why
Plugins' data live in one browser on one computer. Players lose them when they clear the site's data or change computers. A file that they save themselves is the only thing
that helps. The same part gives them a button that saves the picture the reader last took.

## Product changes
- "Save my data to a file" and "Bring data back", which replaces what is there after a warning.
- "Save my data to a file" also where the page meets data of a newer version.
- **"Save this picture"** writes the picture to the player's own disk. **This depends on question 1:** it takes the place of sending pictures to us, if the owner agrees to
  drop that plan.

## Out of scope
Sending anything to the server; copies made by themselves; settings that follow the account (child 11).

## What must hold
The parent's criteria 14 (with child 9), 15 and 30.

## Its own spec settles
- The file's form, and how it is checked whole before the reader stops, also at 200 MB.
- What the file says about whom it belongs to, since a player may bring it into another account.
- Whether the settings are in the file, and how the page says so. Which of them win afterwards is for child 11.
- "Save this picture": the pixels are the same as the reader's. The page says that other players' names and chat may be on it.

## Constraints
- **Question 1 is open.** The two buttons for data do not wait for it. If the answer keeps the plan of sending pictures, that gets a design of its own after the opening, and
  the owner is asked whether "Save this picture" is still wanted here. Criterion 30 then stands or falls with it.
- A file is read as a stranger's: the limits, no path out of its folder, a known format. If anything fails, nothing is changed.
- No request and no message goes out for either. The library offers both in general words, for any page.
- Pictures and data in tests are made up; no player's name and no picture of the game goes into the repository.
- Documents: `docs/displays.md`, `official-web-app/docs/design.md`, a release note.

## References
- The parent's spec, `../spec/spec.md`, question 1 and section 9 ("The data of an account").
- `../2026-12-20-server-part-9-kept-pictures-only-with/`: the plan that question 1 would drop. It stays open until the owner has answered.

## Added 2026-12-31

From `2026-12-23-web-app-reports-and-captured-pictures`, which became development mode for the local site and leaves the official site out:

- **"Save a report"** as a download: the picture with everything LeafPeek read from it, in one file (the parent's spec, section 15, and its criterion 45 for the download alone). That item had it until now, and "Save this picture" too, which stands here already.
- **Ask first whether either is still wanted.** Since then a player can add a picture to a problem report, with the names covered (`2026-12-24-players-can-attach-a-screenshot-of-the-game-to-a-problem-report-if-they-want-to`). Neither is wanted now. The two buttons for data do not depend on that.
