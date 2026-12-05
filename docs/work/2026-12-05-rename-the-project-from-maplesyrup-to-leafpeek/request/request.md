# Rename the project from MapleSyrup to LeafPeek

## What and why

The project owner wants a new name. "MapleSyrup" is hard to find in searches, because the condiment of the same
name fills the results, and its initials (MS) are the game's (MapleStory), which confuses readers. The owner chose
**LeafPeek** (2026-12-05) after comparing names for clashes on PyPI, GitHub and the web: it says the project only
looks at the screen, and nothing else uses the name.

## Product changes

- The project, Python package and command become LeafPeek (`leafpeek`), and the planned "MSy server" becomes the
  LeafPeek Server.
- Settings and folders that carry the name change with it: `MAPLESYRUP_DATA`, `MAPLESYRUP_LIVE` and
  `~/MapleSyrupData`.
- The owner chose a clean break: the old command, settings and folder stop working; the owner's data folder is moved
  once.
- The owner chose to rewrite every mention, including finished work records and reports, and the TCW project ID
  (`maplesyrup` → `leafpeek`). Git history may be squashed to one commit so the old name leaves the history too.

## Out of scope

- Renaming the GitHub repository and the local folder: the owner does both after the commit.
- Force-pushing a squashed history: only with the owner's go-ahead in chat.

## Constraints

- The project's rules (design section 2) are unchanged; only names change.
- Nothing outside this repository uses the package, so no compatibility is needed (owner's choice).

## References

- Chat with the owner, 2026-12-05: the name comparison and the four choices above.
