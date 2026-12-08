# Spec

## Capability changes

- **New:** `leafpeek.capabilities/plugins/market-analyzer`: record what player shops offer and sell, keep it, see
  each item's usual price and history on a web page, and see on the game which items in an open shop are cheaper
  than usual.
- **Changed:** `leafpeek.capabilities/apps/displays`: a plugin's own web page may send clicks of its own (such as a
  search), not only the panel's buttons.
- **Changed:** `leafpeek.capabilities/tools/overlay`: `leafpeek run --page` also shows the plugins on a web page on
  this computer.

## What the owner chose (2026-12-08)

- The usual price follows what cozy.markets and meso.watch do (below), read from their pages in the Claude
  browser on 2026-12-08.
- The item page has all four views: a price history chart, current listings, summary numbers, and a live stream of
  scans on the main page.

What the two sites do, in their own words where it matters:

- **cozy.markets** shows an "FM usual" price per item. Its About page: "Once an item has sold 10 or more times, it's
  the middle of what it sold for: over the last day, the last 3 days, or the week. Before that, the middle of what
  it's listed for. Lowball and joke prices are left out, and it's worked out again every day." An item page also shows
  average listed, average sold and volume; a price chart (week, 3 days, 24 hours and shorter; listed and sold, as
  dots); and listings with when, channel, FM room, seller, shop title, in stock, price, price each, how far from usual
  ("+26%"), "↓ from 825" when a shop's price changed, and SOLD. Deals are "listings well under their usual price".
- **meso.watch** counts only sales: "A sale is a shop row seen sold out, or one whose stock dropped between visits, at
  the price printed on it. Asking prices of unsold rows are shown separately, never as a sale."

## What the shop reader hands over (the contract for the reader part)

The player-shop reader (part `…read-player-run-shops-…`) is not built: it needs pictures of other players' shops.
This plugin is built against the value below, with made-up shops in its tests; the reader part must produce it. It
uses the words of the NPC shop's value (`shop`, `leafpeek/builtin/shop.py`, design 6.5), so the two readers agree.

`player_shop`, while a player's shop window is open, else not visible:

```
{"title": "Stuff", "seller": "Made-up Seller",
 "rows": [{"name": "Dark Avenger", "id": 1332022, "category": "Equip", "count": 1, "per_bundle": 1, "price": 999999,
           "sold": false, "place": [x, y, width, height]}, None, ...]}
```

- One entry per row on screen, top to bottom; a row that cannot be read for certain is None (as in `shop`), never a
  shorter text. `place` is relative to the reader's area (`state.areas["player_shop"]`), in pixels of the interface, as `shop`'s (design 6.5). `id` is None when several items
  share the name.
- `count` is the bundles in stock, `per_bundle` the items in each, and `price` is per bundle, as the game prints it
  ("1 for 999,999 mesos" is per_bundle 1, price 999999). Price each is price / per_bundle.
- Nothing says where in a scrolled list the rows are; the plugin does not need it (below).
- **Open questions for the reader part**, which change this plugin if answered otherwise: whether a visitor sees sold
  rows (the owner's own shop shows a "Sold items" button), and whether every row shows its bundles in stock.

Also used: `map` (the minimap, built), and `channel` and `server` (part `…detect-the-server-and-channel-…`, not
built). Missing ones are recorded as unknown, never guessed.

## Scans, listings and sales

- **A shop** is its seller, on a server when the server is known (a character has one shop, and names are unique on a
  server). The title is kept, but a new title is the same shop.
- **A visit** is one shop window, from when it opens to when it closes: not visible for 2 seconds, or at once when
  another seller's shop is seen. It is kept as one record, written when it opens and rewritten every 10 seconds while
  open and when it closes, so a crash loses little.
- **Its listings** are gathered from every picture by what they show, not by where: for each kind of row (name, price,
  per bundle, count, sold), the most times it was seen in one picture. Scrolling then adds rows without counting a
  row twice. Two equal stacks on different parts of the list count as one: an accepted limit.
- **A sale** follows meso.watch, comparing a visit only with the same shop's previous finished visit:
  - each sold row that the previous visit did not already show sold (as many as there are more of them now);
  - and, for each item and price each, the drop in its total stock over all its stacks, the larger of the two (a stack
    seen selling out is both), and only when at least as many of its rows, sold ones included, were seen as before (a visit that did not
    scroll to a stack would otherwise count it as sold; amended after code review).
  A visit left open by a crash is taken as finished when the store opens next (amended after code review).
  Amended 2026-12-08 (work item `2026-12-08-market-analyzer-do-not-count-rows-as-newly-sold-when-the-previous-visit-never-saw-them`):
  a sold row counts only when the previous visit saw a row of that item at that price for sale that is not seen for
  sale now, and under the same "at least as many rows" condition as a drop; and a shop seen again within 60 seconds of
  the end of its visit continues that visit, so a visit split in two is not compared with its own first half.
  Amended 2026-12-08 (work item `2026-12-08-market-analyzer-compare-the-player-s-own-shop-while-it-stays-open-so-its-sales-are-recorded`):
  the player's own shop, open for long stretches, is cut into parts while open. A part ends when two pictures in a row
  showing the list's first row show the same change from the newest such picture, place by place, every changed place
  read in both. Only rows read the same in two pictures in a row are kept for that shop (at the top of its list, two
  pictures at the top), so no single picture's misreading reaches its listings or a comparison; the next part is its own visit
  record, compared with the part before by the same rule when only counts or sold marks changed, and not compared when
  an item at a place changed. A sale's time is when its visit (or part) began.
  An item whose price changed since the previous visit is not compared, so a drop hidden by a price change is missed
  (an accepted limit). Its listing keeps the old price as "from", as cozy.markets shows it.

## The usual price

Per single item (price each), for each item:

1. When the item has 10 or more sales in the last 7 days: the median price of its sales, over the shortest of the last
   day, 3 days or 7 days that holds 10 sales.
2. Otherwise: the median of its listings in the last 7 days, taking only each shop's newest listing of the item, and
   only when they come from 3 or more shops. When judging a row on the game, its own shop is left out of that.
3. Otherwise: no usual price, and nothing is highlighted.

Lowball and joke prices are left out: a price below a tenth or above ten times the first median is dropped, and the
median is taken again. The local data is small, so the usual price is worked out again after each visit rather than
daily.

## Where it is kept

- One SQLite store: on `scans.sqlite3` in the plugin's data folder, or on SQLite's `":memory:"` for a run only. Both
  pass the same tests. Today every host gives a data folder, so the file is used; the stub part decides how the public
  server asks for a run only.
- Seller names and shop titles are other players' words: they are kept only in the player's data folder, never in the
  repository, logs or tests (tests make up their own names).

## On the game

While a shop is open, each row on screen whose price each is below its item's usual price gets a box around its
`place` and, beside it, how much cheaper it is ("-23%"), rounded to a whole percent. Rows at or above the usual price,
items with no usual price, and equipment (whose stats change its price, and which this plugin does not read) get nothing. The panel shows the number of visits and listings kept, and the shop open
now with how many of its rows are cheaper than usual.

## The web page

`web/index.html` in the plugin's folder. `leafpeek browser-app` shows it already; `leafpeek run --page` gains the same
page on this computer (http://127.0.0.1:8770, as `examples/web_page.py` does), so a player of `leafpeek run` sees their
own records. The page is laid out for a narrow frame (460 pixels, `leafpeek/host/web_page.py`).

The plugin's data is sent with every drawing, about 10 times a second, and a drawing whose data is over 200,000 bytes
is refused whole (`MOST_DATA`, `leafpeek/host/plugins.py`), boxes on the game included. So the data is small, and built
again only when a visit is written or a search is made:

- `stream`: the 30 newest listings, newest first, each with name, price each, count, sold, seller, shop title, map,
  channel and time.
- `search`: the result for the item last searched, or None. The item's name and id; its summary for the last 7 days
  (usual price and how it was found, average listed, average sold, lowest and highest listed, number of listings and
  of sales); its current listings (each shop's newest visit that still had it, cheapest first, at most 30, with seller,
  title, map, channel, when, count, price each, how far from usual in percent, and "from" when the price changed); and
  its price history in the last 7 days, at most 300 points (when there are more, the median of each of 300 equal
  spans of time, listed and sold apart). When no item has the name exactly, `matches` lists up to 20 scanned names
  that contain it, to choose from.

The page draws the stream on its main view, and a search with a chart of dots (listed and sold in two colours; week,
3 days and 24 hours), the summary and the listings. A search sends a click with the id `search <name>`; the plugin
answers in its next data. Its scripts and styles are in the file itself (docs/plugins.md).

**The library change:** today a click whose id is not one of the panel's buttons is dropped. `Plugin.on_click`
registers a function for those, given the id; a button always wins over it. The host already passes any id of up to
500 letters. Every page showing the plugin shares one search, the last one: each host serves one player.

## Acceptance criteria

1. A visit seen in three pictures while scrolling (rows overlapping between pictures) is kept as one visit with each
   row once; another seller's shop ends it at once.
2. Against the same shop's previous visit: a stack's count dropping, two sold rows, and two stacks of one item
   dropping together are sales with the right counts; a row already sold before is not counted again; a changed price
   is no sale and keeps "from".
3. A shop kept open for a minute is one visit record, rewritten, not one per picture or per write.
4. The usual price: from sales when 10 or more (choosing the shortest window), from listings of 3 or more shops
   otherwise (leaving out the shop being judged), none below that; a joke price (100× the rest) changes nothing.
5. On the game, a row 23% below the usual price gets a box at its place and "-23%"; a row above it, an item with no
   usual price, and equipment get nothing.
6. The file store keeps everything after the plugin is stopped and started again; the run-only store passes the
   same tests except that one.
7. A click `search Opal` makes the next data's `search` hold Opal's summary, listings and history; a part of a name
   gives `matches`; an unknown name gives an empty result, not an error.
8. `Plugin.on_click` gets ids that are not buttons; buttons still go to their own actions.
9. With 20,000 made-up listings of one item and 5,000 item names, the data stays under 100,000 bytes, and building it
   is not repeated between writes and searches.
10. The page loads through `leafpeek run --page` and `leafpeek browser-app` with made-up data, shows the stream, and a
    search shows the chart, summary and listings (looked at, with a screenshot).
11. Missing `channel`, `server` or `map` are recorded as unknown; no test or file in the repository holds a real
    player's name.
12. Every existing test passes; check-rules is clean on the plugin's folder.

## Not in this change

- Reading player shops (the reader part), and the channel and server (their part).
- The public server's storage (the stub part).
- Equip stats ("same stats" on cozy.markets), alerts, favourites, and trading.

## Risks

- Building before the reader: storage, the usual price, the page and the boxes on the game do not depend on how the
  reader works; the visit and sale rules depend on its open questions above. If those come out otherwise, the sale
  rules change in the reader part.

- The reader part may find the game shows less than assumed here (for example no sold marker for a visitor). The
  contract then changes in that part, and this plugin with it; the tests use the contract, so they show what breaks.

## Review, 2026-12-08

An adversarial spec review found the data limit, the missing page for `leafpeek run`, the clash with `shop`'s
words, the belief that a scrolled row's index is known, holes in the sale rules, and the shop's key; all are
changed above. Also taken: data built only when it changes, one store on a file or in memory, the judged shop left
out of its usual price, no boxes on equipment, buttons winning over `on_click`, the narrow frame.
