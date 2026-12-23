# Web app: a service worker keeps the reader's files

## What and why
A service worker is a small program of the site that the browser starts when files are asked for. Here it keeps all files of one version of the reader together, so that a page
never mixes two versions, and an update comes whole or not at all.

It makes nothing faster (measured in the findings: 1.5 to 1.6 seconds with it and without), so it comes after the opening.

## Product changes
None that a player sees.

## In
- The service worker for `/reader/` alone, so that it never sees a page, a cookie or a sign-in.
- Taking in a new version whole, and removing the old one.

## Out of scope
Opening the site without a connection; keeping anything of a player; messages to a player from the site.

## What must hold
The parent's criterion 28. Criterion 24 goes on holding.

## Its own spec settles
- **First step, an assumption to test:** the reader's worker falls under the scope `/reader/`, as the standard says.
- What an open page of the old version does while the files of the new one replace those that it may still ask for.
- How the site takes the service worker back, if one with a fault was given out.
- **Whether it is worth building,** since the files of a version have addresses that never change. If the answer is no, the owner gets the reasons and the item is closed.

## Constraints
- It keeps files that everybody gets, and nothing else. Nothing about it is asked of or sent to another address.
- No player's name and no picture of the game goes into the repository.
- Documents: `official-web-app/docs/design.md` ("New versions").

## References
- The parent's spec, `../spec/spec.md`, section 4 ("Service worker").
- The findings, `../2026-12-22-could-the-player-s-browser-read-the/spec/findings.md`, "Which kind of worker".
- Children 3 and 5: the files, their addresses and how they are given out.
