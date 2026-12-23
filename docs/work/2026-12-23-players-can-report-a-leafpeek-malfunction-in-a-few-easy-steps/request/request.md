# Players can report a LeafPeek malfunction in a few easy steps

A streamlined experience around receiving reports of malfunctions from the people who use LeafPeek: something is read wrongly or not at all, a plugin counts wrongly, or LeafPeek does not work.
It should be easy for a player to send one, and each report should arrive with what is needed to find the fault.

**This is a placeholder.** The owner asked for it as a follow-up; what it has to do is still to be worked out.

## What there is today

- **"Report issue"** in the overlay's settings window only opens LeafPeek's list of issues at GitHub (`leafpeek/host/targets.py`). A player needs an account there, and must describe everything by hand.
- **The Development plugin's reports** save the game's picture with everything that LeafPeek read from it. They are made for the owner, in development mode, and stay on that computer.

## Questions for the request stage

- **Where do reports arrive,** and who sees them: at GitHub, on the official site's server, or elsewhere? Can a player send one without an account?
- **What may a report hold?** A picture of the game shows other players' names and chat. The plan of the web app says that no picture is ever sent to the server, so a report with one would be an exception that the player chooses each time, after seeing what is sent.
- **What comes along by itself:** the version, the system, the log, the values read?
- **Where does the button stand:** the official web app, the page of `leafpeek run`, the overlay, or all three?
- **What does the player hear back,** and how are many reports of the same fault kept apart from new ones?
- **How long are reports kept,** and what does the privacy notice say?

## Origin

The owner in chat, 2026-12-23: "Let's make a placeholder follow-up TCW work item which is to create a streamlined UX around receiving user reports of LeafPeek malfunctions from users."

## References

- `2026-12-23-web-app-reports-and-captured-pictures` (child of the web app's plan): brings the Development plugin's reports into the browser. It covers the owner's own reports, not those of players.
- `2026-12-13-debugger-plugin-a-report-menu-that-captures-the-screen-with-what-leafpeek-read-for-things-it-failed-to`: the reports of today, and docs/recordings.md, "Reports".
- docs/design.md, section 14.5: whole pictures show other players' names and chat, and are never committed.

No known blockers.
