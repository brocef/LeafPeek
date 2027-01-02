## Changed

- **Progression Tracker: a session's time runs only while you fight.** It starts with your first fight after `Start session`, and not with the click. After 20 seconds in which you gain no EXP and lose no MP or HP, the session says `waiting for a fight`, and it goes on by itself once you fight again. Walks, shops and talks no longer lower your numbers per hour.
- **The numbers are now called "per fighting hour"** and are higher than before, since they leave out more of the time. Sessions that you finished before keep their old time. One that you go on with has time of both kinds.
- **A session that you pause with the button stays paused** until you click `Resume`, as before.
- **Mesos that you get while the session waits** are in its sum, and not in the numbers per hour.
- **New setting `only_while_fighting`.** Turn it off for a boss that you fight without MP, and from about level 57 if you use no MP: LeafPeek cannot tell such a fight, and the session would wait (docs/bundled-plugins.md, "Progression Tracker").

## Removed

- **Progression Tracker: the settings `pause_when_away` and `away_after_minutes`.** The new rule takes their place, also if you had turned the pause off. To have all the time count again, turn `only_while_fighting` off.
