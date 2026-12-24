QA plan

**What changed for a player:** when the browser crashes while LeafPeek saves, the settings, shop visits and sessions are still there afterwards.

| What to do | What should happen |
|---|---|
| Sign in to the web app, share the game, change a setting, wait 5 seconds, and force the browser to quit. Open it again and share | The setting is as you changed it |
| Clear the site's data in the browser's settings, and share again | LeafPeek begins with nothing. Nothing old comes back |
| Clear the site's data while LeafPeek reads the game | The page says that nothing is kept now. After a reload LeafPeek begins with nothing |

**You need** Chrome or Edge, and an account for the web app.

**Not tested by hand:** a damaged browser database. It comes about once in 70 forced quits, so an automatic test does it.
