# The plugins that come with LeafPeek

What the Progression Tracker, the Market Analyzer and Party Quester show on the game and on their web pages, and what you have to do for it. The fourth one, the Debugger, shows everything that is read and where,
outlined on the game, and each part that does not read, with the reason. It is off until you turn it on: with **Run** on its page of the web page, or **Start** in the overlay's settings window. Its outlines and labels follow every picture that LeafPeek reads, 10 a second until you choose another number. Its card, and its red and violet marks for what does not read, change at most 5 times a second, so that they do not flicker.

[plugins.md](plugins.md) says how to use the overlay and its settings, and how to write a plugin of your own.

**What is read for each.** LeafPeek always reads the status bar, the minimap and the window "Change Channel", and the rest only while a plugin that is on needs it:

- **Progression Tracker:** the gain messages, the inventory, NPC shops and item descriptions. The last two give the things in the inventory their names.
- **Market Analyzer:** players' shops, item descriptions, the window "To sell", and the item you drag there.
- **Party Quester:** the inventory, NPC shops and item descriptions.
- **Debugger:** everything.

Both the Tracker and the Market Analyzer are on at first, and then everything is read. "What is read" on the web page's Overview says what is not. Turned on again, a plugin has its values with the next picture.

## Progression Tracker

Counts EXP, mesos and items in sessions you start, pause and end.

Its card on the web page's Overview has the session's buttons, the EXP and mesos you gained, and both per hour of fighting: over the last 10 minutes, and below that over the whole session.

**The time runs only while you fight.** LeafPeek goes by three things: EXP that you gain, MP that falls and HP that falls.

- **After `Start session`** the time stands at 0 until your first fight.
- **After 20 seconds without any of the three** the session says `waiting for a fight`. Those 20 seconds do not count either: the time ends at the last sign of a fight. It goes on by itself once you fight again, in the same session and with all its numbers.
- **On a short walk** the clock stands still too, and has caught up at your next fight. It never runs back.
- **`Pause` holds until you click `Resume`,** however much you fight meanwhile, and nothing counts until then.
- **EXP, mesos and items count** while the session waits, and not while it is paused.

**The numbers per hour are of this time,** so they say `per fighting hour`. An hour of play with walks and shops brings less. The time to the next level is time of fighting too. Mesos that you get while the session waits are in its sum and not in the numbers per hour, and so is the EXP of a kill that ends a wait.

**Where nothing tells of a fight,** the session waits although you fight:

- **A boss that you fight without MP,** while it does not hit you. Its EXP counts at the kill and the time of the fight does not, so the numbers per hour come out too high.
- **From about level 57** the game shows your EXP only as a percentage, which LeafPeek does not read. Then it goes by MP and HP alone. If you use no MP, the session mostly waits.

Turn `only_while_fighting` off in the Tracker's settings for these: then the time runs from `Start session` to `End`, but for your pauses and the time without the game.

**Items** are counted from the game's messages, of which many are missed, most of all in a party. So the tracker also counts them from your inventory, when you show it:

- **At the start** it asks you to open the inventory and show equip, use and etc. Scroll each tab from its top to its end. `Not now` hides the line, and it goes by itself after five minutes.
  If you click it and never show a tab, you are not asked again in that session.
- **While you play,** each message counts at once. Whenever a tab is open, its items are set to what is in the bag.
- **After a shop, a pause or another character** it asks again, since what you bought, sold or stored is no gain and no loss. Show the bag before you sell, too.
- **At End** you have a minute to show the same tabs once more, or click `Finish`.

What the rows say, once a tab was seen:

- `Horny Mushroom Cap: 20 (checked in your bag)`: your bag has 20 more than at the start. This is only for etc, and only if you showed the tab soon after Start, before the first drop. What came and
  went between two looks cannot be told apart, and what you took out of the storage or got in a trade looks like a drop. It never stands while something in the tab has no name here.
- `at least 21`: the messages told of so many, or the bag shows them, and there can be more. A piece of equipment that you took off while its tab was closed counts here too, since nothing on the screen tells it from a drop.
- `Leaf (etc)`: a name that is a thing in two tabs says which one it is.
- `Blue Potion: at least 12 gained, at least 50 used or gone`: in the use tab nobody can tell a potion that you drank from one that you threw away or traded. Arrows count in the same way.
- `etc: 4 things have no name here, so their drops count only from messages`: LeafPeek does not know their pictures.

If you never show the inventory, everything is as before: `20 × Horny Mushroom Cap`, from the messages alone.

**Your sessions are kept** in the Tracker's folder, `plugin-data/progression_tracker`:

- `current.json` has the session that is not finished, and is written every 10 seconds. After a restart that session is paused, and `Resume` goes on with it. One that cannot be read is set aside, never deleted.
- `sessions.jsonl` has the finished ones, one on each line. Once it would grow beyond 1 MB it is renamed to `sessions-1.jsonl`, the next time to `sessions-2.jsonl`, and a new `sessions.jsonl` begins. So the highest number is the newest of the older lists.
- When something cannot be saved, the card says so and why.

In `leafpeek run` and `leafpeek host-process` the Tracker needs [Node 24](plugins.md#with-the-kit), and is off without it.

## Market Analyzer

Records what player shops sell and for how much. Beside a row of another player's shop it shows how far the price is from
what the item sold for, green for a good deal and red for a bad one, once it has seen that item sold in 3 or more other shops. Until then `-` stands there.
`spot?` stands there when a shop probably sells its place: one cheap thing, such as an ore, for 100,000 mesos or more and at least 1,000 times what an NPC shop pays. Such prices count for no market value; an item's page says how many were left out.
Equipment, scrolls and throwing stars are never marked so, since a high price can be real there.
After it stand the price it read in the row and the item's market value, both for one item: `1,050, market sold 1,190`. Throwing stars are only sold as a whole stack, so all their prices are for a stack, however many stars it holds. "Sold" is what the item sold for in those shops in the last days,
and `market -` means that too few were seen sold. What other shops ask is shown in your own shop and on the web page.
On a line below stands the last price you listed that item for in your own shop, and how long ago.
A sold row has its price and market value too, light on dark, with no percent and without your last price.
Your own shop shows the percent and the price too, and below them both market values, `market sold 1,190, listed 1,300`. Where one is not known it says `-`, as in `market sold -, listed 450`. The percent compares with the sold one there too. It is in black there, since cheap is good for a buyer and not for you; the last price you listed is not repeated there.

**What an NPC shop pays you** stands in your own shop too, so that you never ask for less by mistake:

- **Beside each row for sale:** `NPC 300`, behind the price, while you stock the shop and once it is open. Beside a bundle it is for one item, `NPC 3 each`. Where the line is full it stands below, and where there is no room at all it is left out.
- **For the item under the mouse,** also one still in your inventory: a line on the card on the game, `NPC 12, market sold 300, listed 350`, and the same behind the item's name on the web page. What is not known is left out. Equipment that takes scrolls has its NPC price alone here, since its market value depends on its stats.
- **Throwing stars** have a plus, `NPC 1,500+`: that is for the stack, and the shop pays a little more for each star in it.
- **On the web page,** "Shop open now" has a column "NPC".

Stats and scrolls do not change it. Nothing is shown for a sold row, in other players' shops, and where the price is not known: for items without a price or not meant for sale, such as plain Arrows for Bows and quest items, and for a name whose items have different prices, such as Leaf. The prices come from OSMS Data Explorer ([game-data.md](game-data.md)), so one can be out of date after a patch. On the game it is hidden together with the other Values; the web page keeps it.

While you stock your shop, the panel says "Your shop, not open yet" and nothing of it is recorded. The record begins when you press "Open Store", and putting up fewer of an item than your last shop had left counts as no sale. Stats that you check while you stock are lost if the shop's window is closed for more than a minute before you open.
While something covers that button, nothing of your shop is recorded for up to a minute; then LeafPeek takes the shop to be open.
Sales on the page in sight count from the opening on, and those on other pages once you look there again. If LeafPeek was started, or the shop's window was closed, while you stocked, look at every page once after the opening: until then a sale on a page you do not look at can be missed. A stack counts as sold from when LeafPeek saw it at the same place before and now. For the last row of the first page it must have seen the next page too.
When you drag the shop's window or scroll its list, the labels, the NPC price among them, move with their rows, or go until LeafPeek is sure again which row is which. A row that just came into sight gets its label a moment later. The lines beside an item's description move and go with it in the same way.
The labels stay where they are while an item's details lie over the rows, and can hide a part of those details. `?` stands beside a row that something covers and that LeafPeek has not read yet, or that may have changed since, as after you turned the page, or when the item under the mouse is no longer the one that stood there.
While the game asks you for a price, in its window "To sell", nothing stands beside the rows, so that no label covers the window. From a browser with the game at normal size, labels can stay beside items with a short name and a price below 10,000.

**Beside the window "To sell"** stands what is known of the price of the item you dragged, above the window or, without room there, below it:

```
Lupin Doll
market sold 130, listed 150
yours 124, 3d ago
NPC 100
```

- **The name comes first,** so that you see which item LeafPeek takes it for. Equipment that takes scrolls has its stats behind the name, and the prices of pieces like it.
- **`yours`** is the last price you listed it for, before this shop. It is not there once your shop is open, nor for equipment that takes scrolls: that price depends on the piece's stats, and the last one may have been for another piece.
- **All prices are for one item.** With "SELL IN A BUNDLE" ticked, or while the mouse hides that, they say `each`. Equipment and throwing stars never say it.
- **While you move the window** the lines are gone, and they go a moment after it closes.
- **From a browser** they come with the game's interface at double size. LeafPeek must see your drag: with 4 pictures a second or more it can know the item, with 2 often not. No drag was followed in play yet: this comes from recordings made to look as a browser sends them. Hold the mouse on the item for a moment before you drag it. Where LeafPeek is not certain, nothing stands there.
- **To hide them on the game,** turn off "Values" (market and NPC) or "Own prices" (`yours`).

The game does not write which item the window is for, so LeafPeek follows your drag. Where it is not certain, it shows nothing rather than another item's prices. If no lines come:

- Hold the mouse on the item for a moment before you drag it, until its description is open. The NPC price needs a little longer than the others.
- Drag it to your shop without scrolling or changing the tab, and let go there. Take it up anew for each window.
- LeafPeek must read at least 2 pictures a second. Without a choice of yours it reads 10.
- LeafPeek does not know every item, also when you do all this. In recordings of the game on Windows it knew 7 of 12, and named none wrongly.
- From a browser it does not work.

Equipment that can be scrolled has `hover to check` first, for sale or sold, in your own shop too: hold the mouse on the row for a moment and LeafPeek
keeps the piece's stats and remaining enhancements with its price. Two pieces alike in item and price each need their own hover, and `could not read` means to try again.
When you visit the shop again within 7 days, a piece you hovered before does not ask again, also when it has sold, unless LeafPeek cannot tell it from another one.
While something is missing, the panel says what, and what to do, such as `Move the mouse off the list to read the row`. Where a row further up does not read, hold the mouse on the right end of the row: LeafPeek can then tell that no other window lies there. In the browser's reading that does not help, and nothing is kept below such a row. Prices are recorded with or without this.
A piece you hovered is compared only with others that were hovered and have the same main stats (for a weapon its attack, for a hat its STR, DEX, INT, LUK, critical stats and accuracy, for gloves their weapon attack, magic attack, STR, DEX, INT, LUK and critical stats) and the same enhancements left, seen in the last 30 days.
Once 3 other shops had sold such a piece, its row shows the percent and the market value as above, with the age of the newest price: `880K, market sold 1.00M, 12d ago`. Until then it says what the piece is and the few prices
it sold for: `DEX 6, 7 left` and `2 shops sold 320K-410K`. `clean, average` is a piece with the usual main stats and all its enhancements left; below any other piece stands what that one goes for: `clean, average: sold 15,000`. In your own shop, what shops ask for such pieces is shown too: `DEX 7, 7 left` and `880K, market listed 1.00M`.
Equipment that takes no scrolls is priced by its name, like other items. A name that different items share, such as Leaf, gets only the recorded price and `market -`, and so does equipment you did not hover. What is shown beside a row needs `--overlay`.

**Each world has its own prices.** All prices on the game and on the web page, your own last price too, are from the world you are on, Windia or Zenith. LeafPeek reads that when you choose a world and channel, with the game at 1366 × 768, or on Windows at 2560 × 1440, so start it before you log in. At other sizes it does not read it yet.
While it does not know your world, an open shop has the prices of the world in which LeafPeek saw its seller before. If that does not tell, and while no shop is open, the prices are of the world in which you last visited a shop with the world known.
A shop that it visited without knowing the world counts for the world in which it saw that seller at another time. If it never did, the shop counts in both, and if it saw that name in both worlds, in none.
The list of recorded items names those of both worlds, and the newest listings are of both.
**Each shop is recorded with its channel,** where LeafPeek knows it: from the login, or from the game's window "Change Channel" when you open it. After you change the channel, open that window once more. The shops you visited since the change then get the channel too, if you did not leave the game's screen meanwhile.

Once shops of both worlds are recorded, the web page says from which world its prices are, and `(assumed)` where that is only the last one known. The newest listings then name each shop's world, or `World ?`. The overlay does not name it.

**Its page can be used with the game closed,** on LeafPeek's site: press "Look up prices without the game". You see what this browser has recorded for your account, and can search it and open each item. "Shop open now" and "Under the mouse" are empty then. The other plugins' pages need a shared game.

Each of these can be hidden: open Settings on the game, choose the Market Analyzer, and turn off Deals, Values, Own prices or Checks. Its web page and its records stay the same.

Its card on the game says how much is recorded, `85 shop visits, 426 listings kept`, and in another player's shop how many deals there are: `ShopSeven's shop: 2 good and 2 bad deals`.
Only the rows on screen are counted, so the numbers change when you scroll the list. `Until it stops: 85 visits, 426 listings` means that the records' file could not be opened: what is recorded now is lost when the Market Analyzer stops.
While another program holds that file, at the start or later, the panel says that the records cannot be read or a shop visit is not saved yet. Nothing is lost if the file is free again before LeafPeek stops: LeafPeek tries every 10 seconds and saves what it saw meanwhile.

Its card on the web page's Overview lists the rows of the open shop that are in sight, in the shop's order, each with its percent and its price for one. Only a price that reaches your good or bad deal setting is green or red there,
`hover` stands where a row still waits for your mouse, and a violet row is covered now and shown as it was last read.

On its page on `leafpeek run`'s web page, "Under the mouse" shows the name and stats read of the item you hold the mouse on, and says whether they are kept for its row or what to do. Where the row was checked before, in this visit or an earlier one, the page and the overlay say so, and you need not hold the mouse there. For an item without stats the page says that it needs no check. "Shop open now" shows the same for each row of the shop open in the game, your own shop too, with how many shops a market value rests on, or why there is none. A row that something covers stays there as it was last read, in violet, and says how long ago that was.

Where the seller's name does not read, mostly because the seller's own character stands over it, the rows that read are shown all the same, on the game and on the page, and no deal is marked.
Their prices are recorded without a seller, after 2 seconds, and count towards the market values: then the line says `Seller's name not read: prices kept without it`. That needs the shop's title, and a row counts only from a picture in which the shop's button `BUY ITEM` is in sight,
since your own shop has another button there. Until then, and on a page of the shop's list that was never in sight together with that button, the line says `Seller's name not read, so nothing is recorded`.
Of equipment that can be scrolled such a price counts towards no market value, since its stats are not kept without a seller. It counts only towards the price of a clean piece, from which `Cost to make` is worked out.
Shops without a name that have the same title count as one shop, with the newest price. Where LeafPeek saw a seller with that title have the item, that seller's own price counts in their place. On an item's page such a shop has `Not read` in place of the seller, with its title. What such a shop sells between two looks is not noticed as sold, and "Newest listings" and the numbers of visits and listings leave it out.
The game's window "Character Info" can help with the name, on Windows and on a Mac. The game cuts a long name off at both ends in the shop, and shows it whole in that window. After 2 seconds without the name, a second line says what you can do, and the page says it in more words:

- `For the seller, click SELLER INFO`, or `Uncover the name, or click SELLER INFO` where something lies over it. Click that button in the shop and leave the window open for a moment beside it. Once two pictures in a row show the same name, the shop is recorded with its seller, as any other. You can close the window then.
- `Close Character Info, click SELLER INFO again`: the window was open before this shop, so it can be another player's.
- `Character Info shows another player`: the name there is not the one in this shop.
- `Character Info did not help with the name`: LeafPeek takes a name only where it is whole in the window, and at least 3 of its letters are whole in the shop. Where the seller's weapon hangs over both, the shop stays without a seller.

The name holds while the shop stays in sight, and the next time you open the shop the click is needed again. From a browser LeafPeek does not read this window yet, so there only the first line stands.
Under the name of equipment that can be scrolled stand the stats and enhancements left that your hover read, or `not checked`.
Below that it lists every item it has recorded, with its icon, what it sold for and what it is listed for, the lowest price now and how the price went over
the last 7 days. Click an item in any of these lists, or search for it, to see its price history, your own last price and who lists it now. 
For equipment that can be scrolled the list has the prices of a `clean, average` piece, from the pieces you hovered in the last 30 days, and `none checked: hover one` where there are none. Click it to see the prices of pieces with other
stats: `Show` picks a piece that was seen, and buttons such as `DEX 6` or `0 left` change one number. The figures, the history and the lists of what is for sale and what was sold then show only pieces with those stats.
Rows that you did not hover stand apart, under "Not checked", and count for no price.

Below the list are the newest listings.

## Party Quester

Shows how many of a party quest's items you hold, and how old that number is. On https://leafpeek.app it also shows the numbers of your party ("Your party", below).

| Party quest | Where its card appears | What it counts |
|---|---|---|
| Forgotten Hollow | The Dimlit Path | Glowing Dust |
| Kerning City | the first and the last stage | Coupon and Pass |

Everywhere else there is no card. Kerning City was built without any picture of that quest, so it may show nothing there.

**Point at the item once.** These items look exactly like others, such as Glowing Pollen, so LeafPeek cannot tell by the picture alone. Open the Etc tab, point at your item and hold the mouse still for a second or two.
Then its number is read as long as the tab is open. With the inventory closed, the card keeps the last number and says how long ago it was seen.

- **"Move the inventory away from the edge":** at the right or bottom edge the game moves the description, and it no longer says which item is meant.
- **"Another item looks the same. Point at it too":** that one is not counted until you point at it.
- **"Open the Etc tab with the mouse off the inventory, so that its number can be read":** the number counts only while the hand and the description cover no slot, since a covered one could be the other half of a change of places. If it stays, another window covers an item that looks the same: move that window, or type the number.
- **The number stays as it was, with its age,** when you pick up more while the mouse is on a slot. It goes on once the mouse is away.
- **"Not sure any more which is your …":** you sorted the tab, two such items may have changed places, or the item is gone. It also comes when you opened the tab with the mouse already on the item and another one looks the same. Point at it again.
- **Two stacks** are added only when you have pointed at both and both are in sight together.
- **If another item lies right above or below** and the mouse gives no name, point at the lower edge of the slot.

**Type the number** on Party Quester's own page when it does not read: from a browser with the game at normal size, and for Coupon and Pass, whose pictures do not come with LeafPeek. `leafpeek run` learns those two when you point at them; the website does not. In `leafpeek run` Party Quester needs [Node 24](plugins.md#with-the-kit), and is off without it.
"I have none", on the card and on the page, is the same as typing 0. The next number that is read takes the place of the typed one.

**The numbers are forgotten** when you leave the quest, change the character or stop LeafPeek. Nothing is saved, and nothing is sent unless you are in a party.
On the website they are also forgotten when the browser ends the part in which the plugins run, for lack of memory for example. Party Quester then starts again by itself with your party, and you type your number again.

### Your party

**On https://leafpeek.app** up to 4 players see each other's numbers, on the game and on Party Quester's page. `leafpeek run` shows your own count alone, since it passes nothing between players.

1. One player opens Party Quester's page and presses **Make a party**. The page shows a code, such as `K7QM-3XWD`.
2. The others type the code there and press **Join**. Your party sees the name in the field, which you can change before, and how many of the items you hold.
3. A new number is seen by the others within about 30 seconds.

| Member | Glowing Dust |
|---|---|
| Ann | at least 12 |
| Ben | 9, 2 min ago |
| Cem | 0 |
| Dan | 4, typed 30 s ago |

Total Glowing Dust: at least 25, not all of it new

- **The total stands alone** only when each member has a number that is at most 60 seconds old. "At least" means that on some member's own card "Another item looks the same". Passes have a total too, and Coupons none, since each player needs another number of them.
- **After you hand items over,** press **I have none**. By itself LeafPeek seldom reads a 0. Until then the others see "no number yet", and the same items can count twice. In The Dimlit Path the card says so while two members have some.
- **On the game the party comes first.** In Kerning City what the card asks you to do can stand behind "N more" below it, and your numbers can be typed on Party Quester's page.
- **A party ends** after 90 minutes, or when the last member leaves. Whoever made it can close joining. If your page is silent for 15 minutes, you are out and can join again.
- **When the game ends or its window closes,** share it again within 15 minutes, and you are still in.
- **A number is what each player's LeafPeek says.** Nobody can check it.
- **It is free for all, and small:** the site has room for about 4 parties a day. When that is used up the page says so, and your own count goes on.
