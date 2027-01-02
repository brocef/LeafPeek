# Privacy: what LeafPeek reads, and where it stays

LeafPeek works from pictures of the game's window. They show more than your own character: other players' names, and the chat. This page says where those pictures go, what is kept, and who can see it, for
each way to run LeafPeek.

**In short**

- **In the official web app** your own browser reads the game. No picture of it is sent to the site, and nothing that is read from it, except the details that go along when you report a problem, and a picture if you add one to that report. If you join a party there, the party gets
  the name you choose and how many of the quest's items you hold. The site does keep who you are at Discord, your sign-ins, your reports, and your party while it goes on.
- **The overlay** is the one program for your computer, and you need it only to see LeafPeek on top of the game. It takes no pictures, and speaks with your browser on the same computer and with nobody else.
- **On a page or a server that somebody else runs,** ask whoever runs it what happens to your pictures.
- **With the developers' program,** which is not given out, the game is read on your own computer, and what is kept stays there.

## What is read, and when

**While it runs with its plugins, LeafPeek reads what a plugin that is on needs.** It always reads the status bar, the minimap and the window "Change Channel". It reads your inventory, NPC shops, players' shops, item descriptions and the gain
messages only while a plugin that is on needs them, and "What is read" on the Overview says which are not read. From pictures that the developers' program takes, and not from a browser's, it also reads the name in the game's window "Character Info" while that is open beside a player's shop, to see whether it is that shop's seller. It keeps the name only then, with the shop: another player's name from there goes nowhere, not into a log either. On the screens before the game it reads the world and the channel that you choose, and otherwise only which of the screens is shown: nothing of your login ID, and nothing of your characters. In play it reads the same two from the game's window "Change Channel" when you open it. Both are given to your plugins, and
LeafPeek's log gets a line with them. It does look for where these windows are, also when it does not read them: so that the overlay can keep
clear of them, and so that plugins know that one is open.

With the Progression Tracker and the Market Analyzer on, as at first, everything is read. A plugin of somebody else that does not say what it needs gets everything too, and so do the commands `leafpeek events`,
`leafpeek browser-check` and `leafpeek recording moments`, and programs of others that use LeafPeek and do not say what they need. `leafpeek read` reads the status bar alone, and `leafpeek record` saves pictures and reads nothing. The pictures themselves are
always whole, and so are the recordings.

## The ways compared

| | In the official web app | On somebody else's page or server | With the developers' program (`leafpeek run`) |
|---|---|---|---|
| **What is read** | Pictures of what you share: choose the game's window alone, since a whole screen shows more | The same as in the web app | Pictures of the game's window |
| **Where it is read** | In your browser, on your computer | In your browser, or on the server | On your computer |
| **Where the pictures go** | Nowhere, but for one that you add to a problem report | What whoever runs it chooses; to the server, if that reads them | Nowhere. Some are saved on your computer (below) |
| **What is kept of your game** | Settings, sessions, and shop visits with the sellers' names and the shops' titles, or with the title alone where the name was not read: in your browser | What whoever runs it chooses | Settings, sessions, shop visits as in the web app, some recordings and pictures, logs: on your computer |
| **What is kept of you** | On the site: your Discord identity, your sign-ins, your reports, your party while it goes on, and requests in logs | What whoever runs it chooses | Nothing elsewhere |
| **Who can see it** | In your browser: whoever can use that browser. On the site: whoever runs it, in part the companies that run it for them, and for problems that you report an AI assistant from Anthropic. In a party: its members see the name you chose and how many of the items you hold | Whoever runs it | Whoever can use your computer |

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

If you connect [the overlay](#the-overlay-on-your-computer) with the page, the page gives it what it draws: the cards and marks, with what was read of the game. That goes from your browser to a program on the
same computer, and not over the internet. No picture goes with it, and the site gets nothing of it. In a party the overlay also gets the members' names and numbers.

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

## The overlay on your computer

`leafpeek-overlay` is a small program that you download. **You need it only if you want to see LeafPeek on top of the game.** It holds no code that takes pictures, records, reads the game or contacts the internet: tests look for such code in its source and in the finished program. They are no
absolute proof, since a name could be hidden on purpose, so a person also reviews what speaks with the system.

**What it asks of your computer**

| | On a Mac | On Windows |
|---|---|---|
| **Permission** | None, and it asks for none | None |
| **All windows** | Number, program's name and process number, place and size, layer, whether it can be seen through, whether it is on the screen | Of which kind it is (its "class") |
| **The game's window** | The same | Place and size, whether it can be seen, is minimised, is hidden by Windows or is on a screen |
| **Windows above the game** | The same | Kind, style (such as "always on top"), place and size, whether it can be seen, is minimised or is hidden by Windows |
| **Titles of windows** | Never | Never |
| **Your screens** | Place, size, and how many pixels a point has | Nothing |
| **Your mouse** | Where the pointer is | The same |
| **Internet** | Nothing | Nothing |

- **Your mouse and keyboard:** it gets clicks, drags and scrolling only on its own buttons and windows, and none that go to the game. It never takes the keyboard.
- **It connects only to the browser on the same computer.** It waits for the page at `127.0.0.1`, port 8773, which no other computer can reach. **Only the two that you connected speak with each other:** each proves to the other that it knows a key, before anything is said.
- **It opens two things,** both in your browser: a small file of its own that leads to the page, at the first start and whenever you connect the two anew, and LeafPeek's page at GitHub when you press "Report issue" on it. On a Mac it uses the system's program `/usr/bin/open` for that, the only one that
  it starts. On Windows it asks Windows.
- **Of your settings** it reads where the LeafPeek folder is, if you have moved it (`LEAFPEEK_DATA`), and the time zone.

**What it keeps** is in the folder `LeafPeekData` in your home folder, or in the one that `LEAFPEEK_DATA` names. All of it stays on your computer.

| File | What it holds |
|---|---|
| `overlay.json` | Its settings, and where you put things. One that cannot be read is put aside as `overlay-damaged.json`, `overlay-damaged-2.json` and so on |
| `overlay-page.json` | A key for each site that you connected it with, beside that site's address |
| `overlay-join.html` | Leads your browser to the site while the two are being connected. It is there for 10 minutes at most, as a rule; where it could not be deleted, the next start does so |
| `logs/overlay.log`, with `.1` to `.3` | What it did and what went wrong, each with the time and your time zone's distance from UTC. Also the overlay's version, your system with its version, and the kind of processor |

While one of them is written, a second file with its name lies beside it for a moment.

- **The site's own key** lies in your browser. The site never gets it.
- **Another program that you run on the same computer** could read either key, as it could read anything else of yours. LeafPeek cannot prevent that.
- **To end it:** "Forget the overlay" on the site deletes the browser's key. Delete `overlay-page.json`, with the overlay closed, and its keys for all sites are gone.
- **This is so since the overlay is a program of its own.** Up to version 0.4.0 it was a part of a larger program, which can take pictures of your screen. On a Mac you allowed Terminal to record the screen for that one. If you need it for nothing else, turn it off
  ([README](../README.md#if-you-used-leafpeek-040-or-earlier)).

## A site in development mode

This is only for people who work on LeafPeek, and start its site on their own computer with `npm run dev`. leafpeek.app has none of it, and neither has a site that was built.

- **What it saves:** with Report or Capture in the Development panel, one whole picture of the game's window and what LeafPeek read from it. The picture shows the names and the chat that were on the screen. Nothing is saved by itself.
- **Where:** in `reports/` and `tasks/` in the folder `LeafPeekData`, or in the one that `LEAFPEEK_DATA` or the setting `data_folder` names. It stays on that computer until somebody deletes it.
- **No other computer can have something saved,** and in the browser only LeafPeek's own page can: not another site, and no plugin from a file. Another program on the same computer could, also one that another user of it runs.

## On a page or a server that somebody else runs

LeafPeek is open source, so others can build on it, and **what their site does is theirs to say, not LeafPeek's**. Two things tell you where you stand:

- **Does your browser read the game, or the server?** LeafPeek's reader for web pages sends no picture and no value anywhere. But the page around it is its maker's, and could.
- **If the server reads it,** it gets the pictures, with other players' names and the chat in them. LeafPeek then keeps the settings, the logs and what the plugins note on that server, in a folder for each player.

Ask who runs it, what they keep, and for how long.

## With the developers' program

`leafpeek run` is for people who develop LeafPeek or build on it, and is not given out. It takes pictures of the game's window and reads them on your computer. Its web page answers on that computer alone, at `127.0.0.1`.

**What it saves by itself** is in your LeafPeek folder, or in the data folder that you chose:

- **A recording** around each level-up, each death and each level that it cannot read, and **a picture** where something does not read. These show other players' names and chat. Both can be turned off. A recording stays until you delete it.
  Pictures of the login, the channels and your characters are left out where LeafPeek recognises these screens, which is with the game at 1366 × 768 or 2560 × 1440, and at every size until your character first stands in the game. At another size, one can still be saved
  after you log out of the game: as such a picture after 5 seconds, or in a recording whose moment was less than 15 seconds before you logged out or less than 10 seconds after you came back.
- **Small pictures of items,** cut out of your inventory and of shops, so that LeafPeek knows them again. No new one is kept while no plugin that is on needs the inventory or NPC shops; no setting turns it off.
- **What the plugins note,** such as your sessions, and the shops that you opened with their sellers' names and titles, the world and the channel, where they are known. A shop whose seller's name was not read is kept too, with its title and its prices. They stay until you delete them.
- **Logs.** They hold no pictures, and no chat or names of other players, though the message of an error can quote what it failed on. Your own character's name may stand in them.

**What it saves when you ask:** Capture, on the web page's Controls or in the overlay's settings window, saves one whole picture of the game on your computer. It shows other players' names and chat, and goes nowhere by itself.
On the page, only a browser on the computer that runs LeafPeek can use Capture, open your files or shut LeafPeek down. Report an issue there is a link to GitHub, and LeafPeek adds nothing to it.

[The guide for developers](for-developers.md#where-it-keeps-its-files) says where each of these lies and how to turn it off.

**What it contacts:** one web site, osmsdataexplorer.com, for the icons of items that its tables show. That site can see your internet address and which icons were asked for.
LeafPeek sends it nothing else: no picture, no character's name, nothing that it has read. The setting `item_icons` turns this off ([more about it](for-developers.md#what-it-contacts)).

**With your browser's screen sharing,** `leafpeek browser-app`, which will be taken out, reads what the browser shares, on the same computer. Only with the option `--network` can another computer on your home network take part, and only
one whose address you typed: after `--network`, or after `--share` as the computer that shares the game. There is no password, and what goes over your network then is not encrypted ([displays.md](displays.md#from-another-computer-on-the-home-network)).

## Plugins

A plugin is a program. Those that come with LeafPeek keep to what this page says. For one that somebody else wrote it matters where it runs.

### One that you load from a file, in your browser

Some pages have "Manage plugins", where you can load a plugin from a file. LeafPeek's own site does not have it yet. Nobody has checked such a plugin, so LeafPeek has your browser shut it in, and tells you what it gets before any of it runs.

| | |
|---|---|
| **It always sees** | your level, job, HP, MP and EXP, your character's name, the map, your world and your channel, and which of the game's windows are open, and where |
| **It sees if its file asks for it** | what else LeafPeek reads, such as your inventory or the prices in shops. The list before "Load" names each, and a newer file that wants more has to ask you again |
| **It never gets** | a picture of the game; the names of other players, so no seller, no shop's title and nothing of "Character Info"; what LeafPeek's own plugins or other plugins have kept, but for the copy below |
| **It cannot reach** | the internet, your accounts, what the page keeps in your browser, or the files of your computer |
| **It may keep** | up to 5 MB in this browser, in files or in a database of its own. Before "Load" you read whether it keeps a database. No other plugin can reach either. You delete that on "Manage plugins". If you remove a plugin and keep its data, another one with the same name can get them, and you are asked first |

- **A plugin in the place of one of LeafPeek's own** can begin with a copy of what that one has kept, such as your sessions. You are asked, with a box that is ticked at first: take the tick away if you do not want it. There is no copy of what the Market Analyzer has kept, since sellers' names are in it.
- **What it can still do:** show you wrong numbers, draw something that looks like LeafPeek, and slow your computer down. Your browser may go on working on it even after LeafPeek has turned it off or you have removed it, until all tabs with LeafPeek are closed. It gets nothing to see by that. What it draws can be seen by whoever sees your screen, as in a stream.
- **What it writes into its log** stands in your browser's own tools for developers too, until you close the page, and can hold what it sees, such as your character's name. Nobody else gets it.
- **It is your browser that shuts it in.** A fault in the browser could let something out. Safari does not keep such plugins apart from each other, so LeafPeek loads none there.

### One in the developers' program

With `leafpeek run` a plugin is a program with all your own rights on your computer. LeafPeek cannot stop it from reading your files or from sending what it gets to another place, so use only plugins that you trust.

## What LeafPeek never does

It never reads the game's memory, its files or its network traffic, and never sends it a key or a click ([design, section 2](design.md#2-rules-that-cannot-be-broken)). A test looks through the source for functions
that could, and `leafpeek check-rules FOLDER` does the same for a plugin's Python and Rust files. That is an early warning and no proof.

This says what LeafPeek does. It is no promise that the game's owners permit its use ([Disclaimer](../README.md#disclaimer)).
