// The look of the Overview's cards (criteria 19 to 23 and 25 of the item "The web page's Overview shows each plugin's key facts"), measured in a real browser: LeafPeek's built page shows one kept state of both cards after the
// other (tests/data/overview-cards.json), and a page of the test's own (tests/overview_page/) holds it in frames of four widths and says where everything stands.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { test } from "node:test";
import { TESTS, noBrowser } from "./page.mjs";
import { TITLES, measuring, view } from "./shown-page.mjs";

// 685 is what a window 700 wide has left beside a scrollbar that is always there, as on Windows, or on a Mac with a mouse. The browser hides its own, so that the computer's setting changes nothing here.
const WIDTHS = [1280, 1000, 700, 685], NARROW = 700, HIGH = 800, HIDDEN = ["--hide-scrollbars"];
const { market_analyzer: MARKET, progression_tracker: TRACKER } = JSON.parse(readFileSync(join(TESTS, "data", "overview-cards.json"), "utf8"));
const LONG = "long names"; // how the states begin that may be higher
const FAILED = "the drawing failed";
const SHORT = "Row 5 of the shop does not read";
const LONGEST = "The pointer is where the name begins: move it up"; // 48 letters, the most of a `short`

const FULL = MARKET["a shop with deals"], RUNNING = TRACKER.running;
const WHOLE_PAGES = [{ short: SHORT }, { short: SHORT, others: false }, { short: SHORT, warning: true }, { short: LONGEST, warning: true, others: false }];
const EIGHT = 98_765_432, SEVEN = 9_876_543;
const CRASH = "It stopped (exit code 1), and is started again in 10 seconds.";
const WITHOUT = { // a card or both without a drawing, after the page has seen them: what is given for each, and its problem
  "the Market Analyzer crashed": [[null, RUNNING], [CRASH, ""]], "the Progression Tracker crashed": [[FULL, null], ["", CRASH]], "both crashed": [[null, null], [CRASH, CRASH]], "LeafPeek was started again": [[null, null], ["", ""]] };

/** Each state of either card once, beside one of the other: the shorter list begins again. */
function states() {
  const markets = Object.keys(MARKET), trackers = Object.keys(TRACKER);
  return Array.from({ length: Math.max(markets.length, trackers.length) }, (_, n) => [markets[n % markets.length], trackers[n % trackers.length]]);
}

/** The running tracker's card with this much gained of both. */
const withNumbers = (number) => RUNNING.map((part) => (part.type === "stat" && "number" in part.value ? { ...part, value: { ...part.value, number } } : part));

/** Everything that is measured, from one browser. In the states the line beside the heading comes and goes. */
async function allMeasured(t, letters) {
  const page = await measuring(t, "overview_page", { widths: WIDTHS, letters }, view(0, null, null), HIDDEN);
  let number = 0;
  const look = (market, tracker, more) => page.next({ number: (number += 1), view: view(number, market, tracker, more) });
  const found = { states: [], whole: [], lines: new Map(), without: new Map(), numbers: new Map() };
  for (const [n, [market, tracker]] of states().entries()) found.states.push({ market, tracker, frames: await look(MARKET[market], TRACKER[tracker], { short: ["", SHORT, LONGEST][n % 3] }) });
  for (const more of WHOLE_PAGES) found.whole.push(await look(FULL, RUNNING, more));
  for (const short of [SHORT, LONGEST, ""]) found.lines.set(short, await look(FULL, RUNNING, { short }));
  for (const [name, [given, problems]] of Object.entries(WITHOUT)) found.without.set(name, await look(...given, { problems }));
  for (const gained of [EIGHT, SEVEN]) found.numbers.set(gained, await look(FULL, withNumbers(gained)));
  return found;
}

const cards = (frame) => Object.fromEntries(frame.cards.map((card) => [card.name, card]));
const places = (card, sides) => sides.map((side) => card[side]);
const different = (all) => new Set(all.map((one) => JSON.stringify(one))).size;

for (const [letters, how] of [[0, "as it is"], [0.03, "letters 3% further apart"]]) {
  test(`the Overview, ${how}`, { skip: noBrowser() }, async (t) => {
    const measured = await allMeasured(t, letters);

    await t.test("the rows and the figures are in sight without scrolling", () => {
      assert.equal(FULL[1].rows.length, 6);
      for (const frames of measured.whole) {
        for (const width of [1280, 1000]) {
          const found = cards(frames.get(width)), all = [...found[TITLES[0]].rows, ...found[TITLES[1]].figures];
          assert.equal(all.length, 10);
          assert.ok(all.every(({ top, bottom }) => top >= 0 && bottom <= HIGH), `${width} wide: down to ${Math.max(...all.map(({ bottom }) => bottom))}`);
        }
      }
    });

    await t.test("no card moves or grows in any state", () => {
      // But for a shop with long names. "What is read" may grow with its own sentences, below the plugins' cards
      const usual = measured.states.filter(({ market }) => !market.startsWith(LONG));
      assert.ok(usual.length > 1);
      for (const width of WIDTHS) {
        for (const [name, sides] of [[TITLES[0], ["top", "bottom"]], [TITLES[1], ["top", "bottom"]], ["Status bar", ["top"]], ["What is read", ["top"]]]) {
          const found = usual.map(({ frames }) => places(cards(frames.get(width))[name], sides));
          assert.equal(different(found), 1, `${name}, ${width} wide: ${JSON.stringify(found)}`);
        }
      }
    });

    await t.test("no card moves or shrinks while one has no drawing", () => {
      // After a crash, with its problem above, and before the first drawing
      for (const width of WIDTHS) {
        const usual = cards(measured.lines.get("").get(width));
        for (const [state, frames] of measured.without) {
          const found = cards(frames.get(width));
          for (const title of TITLES) assert.deepEqual(places(found[title], ["top", "bottom"]), places(usual[title], ["top", "bottom"]), `${title}, ${width} wide: ${state}`);
          assert.equal(found["Status bar"].top, usual["Status bar"].top, `${width} wide: ${state}`);
        }
      }
    });

    await t.test("every column begins at the same place in every state", () => {
      for (const width of WIDTHS) {
        const found = measured.states.filter(({ market }) => market !== FAILED).map(({ frames }) => cards(frames.get(width))[TITLES[0]]);
        assert.ok(found.length && found.every(({ columns }) => columns.length === 3));
        assert.equal(different(found.flatMap(({ columns, cells }) => [columns, ...cells])), 1, `${width} wide`);
      }
    });

    await t.test("the line beside the heading is in sight, and there only with a fault", () => {
      assert.equal(LONGEST.length, 48);
      for (const [short, frames] of measured.lines) {
        for (const [width, { line, heading }] of frames) {
          if (!short) {
            assert.equal(line, null);
            continue;
          }
          assert.equal(line.text, `! ${short}`);
          assert.ok(line.lines.length && line.lines.every((one) => one.left >= 0 && one.right <= width && heading.top <= one.top && one.bottom <= heading.bottom), `${short}, ${width} wide`);
        }
      }
    });

    await t.test("the two cards stand side by side or one below the other, and none is too wide", () => {
      for (const { market, tracker, frames } of measured.states) {
        for (const [width, frame] of frames) {
          const [one, two] = TITLES.map((title) => cards(frame)[title]), where = `${market}, ${tracker}, ${width} wide`;
          assert.deepEqual([one.top === two.top, one.left === two.left, one.right < two.left], [width === 1280, width !== 1280, width === 1280], where);
          assert.ok(frame.wide <= width && frame.cards.every(({ right }) => right <= width), where);
          if (width > NARROW || !letters) assert.deepEqual([one.spilling, two.spilling], [[], []], where); // at 700 and less a tile has room for the page's own letters alone
        }
      }
    });

    await t.test("a large number stays within its tile", () => {
      for (const [gained, widths] of [[EIGHT, [1280, 1000]], [SEVEN, letters ? [1280, 1000] : WIDTHS]]) {
        for (const width of widths) assert.deepEqual(cards(measured.numbers.get(gained).get(width))[TITLES[1]].spilling, [], `${gained}, ${width} wide`);
      }
    });

    await t.test("each request stands on one line with its button", () => {
      const asked = new Set();
      for (const { tracker, frames } of measured.states) {
        const { last } = cards(frames.get(1280))[TITLES[1]];
        if (!last?.button) continue;
        asked.add(tracker);
        assert.ok(Math.max(...last.lines.map(({ top }) => top)) < Math.min(...last.lines.map(({ bottom }) => bottom)), `${tracker}: ${JSON.stringify(last)}`);
      }
      assert.equal(asked.size, 3);
    });
  });
}
