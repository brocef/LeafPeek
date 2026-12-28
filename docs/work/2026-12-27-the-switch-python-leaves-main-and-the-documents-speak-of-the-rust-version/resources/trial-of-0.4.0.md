# Trying LeafPeek 0.4.0 in the game

About an evening on both computers. [On Windows](#on-windows) and [On the Mac](#on-the-mac) each stand alone, and a step has the same number in both. Write down each step that shows something else than it says here: its number, the computer, and what you saw.

**What has to be ready:**

- A draft of the release with the two files `leafpeek-0.4.0-windows-x64.zip` and `leafpeek-0.4.0-mac-arm64.zip`.
- For step 14 the site's test copy, on the Mac alone. In a clone of this branch, `LEAFPEEK_NAME_SIGN_IN=yes npm run dev` in `official-web-app/` starts it. What it needs is in `official-web-app/README.md`, "For developers".

# On Windows

All commands are for PowerShell.

## Before you start

1. **Shut the old LeafPeek down,** also a development one and an overlay that runs by itself. *You see:* http://127.0.0.1:8770 no longer answers in the browser.
2. **Copy your data twice.** Open PowerShell from the Start menu, and run:

   ```powershell
   robocopy $HOME\LeafPeekData $HOME\LeafPeekData-trial /E /XD recordings debug item-icons browser-check reader-measure reader-trial tasks rust-books
   robocopy $HOME\LeafPeekData $HOME\LeafPeekData-backup /E /XD recordings debug item-icons browser-check reader-measure reader-trial tasks rust-books
   ```

   *You see:* two new folders in your home folder.
   - **`LeafPeekData-trial`** is for the trial, which writes into it.
   - **`LeafPeekData-backup`** is for the case that your real data is damaged. Nobody opens it: start no LeafPeek with it, and change nothing in it.
   - Your recordings, debug pictures and item icons are in neither, nor what development left there, which can be over 10 GB.

   **Open `settings\core.yaml` in `LeafPeekData-trial`.** If `data_folder` names a folder there, your records are in that folder. Copy it twice too, and write the path of the first copy in its place, with `/` between the folders, as in `D:/MyRecords-trial`. Otherwise the trial writes into your real records.

## Getting it to run

3. **Download `leafpeek-0.4.0-windows-x64.zip` with your browser,** right-click it and choose **Extract All**. *You see:* a folder, in it a folder of the same name, and in that one `leafpeek` and `LICENCES.txt`.
4. **Double-click `leafpeek`,** before the game is open. *You see:* "Windows protected your PC". Press **More info**, then **Run anyway**. Then a window says how LeafPeek is ended.
   - Windows warns only about a file that came with a browser. A zip that was built on the same PC most likely starts without a word.
   - Note it if Windows speaks of Smart App Control, or if your virus scanner says something.
   - **Close this window again** once LeafPeek runs. All steps below use the copy.

   **A double click opens your real data.** Without the game nothing is counted or recorded, but LeafPeek does write there: into its logs, two small files `running.lock` and `settings.lock`, and perhaps a settings file that was not there yet. Like 0.3 at each start, it also deletes the oldest captures and debug pictures when there are more than your settings keep.
5. **Start it with the copy.** Open the game. In File Explorer right-click an empty place in the folder with `leafpeek`, and choose **Open in Terminal**. Keep this window for all steps, and run:

   ```powershell
   $env:LEAFPEEK_DATA = "$HOME\LeafPeekData-trial"
   .\leafpeek doctor
   .\leafpeek run --overlay
   ```

   *You see:* `doctor` names the window and says that the picture "matches". Then the overlay is on the game, and the page at http://127.0.0.1:8770 has your old sessions, prices and settings.

   **In each new window** the first of these lines comes first again. Without it LeafPeek opens your real data.

## In the game

6. **The overlay.** It was written anew for Windows, so take your time here.
   - Drag a card, fold it, open Settings, move the settings window, hide and show. *You see:* everything stays where you put it, and the texts are sharp and whole.
   - Drag a card, move the mouse out of the game's window and let go there. *You see:* back over the game, the card no longer follows the mouse.
   - Click beside the buttons, and type in the game while the overlay is there. *You see:* the clicks and the keys reach the game.
   - Put another window over the game, then click into the game again. *You see:* the other window covers the overlay too, and afterwards the overlay is back.
   - Minimize the game and bring it back. *You see:* the overlay goes and comes with it.
   - Set the display scaling to 125 % in Windows' settings, look again, and set it back. *You see:* the outlines and labels still sit where they should.
   - Press Ctrl+C in PowerShell, and start LeafPeek again. *You see:* the card is where you dragged it.
7. **The status bar.** Turn on the Debugger in Settings, for steps 7 to 10. *You see:* level, EXP, HP, MP and map as the game shows them, and they change while you hunt. Start a session in the Progression Tracker.
8. **Shops.** Open an NPC shop, then a few player shops, and scroll. *You see:* each row's item and price; beside a player shop's rows how far the price is from the market value. Hold the mouse on a piece of equipment that says "hover to check": its stats are read.
9. **The inventory.** Open it, and show equip, use and etc. *You see:* the items outlined with their names and counts, and the Tracker says "checked in your bag" where it can.
10. **Party Quester,** if you can get into a party quest: The Dimlit Path, or the first or last stage in Kerning City. Point at the quest's item in the inventory once. *You see:* how many you hold. LeafPeek reads no other quests.

## Recording and ending

11. **End it in two ways,** each time while the session runs. *You see* after each new start: the session is there, with its numbers.
    - Press Ctrl+C, and start it again with `.\leafpeek run --overlay`.
    - Close the PowerShell window with its cross. Wait 10 seconds, since the old LeafPeek's address can stay taken for a moment. Then open a new one as in step 5, with its first line.
12. **Record.** With LeafPeek shut down, run `.\leafpeek record trial`. Play for a minute, then press Ctrl+C. *You see:* "stopped." and "saved". `.\leafpeek recording info trial` names about a minute of pictures. The recording shows other players' names: delete it after the trial.

## With the browser

13. **The page and the overlay joined to it.** With LeafPeek shut down, sign in at https://leafpeek.app and share the game there. In PowerShell run `.\leafpeek overlay --page https://leafpeek.app --join`, and press **Connect the overlay** in the browser. The site still shows the old line of 0.3; do not use that one. *You see:* "Joined", and the page's cards on the game. When you stop sharing, they go. End the overlay with Ctrl+C.

Step 14 is for the Mac alone.

## Logging off

15. **Log off while LeafPeek runs.** Nobody has tried this with a real logging off yet.
    1. Start `.\leafpeek run --overlay` with the copy, as in step 5, and hunt with a session until its EXP has grown.
    2. Change a setting, and note it. Note the session's EXP and the time.
    3. Within a few seconds log off: Start menu, your picture, **Sign out**. Do not shut LeafPeek down first.
    4. Log on, open PowerShell as in step 5, with its first line, and start LeafPeek again.

    *You see:*
    - The session has the EXP that you noted, and the setting is as you changed it. Windows tells LeafPeek that you log off, and gives it about 5 seconds to save. **Note it if the last 10 seconds or so are missing:** then Windows ended the Progression Tracker before it could save.
    - Windows did not say for longer than a moment that an app keeps you from signing out.
    - `logs\core.log` in `LeafPeekData-trial`, or in the folder that you wrote into `core.yaml` in step 2, has near the time that you noted a line "ended (shut down)" for each plugin, and then "LeafPeek shut down". Send these lines if anything was missing.

    If it is no trouble, do the same once with **Shut down** in place of **Sign out**, and once with `.\leafpeek run`, without the overlay.

## Afterwards

16. **Say what you decide,** once both computers are done: whether 0.4.0 may be released, and whether you want it signed. After a yes the release comes first, and https://leafpeek.app is updated right after it, on the same day: the release notes speak of the site as already changed.
17. **Clean up.**
    - Delete `LeafPeekData-trial`, with the recording in it. If you copied another data folder in step 2, delete its first copy, which then has the recording.
    - Keep `LeafPeekData-backup`, and the second copy of another data folder, until you have started 0.4.0 with your real data and seen your sessions and prices there. Then delete them too. If something is missing, shut LeafPeek down, keep the backup, and say so.

# On the Mac

All commands are for Terminal.

## Before you start

1. **Shut the old LeafPeek down,** also a development one and an overlay that runs by itself. *You see:* http://127.0.0.1:8770 no longer answers in the browser.
2. **Copy your data twice:**

   ```sh
   rsync -a --exclude recordings --exclude debug --exclude item-icons --exclude browser-check ~/LeafPeekData/ ~/LeafPeekData-trial/
   rsync -a --exclude recordings --exclude debug --exclude item-icons --exclude browser-check ~/LeafPeekData/ ~/LeafPeekData-backup/
   ```

   *You see:* two new folders in your home folder.
   - **`LeafPeekData-trial`** is for the trial, which writes into it.
   - **`LeafPeekData-backup`** is for the case that your real data is damaged. Nobody opens it: start no LeafPeek with it, and change nothing in it.
   - Your recordings, debug pictures and item icons are in neither, nor what development left there, which can be over 10 GB.

   **Open `settings/core.yaml` in `LeafPeekData-trial`.** If `data_folder` names a folder there, your records are in that folder. Copy it twice too, and write the path of the first copy in its place. Otherwise the trial writes into your real records.

## Getting it to run

3. **Download `leafpeek-0.4.0-mac-arm64.zip` with your browser** and open it. *You see:* one folder with `leafpeek`, `Start LeafPeek` and `LICENCES.txt`.
4. **Double-click `Start LeafPeek`,** before the game is open. macOS refuses. System Settings > Privacy & Security has **Open Anyway**. It may be needed a second time, for the program. **Note the exact words, and whether the button works:** the decision about signing depends on it.
   - *You see:* a Terminal window that says how LeafPeek is ended.
   - **If Terminal may not record the screen yet,** macOS asks you, and LeafPeek says what is missing and ends at once. Allow it for Terminal in System Settings > Privacy & Security > **Screen & System Audio Recording**. Quit Terminal, and double-click `Start LeafPeek` again. *You see:* now LeafPeek goes on running.
   - **Close this window again** once LeafPeek runs. All steps below use the copy.

   **A double click opens your real data.** Without the game nothing is counted or recorded, but LeafPeek does write there: into its logs, two small files `running.lock` and `settings.lock`, and perhaps a settings file that was not there yet. Like 0.3 at each start, it also deletes the oldest captures and debug pictures when there are more than your settings keep.
5. **Start it with the copy.** Open the game. In LeafPeek's folder, in one Terminal window that you keep for all steps:

   ```sh
   export LEAFPEEK_DATA=~/LeafPeekData-trial
   ./leafpeek doctor
   ./leafpeek run --overlay
   ```

   *You see:* `doctor` names the window and says that the picture "matches". Then the overlay is on the game, and the page at http://127.0.0.1:8770 has your old sessions, prices and settings.

## In the game

6. **The overlay.** Drag a card, fold it, open Settings, hide and show. Put another window over the game, then click into the game. *You see:* everything sits where it should; clicks beside the buttons reach the game; the place of the card is the same after a new start.
7. **The status bar.** Turn on the Debugger in Settings, for steps 7 to 10. *You see:* level, EXP, HP, MP and map as the game shows them, and they change while you hunt. Start a session in the Progression Tracker.
8. **Shops.** Open an NPC shop, then a few player shops, and scroll. *You see:* each row's item and price; beside a player shop's rows how far the price is from the market value. Hold the mouse on a piece of equipment that says "hover to check": its stats are read.
9. **The inventory.** Open it, and show equip, use and etc. *You see:* the items outlined with their names and counts, and the Tracker says "checked in your bag" where it can.
10. **Party Quester,** if you can get into a party quest: The Dimlit Path, or the first or last stage in Kerning City. Point at the quest's item in the inventory once. *You see:* how many you hold. LeafPeek reads no other quests.

## Recording and ending

11. **End it with Ctrl+C** while the session runs, and start it again. Then the same by closing the window; there, set `LEAFPEEK_DATA` again in the new one. *You see:* the session is there each time, with its numbers.
12. **Record.** With LeafPeek shut down, run `./leafpeek record trial`. Play for a minute, then press Ctrl+C. *You see:* "stopped." and "saved". `./leafpeek recording info trial` names about a minute of pictures. The recording shows other players' names: delete it after the trial.

## With the browser

13. **The page and the overlay joined to it.** With LeafPeek shut down, sign in at https://leafpeek.app and share the game there. In Terminal run `./leafpeek overlay --page https://leafpeek.app --join`, and press **Connect the overlay** in the browser. The site still shows the old line of 0.3; do not use that one. *You see:* "Joined", and the page's cards on the game. When you stop sharing, they go. End the overlay with Ctrl+C.
14. **The site's new reader, in Chrome and then in Edge.** Open the test copy of the site at `http://localhost:3000`, sign in with any name, and share the game. *You see:* "about 3 MB" above the button, the first values after a moment, and the plugins as in steps 7 to 9, as far as a browser's pictures allow. Load the page again: settings and sessions are still there.

## Afterwards

Step 15 is for Windows alone.

16. **Say what you decide,** once both computers are done: whether 0.4.0 may be released, and whether you want it signed. After a yes the release comes first, and https://leafpeek.app is updated right after it, on the same day: the release notes speak of the site as already changed.
17. **Clean up.**
    - Delete `LeafPeekData-trial`, with the recording in it. If you copied another data folder in step 2, delete its first copy, which then has the recording.
    - Keep `LeafPeekData-backup`, and the second copy of another data folder, until you have started 0.4.0 with your real data and seen your sessions and prices there. Then delete them too. If something is missing, shut LeafPeek down, keep the backup, and say so.
