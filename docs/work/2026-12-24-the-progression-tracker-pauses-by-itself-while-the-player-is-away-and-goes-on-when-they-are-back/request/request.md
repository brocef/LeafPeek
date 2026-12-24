# The Progression Tracker pauses by itself while the player is away, and goes on when they are back

Asked for by the owner in chat on 2026-12-24: "we should also have idle detection and simply pause the progression tracker if the player is AFK". It came up over the rates: in a made-up session of 60 minutes of grinding and 12 minutes without a gain, EXP per hour fell from 318K to almost nothing.

## What must hold

- **The time away does not count,** neither for the session's length nor for the rates, and it is left out from the last sign of the player on, not from the moment at which LeafPeek noticed. The tracker does this already for a game that is minimised or closed (`_away_since`, `_leave_out`).
- **It goes on by itself** with the first sign that the player is back, and that first gain counts. Pause by hand is another thing: it stays until Resume, and what is gained meanwhile does not count.
- **It never pauses a player who plays.** A pause by mistake costs trust in every number. When in doubt it runs on.
- **The player sees it:** the overlay and the web page say that the session waits because they are away, since when, and that it goes on by itself.
- **It can be turned off,** and the time until it pauses can be set.
- **Never from keys or the mouse:** no hooks and no asking for the state of the input, on any system (design section 2).

## How being away is told

The owner chose two ways on 2026-12-21 for another purpose (first reference): from the pictures, where the player's own areas stand still, and Chrome's idle detection on a web page. One finding of "away" should serve both items, in the engine or a helper, so that other plugins can use it too.

## To be settled in the spec

- **What is a sign of the player:** EXP, mesos or items gained; the character's place on the minimap; MP that falls; windows that open; the pointer over the game. And what is none: HP and MP that fill up by themselves, chat, other players, animations.
- **Someone who gains EXP without playing,** as in a party while away: the numbers rise, so the session should probably run.
- **In town, shopping or talking:** the player is there but does not grind. The owner said AFK, so this is no pause; the card's session average and "last 10 min" say the rest. To be asked once the first version is tried.
- **How long until it pauses:** a first proposal, two minutes, to be measured on recordings: how long does a playing player show no sign at the most?
- **With pictures that come seldom,** as when a browser's page or the game is hidden: no picture is no sign of being away.

## Origin

Chat, while the Overview's cards were being planned.

## References

- `leafpeek.work/2026-12-05-a-server-package-that-serves-leafpeek-to-many-users-through-their-browser-s-screen-sharing/2026-12-21-send-fewer-pictures-while-the-player-is-away-told-from-the-pictures-and-chrome-s-idle-detection-never-from`: the same finding for sending fewer pictures, the two ways, and facts about `IdleDetector`
- `leafpeek.work/2026-12-24-the-web-page-s-overview-shows-each-plugin-s-key-facts-the-deals-in-the-open-shop-and-exp-and-mesos-gained`: the card that will say it
- `leafpeek/plugins/progression_tracker/main.py`, `leafpeek/helpers/rates.py`
- `docs/findings-m0-situations.md`, lines 32 and 94: another tool pauses after 15 seconds without EXP

No blockers.
