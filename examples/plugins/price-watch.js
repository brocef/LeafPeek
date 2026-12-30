/* leafpeek-plugin
name: price_watch
title: Price Watch
version: 1.0.0
kit: 1
events: []
reads: [player_shop]
settings:
  most: {type: integer, default: 5000, minimum: 1, description: "Rows up to this price for one piece get an outline."}
*/

// Outlines the cheap rows of an open shop, and lists their items until the player removes them.
export default ({ draw, settings }) => {
  const prices = new Map(); // the lowest price of each item

  draw(({ values, areas }) => {
    const shop = values.player_shop;
    const area = areas.player_shop;
    // LeafPeek keeps the last value after the shop has closed, so ask `visible` before you draw on the game
    const rows = shop?.visible && area ? shop.value.rows : [];
    const cheap = rows.filter((row) => row && !row.sold && row.price / row.per_bundle <= settings.most);
    for (const { name, price, per_bundle } of cheap) prices.set(name, Math.min(price / per_bundle, prices.get(name) ?? Infinity));

    return [
      // A row's place is counted from the corner of its panel, in pixels of the game's interface
      ...cheap.filter((row) => row.place).map(({ place: [x, y, width, height] }) => ({
        shape: "outline",
        x: area.x + x * area.scale,
        y: area.y + y * area.scale,
        width: width * area.scale,
        height: height * area.scale,
        tone: "good",
      })),
      prices.size > 0 && {
        type: "table",
        columns: ["Item", "Price", ""],
        rows: [...prices].slice(0, 20).map(([name, price]) => ({
          // Every button here says "Delete". Its id names the item, and not the number of the row
          cells: [name, { price }, { button: { text: "Delete", id: `delete ${name}`, action: () => prices.delete(name) } }],
        })),
      },
    ];
  });
};
