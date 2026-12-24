`RateTracker` works out a rate over the last ten minutes by the clock and leaves out the time that is skipped. After a break of about ten minutes or more, as when the game was minimised or the session paused, almost nothing of the window is left: the Progression Tracker shows no rate for half a minute, and then one from the few seconds since.

Wanted: ten minutes of time that counts. Then the rate stands right after a break as it stood before it.

Found while the pause for an absent player was planned (`leafpeek.work/2026-12-24-the-progression-tracker-pauses-by-itself-while-the-player-is-away-and-goes-on-when-they-are-back`), which needs it.
