// Made-up questions for the helpers, in the form of rust/books/helpers.jsonl: the same ones for the same number. tests/node/plugin-kit-helpers.test.mjs asks them of the kit and of
// Rust. Node runs this file as it is, so it holds nothing of TypeScript but types.

export interface Question {
  function: string;
  arguments: Record<string, any>;
}

/** Chance that is the same at each run (mulberry32). */
function chances(seed: number) {
  let at = seed;
  const share = (): number => {
    at = (at + 0x6d2b79f5) | 0;
    let mixed = Math.imul(at ^ (at >>> 15), 1 | at);
    mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed;
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 2 ** 32;
  };
  const whole = (least: number, most: number): number => least + Math.floor(share() * (most - least + 1));
  return {
    whole,
    is: (often: number): boolean => share() < often,
    one: <T>(among: readonly T[]): T => among[whole(0, among.length - 1)],
    between: (least: number, most: number): number => least + share() * (most - least),
    times: <T>(count: number, make: (at: number) => T): T[] => Array.from({ length: count }, (_, number) => make(number)),
  };
}
type Chances = ReturnType<typeof chances>;

const REASONS = ["pause", "away", "game"];

function stretchStep({ is, one, between }: Chances, now: number, add = "add"): unknown[] {
  const time = is(0.4) ? Math.round(now) : now;
  const kind = one([add, add, "begin", "begin", "end", "end", "cancel", "forget", "begun", "goes_on", "seconds"]);
  if (kind === add) return is(0.1) ? [add, time, time] : [add, time - between(0, 90), is(0.1) ? time - 100 : time];
  if (kind === "seconds") return [kind, time - between(-50, 300), time];
  if (kind === "forget") return [kind, time - between(0, 200)];
  return ["begin", "end"].includes(kind) ? [kind, one(REASONS), time] : [kind, one(REASONS)];
}

function stretches(chance: Chances): Question {
  let now = 0;
  return { function: "helper_stretches", arguments: { steps: chance.times(chance.whole(3, 25), () => stretchStep(chance, (now += chance.between(0, 60)))) } };
}

function rate(chance: Chances): Question {
  const { is, whole, between, one, times } = chance;
  const own = is(0.5);
  let now = between(0, 1000);
  const step = (): unknown[] => {
    now += is(0.1) ? 0 : between(0, 70);
    const kind = one(["add", "add", "add", "per_hour", "per_hour", "left out"]);
    if (kind === "add") return [kind, now, is(0.7) ? whole(0, 5000) : between(-50, 50)];
    if (kind === "per_hour") return [kind, is(0.8) ? now : now - between(0, 200)];
    return own ? ["skip", now - between(0, 120), now - between(-10, 30)] : stretchStep(chance, now, "leave_out");
  };
  return { function: "helper_rate", arguments: { window: one([0.5, 1, 1, 2.5, null]), own, steps: times(whole(5, 60), step) } };
}

function presence(chance: Chances): Question {
  const { is, whole, between, one, times } = chance;
  let now = 1000;
  let old: Record<string, unknown> = {};
  const EVENTS: [string, object][] = [["exp_progress", { amount: 5 }], ["exp_progress", { amount: -5 }], ["exp_progress", { amount: null }], ["item_gained", {}], ["mesos_gained", {}], ["exp_received", {}],
    ["item_not_in_table", {}], ["stint_started", {}], ["game_window_found", {}], ["capture_resumed", { reason: "minimized" }], ["capture_resumed", { reason: "asked" }], ["died", {}]];
  const values: Record<string, () => unknown> = {
    exp: () => whole(1, 4), hp: () => whole(1, 4), mp: () => whole(1, 4), level: () => whole(1, 2),
    map: () => ({ id: whole(1, 2), name: "Town" }),
    player_shop: () => ({ scroll_position: one([null, 0, 186]), title: one(["a", "b"]) }),
    descriptions: () => (is(0.1) ? [] : [{ name: one(["Hat", "Cape"]), equipment: is(0.4) ? null : { stats: [{ name: "STR", total: whole(1, 2) }], type: "Hat" } }]),
  };
  const quiet = is(0.6);
  const step = (): unknown[] => {
    now += is(0.1) ? between(4, 80) : is(0.05) ? -1 : between(0, 5);
    if (is(quiet ? 0.03 : 0.2)) {
      const [kind, data] = one(EVENTS);
      return ["event", kind, now - (is(0.3) ? between(0, 40) : 0), data];
    }
    if (is(0.03)) return ["sign", now - (is(0.2) ? 10 : 0), "a click"];
    const pairs: unknown[] = [["time", now], ["picture", is(0.05) ? null : now], ["new", now]];
    for (const [name, make] of Object.entries(values)) {
      if (!is(0.6)) continue;
      const value = name in old && !is(quiet ? 0.02 : 0.2) ? old[name] : make();
      old = { ...old, [name]: value };
      pairs.push([`v:${name}`, value], [`r:${name}`, [now, is(0.9)]]);
    }
    const areas = is(0.1) ? [] : ["descriptions", "inventory", "player_shop", "shop"].filter((_, at) => (quiet ? at === 1 && !is(0.02) : is(0.5)));
    for (const name of areas) pairs.push([`a:${name}`, [1, 2, one(["", "", "not_needed", "covered"]), 1]]);
    return ["anew", ...pairs];
  };
  return { function: "helper_presence", arguments: { time: 1000, ...(is(0.8) ? { away_after: whole(10, 60) } : {}), steps: times(whole(10, 60), step) } };
}

function covered({ is, whole, one, times }: Chances): Question {
  const kinds = whole(1, 4);
  const size = whole(0, 7);
  const long = times(size + 14, () => [one(["a", "b", "c", "d"].slice(0, kinds)), whole(0, 1)]);
  const part = (from: number, hidden: number, count = size) => times(count, (at): (string | number | null)[] | null => (is(hidden) ? null : is(0.15) ? [long[from + at][0], null] : [...long[from + at]]));
  const key = () => times(2, () => (is(0.2) ? null : is(0.9) ? 0 : one([1, true, "x"])));
  const moved = is(0.4) ? whole(0, 7) : 0;
  const memory = is(0.05) ? null : [key(), part(3, 0.3).map((entry, at) => [entry, at, whole(1, 3) + 0.5])];
  const picture = part(3 + moved, 0.4, is(0.1) ? size + 1 : size).map((entry, at) => [entry, at + 10]);
  return {
    function: "helper_covered",
    arguments: { memory, key: key(), picture, read_at: 9.25, same: one(["known", "equal"]), shifts: one([null, null, [], [-1, 1], [-6, 0, 6]]), unknown_differs: is(0.3) },
  };
}

const NAMES = ["Red Potion", "Orange Potion", "Blue Potion", "Leaf", "Brown Skullcap", "Green Skullcap", "Orange Pot...", "No Such Thing", "Zelya\u2019s Golden Statue"];

/** A player's shop, and what somebody does in front of it: turns its pages, holds the mouse on a row, buys, closes it and opens another one. */
function shop(chance: Chances, remembered: boolean): Question {
  const { is, whole, one, between, times } = chance;
  const rows: Record<string, unknown>[] = [];
  const numberOf = (row: Record<string, unknown>): number => {
    const known = rows.findIndex((one) => JSON.stringify(one) === JSON.stringify(row));
    return known >= 0 ? known : rows.push(row) - 1;
  };
  const kinds = one([2, 5, NAMES.length]);
  const item = () => ({ name: one(NAMES.slice(0, kinds)), id: null, category: null, count: whole(1, 3), per_bundle: 1, price: whole(1, is(0.5) ? 2 : 90), sold: false });
  const open = () => ({ title: one(["Wares", "Wares", "Hats"]), seller: one(["Ann", "Ann", "Bob"]), list: times(one([0, 2, 5, 6, 7, 11, 12, 13, 18, 24, 31]), item), page: 0 });
  let its = open();
  let now = 10;
  let mouse: { row: number; name: string } | null = null;
  const sees = { bar: one([0.1, 0.4, 0.9]), seller: one([0.1, 0.5]), row: one([0.05, 0.3]) };

  const step = (): unknown[] => {
    now += is(0.05) ? between(1, 70) : one([0.25, 0.25, 0.5, 1]);
    const pages = Math.max(1, Math.ceil(its.list.length / 6));
    if (is(0.12)) [its.page, mouse] = [whole(0, pages - 1), is(0.5) ? mouse : null];
    if (is(0.06) && its.list.length > 0) its.list.splice(whole(0, its.list.length - 1), 1);
    if (is(0.05) && its.list.length > 0) one(its.list).count = 0;
    if (is(0.03)) its = open();
    its.page = Math.min(its.page, Math.max(1, Math.ceil(its.list.length / 6)) - 1);
    const shown = its.list.slice(6 * its.page, 6 * its.page + 6);
    if (is(0.35)) mouse = null;
    else if (is(0.5) && shown.length > 0) mouse = { row: whole(0, shown.length - 1), name: "" };
    if (mouse) mouse.name = is(0.95) ? (shown[mouse.row]?.name ?? "Leaf") : one(NAMES);
    if (is(0.03)) return ["forget"];
    const picture = is(0.04) ? null : now;
    const readAt = picture ?? now - 0.25; // without a picture the values are those of the last one
    const pairs: unknown[] = [["time", now], ["picture", picture], ["new", is(0.05) && picture ? now - 0.5 : picture]];
    if (is(0.06)) return ["anew", ...pairs]; // no shop in this picture

    const under = mouse;
    const hidden = (at: number): boolean => is(sees.row) || (under !== null && (at === under.row ? is(0.7) : at > under.row && is(0.8)));
    const last = its.page === Math.max(1, Math.ceil(its.list.length / 6)) - 1;
    const places = under && is(0.5) ? 6 : shown.length;
    const list = times(places, (at) => (at >= shown.length || hidden(at) ? null : numberOf({ ...shown[at], place: [5, 156 + 40 * at, 199, 36] })));
    const bar = !is(under ? sees.bar : sees.bar / 4);
    const end = Math.max(1, Math.ceil(its.list.length / 6)) - 1;
    const value = {
      title: is(0.1) ? null : its.title, seller: is(sees.seller) ? null : its.seller, rows: list,
      first_row_visible: bar ? its.page === 0 : is(0.8) ? null : false, last_row_visible: bar ? last : null, scroll_position: bar ? Math.round((186 * its.page) / Math.max(1, end)) + (is(0.05) ? one([-1, 1, 9]) : 0) : null,
      covered: list.map((row) => (row === null ? one([null, true, false, false]) : null)), price_end_covered: list.map(() => false), text_in_view: list.map((_, at) => at < shown.length && is(0.3)),
      own_open: null, buy_item: false, seller_unread: null, seller_letters: [], seller_info: false,
    };
    if (!remembered && is(0.2)) return ["take", value];
    const scale = one([1, 1, 2]);
    pairs.push(["v:player_shop", value], ["r:player_shop", [readAt, is(0.97)]], ["a:player_shop", [100, 50, "", scale]]);
    if (under) {
      const [right, below] = [100, 156 + 40 * under.row + whole(-2, 38)];
      const told = is(0.5) ? { mouse: [right, below], place: [1, 1, 1, 1] } : { mouse: null, place: [right + 6, below + 36 + (is(0.3) ? 24 : 0), 200, 300] };
      pairs.push(["v:equipment_numbers", [{ name: is(0.95) ? under.name : null, at_edge: is(0.2), ...told }]], ["r:equipment_numbers", [is(0.95) ? readAt : now - 1, is(0.95)]], ["a:descriptions", [100, 50, "", scale]]);
    }
    return ["anew", ...pairs];
  };
  return { function: remembered ? "helper_remembered" : "helper_slots", arguments: { rows, steps: times(whole(8, 60), step) } };
}

function said({ one, whole, is }: Chances): Question {
  const world = () => one([null, "Windia", "Scania", "Bera"]);
  return { function: "helper_said", arguments: { server: world(), channel: is(0.3) ? null : whole(0, 20), world: world() } };
}

const LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789";

function names({ one, whole, is, times }: Chances): Question {
  const some = (most: number) => times(whole(0, most), () => one(["I", "l", "i", "a", "1"])).join("");
  const name = is(0.02) ? "" : some(3);
  return { function: "same_name", arguments: { name: is(0.05) ? null : name, folded: is(0.5) ? name.replaceAll("I", "l") : is(0.05) ? null : some(3) } };
}

function letters({ one, whole, is, times }: Chances): Question {
  const name = times(whole(1, 14), () => one([...LETTERS])).join("") + (is(0.03) ? one([" ", "é", "😀"]) : "");
  // Most of them near a place where that letter can stand
  const seen = times(whole(0, 8), () => [is(0.7) ? one([...name]) : one([...LETTERS, "é", "ab"]), whole(-3, 86)]);
  return { function: "compare_letters", arguments: { name, seen, width: 85 } };
}

/** A few thousand questions. Another `round` gives others. */
export function questions(round: number): Question[] {
  const chance = chances(round);
  const { times } = chance;
  return [
    ...times(500, () => stretches(chance)), ...times(800, () => rate(chance)), ...times(800, () => presence(chance)), ...times(1500, () => covered(chance)),
    ...times(800, () => shop(chance, false)), ...times(1500, () => shop(chance, true)), ...times(200, () => said(chance)), ...times(200, () => names(chance)), ...times(1500, () => letters(chance)),
  ];
}
