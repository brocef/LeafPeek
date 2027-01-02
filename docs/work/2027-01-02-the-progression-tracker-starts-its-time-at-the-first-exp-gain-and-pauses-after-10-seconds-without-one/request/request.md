# The Progression Tracker starts its time at the first EXP gain and pauses after 10 seconds without one

The owner, on 2 January 2027, while testing on Windows (main at 606921da8): "The progression tracker should wait for the first XP gain message to start the timer and auto pause if no xp gains in past 10 seconds".

## What should change

- After Start the time stands still until the first EXP gain.
- After 10 seconds without an EXP gain the time pauses by itself.

## What it replaces

Today's rule, built in 2026-12-24-the-progression-tracker-pauses-by-itself-while-the-player-is-away-… and at qa: a pause after 2 minutes without any sign of play (EXP, a gain message, MP used, a window, a shop), settable from 1 to 30 minutes. Its spec chose never to pause a player who plays. The owner's words go before that.

## Asked of the owner, and assumed until they answer

- The 10 seconds are left out of the time too: it stops at the last EXP gain, as today's pause does.
- Only EXP starts the time again, by itself. Mesos and items that are picked up meanwhile count.

## To settle in the spec

- EXP per hour then speaks of fighting alone: walks, potions and shops of more than 10 seconds drop out, and the number becomes higher than what an hour of play gives. The words on the page and the overlay should say so. Mesos per hour goes by the same time.
- The first gain counts but opens the time, so a rate after a few seconds would be huge. From when on is one shown?
- Mesos and items between Start and the first EXP gain: counted, or not.
- Pictures that stop, with the page or the game hidden, are no proof that no EXP came.
- Slow fights, such as with bosses, give no EXP for longer than 10 seconds. Whether the 10 seconds can be set, and what becomes of the setting that there is today.
- A session that was saved under today's rule stays as it was counted.

## Origin

The owner's test on Windows on 2 January 2027, passed on by the Windows session.

## References

- leafpeek.work/2026-12-24-the-progression-tracker-pauses-by-itself-while-the-player-is-away: today's rule and its reasons
