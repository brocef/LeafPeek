## New

- **Party Quester shows your party's numbers** on https://leafpeek.app: up to 4 players see how many Glowing Dust, Coupons or Passes each of them holds, on the game and on the plugin's page, with a total. One player makes a party on Party Quester's
  page and tells the others the code. Your party sees the name you choose and your numbers, and nothing before you press the button. A party ends after 90 minutes at the latest. The site has room for about 7 parties a day.
- `leafpeek run` shows your own numbers alone, since it passes nothing between players.

## Changed

- Party Quester is on at first. Turn it off with **Run** on its page. If you turned the Progression Tracker and the Market Analyzer off, turn Party Quester off too, or LeafPeek reads your inventory again.

## For plugin authors

- `@plugin.on_handed` gets what a web page that runs LeafPeek's reader hands your plugin to show, with `reader.hand(plugin, data)` of `@leafpeek/web/reader`: anything that JSON can hold, up to 4,000 bytes. In another language it is the message `handed`.
