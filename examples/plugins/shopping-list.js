/* leafpeek-plugin
name: shopping_list
title: Shopping List
version: 1.0.0
kit: 1
events: [item_gained]
reads: []
tables: [items]
settings:
  count: {type: integer, default: 100, minimum: 1, description: "How many of an item you want when you put it on the list."}
*/

// Keeps a list of items that the player wants, counts what is picked up, and has the list again the next time.
const FILE = "list.json";

export default async ({ draw, files, format, items, on, settings }) => {
  let wrong = "";
  // LeafPeek draws nothing and tells of nothing before this function is over, so the list is there from the beginning
  const wanted = JSON.parse((await files.read(FILE)) ?? "[]");

  const save = async () => {
    // It is written whole. If the browser closes meanwhile, the old list is still there
    await files.write(FILE, JSON.stringify(wanted));
  };

  const add = (text) => {
    const item = items.named(text.trim());
    wrong = item ? "" : "No item has this name";
    if (!item || wanted.some(({ name }) => name === item.name)) return;
    wanted.push({ name: item.name, left: settings.count });
    return save(); // an error in it comes into the plugin's log
  };

  const remove = (gone) => {
    wanted.splice(wanted.indexOf(gone), 1);
    return save();
  };

  on("item_gained", ({ data }) => {
    const one = wanted.find(({ name }) => name === data.item);
    if (!one || one.left === 0) return;
    one.left = Math.max(0, one.left - data.count);
    return save();
  });

  draw(() => [
    { type: "input", id: "add", button: "Add", placeholder: "The name of an item", action: add },
    wrong && { type: "notice", text: wrong },
    wanted.length > 0 && {
      type: "table",
      columns: ["Item", "Still to find", ""],
      rows: wanted.slice(0, 20).map((one) => ({
        cells: [one.name, one.left > 0 ? format.number(one.left) : "done", { button: { text: "Delete", id: `delete ${one.name}`, action: () => remove(one) } }],
      })),
    },
  ]);
};
