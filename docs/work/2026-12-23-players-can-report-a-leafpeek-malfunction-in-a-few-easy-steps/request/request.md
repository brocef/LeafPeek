# Players can report a problem or suggest an improvement in a few easy steps

A player on the official site can tell us that something does not work, or suggest a feature. Both are saved in the site's production database with the account that sent them, so that we can later tell that player
when their problem is solved or their suggestion is built.

- **A problem:** something is read wrongly or not at all, a plugin counts wrongly, or LeafPeek does not work. It should arrive with what is needed to find the fault.
- **A suggestion:** something that LeafPeek should be able to do. It needs little more than the player's own words.

## What the owner decided (2026-12-23)

- Suggestions belong to this item, beside reports of problems.
- Both are saved in the production database, not only at GitHub.
- Each is tied to the player who sent it.
- The purpose of that tie: "we can alert those users in the future once their issues or suggestions have been added". The alert itself comes later; this item stores what it needs.
- **No picture of the game** in the first version.
- **Players see a list of what they sent,** with the state of each, on the profile page. A later alert can lead there.
- **A report brings a good deal of debug information along by itself,** without the player's name.

## What follows from that

- **Only a signed-in player can send one.** The first place for it is the official web app, where every player is signed in.
- **Each one has a state** that we can change, such as new, planned, done or declined, and the time of the change. Without it a later alert has nothing to tell.
- **We must be able to read them and change their state.** The smallest way that works is enough at first.
- **An alert must reach the player on the site itself.** The site knows a player's Discord id and name, and on purpose no e-mail address.
- **Strangers can write into the database,** since the site is open to everybody. So the server needs a limit for each account on how many and how long they are, and it must treat the text as text wherever it is shown.
- **What is sent leaves the player's computer.** Until now the site gets nothing of what is read. The form must say what is sent, and show everything beyond the player's own words before it goes.

## What there is today

- **"Report issue"** in the overlay's settings window only opens LeafPeek's list of issues at GitHub (`leafpeek/host/targets.py`). A player needs an account there, and must describe everything by hand.
- **The Development plugin's reports** save the game's picture with everything that LeafPeek read from it. They are made for the owner, in development mode, and stay on that computer.
- **The site's database** has no table of players: the sign-in keeps them, and only its id for a player (`auth.users.id`) may be pointed to. Each new table is closed to Supabase's own web access in the file that makes it
  (`official-web-app/docs/design.md`, "The database").

## Questions still open

For the spec:

- **What is the debug information?** Proposed: LeafPeek's version, the browser and system, the page, the window's size and scale, the settings, which plugins run, what LeafPeek read last with why a value was refused, and the newest lines of the log.
- **How are names kept out?** Meant here is the name of the player's character. Proposed: other players' names too, since they did not choose to send anything.
  - `leafpeek/host/readings_file.py` (`WITHHELD`) already leaves out a player shop's title and seller, and `tests/test_reading_privacy.py` makes each new reading be sorted. The player's own character name counts as allowed there, so a report from
    the site needs a stricter list.
  - The log is free text, and a name can stand in it misread. Replacing the known name is therefore not enough. Proposed: send only lines of kinds that are known to hold no name.
  - It is done in the browser, before anything is sent, and the form shows the player the result.
- **What happens when an account is deleted?** Proposed: what it sent is deleted with it.
- **How long are they kept,** and what does the privacy notice say?
- **How do several reports of one fault belong together,** so that all their senders can be told at once? Proposed: each can name the work item or GitHub issue that it led to.
- **What about LeafPeek on the player's own computer** (`leafpeek run` and the overlay), where nobody is signed in? Proposed: "Report issue" stays as it is in this item.

## Out of scope

- Pictures of the game. Without one a wrong reading is harder to find, so what LeafPeek read must be told well.
- The alert itself. It needs an item of its own once this one is built.
- Voting on, or reading, what other players sent.
- The owner's own reports in the Development plugin (`2026-12-23-web-app-reports-and-captured-pictures`).

## Origin

The owner in chat, 2026-12-23: "Let's make a placeholder follow-up TCW work item which is to create a streamlined UX around receiving user reports of LeafPeek malfunctions from users."

Later that day: "I want to expand that a little bit to have a UX for users to offer suggestions for features or capabilities, and I'd like to save both of those to the actual production database and associate them with
the user that submitted it, so that way we can alert those users in the future once their issues or suggestions have been added."

On pictures: "Not for the first iteration". On the list on the profile page: "Yes, we can include a bunch of debug info with the report (scrub player name though)".

## References

- `2026-12-23-web-app-reports-and-captured-pictures` (child of the web app's plan): brings the Development plugin's reports into the browser.
- `2026-12-13-debugger-plugin-a-report-menu-that-captures-the-screen-with-what-leafpeek-read-for-things-it-failed-to`: the reports of today, and docs/recordings.md, "Reports".
- `2026-12-20-server-part-5-limits-the-record-of`: what a stranger can use up on the site. The limits of the new form should fit with it.
- docs/design.md, section 14.5: whole pictures show other players' names and chat, and are never committed.

No known blockers.
