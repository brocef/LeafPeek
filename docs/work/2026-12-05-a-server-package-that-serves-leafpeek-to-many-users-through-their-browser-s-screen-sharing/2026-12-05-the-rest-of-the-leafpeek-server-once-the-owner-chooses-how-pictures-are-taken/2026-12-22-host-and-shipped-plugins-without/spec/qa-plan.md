QA plan

For the project owner. Nothing changes for players, so this only confirms that. Needs the computer with the game; no account.

1. **LeafPeek runs as before.** Start `leafpeek run`, play a few minutes, and open the pages of the Debugger, the Market Analyzer and the Progression Tracker. They fill as
   before.
2. **What plugins keep is kept.** Start a session in the Progression Tracker, stop LeafPeek with Ctrl+C, and start it again. The session is there, paused. The Market
   Analyzer still knows the shops from before.
3. **Turning a plugin off and on** in the settings still works, and the other plugins go on.

Not tested by hand: the new way to run the host step by step. It has no screen of its own yet; the developers' tests cover it, and the owner sees it with "The reader in a
browser worker".
