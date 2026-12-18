The owner's words (2026-12-18, passed on by the Windows agent): "Let's push what we have now and I also want to start versioning LeafPeek as I'm going to share it with the community in a bit."

## Now

- `pyproject.toml` and `leafpeek/__init__.py` each say 0.0.1 by hand. The README says "LeafPeek is early (version 0.0.1)". The web packages say 0.0.0.
- There are no Git tags and no GitHub releases.
- `docs/release-notes/upcoming/` holds the waiting notes. Its README says that cutting a version combines them into `docs/release-notes/v{version}.md`; nothing says when, or what else cutting a version takes.
- No document says what a version number promises.

## What is asked

- A first version, with its number in one place or checked to agree everywhere a person sees it.
- A Git tag for it, and its release notes made from the upcoming ones, readable by a player.
- A short written procedure for the next versions, and what a number promises while LeafPeek is 0.x (design: the interfaces are "unstable, version 0.x").

## Settled by the owner (2026-12-18, answers passed on by the Windows agent)

- The first number is 0.1.0.
- The Mac builds it: the version number in one place, `leafpeek --version`, the waiting notes gathered into one note per version, a Git tag, and how to cut a version written down in CONTRIBUTING.md.

## Limits

- Making the tag and the GitHub release public waits for the owner's word on that version.
- "Before the repository goes public: settle meowdb.com's permission for meowdb.json" comes before LeafPeek is announced.
- Nothing is published to a package registry as part of this.
