Found by the review of the wait while the player is away (2026-12-24). It was so before.

Click Start on the web page while the game is minimised: the session says `running` and its time counts until the game is back and minimised once more. The tracker hears of `capture_paused` only while it has a session (`Tracker.add`), so a new one does not know that a pause had begun. The capability says that this time stands still.

A way: the tracker remembers since when the game is away, also without a session, and `start` begins the stretch "game" on the new session's list. To look at then: End and a new Start during the same pause, and a plugin that starts while the game is minimised already, which gets no `capture_paused` at all.
