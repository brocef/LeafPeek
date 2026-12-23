# Web app: places, and waiting in line for one

## What and why
The owner wants a limit on how many people use the site at once, and a line for the others. Reading costs the server nothing now, so this is built small, with a high limit
that is turned down only on a bad day.

## Product changes
- When all places are taken, the button says "Get in line". The player sees "You are number 7 of 11", and the page and the tab's title say when it is their turn.
- One place for each account: a second computer takes it over once it has chosen a window.
- A place that nobody uses for 15 minutes is freed when others wait, after a warning.

## In
- The five states and all rules of the spec's section 8, kept in Postgres and changed by the session program alone.
- The limit as the setting `LEAFPEEK_PLACES`, 200 at first.
- A page with a place or in line tries again at least every 10 seconds.

## Out of scope
The record of use (child 14); the owner's tools to see who waits or to end a share, and the final number of places (the public server item); a time limit for a visit: there is none.

## What must hold
The parent's criteria 17, 18, 19 and 20.

## Its own spec settles
- **A player in line has the game in front and may miss the turn,** and Chrome may put the waiting tab to sleep. A notification that the player allows may help with both.
- How the messages about places that child 7 made are met, and what an open page of the version before does.
- How the tests move the clock instead of waiting.
- Assumption to test, from the log of the owner's first try: the game's picture moves all the time, so 15 minutes without a new one mean a hidden or still window.

## Constraints
- Nothing about the game is sent: the page itself judges whether a status bar was read, and only gives its place up.
- No fixed waits in tests. Tests use made-up accounts: no player's name and no picture of the game goes into the repository.
- A new file of migrations; merged ones are not edited.
- Documents: `official-web-app/docs/design.md`, `official-web-app/.env.example`, a release note.

## References
- The parent's spec, `../spec/spec.md`, sections 6 and 8.
- The public server item, which chooses the limit, and `queue.html` among the web redesign's mockups: its hour for each session is not used.
