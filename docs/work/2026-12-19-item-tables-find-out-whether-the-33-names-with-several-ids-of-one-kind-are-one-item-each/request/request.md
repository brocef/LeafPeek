# Item tables: find out whether the 33 names with several IDs of one kind are one item each

The Market Analyzer shows a percent beside a shop row unless the tables show that its name belongs to different items (`equipment.shared`). For 33 names, Red Potion, Blue Potion, Elixir and
Maple Leaf among them, the tables hold only the same name, category and sub-category for every ID. So the answer is "not known" and the percent stays. It is wrong if the IDs are different items.

## Asked for

`leafpeek tables update` already reads OSMS's items.json, whose records have a price and stats for every item. Look at whether those fields agree for the IDs of each of the 33 names. If they tell
the IDs apart, keep in the table whether a name's IDs agree, and let `equipment.shared` use it. Names shown to differ then lose the percent, and the web page stops saying of the others that their
prices can be of different items.

It needs a fetch from the network by a developer.

## Origin

The work on 2026-12-19-market-analyzer-the-usual-price-its-percent-label-and-the-web-page-mix-the-items-of-a-shared-name, whose spec lists the 33 names.
