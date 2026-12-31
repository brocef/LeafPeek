# Privacy: what LeafPeek reads, and where it stays

LeafPeek works from pictures of the game's window. They show more than your own character: other players' names, and the chat. This page says where those pictures go, what is kept, and who can see it, for
each way to run LeafPeek.

**In short**

- **On your own computer** the game is read there, and what is kept stays there. You need no account.
- **In the official web app** your own browser reads the game. No picture of it is sent to the site, and nothing that is read from it, except the details that go along when you report a problem, and a picture if you add one to that report. If you join a party there, the party gets
  the name you choose and how many of the quest's items you hold. The site does keep who you are at Discord, your sign-ins, your reports, and your party while it goes on.
- **On a server that somebody else runs,** the pictures go to that server. Ask whoever runs it what happens to them.

## What is read, and when

**While it runs with its plugins, LeafPeek reads what a plugin that is on needs.** It always reads the status bar, the minimap and the window "Change Channel". It reads your inventory, NPC shops, players' shops, item descriptions and the gain
messages only while a plugin that is on needs them, and "What is read" on the Overview says which are not read. From its own pictures of the game, and not from a browser's, it also reads the name in the game's window "Character Info" while that is open beside a player's shop, to see whether it is that shop's seller. It keeps the name only then, with the shop: another player's name from there goes nowhere, not into a log either. On the screens before the game it reads the world and the channel that you choose, and otherwise only which of the screens is shown: nothing of your login ID, and nothing of your characters. In play it reads the same two from the game's window "Change Channel" when you open it. Both are given to your plugins, and
LeafPeek's log gets a line with them. It does look for where these windows are, also when it does not read them: so that the overlay can keep
clear of them, and so that plugins know that one is open.

With the Progression Tracker and the Market Analyzer on, as at first, everything is read. A plugin of somebody else that does not say what it needs gets everything too, and so do the commands `leafpeek events`,
`leafpeek browser-check` and `leafpeek recording moments`, and programs of others that use LeafPeek and do not say what they need. `leafpeek read` reads the status bar alone, and `leafpeek record` saves pictures and reads nothing. The pictures themselves are
always whole, and so are the recordings.

## The ways compared

| | On your own computer (`leafpeek run`) | In the official web app | On somebody else's server |
|---|---|---|---|
| **What is read** | Pictures of the game's window | Pictures of what you share: choose the game's window alone, since a whole screen shows more | The same as in the web app |
| **Where it is read** | On your computer | In your browser, on your computer | On the server |
| **Where the pictures go** | Nowhere. Some are saved on your computer (below) | Nowhere, but for one that you add to a problem report | To the server |
| **What is kept of your game** | Settings, sessions, shop visits with the sellers' names and the shops' titles, or with the title alone where the name was not read, some recordings and pictures, logs: on your computer | Settings, sessions, and shop visits with the sellers' names and the shops' titles, or with the title alone where the name was not read: in your browser | What whoever runs it chooses |
| **What is kept of you** | Nothing elsewhere | On the site: your Discord identity, your sign-ins, your reports, your party while it goes on, and requests in logs | What whoever runs it chooses |
| **Who can see it** | Whoever can use your computer | In your browser: whoever can use that browser. On the site: whoever runs it, in part the companies that run it for them, and for problems that you report an AI assistant from Anthropic. In a party: its members see the name you chose and how many of the items you hold | Whoever runs it |

## On your own computer

`leafpeek run` takes pictures of the game's window and reads them on your computer. Its web page answers on that computer alone, at `127.0.0.1`.

**What it saves by itself** is in your LeafPeek folder, or in the data folder that you chose:

- **A recording** around each level-up, each death and each level that it cannot read, and **a picture** where something does not read. These show other players' names and chat. Both can be turned off. A recording stays until you delete it.
  Pictures of the login, the channels and your characters are left out where LeafPeek recognises these screens, which is with the game at 1366 × 768 or 2560 × 1440, and at every size until your character first stands in the game. At another size, one can still be saved
  after you log out of the game: as such a picture after 5 seconds, or in a recording whose moment was less than 15 seconds before you logged out or less than 10 seconds after you came back.
- **Small pictures of items,** cut out of your inventory and of shops, so that LeafPeek knows them again. No new one is kept while no plugin that is on needs the inventory or NPC shops; no setting turns it off.
- **What the plugins note,** such as your sessions, and the shops that you opened with their sellers' names and titles, the world and the channel, where they are known. A shop whose seller's name was not read is kept too, with its title and its prices. They stay until you delete them.
- **Logs.** They hold no pictures, and no chat or names of other players, though the message of an error can quote what it failed on. Your own character's name may stand in them.

**What it saves when you ask:** Capture, on the web page's Controls or in the overlay's settings window, saves one whole picture of the game on your computer. It shows other players' names and chat, and goes nowhere by itself.
On the page, only a browser on the computer that runs LeafPeek can use Capture, open your files or shut LeafPeek down. Report an issue there is a link to GitHub, and LeafPeek adds nothing to it.

[The README](../README.md#where-leafpeek-keeps-its-files) says where each of these lies and how to turn it off.

**What it contacts:** one web site, osmsdataexplorer.com, for the icons of items that its tables show. That site can see your internet address and which icons were asked for.
LeafPeek sends it nothing else: no picture, no character's name, nothing that it has read. The setting `item_icons` turns this off ([README](../README.md#what-leafpeek-contacts)).

**With your browser's screen sharing,** `leafpeek browser-app` reads what the browser shares, on the same computer. Only with the option `--network` can another computer on your home network take part, and only
one whose address you typed. There is no password, and what goes over your network then is not encrypted ([displays.md](displays.md#from-another-computer-on-the-home-network)).

## In the official web app

This is LeafPeek's own site, https://leafpeek.app. It runs in your browser with nothing to install, is in an early state ([more about it](../official-web-app/README.md)), and asks you to sign in with Discord.

### How your browser reads the game

The page brings LeafPeek itself into your browser: its readers and plugins, compiled to **WebAssembly**, a form of program that browsers can run. You choose the game's window in the browser's own
chooser, and the page reads it there.

- **No picture of the game is sent to the site,** unless you add one to a problem report. LeafPeek takes it when you ask, and covers all of it but the parts that it knows to be harmless: the level, the job, HP, MP and EXP, the rows of a player's shop, the game's own shop, and the inventory.
  You see it before you send it, can add one more part, and can cover whatever you like. A name that you leave in it is sent.
- **Nothing that is read is sent,** but what a party gets (below), and the details that go along with a problem that you report. The page shows them before you send: among them your character's level, job, EXP, HP, MP and
  map, and your settings, but no character's name.
- **The browser holds the page to this in part.** The site's rules for it (its Content-Security-Policy) let its scripts contact no other site, and let the reader load its own files and nothing else. The one other place that the page may
  reach is LeafPeek's overlay on your own computer.

### In a party

On Party Quester's page you can make a party, or join one with its code. **Before you press the button nothing of it is sent,** and above the button stands what will be.

- **Your party sees** the name in the field, which is your character's until you write another, and for each of the quest's three items how many you hold: with its age, whether it was read or typed, and whether it can be more. Nothing else: no level, no map, no other item.
- **Whoever has the code can come in,** up to 4 players, until the one who made the party closes joining. So a code in the game's public chat is open to strangers.
- **It ends** when you press "Leave the party", press "Stop sharing" on LeafPeek's page or sign out, and after 90 minutes at the latest. If your page is silent for 15 minutes, you are out too: so it is after the browser's own button to stop sharing, when you close the page, and when the site's database or sign-in does not answer as you stop sharing or sign out.
- **After that** a member's page can still show your numbers until it next asks the site, as a rule within a minute, and at the latest when the party's 90 minutes are over.
- **The page asks once at Start whether you are in a party,** also when you never made one. That names your account and nothing that was read.
- Your browser and LeafPeek hold the party in memory alone: it is in no log, no file and no problem report.

### With the overlay on the game

If you start LeafPeek's overlay on your computer and join it to the page (`leafpeek overlay --page`), the page gives it what it draws: the cards and marks, with what was read of the game. That goes from your browser to a program on the
same computer, and not over the internet. No picture goes with it, and the site gets nothing of it. In a party the overlay also gets the members' names and numbers.

- **Only the two that you joined speak with each other.** Each proves to the other that it knows a key, before anything is said.
- **The key** lies in your browser and in the LeafPeek folder (`overlay-page.json`). The site never gets it.
- **Another program that you run on the same computer** could read that key, as it could read anything else of yours. LeafPeek cannot prevent that.

### What the site keeps

| What | Until |
|---|---|
| Your Discord id, username, display name, and the address of your Discord picture | you delete your account |
| When your account was made, and when you last signed in | you delete your account |
| For each browser that you are signed in with: since when, when that was last renewed, and your internet address then | you sign out, or delete your account |
| What you report or suggest: your words, whether it had a picture, and with a problem the details above | you delete your account |
| In a party: your name for it, whether you made it, your numbers of the three items with their times, when you joined, and when your page last asked | you leave, or about an hour after the party ended |
| The party's code, when the party was made, and whether joining is open | its last member's entry goes |
| How often your page asked for a party today, "Leave the party" and "Stop sharing" included | about an hour after the day is over (UTC) |
| A picture that you add to a problem report | the report is dealt with, after 28 days at the most, or you delete it in your profile |

**What goes by itself goes only while the site runs.** After a standstill, a party and the day's number go as soon as it runs again.

**The 28 days have three exceptions.** If the site stands still for longer, the picture goes as soon as the site runs again. A copy that we saved to look at it goes when we next look at the reports. The AI assistant's record on our computer (below) can hold it for longer.

- **Two companies run the site,** Vercel and Supabase, and both keep logs of the requests that reach them: the time, the page, your internet address and your browser. Supabase also logs your account's number and
  your Discord username when you sign in or out, and about once an hour while you use LeafPeek. So the logs show when you had it open.
- **How long the logs last:** we can look at them for about a day. How long the companies keep them for themselves, we do not know.
- **An AI assistant from Anthropic may read the problems that you report,** to help find the fault: your words, the details that went with them, the picture if you added one, when you sent them, and the report's number and state. So Anthropic receives them. It gets
  nothing else of your account, no idea that you suggest, and no problem that was sent before the site said so. A record of its work stays on our computer, as a rule for 30 days, also when you have deleted your account meanwhile.
- **Discord learns** that you sign in to LeafPeek, and when. A message there can also tell us that something new was sent to us: how many problems and ideas, and nothing of who sent them or what they say.
- **Something can stay a little longer:** if you break off a sign-in half-way, a note of it, with passes from Discord, stays for about a day, and if you only delete your cookies, the entry for that browser stays until you sign out everywhere.
- **It asks for no e-mail address** and has no password, no advertising and no visitor statistics.

The site's own Privacy Policy, at `/privacy` there, tells all of it, with the smaller things that are left out here, and how to delete your account. Its source is [official.tsx](../official-web-app/app/privacy/official.tsx).

### What your browser keeps

Your settings, your sessions, and the shops that you looked at, with the sellers' names and the shops' titles. A shop whose seller's name was not read is kept too, with its title and its prices. The site gets none of it but the settings that go along with a problem that you report. It stays in the browser when you
sign out, and whoever uses the same browser on your computer can read it. If you joined the overlay, its key lies there too. The page `/privacy` has a button that deletes all of it, also when you are signed out.

Cookies keep you signed in, and serve nothing else.

### See for yourself

Open your browser's developer tools and their "Network" list, and share the game. You see the page's files, those of the reader, every few minutes the question whether you are still signed in, and at Start one question to `/party`. In a party there is one to that address every 15 seconds, or once a minute outside the stages that ask for items, and it shows your numbers.

## On a page or a server that somebody else runs

LeafPeek is open source, so others can build on it, and **what their site does is theirs to say, not LeafPeek's**. Two things tell you where you stand:

- **Does your browser read the game, or the server?** LeafPeek's reader for web pages sends no picture and no value anywhere. But the page around it is its maker's, and could.
- **If the server reads it,** it gets the pictures, with other players' names and the chat in them. LeafPeek then keeps the settings, the logs and what the plugins note on that server, in a folder for each player.

Ask who runs it, what they keep, and for how long.

## Plugins

A plugin is a program. Those that come with LeafPeek keep to what this page says. LeafPeek cannot stop somebody else's plugin from sending what it gets to another place, so use only plugins that you trust.

## What LeafPeek never does

It never reads the game's memory, its files or its network traffic, and never sends it a key or a click ([design, section 2](design.md#2-rules-that-cannot-be-broken)). A test looks through the source for functions
that could, and `leafpeek check-rules FOLDER` does the same for a plugin's Python and Rust files. That is an early warning and no proof.

This says what LeafPeek does. It is no promise that the game's owners permit its use ([Disclaimer](../README.md#disclaimer)).
