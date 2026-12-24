# Implement, round 2

After a review on Windows with the real engine, a driven host and a made-up clock.

1. **Start in the first 3 seconds of a failing capture counted all the time after it** (10 minutes in place of 0). The state still has the last picture's time then, and the event came before the session. Now any drawing without a picture stops the clock, so at most those seconds count.
2. **Resume had no test that needed the new rule.** One with a session kept from before LeafPeek was started again does.
3. **"You seem to be away" right after Start,** when a browser's share or a failed capture had been gone for more than two minutes. The two minutes now begin with the first picture.
4. The comment that no event comes for a browser's new share was wrong: the engine sends one.

**Left:** in the middle of a session a share that was gone for more than two minutes, and whose first picture shows no sign, still finds the player away, as the rule for the computer's sleep wants it.
