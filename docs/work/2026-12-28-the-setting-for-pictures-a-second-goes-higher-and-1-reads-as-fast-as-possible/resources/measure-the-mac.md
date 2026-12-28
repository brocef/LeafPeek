# Measuring the Mac's lasting capture

For the owner, with the game open. It takes about 2 minutes. No picture is shown, written or kept, and nothing is sent to the game.

1. Quit LeafPeek if it runs, open the game in a window, and stand somewhere with movement on the screen.
2. In the terminal in which LeafPeek usually runs, start this:

   ```
   cd /Users/brian/Projects/LeafPeek/.claude/worktrees/pace-mac/rust
   cargo dev capture-times
   ```

   The first start builds the program, which can take a few minutes. If the permission to record the screen is missing, it says so and ends.
3. Play on as usual for 60 seconds. Look whether macOS shows its sign for screen recording in the menu bar, and whether the game gets less smooth.
4. When it says "Now, within 30 seconds", minimise the game, wait 3 seconds, and bring it back. With a second screen, drag the game there too.
5. Copy all that it printed, and add what you saw in step 3.

## What you should see

One block for each way: one picture at a time as today, a lasting capture that is asked for 20 a second, and one that is asked for 60. The numbers here are made up:

```
One lasting capture, asked for 20 a second (started in 0.21 s):
  19.8 pictures a second (396 in 20 s, 396 of them other than the one before)
  slowest gap between two pictures: 67 ms
  age when copied, since the screen showed it: middle 21 ms, 95 of 100 within 30 ms, longest 48 ms
  what came: 396 new; longest time without any of it: 67 ms
  this program's work: 9% of one processor core
  At least 15 a second: yes
  A picture taken alone meanwhile: came, and 97.5% of its pixels are those of the lasting capture's last one
  stopped, after 0.03 s
```

Then comes a line for each of the 30 seconds in step 4.

**"At least 15 a second" decides:** with "yes" the lasting capture is built further for 0.4.0, with "no" it waits.
