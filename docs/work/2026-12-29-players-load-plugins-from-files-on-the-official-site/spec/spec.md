# Spec: players load plugins from files on the official site

Most of this is built. The library loads, updates, turns off and removes a plugin from a file, shut in, with tests in a real browser (31 December 2026). **What is lacking is the official site and the command line.** This item builds both, with the site's switch at "off". Turning it on is a step of its own, which needs the owner's yes.

## Capability changes

`capabilities.yaml` has them: `official-web-app/plugin-pages`, `official-web-app/kept-between-visits`, `official-web-app/feedback`, `official-web-app/party` and `plugins/load-from-file` for the site, `host/manage-apps` and `plugins/write-one` for the command line.

## Problem

- **The site does not offer it.** It gives the library's `App` no `plugins` (`official-web-app/app/(player)/Shell.tsx:139`), so there is no page "Manage plugins" (`web/library/src/pages/App.tsx:59-60,70`). Only the developers' small page does (`web/local-app/reader/main.tsx`).
- **Before a share the site has no reader,** and the page needs one (`sharing.ts`, `#make`). While prices are looked up without the game, loading is refused (`rust/host/src/in_browser.rs:29,431`).
- **Three places of the site would take a stranger's words or numbers as LeafPeek's own:** the details of a report (`official-web-app/shared/feedback.ts:136,227`), the counts of a shared party (`app/(player)/party.ts`, `ownIn`), and the question before "Delete my data", which names only settings, shop visits and sessions (`deleting-words.ts`).
- **In a browser that cannot keep plugins apart,** a player learns so only after choosing a file (`web/library/src/reader/plugins/loading.ts:81`).
- **`leafpeek run` takes plugins from one folder alone,** the data folder's `plugins` (`rust/leafpeek/src/run.rs:215`, `words.rs:33-43`). Somebody who writes one has to copy it there, start LeafPeek anew after a change of the manifest, and look for a log file.

## Goals

1. On the official site a signed-in player loads a plugin from a file, turns it off and on, puts a newer one in its place, and removes it with or without what it kept.
2. A test on the site itself holds this, over a new visit, also for a plugin that goes wrong.
3. Nothing of what a loaded file says reaches the site's server: no code, name, title, setting, log, or number that it shows. A report still says how often LeafPeek had a warning and how long a look took, and a stranger's plugin can change these.
4. `leafpeek run --plugins` runs a plugin from where it lies, alone if wanted, with its log on the terminal, and loads it anew when its file changes.
5. It can be merged and deployed without being on.

## Non-goals

- A list or a shop of plugins on the site, sharing one by a link, or checking strangers' plugins.
- Plugins from files in browsers of WebKit's kind, or in `leafpeek host-process`.
- Any protection in `leafpeek run`. There a plugin is a program with the developer's own rights (docs/privacy.md, "One in the developers' program").
- Finished legal wording.
- The new interface for plugins (`leafpeek.work/2027-01-02-leafpeek-keeps-what-it-knows-of-the-game-and-the-debugger-shows-that-in-place-of-what-the-newest-picture`).

## Design

### 1. What it waits for

| | To build | To go online |
|---|---|---|
| The epic of 30 December as a whole; the Market Analyzer's move; the end of `host-process`; the documents written anew | no | no |
| A plugin that does not stop is turned off at once (`2027-01-01-a-plugin-from-a-file-that-does-not-stop-…`) | no, it is built | its `qa` |
| LeafPeek's own plugins as projects (`2027-01-02-each-of-leafpeek-s-own-plugins-…`) | no | no, but the guide is better with it |
| The new interface for plugins and the kit's number (section 7) | no | **yes** |
| The site's texts, seen by the owner's specialist (section 8) | no | **yes** |
| The ways out of a plugin tried on Windows too (`docs/compatibility.md:127-129`) | no | **yes** |
| The owner's word | no | **yes** |

So nothing blocks the building, and both blockers in the record go.

### 2. The switch

- **A new setting of the site, `LEAFPEEK_PLUGINS_FROM_FILES`,** is read in `official-web-app/shared/settings.ts` like the others. Only `yes` turns it on. Anything else but nothing is an error at the start. It is off where it is not set, also on copies of the site that others run.
- **Off means:** `App` gets no `plugins`, and the pages and texts do not speak of it.
- **Turning it off again** hides the page, and no plugin from a file runs or is shown after the next load of the page. LeafPeek's own run in their places. What is kept stays, also for the day on which it is on again, and "Delete my data" takes it.
  - This needs a new option of `BrowserReader`, `{ files: false }`. The core is then given no loaded plugins at all (`loaded: None`, `rust/host/src/in_browser.rs:91`, made in `rust/web/src/page.rs:147-153`). It is not enough that the worker stays silent on whether the browser keeps plugins apart: until that is known a stand-in has the place of LeafPeek's own already (`loaded.rs:353`) and never starts (`rust/web/src/shut_in.rs:388`), so the player would have neither.
- **It is the way to stop all strangers' plugins** if a fault is found in a browser. A page that is open goes on as it was until it is loaded anew.

### 3. "Manage plugins" on the site

- **It is always in the side bar** once the switch is on. `Sharing` offers one `plugins` object for as long as the page lives. It hands everything to the running reader's `plugins`, and tells its listeners when the reader is another one. A question that is half answered on the page is then closed, since it was about the reader before.
- **Without a reader** its `waits` says: "Share the game's window first. Then you can load, change and remove plugins here." With one that only looks prices up, it says the same.
- **Between the share and "Start"** the reader is there and no plugin runs (`checking`, `in_browser.rs:107`). So a player can remove a plugin there before it starts again. That is the way out if one spoils every visit. It needs a page that is loaded anew, since a second share goes on with the reader of the first, whose plugins run. The page says it in these words: "Does a plugin spoil every visit? Load this page anew, share a window, and do not press Start. Then remove it here." Any window will do.
- **While prices are looked up without the game** the reader is made with `files: false` always. No plugin from a file runs there as it is. But one that stands in for the Market Analyzer would take its place and show nothing. So LeafPeek's own gives the prices.
- **A browser that does not keep plugins apart:** `plugins.list()` says so already (`apart`, `loading.ts:81`), but where nothing is kept yet nobody finds it out before a file is chosen. A new `plugins.tries()` does. The page asks when it opens, and at a no it shows no button, but: "This browser cannot keep plugins from files apart from each other, so LeafPeek loads none here. Chrome and Edge can." Beside it stands "Try again", since a browser that is too busy to answer counts as one that cannot (`web/library/src/reader/plugins/keeps-apart.ts`). While it is not known, the button waits. The refusal after choosing stays as the second lock. The site reads the game only in Chrome and Edge today (`docs/compatibility.md:118`), so this is mostly for the library's other users.

### 4. What a player is told and asked

These words are in the library already (`web/library/src/pages/LoadPlugin.tsx:11-13,99-104`), and come before any of the code runs:

- its title, name and version, and that nobody has checked it;
- what it gets to see, when it is told something, how much it may keep, and whose place it takes;
- "It cannot reach the internet, your accounts or your files. It can show you wrong numbers, draw something that looks like LeafPeek, and slow your computer down, sometimes until you close all tabs with LeafPeek. You can remove it at any time."

Two things are added. On the site: "LeafPeek's makers cannot help with it. Ask whoever gave it to you. To remove it, share a window first." And the sentence about the party goes, since its counts are no longer shared (section 6).

**Other players' names.** The owner said on 29 December 2026 that a plugin from a file may see them, such as sellers and shop titles, after a plain warning (the comment of that day on the plugin kit's item, and this item's request). The code still has the switch at `Hidden` "until the project's owner has decided" (`rust/host/src/plugins/names_of_others.rs:30`), and `docs/privacy.md`, `docs/design.md:3632` and `docs/browser-reader.md:262` say the same. So the answer was not carried out.

- **This item leaves the switch where it is,** and the sentences that say "until the owner has decided" are mended to what was decided. The warning before "Load" is written already ("It sees the names of other players, as in their shops").
- **Turning it belongs to going online,** since the site's texts have to say it, and the specialist has to know it. Whoever loaded a plugin before is asked again then; the code does that (`Loaded::not_agreed`).
- **My proposal: what a page hands over stays out either way.** The same switch would give a stand-in Party Quester the names and counts of the whole party (`running.rs:839,1137`). They gave these to their party, and the owner's answer spoke of shops. So that way gets a switch of its own, at "no".

### 5. Settings and data

This is how it works today (`rust/host/src/plugins/loaded.rs`), and it stays. The site's test holds each row.

| What the player does | Settings and data | On or off |
|---|---|---|
| Loads a newer file of the same name | stay. Asked only for what is new | as it was. If LeafPeek no longer takes the older file, the new one counts as a first one and is on |
| Loads another plugin that has the same name | the same: LeafPeek cannot tell them apart. If the title differs, it warns first | as it was |
| Loads one with the name of LeafPeek's own | its own stay untouched. The new one can begin with a copy, if the player wants it. Of the Market Analyzer there is no copy once it has records, as long as other players' names stay out: they hold sellers (`loaded.rs`, `copying`) | the new one runs in its place |
| Goes back to LeafPeek's own | both keep theirs | LeafPeek's own runs |
| Removes it, keeps the data | stay. A later one of that name gets them, and the player is asked first | gone |
| Removes it with its data | deleted for good, after a second question | gone |
| "Delete my data" or "Delete my account" | all of it, with the code | gone |

**What stops one that misbehaves:** off at the first time it does not answer; off at the third end in ten minutes; at most 5 MB kept each, 50 MB together. If LeafPeek's own was replaced, it runs again by itself. What stays possible is a busy processor until all tabs are closed, and much memory. The page says so.

### 6. What the site's server gets

**The rule: a plugin whose entry in the view has `from` other than `"leafpeek"` gives the server nothing.** An entry without `from` counts as a stranger's, as on the overlay (`docs/design.md:3919`).

- **Reports and suggestions.** `detailsOf` leaves out the entries of such plugins, and their settings. In their place goes `from_files: { count, instead_of }`: how many were on, and the names of LeafPeek's own that one stood in for. `readDetails` takes only names of LeafPeek's own there, so the server cannot be given another word by mistake. Of the log a report holds only how often which part of LeafPeek had an error, and places in LeafPeek's own files (`errorsIn`), so a plugin's words do not get in by that way. The test tries it with a plugin that logs lines which look like LeafPeek's. The form shows the player the details before sending, as today. It says: "Is it about a plugin that you loaded from a file? Then please write to whoever made it. We cannot repair it."
- **The party.** `ownIn` counts Party Quester as not running when it is from a file. The party's page says: "Your Party Quester is from a file, so its numbers are not shared. Go back to LeafPeek's own to share them."
- **Nothing else goes there.** The file is read by the page and handed to the worker. An error's message is the one text of a plugin that the page itself handles, and it goes into no request either. A test watches every request between choosing the file and the plugin's removal, and looks for a marked word in the plugin's title, settings, log, drawings and code, and for its name unless that is one of LeafPeek's own, also after the plugin has thrown an error whose text holds these: at its start, in `draw` and in a function for an event.

### 7. The kit's number

Once players can load plugins on the site, the kit is a promise to people whom nobody can reach. Today the number is 1, and a LeafPeek refuses only a higher one (`rust/host/src/plugins/package.rs:308-313`). The new interface adds `game` and `picture`, and later takes today's fields and four helpers away.

- **Adding them does not change the number** (`docs/plugins.md:91`). Taking away is kit 2.
- **The condition for going online:** the types of the new interface are settled and can be used, and the guide teaches them. Whoever begins then begins with what stays. The core behind them may still change.
- **My proposal for kit 2:** LeafPeek then refuses a file of kit 1, with words that say so to the player ("This plugin is written for an older LeafPeek. Ask its maker for a newer file."). A plugin that is loaded already is turned off with the same words and keeps its data. To carry both would keep alive all that the new interface is to replace. If kit 2 is there before going online, nobody is refused.

### 8. What the site's texts need

Points for the owner's specialist, and no wording:

- A player can load programs of others. Who is responsible for what they do, and that LeafPeek's makers neither check nor choose them.
- What such a program sees in the browser, and that this includes the character's name; and, once section 4's switch is turned, the sellers and shop titles of other players, who agreed to nothing.
- That it can reach neither the internet nor the server, that this rests on the browser, and that a fault in a browser could change it.
- Where its code, settings and data lie (this browser only), for how long, and how they are deleted, with the account too.
- What a report says of such plugins (section 6).
- That the player is responsible for having the right to use the file, and for the game's own rules.
- Whether everybody has to agree anew (`LEAFPEEK_AGREEMENT_SINCE`), and whether anything follows from the age of players.
- Whether the site may refuse or turn off plugins at any time.

### 9. The command line

`leafpeek run --plugins PATH`, which may be given more than once. `PATH` is one of these, looked at in this order:

1. **a file that ends in `.js`:** that plugin;
2. **a folder with `plugin.yaml` that names a `command`:** that plugin;
3. **a project's folder,** as LeafPeek's own plugins will have: `plugin.yaml` without `command`. LeafPeek takes `built/<name>.js`. If that is not there: "… is not built yet. Run `npm run build` there first.";
4. **any other folder:** every plugin in it, of the three kinds above.

The first that fits counts. So in a project's folder other `.js` files are no plugins. "Is not built yet" is said only where `plugin.yaml` can be read and has a name; else the terminal says what is wrong with it. A path is made whole at the start, as `host-process` does it (`served.rs:67`), since Node has a working folder of its own.

- **What is not there, or holds no plugin, is an error at the start.** Today a missing folder is passed over silently (`rust/host/src/plugins/manifest.rs`, `find`), which is right for the data folder and wrong for what somebody has typed.
- **They come before the data folder's.** Of two with one name the first counts, and the terminal names the other. Today the second of two with a `command` is passed over without a word (`manifest.rs:346`), so this is new. It then has the settings and data of the one that it replaces: somebody who works on their own plugin wants that, and for anything else there is `--alone`.
- **One with the name of LeafPeek's own is not started,** as today (`rust/leafpeek/src/own_plugins.rs:76`): beside LeafPeek's own it would write into the real data of that plugin. The message says: "Start it with `--alone`."
- **`--alone`** starts only the plugins that `--plugins` names, none of LeafPeek's own and none of the data folder. Without `--plugins` it is an error.
  - **It has data of its own:** settings, plugins' data and logs lie in `alone/` in the data folder, whoever wrote the plugin. So nothing that is tried there can spoil what the developer has as a player. `Options` takes the folder and the settings' folder apart already (`rust/leafpeek/src/making.rs`). The core's settings are copied there at each start, so that the game is read as always. Recordings and learned pictures stay where they are.
  - **So the name of one of LeafPeek's own is allowed there.** Whoever works on one of the four runs `leafpeek run --plugins plugins/party_quester --alone` in the copy of the repository. It runs as a plugin of somebody else's would: what only LeafPeek's own may do is refused there too, which shows early where one still needs it.
  - **The data stay** for the next run with `--alone`. To begin anew, one deletes the folder, and the terminal names it at the start.
  - **The Development plugin** of development mode does not start with it.
- **The log on the terminal:** the lines that plugins named by `--plugins` log also go to the terminal, with the plugin's name before them, and so does each reason why one was not taken or has ended. The log files stay as they are. Control characters are left out, since a log can hold any text.
- **Loaded anew when the file changes:** once a second LeafPeek looks at the time and size of each `.js` file from `--plugins`. When both are the same twice in a row after a change, it reads the file and puts it in the place of the old one with `Host::put` (`rust/host/src/core/mod.rs:675`), which the browser uses for an update. For a project's folder that file is `built/<name>.js`, so after each `npm run build` the new one runs. The guide for plugin authors names this as the best way to work on one. The old one has two seconds to save. If the new file is refused, the old one goes on **as long as it runs**, and the terminal says why. Node reads the file anew at each start (`web/plugin-kit/src/node.ts:112-117`), so after a crash, or off and on, the broken one is there and its panel says what is wrong. To keep the old text for that is not worth a second copy of each file. The line that Node logs then, "Start LeafPeek again", becomes "LeafPeek reads it anew in a moment" for a watched file. Plugins with a `command` are not watched: LeafPeek does not know which files are theirs. A new file in a folder is taken at the next start. A change that leaves size and time as they were is not seen. A plugin that writes its own file is loaded anew each time, at most once in two seconds, and the terminal shows it.
- **No protection,** and `--help` says so: "a plugin there runs with all your rights".

### 10. What the separation rests on

- A frame with an origin of its own, which has no access to the site; a policy on that frame that allows no connection; a worker inside it; a guard between it and LeafPeek's reader, which checks each message again (`docs/browser-reader.md`). The site's own policy allows that one frame file alone (`official-web-app/shared/policy.ts`).
- **Tried already:** some 60 ways to a server, to what the site keeps and to its pages, on the page of a signed-in player, with a control that shows that each way would have been noticed (`official-web-app/test/browser/plugin-ways-out.test.ts`, `tests/reader_page/ways-out.js`); floods of messages, endless loops and full memory (`tests/browser/plugin-goes-wrong.test.mjs`).
- **It rests on the browser.** A fault there could open it. Section 2's switch is the answer to that.

## Acceptance criteria

1. With the setting at `yes`, a signed-in player on the site loads a plugin from a file, and it draws. After a new visit it is there and runs without a question.
2. They turn it off and on, load a newer file that asks for more and are asked for that alone, and remove it with and without its data. Each row of section 5's table is held by a test on the site or, where named in the plan, by the library's.
3. A plugin that never answers is off at the first time, the site goes on, and the player can remove it, also on a page loaded anew between the share and "Start", where it has not run.
4. No code of a file runs before "Load".
5. Between choosing a file and its removal no request holds a marked word from the plugin's title, settings, log, drawings, errors or code, nor its name where that is its own. A report sent meanwhile holds only the count and the names of LeafPeek's own. A stand-in Party Quester shares no counts.
6. "Delete my data" and "Delete my account" leave nothing of it, and the questions before them name plugins, also the one on `/privacy`.
7. Without the setting no page or text of the site speaks of plugins from files, and one that was loaded earlier is not shown and does not start. LeafPeek's own runs in the place of a stand-in, with its own data. When the switch is on again, all is there as before.
8. Before a share and while prices are looked up, "Manage plugins" says what to do first. Where a browser does not keep plugins apart, it offers no button and says why.
9. `leafpeek run --plugins` takes each of the four kinds of path; a wrong path ends it with an error that names the path.
10. `--alone` starts nothing else, also for a project with the name of one of LeafPeek's own, and writes nothing into the settings and data that a run without it uses. What the plugin logs stands on the terminal.
11. After a saved change the new version draws without a new start. A broken file leaves the old one running as long as it does not end, and the terminal says why.
12. While prices are looked up, LeafPeek's own Market Analyzer gives them, also where one from a file stands in for it.
13. The documents that the plan names tell of it. `tcw validate`, `leafpeek check-rules`, the full tests and the site's are clean.

## Risks

- **A fault in a browser lets a plugin out.** The switch turns all of them off for everybody at their next page load. An open page goes on until then.
- **Players blame LeafPeek for a stranger's plugin.** The sign "file" stands beside each title, and the form and the page point to its maker.
- **Somebody hands out a plugin that deceives,** such as one that draws a false question for a password. It can send nothing anywhere, but it could ask the player to type something elsewhere. The words before "Load" name false drawings. More cannot be promised.
- **The interface changes after going online.** Hence section 7's condition.
- **The new option of `BrowserReader` is forgotten at one of the places that make a reader.** Criterion 7 is tested for the share, the second reader and the one that looks prices up.
- **The watch reads a half-written file.** It waits for two equal looks, and a refused file changes nothing.

## For the owner

Each has a recommendation, on which the plan builds:

1. **Is it built now and switched on later?** Yes: it waits for nothing until it goes online.
2. **Is a stand-in Party Quester kept out of the shared party?** Yes: else a stranger's numbers go to the server and to the others in the party.
3. **When kit 2 comes, are plugins of kit 1 refused with a clear sentence?** Yes, and going online waits for the new interface's types, so that few or none are hit.
4. **May a plugin from a file see other players' names?** You said yes on 29 December 2026, for shops and after a plain warning. It is not carried out yet. I recommend to do it with going online, when the site's texts say it, and to keep what a party shares out of it.
5. **Does "Manage plugins" need a shared game at first?** Yes: it is simple, and a plugin does nothing without one. To see and remove plugins without a share can follow if players ask.
