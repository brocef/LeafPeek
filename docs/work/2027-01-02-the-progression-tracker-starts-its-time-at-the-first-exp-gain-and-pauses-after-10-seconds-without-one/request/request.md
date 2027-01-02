# The Progression Tracker's time runs only while the player fights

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

## Added 2027-01-02: what the 10 seconds were for

The owner, asked about boss fights: "the 10 seconds bit was really a way to do idle detection, abstractly speaking we should pause when the player is not fighting (aka idle)".

**This goes before what stands above.** The time runs while the player fights and stands still while they do not. EXP within 10 seconds was one way to tell it, and is not the requirement.

- **A boss fight is fighting:** the time runs there, without the player setting anything.
- **Fighting starts the time,** after Start and after each pause, and not EXP alone.
- Still assumed: the time stops at the last sign of fighting, and mesos and items picked up while idle count.

For the spec:

- **Which signs mean fighting.** Read today: EXP gained, MP that falls, HP that falls. Today's pause also takes opening a window, a shop and moving about as signs; those are no fighting. MP falls for skills that are no attack too, and HP by a fall. Damage numbers on the screen would be the plainest sign, also for a boss and for somebody who uses no MP, but they are not read, and other players' numbers look alike.
- **Somebody who fights a boss without using MP** and is not hit gives none of today's signs. What the tracker does then has to be said.
- **How long a sign holds** is to be measured on the recordings of grinding, with the owner's 10 seconds as the first idea. Whether the player can set it is open.

## Added 2027-01-02: the time goes on by itself, and the button

Both are the owner's words of 2 January 2027, passed on by the Mac session through the Windows session.

- "The clock should restart once fighting begins again though". **A requirement:** after a pause for idling the time goes on by itself at the next sign of fighting, in the same session and without a press. The numbers so far stay, and the clock does not begin at zero.
- On a session that the player paused with the button, which stays paused until the button is pressed: "That's what the button is for." **A requirement,** and no longer an assumption. No sign of fighting ends such a pause.
- The panel shows which of the two it is, in the overlay and on the page.
