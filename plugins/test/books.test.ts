// Party Quester answers what version 0.3 did: every message of its answer book, by the sources as they are now and by the file that is built from them.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { playBook, tableTexts } from "@leafpeek/plugin-kit/testing";
import { expect, test } from "vitest";
import quester from "../party_quester/index.js";

const read = (path: string): string => readFileSync(new URL(`../../${path}`, import.meta.url), "utf8");
const tables = tableTexts(["items"], (file) => read(`leafpeek/tables/${file}`));
const manifest = read("plugins/party_quester/plugin.yaml");
const built = new URL("../built/party_quester.js", import.meta.url);
const sha256 = (text: string): string => createHash("sha256").update(text).digest("hex");

test.each([["its sources", quester, { manifest }], ["the built file", built, {}]])("Party Quester answers all of its book: %s", (_, plugin, given) => {
  const { messages, different } = playBook(plugin, read("rust/books/quester.jsonl"), { ...given, tables, sha256 });
  expect(different).toEqual([]);
  expect(messages).toBe(4473);
}, 120_000);
