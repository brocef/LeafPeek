# Recording the game with 60 pictures a second, on Windows

For the owner. There are two recordings. They are independent of each other: make one, or both.

1. **Get ready.** Quit LeafPeek. Open the game in a window of 1366 x 768. In PowerShell, go to the folder that you were told. Make a folder on the disk with the most room, for example `D:\Recordings`, and use yours below.
2. **The fight, 30 seconds.** Start this, and go to the game while it counts down from 5:

   ```
   cargo dev record-fast --seconds 30 --to D:\Recordings fast-fight-2
   ```

   Fight where many monsters die at once, and pick everything up as fast as you can, so that many messages of EXP, mesos and items come together. A bright map, such as one with sky, helps most: `fast-fight` was in a dark cave.
3. **The shop, 25 seconds.** Stand near another player's open shop, and start:

   ```
   cargo dev record-fast --seconds 25 --to D:\Recordings fast-shop
   ```

   Open the shop, scroll its list down and up, drag its window, and rest the mouse on two items until each description shows. Then close it and open your inventory.
4. **Leave the window's size alone, and do not minimise it.** Both end the recording. Ctrl+C ends it early too, and what is there is kept.
5. **Copy what the terminal printed** once it says "Saved", and say whether the game was less smooth than usual.

## What it takes

- **Memory:** up to 5.7 GB for 30 seconds, until it is written. It refuses to start if that is more than a quarter of what is free, and says how many seconds fit.
- **Disk:** 1 to 2.5 GB for 30 seconds, and never more than 5.7 GB. It does not tell on Windows how much is free, so look first: 7 GB is always enough.

## Where it stays

- **It shows other players' names and chat.** It never belongs in the repository or on a web site.
- LeafPeek never deletes it by itself. To delete one, delete its folder in the one that you chose.
