// Works out the figures of spec/spec.md, with made-up prices and the table of equipment. Run with Node: node figures.mjs
// Two calculations that share no code: `plan`, in the way of rust/market/src/scrolling.rs, for any number of stats, and `separate`, for one stat. What only the first one gives says so.
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

let root = dirname(fileURLToPath(import.meta.url));
while (!root.endsWith("/docs")) root = dirname(root);
const { equipment, scrolls } = JSON.parse(readFileSync(join(root, "../leafpeek/tables/equipment.json"), "utf8"));
const PRICE = { Lesser: 60_000, Intermediate: 90_000, Greater: 120_000, Chaos: 900_000 };
const kindOf = (piece) => Math.floor(piece.id / 10_000);
const scrollsFor = (kind) => [...new Map(scrolls.filter((one) => one.kind === kind).map((one) => [one.name, { ...one, price: PRICE[one.tier] }])).values()];

/** The best way on from each situation, where a new start costs `again`. `cost`: on average in all; `spent`: on this piece; `chance`: that it gets there. */
function ways(again, choices, stats) {
  const known = new Map();
  const after = (need, scroll) => need.map((one, at) => Math.max(0, one - (scroll.adds[stats[at]] ?? 0)));
  const from = (need, left) => {
    if (need.every((one) => one === 0)) return { cost: 0, spent: 0, chance: 1, next: "finished" };
    const key = `${need} ${left}`;
    if (known.has(key)) return known.get(key);
    let best = { cost: again, spent: 0, chance: 0, next: "new one" };
    if (left > 0) for (const scroll of choices) {
      if (!stats.some((stat, at) => need[at] > 0 && scroll.adds[stat] > 0)) continue;
      const works = from(after(need, scroll), left - 1), fails = from(need, left - 1), { success, destroy, price } = scroll, stays = (1 - success) * (1 - destroy);
      const cost = price + success * works.cost + stays * fails.cost + (1 - success) * destroy * again;
      if (cost < best.cost * (1 - 1e-12)) best = { cost, spent: price + success * works.spent + stays * fails.spent, chance: success * works.chance + stays * fails.chance, next: scroll.tier, scroll };
    }
    known.set(key, best);
    return best;
  };
  return { from, after };
}
function plan(clean, choices, stats, need, slots) {
  for (let again = 1e15; ; ) {
    const { from, after } = ways(again, choices, stats), start = from(need, slots);
    if (start.chance === 0) return null;
    const next = (clean + start.spent) / start.chance;
    if (Math.abs(next - again) <= 1e-11 * next) return { average: next, chance: start.chance, from, after, clean, need, slots };
    again = next;
  }
}

/**
 * The second calculation, for one stat, by the numbers still needed: C is where a clean piece and the best way on cost just C, found by halving an interval.
 * `rows[left][need]` has the average cost from there and the scroll to use, null for a new piece. It takes nothing from `plan`, and its rule, counts and plays are its own.
 */
function separate(clean, choices, stat, need, slots) {
  const rowsAt = (again) => {
    const rows = [Array.from({ length: need + 1 }, (_, one) => ({ cost: one === 0 ? 0 : again, scroll: null }))];
    for (let left = 1; left <= slots; left++) rows.push(rows[left - 1].map((fails, one) => {
      let best = { cost: one === 0 ? 0 : again, scroll: null };
      if (one > 0) for (const scroll of choices) {
        const works = rows[left - 1][Math.max(0, one - (scroll.adds[stat] ?? 0))].cost;
        const cost = scroll.price + scroll.success * works + (1 - scroll.success) * (scroll.destroy * again + (1 - scroll.destroy) * fails.cost);
        if (cost < best.cost - 1e-9 * best.cost) best = { cost, scroll };
      }
      return best;
    }));
    return rows;
  };
  let low = 0, high = 1e15;
  for (let turn = 0; turn < 110; turn++) { const middle = (low + high) / 2; if (clean + rowsAt(middle)[slots][need].cost > middle) low = middle; else high = middle; }
  return { average: high, rows: rowsAt(high), clean, stat, need, slots };
}
/** Follows many pieces of the second calculation at once, by the share of them in each situation: the chance, and how many of each scroll one piece uses. */
function shares({ rows, stat, need, slots }) {
  let now = new Map([[need, 1]]), chance = 0;
  const uses = {};
  for (let left = slots; left >= 0; left--) {
    const then = new Map(), add = (one, share) => then.set(one, (then.get(one) ?? 0) + share);
    for (const [one, share] of now) {
      const { scroll } = rows[left][one];
      if (one === 0) chance += share;
      else if (scroll) {
        uses[scroll.tier] = (uses[scroll.tier] ?? 0) + share;
        add(Math.max(0, one - (scroll.adds[stat] ?? 0)), share * scroll.success);
        if (scroll.success < 1) add(one, share * (1 - scroll.success) * (1 - scroll.destroy));
      }
    }
    now = then;
  }
  return { chance, uses };
}
/** Plays the second calculation's rule until one piece gets there, again and again. */
function playsOf({ rows, clean, stat, need, slots }, many, seed) {
  const random = numbers(seed);
  return inOrder(many, () => {
    let spent = clean, one = need, left = slots;
    while (one > 0) {
      const { scroll } = rows[left][one];
      let gone = scroll === null;
      if (scroll) { spent += scroll.price; left -= 1; if (random() < scroll.success) one = Math.max(0, one - (scroll.adds[stat] ?? 0)); else gone = random() < scroll.destroy; }
      if (gone) [spent, one, left] = [spent + clean, need, slots];
    }
    return spent;
  });
}

function numbers(seed) { // mulberry32
  return () => { seed = (seed + 0x6d2b79f5) | 0; let one = Math.imul(seed ^ (seed >>> 15), 1 | seed); one = (one + Math.imul(one ^ (one >>> 7), 61 | one)) ^ one; return ((one ^ (one >>> 14)) >>> 0) / 4294967296; };
}
/** Plays one piece. With `succeeds` the chances are those of a piece of which it is known that it gets there. */
function piece({ from, after, need, slots, clean }, random, succeeds) {
  for (let spent = clean, left = slots; ; left--) {
    const { scroll, next, chance } = from(need, left);
    if (!scroll) return [spent, next === "finished"];
    spent += scroll.price;
    const then = after(need, scroll), drawn = random();
    if (drawn < (succeeds ? (scroll.success * from(then, left - 1).chance) / chance : scroll.success)) need = then;
    else if (!succeeds && random() < scroll.destroy) return [spent, false];
  }
}
const inOrder = (many, play) => Float64Array.from({ length: many }, play).sort();
const everyPiece = (one, many, seed) => { const random = numbers(seed); return inOrder(many, () => { for (let all = 0; ; ) { const [spent, there] = piece(one, random); all += spent; if (there) return all; } }); };
/** Section 9, below 0.1%: the failed pieces by their number, the last one played. */
function byNumber(one, many, seed) {
  const random = numbers(seed), won = (need, left) => { // chance times cost of a piece that gets there
    const { scroll, chance } = one.from(need, left);
    return scroll ? scroll.price * chance + scroll.success * won(one.after(need, scroll), left - 1) + (1 - scroll.success) * (1 - scroll.destroy) * (scroll.success < 1 ? won(need, left - 1) : 0) : 0;
  };
  const failed = (one.clean + one.from(one.need, one.slots).spent - one.clean * one.chance - won(one.need, one.slots)) / (1 - one.chance);
  return inOrder(many, () => Math.floor(Math.log(1 - random()) / Math.log(1 - one.chance)) * failed + piece(one, random, true)[0]);
}
const nine = (costs) => costs[Math.ceil(costs.length * 0.9) - 1];

const say = (title, ...lines) => console.log(`\n${title}\n${lines.map((line) => `  ${line}`).join("\n")}`);
const whole = (number) => Math.round(number).toLocaleString("en");
const share = (number) => `${(100 * number).toFixed(2)}%`;
const told = (one) => `${whole(one.average)}, chance ${share(one.chance)}, clean pieces ${(1 / one.chance).toFixed(2)}, first ${one.from(one.need, one.slots).scroll.name ?? ""}`;
const ATTACK = "Weapon Attack", DAGGER = 133;
const dagger = (goal, clean = 50_000, slots = 7, choices = scrollsFor(DAGGER)) => plan(clean, choices, [ATTACK], [goal - 68], slots);

say("The dagger, 68 attack and 7 slots", ...[76, 77, 78, 79, 80, 81, 82].map((goal) => `${goal}: ${told(dagger(goal))}`));
say("Without one tier, goal 79", ...["Lesser", "Intermediate", "Greater"].map((tier) => `${tier}: ${whole(dagger(79, 50_000, 7, scrollsFor(DAGGER).filter((one) => one.tier !== tier)).average)}`));
say("Other kinds; the robe from the first calculation alone", `Work Gloves, Weapon Attack 10: ${told(plan(50_000, scrollsFor(108), [ATTACK], [10], 5))}`, `Red Kendo Robe, STR 11 and INT 5: ${told(plan(50_000, scrollsFor(105), ["STR", "INT"], [7, 5], 10))}`,
  `The cost to make of the dagger with 79 and 2 slots left: ${whole(dagger(79, 50_000, 5).average)}`);
const hand = plan(10_000, [{ tier: "the only one", name: "the only one", price: 6000, success: 0.6, destroy: 0, adds: { a: 2 } }], ["a"], [2], 2);
say("By hand", told(hand), `9 of 10: ${whole(nine(everyPiece(hand, 10_000, 7)))}; from here with 1 slot left ${whole(hand.from([2], 1).cost)}`);
const goal79 = dagger(79);
say("From here, goal 79", ...[[72, 4], [76, 1], [78, 1], [80, 0], [70, 4], [74, 0], [70, 7]].map(([has, left]) => { const { next, cost } = goal79.from([Math.max(0, 79 - has)], left); return `${has}, ${left} left: ${next}, ${whole(cost)}`; }));
const dear = dagger(79, 500_000);
say("With a clean price of 500,000", `average ${whole(dear.average)}; 67, 7 left: ${dear.from([12], 7).next}, ${whole(dear.from([12], 7).cost)}`);
say("What next, goal 79", ...[7, 6, 5, 4, 3, 2, 1].map((left) => `${left} left: ${Array.from({ length: 11 }, (_, at) => `${68 + at} ${goal79.from([11 - at], left).next}`).join(", ")}`));
const agree = (what, ...pairs) => { for (const [one, other] of pairs) if (Math.abs(one - other) > 1e-9 * Math.max(1, Math.abs(one))) throw new Error(`${what}: ${one} and ${other}`); };
const secondOf = (goal) => separate(50_000, scrollsFor(DAGGER), ATTACK, goal - 68, 7);
for (const goal of [75, 76, 77, 78, 79, 80, 81, 82, 84, 87]) {
  const one = dagger(goal), other = secondOf(goal);
  agree(goal, [one.average, other.average], [one.chance, shares(other).chance]);
  for (let left = 1; left <= 7; left++) for (let need = 1; need <= goal - 68; need++) {
    const { cost, next } = one.from([need], left), there = other.rows[left][need];
    agree(`${goal}, ${left} left, ${need} needed`, [cost, there.cost]);
    if (next !== (there.scroll?.tier ?? "new one")) throw new Error(`${goal}, ${left} left, ${need} needed: ${next} and ${there.scroll?.tier}`);
  }
}
const { chance, uses } = shares(secondOf(79)), used = Object.entries(uses).map(([tier, many]) => [tier, many / chance]);
say("Used on average, goal 79, by the second calculation", ...used.map(([tier, many]) => `${tier} ${many.toFixed(2)}`), `in all ${whole(50_000 / chance + used.reduce((all, [tier, many]) => all + many * PRICE[tier], 0))}`);
say("The second calculation agrees on the average, the chance, and each situation's scroll and cost, for ten goals from 75 to 87");
say("9 of 10, and the share of the second calculation's plays that cost no more", ...[[75, 200_000], [79, 200_000], [81, 200_000], [84, 200_000], [87, 60_000]].map(([goal, many]) => {
  const one = dagger(goal), began = performance.now(), figure = nine(everyPiece(one, 10_000, 7)), took = performance.now() - began;
  const full = playsOf(secondOf(goal), many, 99);
  return `${goal}: chance ${share(one.chance)}, ${whole(figure)} in ${took.toFixed(0)} ms; ${share(full.filter((cost) => cost <= figure + 0.5).length / many)} of ${whole(many)}`;
}));
{
  const one = dagger(88), began = performance.now(), figure = nine(byNumber(one, 10_000, 7)), took = performance.now() - began, full = playsOf(secondOf(88), 20_000, 99);
  say("Goal 88, below 0.1%, by the number of failed pieces", `chance ${(100 * one.chance).toFixed(2)}%, roughly ${whole(figure)} in ${took.toFixed(0)} ms; ${share(full.filter((cost) => cost <= figure + 0.5).length / full.length)} of ${whole(full.length)}`);
}
say("From here, goal 79, with a clean piece that is bought", whole(goal79.from([11], 7).cost));
const free = { tier: "free", name: "free", price: 0, success: 0.02, destroy: 0, adds: { a: 1 } }, sure = { tier: "sure", name: "sure", price: 1_000_000, success: 1, destroy: 0, adds: { b: 1 } };
say("A free scroll of 2%, then one for 1,000,000 that always works", whole(nine(everyPiece(plan(1, [free, sure], ["a", "b"], [1, 1], 2), 10_000, 7))));
const cheap = { ...free, price: 1 }, half = { ...sure, success: 0.5 }, dearFailures = plan(1, [cheap, half], ["a", "b"], [1, 1], 2);
say("A scroll for 1 of 2%, then one for 1,000,000 of 50%", told(dearFailures), `every piece played ${whole(nine(everyPiece(dearFailures, 10_000, 7)))}; by number, which is wrong here, ${whole(nine(byNumber(dearFailures, 10_000, 7)))}`);

const times = [];
let apart = 0;
for (const one of equipment) {
  const choices = scrollsFor(kindOf(one));
  if (one.slots) for (const stat of new Set(choices.flatMap(({ adds }) => Object.keys(adds)))) for (const more of [3, 10, 20]) {
    const began = performance.now(), found = plan(50_000, choices, [stat], [more], one.slots);
    times.push(performance.now() - began);
    if (found && found.average < 1e13) apart = Math.max(apart, Math.abs(found.average / separate(50_000, choices, stat, more, one.slots).average - 1));
  }
}
times.sort((one, other) => one - other);
say("Every piece, one stat at +3, +10 and +20", `${whole(times.length)} plans, median ${times[times.length >> 1].toFixed(2)} ms, longest ${times.at(-1).toFixed(1)} ms, largest difference from the separate calculation ${apart.toExponential(1)}`);
say("An overall with 10 slots, +8 on each", ...[2, 3, 4].map((many) => { const began = performance.now(); plan(50_000, scrollsFor(105), ["STR", "DEX", "INT", "LUK"].slice(0, many), Array(many).fill(8), 10); return `${many} stats: ${(performance.now() - began).toFixed(1)} ms`; }));
