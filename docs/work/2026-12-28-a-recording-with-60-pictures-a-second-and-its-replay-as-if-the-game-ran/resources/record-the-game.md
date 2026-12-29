# Recording 30 seconds of the game with 60 pictures a second

For the owner, on the Mac. The recording takes 30 seconds, and writing it afterwards about as long.

1. **Get ready.** Quit LeafPeek. Open the game in a window at its usual size, near another player's open shop and some monsters.
2. **Start it.** In the terminal in which LeafPeek usually runs, go to the folder that you were told, and start:

   ```bash
   cargo dev record-fast --seconds 30 fast-1
   ```

   Go to the game while it counts down from 5. If it says how many seconds fit into the memory, use that number.
3. **About 10 seconds: walk and fight,** so that messages of EXP, mesos and items come one after the other.
4. **About 12 seconds: open the shop.** Scroll its list down and up, drag the shop's window, and rest the mouse on two items until each description shows.
5. **The rest: close the shop and open your inventory.** Leave the window's size alone, and do not minimise it: both end the recording.
6. **Copy what the terminal printed** once it says "Saved". Say whether the game was less smooth than usual.

Ctrl+C ends it early and keeps what is there. No order has to be exact, and a second try only needs another name, such as `fast-2`.

## What it takes

- **Memory:** up to 5.7 GB at 1366 x 768 until it is written. It refuses to start if that is more than a quarter of what is free.
- **Disk:** about 2 to 3 GB.

## Where it stays

- It is in `recordings/fast-1` in the data folder (`~/LeafPeekData` unless you chose another), and never in the repository. **It shows other players' names and chat.**
- LeafPeek never deletes it by itself. To delete it, move that folder to the Trash, or run `rm -r ~/LeafPeekData/recordings/fast-1`.
