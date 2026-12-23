# Web app: the record of use, its clean-up and totals

## What and why
The owner wants to follow the use of the site by account. The record holds only that an account had a place, from when and until when. It says nothing about the game, not even
whether it was read.

## Product changes
None that a player sees, but the privacy notice (child 16) names it.

## In
- One row for each time an account held a place: account, from, until. `until` is written once a minute and at the end.
- The daily clean-up: after 90 days, a setting, a row goes into the totals of its day (how many players, how many hours) and is deleted.
- What happens to a row when the server was away.

## Out of scope
Showing the record to the owner (the public server item); any other fact about a visit; counting pages or pictures.

## What must hold
The parent's criterion 21.

## Its own spec settles
- How the number of players in a day is counted when rows are added to its totals on different days, without keeping who they were.
- To which day a visit over midnight belongs, and in which time zone.
- What the totals keep of an account that is deleted before its 90 days are over: child 15 deletes its rows.
- What happens when the clean-up did not run for some days, or is cut off.

## Constraints
- No other column, ever, without a change of the privacy notice. Nothing read from the game.
- A new file of migrations; merged ones are not edited. Tests move the clock, and use made-up accounts.
- No player's name and no picture of the game goes into the repository.
- Documents: `official-web-app/docs/design.md` ("The database"), `official-web-app/.env.example`.

## References
- The parent's spec, `../spec/spec.md`, section 1 and the end of section 8.
- The states of a place in child 13.
