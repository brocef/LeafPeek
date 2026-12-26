// Each number stands for exact words: whoever changes a text that players agreed to finds out here.
import { createElement as make, Fragment, type ReactNode } from "react";
import { describe, expect, it } from "vitest";
import type { Given, Texts } from "../../app/Agreement.tsx";
import { PRIVACY } from "../../app/privacy/versions.ts";
import { TERMS } from "../../app/terms/versions.ts";
import { currentOf, ENTRIES, TITLES, type Entry } from "../../shared/agreement.ts";
import { checksumOf, linesOf, whatIsWrong } from "../checksum.ts";

it.each([["terms", TERMS], ["privacy", PRIVACY]] as const)("the entries and the texts of the site's own %s fit", (which, texts) => {
  expect(whatIsWrong(ENTRIES[which], TITLES[which], texts)).toEqual([]);
  expect(texts[currentOf(ENTRIES, which).number]).toBeDefined();
});

const TITLE = "Terms of Service";
const ENTRY: Entry = { number: 1, box: "I agree to the Terms of Service." };
const link = (address: string) => make("a", { href: address }, "our page");
type Body = (given: Given) => ReactNode;
/** A made-up text. Only its body differs from test to test. */
const text = (body: Body): Texts[number] => (given) => ({ above: make("p", null, "Version 1. In force from 1 January 2030."), parts: [{ title: "1. Who we are", body: body(given) }] });
const BODY: Body = ({ contact }) => make(Fragment, null, make("p", null, "1.1 We run ", link("https://example.org/a"), ". You may write."), make("ul", null, make("li", null, "(a) Write to ", contact, ".")));
const sum = (body: Body, entry = ENTRY) => checksumOf(entry, TITLE, text(body));
const FIRST = sum(BODY);

describe("the checksum of a text", () => {
  it.each<[string, string]>([
    ["a letter", sum(({ contact }) => make(Fragment, null, make("p", null, "1.1 We ran ", link("https://example.org/a"), ". You may write."), make("ul", null, make("li", null, "(a) Write to ", contact, "."))))],
    ["the address of a link", sum(({ contact }) => make(Fragment, null, make("p", null, "1.1 We run ", link("https://example.org/b"), ". You may write."), make("ul", null, make("li", null, "(a) Write to ", contact, "."))))],
    ["the number of a section", sum(({ contact }) => make(Fragment, null, make("p", null, "1.2 We run ", link("https://example.org/a"), ". You may write."), make("ul", null, make("li", null, "(a) Write to ", contact, "."))))],
    ["a paragraph cut in two", sum(({ contact }) => make(Fragment, null, make("p", null, "1.1 We run ", link("https://example.org/a"), "."), make("p", null, "You may write."), make("ul", null, make("li", null, "(a) Write to ", contact, "."))))],
    ["the box", sum(BODY, { ...ENTRY, box: "I accept the Terms of Service." })],
    ["the version's number", sum(BODY, { ...ENTRY, number: 2 })],
    ["the title of a part", checksumOf(ENTRY, TITLE, (given) => ({ ...text(BODY)(given), parts: [{ title: "1. Who you are", body: BODY(given) }] }))],
    ["the day above", checksumOf(ENTRY, TITLE, (given) => ({ ...text(BODY)(given), above: make("p", null, "Version 1. In force from 2 January 2030.") }))],
    ["whom to write to left out", sum(() => make(Fragment, null, make("p", null, "1.1 We run ", link("https://example.org/a"), ". You may write."), make("ul", null, make("li", null, "(a) Write to ."))))],
  ])("changes with %s", (_, other) => {
    expect(other).toMatch(/^[0-9a-f]{64}$/);
    expect(other).not.toBe(FIRST);
  });

  it.each<[string, Body]>([
    ["more spaces, line breaks and spaces that do not break", ({ contact }) => make(Fragment, null, "  ", make("p", null, " 1.1\u00a0We   run ", link("https://example.org/a"), ".\n You may", make("br"), "write. "), make("p"), make("ul", null, make("li", null, "(a) Write to ", contact, ".")))],
    ["bold", ({ contact }) => make(Fragment, null, make("p", null, make("b", null, "1.1"), " We run ", link("https://example.org/a"), ". You ", make("strong", null, "may"), " write."), make("ul", null, make("li", null, "(a) Write to ", contact, ".")))],
    ["a table in the place of a list", ({ contact }) => make(Fragment, null, make("p", null, "1.1 We run ", link("https://example.org/a"), ". You may write."), make("table", null, make("tbody", null, make("tr", null, make("td", null, "(a) Write to ", contact, ".")))))],
  ])("does not change with %s", (_, body) => {
    expect(sum(body)).toBe(FIRST);
  });

  it("holds fixed words for whom to write to, and for the button that deletes what is in the browser", () => {
    let given: Given | undefined;
    checksumOf(ENTRY, TITLE, (one) => { given = one; return text(BODY)(one); });
    expect([linesOf(given!.contact), linesOf(given!.dataHere)]).toEqual([["[whom to write to]"], ["[what this browser keeps, and the button that deletes it]"]]);
  });

  it("is over these lines, in this order", () => {
    expect(linesOf(make(Fragment, null, make("h2", null, "1. Tom & \"Ann\""), BODY({ contact: "x", dataHere: null })))).toEqual(['1. Tom & "Ann"', "1.1 We run our page <https://example.org/a>. You may write.", "(a) Write to x."]);
  });

  it.each(["ol", "img", "hr"])("cannot be had for a text with <%s>, whose numbers or picture it would miss", (tag) => {
    expect(() => sum(() => make(tag))).toThrow(`<${tag}>`);
  });
});

describe("an entry that does not fit its text is found:", () => {
  const good: Entry = { ...ENTRY, checksum: FIRST };
  const zero: Entry = { number: 0, box: ENTRY.box };
  it("none, when all fit", () => {
    expect(whatIsWrong([zero, good], TITLE, { 0: text(() => "other"), 1: text(BODY) })).toEqual([]);
  });
  it.each<[string, Entry[], Texts, RegExp]>([
    ["a wrong checksum", [{ ...good, checksum: FIRST.replace(/^./, (one) => (one === "0" ? "1" : "0")) }], { 1: text(BODY) }, new RegExp(`has the checksum ${FIRST}`)],
    ["no checksum", [ENTRY], { 1: text(BODY) }, /says undefined/],
    ["a checksum of number 0", [{ ...zero, checksum: FIRST }], { 0: text(BODY) }, /may change freely/],
    ["no text", [good], {}, /1 has no text/],
    ["a text without an entry", [good], { 1: text(BODY), 2: text(BODY) }, /2 has a text and no entry/],
    ["a number left out", [zero, { ...ENTRY, number: 2, checksum: sum(BODY, { ...ENTRY, number: 2 }) }], { 0: text(BODY), 2: text(BODY) }, /2 does not follow 0/],
    ["a box without the title", [{ ...zero, box: "I agree." }], { 0: text(BODY) }, /does not hold the title/],
  ])("%s", (_, entries, texts, sentence) => {
    expect(whatIsWrong(entries, TITLE, texts)).toEqual([expect.stringMatching(sentence)]);
  });
});
