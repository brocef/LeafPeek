// What the Market Analyzer's own page draws of the shop open now ("This shop"). The page is no part of this library; its test
// is here because these tests have a browser-like environment. The page's real file runs in a frame, as in the web app, and gets
// `view` messages. Every seller, title and price is made up.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { afterEach, beforeEach, expect, test } from "vitest";

const PAGE = join(import.meta.dirname, "../../../leafpeek/plugins/market_analyzer/web/index.html");

type Shown = Record<string, unknown> | null;

let frame: HTMLIFrameElement;

beforeEach(() => {
  frame = document.createElement("iframe");
  document.body.append(frame);
  frame.contentDocument!.open();
  frame.contentDocument!.write(readFileSync(PAGE, "utf-8"));
  frame.contentDocument!.close();
});

afterEach(() => frame.remove());

/** A row as the plugin's `_page_shop` sends it (tests/test_market_row_values.py holds that side). */
const row = (given: Record<string, unknown> = {}): Shown =>
  ({ name: "Opal", recorded: "1,050", bundle: null, market: "1,190", how: "listed by 4 shops", why: null, percent: -12, sold: false, ...given });

const open = (rows: Shown[], given: Record<string, unknown> = {}) =>
  ({ open: true, why: null, seller: "Seller D", title: "Made-up wares", own: false, days: 7, rows, ...given });

const closed = (why: string) => ({ open: false, why, seller: null, title: null, own: false, days: 7, rows: [] });

/** Sends the page a view with this shop, and gives the part of the page that shows it. */
function draw(shop: unknown): HTMLElement {
  const page = frame.contentWindow as Window & typeof globalThis;
  const data = { type: "view", plugin: { data: { stream: [], search: null, shop } } };
  page.dispatchEvent(new page.MessageEvent("message", { source: page.parent, data }));
  return page.document.getElementById("shop")!;
}

/** The table's rows below its heading, each cell as its own text, the small text below it, and its classes. */
const cells = (shop: HTMLElement) =>
  [...shop.querySelectorAll("tr")].slice(1).map((line) =>
    [...line.querySelectorAll("td")].map((cell) => [cell.firstChild?.textContent ?? "", cell.querySelector("small")?.textContent ?? "", cell.className.trim()]));

const deals = (shop: HTMLElement) => cells(shop).map((line) => line[3]);

const PERCENTS = [row({ percent: -12 }), row({ percent: 0 }), row({ percent: 10 })];

test("a row shows its recorded price, its market value with what that rests on, and the deal", () => {
  const shop = draw(open([row()]));
  expect(shop.querySelector("h2")!.textContent).toBe("This shop: Seller D · Made-up wares");
  expect([...shop.querySelectorAll("th")].map((head) => head.textContent)).toEqual(["Item", "Recorded", "Market value", "Deal"]);
  expect(cells(shop)).toEqual([[["Opal", "", ""], ["1,050", "", "n"], ["1,190", "listed by 4 shops", "n"], ["-12%", "", "n cheap"]]]);
  expect(shop.querySelector("p")!.textContent).toBe("Market value over the last 7 days, without this shop's own prices.");
});

test("a percent has its sign, and is green below the market value and red above it", () => {
  expect(deals(draw(open(PERCENTS)))).toEqual([["-12%", "", "n cheap"], ["0%", "", "n"], ["+10%", "", "n dear"]]);
});

test("in the player's own shop a percent has its sign and no colour", () => {
  const shop = draw(open(PERCENTS, { own: true }));
  expect(deals(shop)).toEqual([["-12%", "", "n"], ["0%", "", "n"], ["+10%", "", "n"]]);
  expect(shop.querySelector("h2")!.textContent).toBe("This shop: Seller D · your shop · Made-up wares");
  expect(shop.querySelector("h2")!.className).toBe("own");
});

test("a sold row says so in place of a percent, and keeps its prices", () => {
  expect(cells(draw(open([row({ sold: true, percent: null })])))).toEqual([
    [["Opal", "", ""], ["1,050", "", "n"], ["1,190", "listed by 4 shops", "n"], ["SOLD", "", "n sold"]]]);
});

test("a row that is not read says so, in its place among the others", () => {
  expect(cells(draw(open([row(), null, row({ name: "Topaz" })]))).map((line) => line[0])).toEqual([["Opal", "", ""], ["Not read", "", "dim"], ["Topaz", "", ""]]);
});

test.each([["few", "too few prices yet"], ["stats", "depends on its stats"], ["several", "several items have this name"]])(
  "a missing market value says why (%s), with no percent", (why, words) => {
    expect(cells(draw(open([row({ market: null, how: null, why, percent: null })])))).toEqual([
      [["Opal", "", ""], ["1,050", "", "n"], ["–", words, "n"], ["–", "", "n"]]]);
  });

test("a bundle's price is for each item, with the bundle below it", () => {
  expect(cells(draw(open([row({ recorded: "429", bundle: "700 for 299,999" })])))[0][1]).toEqual(["429 each", "700 for 299,999", "n"]);
});

test.each([["none in sight", "No player shop in sight. It is closed, or something covers its window."],
           ["seller not read", "The seller's name is not read, so nothing is recorded."]])(
  "with no shop to show, a sentence takes the last shop's place (%s)", (why, words) => {
    draw(open([row()]));
    const shop = draw(closed(why));
    expect(shop.textContent).toBe(words);
    expect(shop.querySelector("table")).toBeNull();
  });

test("names and titles with HTML in them stay text", () => {
  const shop = draw(open([row({ name: "<b>x</b>" })], { seller: "<i>y</i>", title: "<img src=z>" }));
  expect(cells(shop)[0][0]).toEqual(["<b>x</b>", "", ""]);
  expect(shop.querySelector("h2")!.textContent).toBe("This shop: <i>y</i> · <img src=z>");
  expect(shop.querySelector("b, i, img")).toBeNull();
});
