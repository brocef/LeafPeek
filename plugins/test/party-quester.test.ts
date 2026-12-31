// What Party Quester's answer book does not ask.
import { readFileSync } from "node:fs";
import type { Slot } from "@leafpeek/plugin-kit";
import { event, play, state, tableTexts } from "@leafpeek/plugin-kit/testing";
import { expect, test } from "vitest";
import quester from "../party_quester/index.js";

const read = (path: string): string => readFileSync(new URL(`../../${path}`, import.meta.url), "utf8");
const given = { tables: tableTexts(["items"], (file) => read(`leafpeek/tables/${file}`)), manifest: read("plugins/party_quester/plugin.yaml") };
const DUST = 4001024;
/** The stage that asks for Glowing Dust. */
const map = { id: 80004400, name: "The Dimlit Path", street: "Hidden Street", region: "Other", town: false };
const type = (text: string) => ({ type: "input" as const, id: `typed ${DUST}`, text });

/** Players with LeafPeek 0.3 are in one party with those who have this one, so the text itself is held: its fields in this order, and whole numbers. */
test("what is shared has exactly the text that it always had, and is that of the newest state", () => {
  const none = (item: number, name: string): string => `{"item":${item},"name":"${name}","count":null,"age":null,"how":null,"at_least":false}`;
  const told = (dust: string): string => `{"party_quest":{"asked":[${DUST}],"counts":[${dust},${none(4001001, "Coupon")},${none(4001002, "Pass")}]}}`;
  const typed = (age: number): string => told(`{"item":${DUST},"name":"Glowing Dust","count":1200,"age":${age},"how":"typed","at_least":false}`);
  const messages = [state({ map }, { time: 1 }), type("1,200"), state({ map }, { time: 6.75 }), event("stint_ended", { reason: "character_changed" }), state({ map }, { time: 7 })];
  const { drawings, log } = play(quester, messages, given);
  expect(log).toEqual([]);
  expect(drawings.map((drawing) => drawing && JSON.stringify(drawing.data))).toEqual([told(none(DUST, "Glowing Dust")), typed(0), typed(5), null, told(none(DUST, "Glowing Dust"))]);
});

test("a number that is typed at the moment of the last reading counts, and one that is read later takes its place", () => {
  const slot: Slot = { name: null, count: null, id: null, empty: true, place: null, covered: null, could_be: [] };
  const at = (time: number) => state({ map, inventory: { tab: "etc", slots: Array.from({ length: 30 }, () => slot), mesos: null }, inventory_part: "whole" }, { time });
  const { drawings, log } = play(quester, [at(10), type("5"), at(11)], given);
  expect(log).toEqual([]);
  expect(drawings.map((drawing) => drawing?.panel)).toMatchObject([
    [{ pieces: [{ text: "Glowing Dust: 0" }] }],
    [{ pieces: [{ text: "Glowing Dust: 5, typed just now" }] }],
    [{ pieces: [{ text: "Glowing Dust: 0" }] }],
  ]);
});

test("of each member the first 10 numbers that a page hands over are looked at", () => {
  const its = (item: number) => ({ item, count: 7, age: 0, how: "read", at_least: false });
  const party = (before: number) => ({ type: "handed" as const, data: { party: { members: [{ name: "Ann", you: false, counts: [...Array.from({ length: before }, (_, n) => its(n + 1)), its(DUST)] }], ends_in: 60 }, note: null } });
  const { drawings } = play(quester, [state({ map }), party(9), party(10)], given);
  expect(drawings.slice(1).map((drawing) => (drawing?.panel[0] as { rows: { cells: string[] }[] }).rows)).toEqual([[{ cells: ["Ann", "7"] }], [{ cells: ["Ann", "no number yet"] }]]);
});
