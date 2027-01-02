# The README's pictures

They show LeafPeek's own web page and overlay. `cargo dev readme-pictures` makes them with the real program, and nothing is captured from a screen.

- **The web page's pictures** are invented altogether: the shops, their sellers, the prices and the character do not exist.
- **The overlay's pictures** show the real game, from pictures that the owner stored. The seller, the character, the hunt and the prices that LeafPeek compares with are invented.

| Picture | What it shows |
|---|---|
| `overlay.png` | The overlay on the game, beside a shop's rows |
| `overlay-equipment.png` | The mouse on a piece of equipment in a shop: its price, and the cost to make one |
| `overlay-unread.png` | The card that says that the pointer hides an item's name |
| `overlay-tracker.png` | The Progression Tracker during a hunt |
| `overlay-settings.png` | The overlay's settings window |
| `overview.png` | The web page's Overview, with an open shop and a running session |
| `market-analyzer.png` | The Market Analyzer's page, with an open shop |
| `item-history.png` | One item in the Market Analyzer's page: its prices of the last 7 days, and who lists it now |

Only `overlay-equipment.png` and `item-history.png` are still made anew. The other six are from before 1 January 2027 and stay as they are: they show the Progression Tracker, the Debugger or Party Quester too, which the command
cannot start any more, since they are files for a browser or for Node. It refuses to write over them. With `--to FOLDER` it makes the ones that it knows without those plugins, to look at.
`overview.png` and `overlay-tracker.png` still show "EXP per hour", from before the tracker's time ran only while fighting.

## Names

**No name of a real player may be readable in a picture here.** This repository is public, and what was once published cannot be taken back.

- **Use the invented data.** Its names say themselves that they are invented: `ShopOne`, `YourName`.
- **In a picture of the real game, cover with full black:** every character's and guild's name and emblem, shop titles, the seller's name, the words over shops and in balloons, the whole chat,
  party and friend lists, and the owner's own character's name. Never blur them: a blur can be undone. Names of items, monsters, maps and the game's own characters may stay.
- **List the boxes for each picture** in `SCENES` in `rust/dev/src/making/readme/scenes.rs`. A search could miss a name. Choose a picture with few players in it.
- **Look at the finished picture enlarged,** part by part, and let somebody look who does not know what was covered.
- **The pictures they are made from stay in the data folder,** and never enter this repository.

The owner allowed the real game in these pictures on 2026-12-26, for the README alone ([design, section 14.5](../design.md#145-privacy-and-copyright-of-test-data)). The game's art in them is © Nexon.

## Making them again

After a page or the overlay has changed, in the folder `rust/`:

```sh
cargo dev readme-pictures                 # the two that can still be made whole
cargo dev readme-pictures item-history    # only this one
```

- **It needs** Rust and Node ([CONTRIBUTING.md](../../CONTRIBUTING.md#setting-up)) and a Chromium, Chrome or Edge, which it runs without a window. The overlay's pictures need a Mac and the owner's recordings; the command names the one that is missing.
- **Look at each picture** before you commit it. `--to FOLDER` writes them somewhere else first.
- **To show another picture in the README,** add it to `SCENES`, or a page to `PAGES`, and its name to `MADE` (`rust/dev/src/making/readme/`).
- **The README links to them by their full address on GitHub,** so that they show elsewhere too. A new picture therefore shows there only once it is in `main`.
- **A picture of the web page has at most 300 KB,** and one of the game 900 KB, since the game's drawing takes far more room. The command stops when one has more: give it a smaller size in `PAGES`, or a smaller `part` in `SCENES`.
- **Each picture in the README** has an `alt` text that says what it shows. Change it when the picture shows something else.
