## Fixed

- When the Market Analyzer could not save a shop, because another program was using its database or the disk was full, that shop could be lost, or its items mixed with
  the next shop's. It now keeps the shop waiting and tries again every 10 seconds, and its panel says how many shop visits are not saved yet. Shops still waiting when
  LeafPeek closes are tried once more, and are lost if the database still cannot be written to.
