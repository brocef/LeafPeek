// Works out the figures of spec/spec.md, with made-up prices and the table of equipment. Run with Node: node figures.mjs
// Two calculations that share no code: `plan`, in the way of rust/market/src/scrolling.rs, and `separate`, which halves an interval.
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

/** The average cost once more: C is where a clean piece and the best way on cost just C. For one stat, by the numbers still needed. */
function separate(clean, choices, stat, need, slots) {
  const all = (again) => {
    let row = Array.from({ length: need + 1 }, (_, one) => (one === 0 ? 0 : again));
    for (let left = 1; left <= slots; left++) row = row.map((fails, one) => (one === 0 ? 0 : Math.min(again, ...choices.map(({ price, success, destroy, adds }) =>
      price + success * row[Math.max(0, one - (adds[stat] ?? 0))] + (1 - success) * (destroy * again + (1 - destroy) * fails)))));
    return clean + row[need];
  };
  let low = 0, high = 1e15;
  for (let turn = 0; turn < 200; turn++) { const middle = (low + high) / 2; if (all(middle) > middle) low = middle; else high = middle; }
  return high;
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
/** Section 9, below 3%: the failed pieces by their number, the last one played. */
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

say("The dagger, 68 attack and 7 slots", ...[76, 77, 78, 79, 80, 81, 82].map((goal) => `${goal}: ${told(dagger(goal))}; separate ${whole(separate(50_000, scrollsFor(DAGGER), ATTACK, goal - 68, 7))}`));
say("Without one tier, goal 79", ...["Lesser", "Intermediate", "Greater"].map((tier) => `${tier}: ${whole(dagger(79, 50_000, 7, scrollsFor(DAGGER).filter((one) => one.tier !== tier)).average)}`));
say("Other kinds", `Work Gloves, Weapon Attack 10: ${told(plan(50_000, scrollsFor(108), [ATTACK], [10], 5))}`, `Red Kendo Robe, STR 11 and INT 5: ${told(plan(50_000, scrollsFor(105), ["STR", "INT"], [7, 5], 10))}`,
  `The cost to make of the dagger with 79 and 2 slots left: ${whole(dagger(79, 50_000, 5).average)}`);
const hand = plan(10_000, [{ tier: "the only one", name: "the only one", price: 6000, success: 0.6, destroy: 0, adds: { a: 2 } }], ["a"], [2], 2);
say("By hand", told(hand), `9 of 10: ${whole(nine(everyPiece(hand, 10_000, 7)))}; from here with 1 slot left ${whole(hand.from([2], 1).cost)}`);
const goal79 = dagger(79);
say("From here, goal 79", ...[[72, 4], [76, 1], [78, 1], [80, 0], [70, 4], [74, 0], [70, 7]].map(([has, left]) => { const { next, cost } = goal79.from([Math.max(0, 79 - has)], left); return `${has}, ${left} left: ${next}, ${whole(cost)}`; }));
const dear = dagger(79, 500_000);
say("With a clean price of 500,000", `average ${whole(dear.average)}; 67, 7 left: ${dear.from([12], 7).next}, ${whole(dear.from([12], 7).cost)}`);
say("What next, goal 79", ...[7, 6, 5, 4, 3, 2, 1].map((left) => `${left} left: ${Array.from({ length: 11 }, (_, at) => `${68 + at} ${goal79.from([11 - at], left).next}`).join(", ")}`));
const used = {};
const count = (need, left, chance) => { const { scroll } = goal79.from(need, left); if (!scroll) return; used[scroll.tier] = (used[scroll.tier] ?? 0) + chance / goal79.chance; count(goal79.after(need, scroll), left - 1, chance * scroll.success); if (scroll.success < 1) count(need, left - 1, chance * (1 - scroll.success) * (1 - scroll.destroy)); };
count([11], 7, 1);
say("Used on average, goal 79", JSON.stringify(used), `in all ${whole(50_000 / goal79.chance + Object.entries(used).reduce((all, [tier, many]) => all + many * PRICE[tier], 0))}`);
say("9 of 10, and the share of full plays that cost no more", ...[[75, 200_000], [79, 200_000], [81, 200_000], [84, 200_000], [87, 60_000]].map(([goal, many]) => {
  const one = dagger(goal), began = performance.now(), figure = nine((one.chance < 0.03 ? byNumber : everyPiece)(one, 10_000, 7)), took = performance.now() - began;
  const full = everyPiece(one, many, 99);
  return `${goal}: chance ${share(one.chance)}, ${whole(figure)} in ${took.toFixed(0)} ms; ${share(full.filter((cost) => cost <= figure + 0.5).length / many)} of ${whole(many)}`;
}));
const free = { tier: "free", name: "free", price: 0, success: 0.02, destroy: 0, adds: { a: 1 } }, sure = { tier: "sure", name: "sure", price: 1_000_000, success: 1, destroy: 0, adds: { b: 1 } };
say("A free scroll of 2%, then one for 1,000,000", whole(nine(byNumber(plan(1, [free, sure], ["a", "b"], [1, 1], 2), 10_000, 7))));

const times = [];
let apart = 0;
for (const one of equipment) {
  const choices = scrollsFor(kindOf(one));
  if (one.slots) for (const stat of new Set(choices.flatMap(({ adds }) => Object.keys(adds)))) for (const more of [3, 10, 20]) {
    const began = performance.now(), found = plan(50_000, choices, [stat], [more], one.slots);
    times.push(performance.now() - began);
    if (found && found.average < 1e13) apart = Math.max(apart, Math.abs(found.average / separate(50_000, choices, stat, more, one.slots) - 1));
  }
}
times.sort((one, other) => one - other);
say("Every piece, one stat at +3, +10 and +20", `${whole(times.length)} plans, median ${times[times.length >> 1].toFixed(2)} ms, longest ${times.at(-1).toFixed(1)} ms, largest difference from the separate calculation ${apart.toExponential(1)}`);
say("An overall with 10 slots, +8 on each", ...[2, 3, 4].map((many) => { const began = performance.now(); plan(50_000, scrollsFor(105), ["STR", "DEX", "INT", "LUK"].slice(0, many), Array(many).fill(8), 10); return `${many} stats: ${(performance.now() - began).toFixed(1)} ms`; }));
