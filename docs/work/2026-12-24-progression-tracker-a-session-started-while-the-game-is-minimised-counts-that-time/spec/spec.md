# Spec

**No picture of the game, no time.** A session that is started or resumed while no picture arrives counts nothing until the first one: the game minimised or closed, a browser that shares nothing, LeafPeek started before the game.

- The tracker goes by the state and not by the events, since a plugin that starts later than the pictures stopped is told of nothing. A state has no `picture_time` while none arrives. An older LeafPeek sends none at all; there a visible value says that pictures come.
- It ends with the event, as before, or with the first picture taken after it began, whichever is first: a click can come between the event and the picture's state. A picture from before does not end it: a state has the last one's time for 3 seconds more while a capture fails.
- A drawing without a picture begins it at any time, also for a session that started in the first 3 seconds of a failing capture, whose event came before the session.
- The first picture after such a start finds nobody away: the two minutes begin with it.
- Nothing else changes: the panel says `session running`, as for a game that is minimised in the middle of a session.

## Criteria

1. Started while the game is minimised, with the tracker there when it happened, and started after it: length 0 until the game is back.
2. The same for Resume, also of a session kept from before LeafPeek was started again, and for End and a new Start during one pause.
3. The first picture ends it also where the event came before the click; a state with an older picture's time does not.
4. The random sessions agree with the plain count as before.
