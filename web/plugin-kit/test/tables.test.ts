import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import type { LeafPeek, MapRecord } from "../src/index.js";
import { type TableName, play, state, tableTexts } from "../src/testing.js";
import { answers, given, manifest as whole } from "./given.js";

test("each title has the maps that the Rust version gives", () => {
  const { titles } = answers("maps") as { titles: { street: string; name: string; maps: MapRecord[] }[] };
  const { maps } = given("maps");
  expect(titles.some((title) => title.maps.length > 1) && titles.some((title) => title.maps.length === 0)).toBe(true);
  for (const { street, name, maps: those } of titles) {
    expect(maps.titled(street, name), `${street}, ${name}`).toEqual(those);
    for (const map of those) expect(maps.byId(map.id)).toEqual(map);
  }
  expect(maps.byId(-1)).toBeNull();
  expect(() => maps.byId("1" as never)).toThrow("the ID that maps.byId takes has to be a number, and not a text");
  expect(() => maps.titled(null as never, "x")).toThrow("a name has to be a text, and not null");
});

test("a table that the manifest does not name says how to name it", () => {
  const NAMES: TableName[] = ["items", "equipment", "maps"];
  for (const named of NAMES) {
    const leafpeek = given(named);
    for (const name of NAMES) {
      if (name === named) expect(leafpeek[name].byId(-1)).toBeNull();
      else expect(() => leafpeek[name]).toThrow(`leafpeek.${name} needs the table: name it in the manifest, as in "tables: [${name}]"`);
    }
  }
  // In a drawing it stands in the panel, as every error does
  const { last } = play((leafpeek) => leafpeek.draw(() => [leafpeek.items.several("Leaf") && { type: "notice", text: "x" }]), [state()]);
  expect(JSON.stringify(last?.panel)).toContain("tables: [items]");
});

test("a test hands over the tables that the manifest names, and the plugin gets no other", () => {
  const all = tableTexts(["items", "maps"], (file) => readFileSync(new URL(`../../../leafpeek/tables/${file}`, import.meta.url), "utf8"));
  const shown = (manifest: string, tables?: typeof all) => play((leafpeek) => leafpeek.draw(() => [{ type: "notice", text: `${leafpeek.items.several("Leaf")}` }]), [state()], { manifest: whole(...manifest.split("\n")), tables });
  expect(shown("reads: []\ntables: [items]", all)).toMatchObject({ log: [], last: { panel: [{ type: "notice" }] } });
  expect(JSON.stringify(shown("reads: []\ntables: [maps]", all).last?.panel)).toContain("leafpeek.items needs the table");
  expect(() => shown("reads: []\ntables: [items]")).toThrow("lacks items.json");
  expect(() => shown("reads: []\ntables: [item]", all)).toThrow('its "tables": there is no table "item". Did you mean "items"?');
  expect(() => shown("reads: []\ntables: items", all)).toThrow('its "tables" has to be a list of names, such as [items]');
});

test("only the files of the named tables are read, each once", () => {
  const read: string[] = [];
  const texts = tableTexts(["equipment", "items"], (file) => { read.push(file); return file; });
  expect(read.sort()).toEqual(["equipment.json", "items.json", "pictures.json", "shared-icons.json"]);
  expect(texts["items.json"]).toBe("items.json");
  expect(tableTexts([], () => "")).toEqual({});
  expect(() => tableTexts(["item"], () => "")).toThrow('there is no table "item". Did you mean "items"?');
  expect(() => tableTexts(["monsters"], () => "")).toThrow("There are items, equipment, maps");
});

test("a plugin has the look's colours and tones", () => {
  const look = JSON.parse(readFileSync(new URL("../../../leafpeek/look/look.json", import.meta.url), "utf8")).themes.dark;
  let given: LeafPeek["look"] | undefined;
  play((leafpeek) => { given = leafpeek.look; }, [state()]);
  expect(given?.colours).toEqual(Object.fromEntries(Object.entries(look.colours as Record<string, { hex: string }>).map(([name, { hex }]) => [name, hex])));
  expect(Object.keys(given?.tones ?? {})).toEqual(Object.keys(look.tones));
  const { good, neutral, info } = given?.tones as LeafPeek["look"]["tones"];
  expect([good.colour, good.mark, good.price_mark, good.strengths[1]]).toEqual([look.tones.good.colour, "✓", "▼", { fill: look.strengths.good[1].fill, text: look.colours.vellum.hex }]);
  expect([neutral.chip.fill, neutral.strengths, info.colour]).toEqual([look.colours.lichen.hex, null, look.colours.lantern.hex]);
});
