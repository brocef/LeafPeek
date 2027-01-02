// No price of the Market Analyzer changes when its old shop visits are summed up: tools/market-year.mjs with a small store, 90 days of 20 shops, asked at noon of two days. The whole year is compared by hand (CONTRIBUTING.md). The sums
// themselves are reckoned in plugins/test/market-days.test.ts.
import assert from "node:assert/strict";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { before, test } from "node:test";
import { notForTests } from "../../tools/build-store.mjs";
import { SMALL, STORES, compareAt, excusedOf, faultsOf, hasCargo, makeStores } from "../../tools/market-year.mjs";

const skip = hasCargo() ? (notForTests() ?? false) : "there is no cargo on this computer, which builds the Rust side of the comparison (CONTRIBUTING.md)";
/** How many answers of a kind each store gives on both days together, at least. */
const LEAST = { "1 beside a row, 30 days, listed": 200, "1 beside a row, 30 days, sold": 20, "2b equipment, the few prices there are": 500, "3 page: an item in full, 7 days": 2000, "5 your last price": 3000, "9 the newest listings": 5000, "10 own shops: sold since the opening": 1, "12 the visit before": 800, "13 the visits before, for a second hover": 200, "14 whether a seller had an item": 500 };
/** Of each store how many answers are other ones as an exception of the spec says, or by a wrong clock, and a checksum over what they say. Exactly: one more is a fault, and not one more excuse, and so is one that says something else. */
const EXCUSED = {
  year: { 2: [355, "7b792e3af420435c"] },
  second: { 2: [364, "2b6e6e8062ca66ed"], older: [12, "37f54c5ae2670eb0"], 3: [8, "55738ce25adc58d3"], clock: [4, "894d98ee09ef3943"] },
};
let folder, sums;

before(async () => {
  if (skip) return;
  folder = mkdtempSync(join(tmpdir(), "leafpeek-market-year-"));
  process.once("exit", () => rmSync(folder, { recursive: true, force: true, maxRetries: 10 }));
  sums = await makeStores(folder, { isSmall: true });
}, { timeout: 900_000 });

test("the small store is the same on every computer", { skip }, () => assert.deepEqual(sums, { year: "5ecc572cc21d9797", second: "b08ce43336185579" }));

for (const store of STORES) {
  test(`${store}: every answer is the same when the visits older than 40 days are summed up`, { skip, timeout: 120_000 }, async () => {
    const all = await Promise.all(SMALL.asked.map((day) => compareAt(folder, store, day, SMALL)));
    assert.deepEqual(all.flatMap(faultsOf), []);
    for (const [kind, least] of Object.entries(LEAST)) {
      const many = all.reduce((sum, { kinds }) => sum + (kinds[kind]?.compared ?? 0), 0);
      assert.ok(many >= least, `${kind}: ${many} answers were compared, and there are to be ${least}`);
    }
    assert.deepEqual(excusedOf(all), EXCUSED[store]);
  });
}

/** What the comparison has to notice, each with a kind of answer that shows it. */
const PLANTED = {
  "visits are whole for 25 days alone": [{ keep: 25 }, /beside a row, 30 days/],
  "no day waits for a clock that was behind": [{ waits: false }, /equipment by its stats, sold/],
  "the worlds of each seller are left out": [{ fault: "delete from seller_world" }, /your last price/],
  "the player's own last prices are left out": [{ fault: "delete from own_price" }, /your last price/],
  "shops without a seller are left out": [{ fault: "delete from unnamed; delete from unnamed_offer" }, /the list of items/],
  "an item's last sight is left out": [{ fault: "update item set seen = null" }, /the list of items/],
  "what the own shops had sold since they opened is left out": [{ fault: "delete from counted" }, /sold since the opening/],
  "what they had sold is another number": [{ fault: "update counted set sold = '[[\"Silver Ore\", 90, 20]]'" }, /sold since the opening/],
  "the own shops being stocked are left out": [{ fault: "delete from stocked" }, /being stocked/],
  ...Object.fromEntries(["visits", "offers", "rows", "sales"].map((what) => [`one of the ${what} that were summed up is not counted`, [{ fault: `update total set many = many - 1 where what = '${what}'` }, new RegExp(`\\d ${what} before`)]])),
  "no place of a list is known": [{ fault: "delete from place" }, /the visit before/],
  "no visit ended well": [{ fault: "update visit set finished = 0" }, /the visit before/],
  "the numbers of the places are left out": [{ fault: "delete from slot" }, /for a second hover/],
  "what one shop had is lost": [{ fault: "delete from offer where visit in (select max(id) from visit group by seller)" }, /whether a seller had an item/],
  "the old prices are left out": [{ fault: "update offer set was = null" }, /newest listings/],
  "a visit is lost": [{ fault: "delete from offer where visit = (select max(id) from visit)" }, /newest listings/],
};
test("a wrong price is noticed beside an evening with a wrong clock, whose own answers stay excused", { skip, timeout: 120_000 }, async () => {
  const day = SMALL.asked.at(-1), right = await compareAt(folder, "second", day, SMALL);
  assert.ok(excusedOf([right]).clock[0] > 0);
  // The gloves of the same evening: another piece than the shoes that the clock excuses
  const gloves = "(select o.item from offer o join visit v on v.id = o.visit join seller s on s.id = v.seller where s.name like 'Glover%' and o.price > 700000)";
  const wrong = await compareAt(folder, "second", day, { ...SMALL, fault: `update looked set price = price + 1000 where item in ${gloves}; update offer set price = price + 1000 where price > 700000 and item in ${gloves}; update slot set price = price + 1000 where price > 700000 and item in ${gloves}` });
  assert.ok(faultsOf(wrong).some((fault) => /equipment by its stats, sold: \d+ of/.test(fault)), faultsOf(wrong).join("\n") || "nothing differs");
  assert.deepEqual(excusedOf([wrong]), excusedOf([right]));
});

test("a wrong price is noticed in a group that an exception excuses already", { skip, timeout: 120_000 }, async () => {
  const day = SMALL.asked.at(-1), right = excusedOf([await compareAt(folder, "second", day, SMALL)]);
  for (const [exception, sellers] of [["3", "Caper"], ["clock", "Booter"]]) {
    const its = `price > 700000 and visit in (select v.id from visit v join seller s on s.id = v.seller where s.name like '${sellers}%')`;
    const wrong = await compareAt(folder, "second", day, { ...SMALL, fault: ["looked", "offer", "slot"].map((table) => `update ${table} set price = price * 9 where ${its}`).join("; ") }), excused = excusedOf([wrong]);
    assert.equal(excused[exception][0], right[exception][0], `${sellers}: as many as before`);
    assert.notEqual(excused[exception][1], right[exception][1], `${sellers}: and they say something else`);
  }
});

test("faults are noticed", { skip, timeout: 120_000, concurrency: 3 }, async (t) => {
  await Promise.all(Object.entries(PLANTED).map(([name, [planted, shows]]) => t.test(name, async () => {
    const faults = faultsOf(await compareAt(folder, "second", SMALL.asked.at(-1), { ...SMALL, ...planted }));
    assert.ok(faults.some((fault) => shows.test(fault)), faults.join("\n") || "nothing differs");
  })));
});
