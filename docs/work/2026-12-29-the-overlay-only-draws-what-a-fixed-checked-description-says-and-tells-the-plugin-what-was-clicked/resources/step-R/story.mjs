// The story that is played on LeafPeek 0.4.0: what a made-up engine read, step by step. Every name in it is made up; the items are the game's own.
// Values, places and stats have the form of those in the answer books of the four plugins (rust/books). Usage: node story.mjs > story.jsonl
//
// A step: `later` seconds after the one before; `read`, the values read in this picture (one that is no longer named stays known and is out of sight);
// `forget`, names that are no longer known; `areas`, by the reader's name [x, y, width, height, reason]; `unread`; `events`; and `send` and `hand`, which come first.

const steps = [];
const step = (scene, later, more = {}) => steps.push({ scene, later, picture: [1366, 768], scale: 1, reading: ["reading", null, 2], read: {}, areas: {}, ...more });
const times = (count, make) => { for (let at = 0; at < count; at++) make(at); };

const HERO = "Hero A";
const TOWN = { id: 100000000, name: "Henesys", street: "Victoria Road", region: "Victoria Island", town: true };
const HUNT = { id: 104040000, name: "Henesys Hunting Ground I", street: "Victoria Road", region: "Victoria Island", town: false };
const MARKET = { street: "Hidden Street", name: "Free Market <1>", ids: [910000001] };
const QUEST = { id: 80004400, name: "The Dimlit Path", street: "Hidden Street", region: "Other", town: false };
const KERNING = { id: 80000400, name: "1st Accompaniment <Last Stage>", street: "Hidden Street", region: "Other", town: false };

let bar = { level: 47, exp: 428089, exp_percent: 77.04, hp: 1204, hp_max: 1513, mp: 527, mp_max: 1242 };
const play = (map) => ({ ...bar, character_name: HERO, character_name_folded: HERO, job: "Bandit", map, server: "Windia", channel: 3, minimap_edge: 170, minimap_bottom: 140 });
const BAR = {
  level_badge: [8, 748, 40, 12], name_text: [67, 752, 128, 11], job_text: [67, 738, 128, 11], hp_text: [224, 737, 90, 12], mp_text: [335, 737, 90, 12],
  exp_text: [451, 737, 106, 12], minimap: [0, 0, 200, 160],
};

// ---- a player's shop, at (100, 50), with a description over it when the mouse is on its second row
const row = (at, name, category, price, count = 1, per_bundle = 1) => ({ name, id: null, category, count, per_bundle, price, sold: count === 0, place: [5, 156 + 40 * at, 199, 36] });
const shop = (seller, rows, more = {}) => ({
  title: "Made-up wares", seller, rows, first_row_visible: true, last_row_visible: true, scroll_position: 0, covered: rows.map((one) => (one ? null : true)),
  price_end_covered: rows.map(() => false), text_in_view: rows.map((one) => one !== null), own_open: null, ...more,
});
const STATS = [{ name: "DEX", total: 9, added: 3 }, { name: "LUK", total: 10, added: 10 }, { name: "MaxMP", total: 5, added: 0 }, { name: "Weapon Def.", total: 83, added: 0 }];
const PLACE = [0, 0, 224, 250];
const equipment = { type: "Outfit", attack_speed: null, requirements: [["level", 50], ["str", 0], ["dex", 60], ["int", 0], ["luk", 150], ["fame", 0]], jobs: ["thief"], stats: STATS, enhancements: 0 };
const AVENGER = [{ name: "Blue Avenger", improved: 6, gender: "F", id: null, equipment, place: PLACE, at_edge: false }];
const NUMBERS = [{ stats: STATS, enhancements: 0, type: "Outfit", name: "Blue Avenger", improved: 6, gender: "F", place: PLACE, at_edge: false, mouse: null }];
const hovered = { descriptions: AVENGER, equipment_numbers: NUMBERS };
const SHOP = { player_shop: [100, 50, 512, 400] }, OVER_SHOP = { descriptions: [250, 312, 700, 500] };

// ---- the inventory
const slotAt = (at) => [36 * (at % 5), 44 + 34 * Math.floor(at / 5), 32, 32];
const inventory = (tab, held, mesos = 120_500) => ({
  tab, mesos,
  slots: Array.from({ length: 30 }, (_, at) => ({ name: null, count: null, id: null, empty: !(at in held), place: slotAt(at), covered: null, could_be: [], ...held[at] })),
});
const thing = (name, count, id = null) => ({ name, count, id });
const BAG = { inventory: [800, 60, 180, 280] };
const DUSTS = ["Fairy Dust", "Glowing Dust", "Glowing Pollen"];

const line = (kind, amount, item = "", category = "", strength = 1) => ({ kind, amount, item, category, strength, drawn: item !== "" });
const GAINS = { gain_lines: [1060, 536, 300, 84] };
const click = (plugin, id) => ({ type: "click", plugin, id });
const TRACKER = "progression_tracker";

// ============================================================ before play
step("nothing came yet", 0, { picture: null, reading: ["waiting", null, null], send: [{ type: "setting", owner: "debugger", name: "started", value: true }, { type: "text_size", size: 1 }] });
step("nothing came yet", 1, { picture: null, reading: ["waiting", null, null] });
times(2, () => step("a screen before play", 0.5, { before_play: true }));

// ============================================================ in town
step("in town", 0.5, { read: play(TOWN), areas: BAR, events: [["game_window_found", {}], ["stint_started", { size: [1366, 768] }], ["whereabouts_changed", { server: "Windia", channel: 3, since: 1002 }]] });
step("in town", 0.5, { read: play(TOWN), areas: BAR });

// ============================================================ the market of the last days, in shops that somebody walked through
const DAY = 86_400;
const sold = [["Seller A", 2_300_000, 800, 52], ["Seller B", 2_410_000, 760, 50], ["Seller C", 2_250_000, 820, 49], ["Seller D", 2_350_000, 790, 51]];
for (const [seller, avenger, opal, potion] of sold) {
  const rows = [row(0, "Opal", "Etc", opal, 0), row(1, "Blue Avenger", "Equip", avenger, 0), row(2, "Red Potion", "Use", potion, 0), row(3, "Opal", "Etc", opal + 100, 7)];
  times(4, (at) => step("shops of the days before", at ? 0.5 : 0.8 * DAY, {
    read: { ...play(MARKET), player_shop: shop(seller, rows), ...(at > 0 ? hovered : {}) }, areas: { ...BAR, ...SHOP, ...(at > 0 ? OVER_SHOP : {}) },
  }));
}
// One of them a second time: fewer of a row are left, so some were sold
const again = [row(0, "Opal", "Etc", 790, 0), row(1, "Blue Avenger", "Equip", 2_350_000, 0), row(2, "Red Potion", "Use", 51, 0), row(3, "Opal", "Etc", 890, 4)];
times(3, (at) => step("a shop seen again", at ? 0.5 : 7200, { read: { ...play(MARKET), player_shop: shop("Seller D", again) }, areas: { ...BAR, ...SHOP } }));
const own = [row(0, "Opal", "Etc", 700, 12), row(1, "Blue Avenger", "Equip", 2_200_000), row(2, "Leaf", "Etc", 90, 30)];
times(3, (at) => step("the player stocks their own shop", at ? 0.5 : 600, { read: { ...play(MARKET), player_shop: shop(HERO, own.slice(0, at + 1), { own_open: false }) }, areas: { ...BAR, ...SHOP } }));
times(3, (at) => step("the player's own shop", at ? 0.5 : 0.5 * DAY, { read: { ...play(MARKET), player_shop: shop(HERO, own, { own_open: true }) }, areas: { ...BAR, ...SHOP } }));
// Later that day: 4 Opals and the piece were sold
const left = [row(0, "Opal", "Etc", 700, 8), row(1, "Blue Avenger", "Equip", 2_200_000, 0), row(2, "Leaf", "Etc", 90, 30)];
times(3, (at) => step("the player's own shop, some of it sold", at ? 0.5 : 10_800, { read: { ...play(MARKET), player_shop: shop(HERO, left, { own_open: true }) }, areas: { ...BAR, ...SHOP } }));
step("the market without a shop", 5, { read: play(MARKET), areas: BAR });

// ============================================================ a player's shop
const wares = [row(0, "Opal", "Etc", 980, 40), row(1, "Blue Avenger", "Equip", 1_900_000), row(2, "Red Potion", "Use", 51, 100), row(3, "Leaf", "Etc", 300, 9, 3), row(4, "Work Gloves", "Equip", 100_000), row(5, "Opal", "Etc", 640, 0)];
const wide = { last_row_visible: false };
times(3, () => step("a player's shop", 0.5, { read: { ...play(MARKET), player_shop: shop("Seller E", wares, wide) }, areas: { ...BAR, ...SHOP } }));
times(3, () => step("a player's shop, the mouse on a piece", 0.5, { read: { ...play(MARKET), player_shop: shop("Seller E", wares, wide), ...hovered }, areas: { ...BAR, ...SHOP, ...OVER_SHOP } }));
const covered = wares.map((one, at) => (at === 2 || at === 3 ? null : one));
const rowsUnread = [["player_shop", "row", "covered", { row: 3 }, [105, 286, 199, 36]], ["player_shop", "row", "in_view", { row: 4 }, [105, 326, 199, 36]]];
times(4, () => step("a player's shop, two rows do not read", 0.5, {
  read: { ...play(MARKET), player_shop: shop("Seller E", covered, { ...wide, covered: [null, null, true, false, null, null] }) }, areas: { ...BAR, ...SHOP }, unread: rowsUnread,
}));
const further = [row(0, "Work Gloves", "Equip", 100_000), row(1, "Opal", "Etc", 640, 0), row(2, "Garnet", "Etc", 1100, 3)];
times(2, () => step("a player's shop, scrolled", 0.5, { read: { ...play(MARKET), player_shop: shop("Seller E", further, { first_row_visible: false, scroll_position: 120 }) }, areas: { ...BAR, ...SHOP } }));
times(2, () => step("a player's shop whose seller does not read", 0.5, { read: { ...play(MARKET), player_shop: shop(null, wares, wide) }, areas: { ...BAR, ...SHOP } }));
step("the market without a shop", 0.5, { read: play(MARKET), areas: BAR });

// ============================================================ a description that does not read whole
const parts = [["descriptions", "stat", "value_unread", { box: 1, line: 2, stat: "STR" }, [310, 380, 200, 18]], ["descriptions", "requirement", "unread", { box: 1, need: "level" }, [500, 340, 24, 7]]];
times(2, () => step("a description that does not read", 0.5, { read: play(TOWN), areas: { ...BAR, descriptions: [250, 312, 700, 400, "stat unread"] }, unread: parts }));

// ============================================================ an NPC's shop
const npc = {
  stock: [["Red Potion", 50], ["Blue Potion", 200], ["Arrow for Bow", 1]].map(([name, price], at) => ({ name, price, count: null, id: null, place: [4, 126 + 40 * at, 157, 36] })).concat([null]),
  own: [["Leaf", 1, 90], ["Opal", 500, 12]].map(([name, price, count], at) => ({ name, price, count, id: null, place: [234, 126 + 40 * at, 157, 36] })),
  own_tab: "etc", buy_back: false, mesos: 120_500, covered: [null, null, null, false, null, null],
};
times(3, () => step("an NPC's shop", 0.5, { read: { ...play(TOWN), shop: npc }, areas: { ...BAR, shop: [400, 100, 461, 376] } }));

// ============================================================ a hunt with a session that is ended
const etc = { 0: thing("Leaf", 90, 4000011), 1: thing("Opal", 12), 2: { count: 3, covered: false } };
const use = { 0: thing("Red Potion", 100), 1: thing("Blue Potion", 40) };
const equip = { 0: thing("Work Gloves", null), 1: thing("Blue Avenger", null) };
const look = (tab, held) => ({ read: { ...play(HUNT), inventory: inventory(tab, held), inventory_part: "whole" }, areas: { ...BAR, ...BAG } });
step("a hunt", 0.5, { read: play(HUNT), areas: BAR, send: [click(TRACKER, "Start session")] });
for (const [tab, held] of [["equip", equip], ["use", use], ["etc", etc]]) times(3, () => step("the inventory", 0.5, look(tab, held)));
const GAINED = [
  ["exp", 120], ["item", 2, "Leaf", "Etc", 4000011], ["mesos", 1380], ["exp", 120], ["item", 1, "Red Potion", "Use", null], ["party_exp", 45], ["mesos", 912], ["exp", 240],
];
let shown = [];
const hunting = (count, scene) => times(count, (at) => {
  const [kind, amount, item = "", category = "", id = null] = GAINED[at % GAINED.length], events = [];
  if (kind === "exp" || kind === "party_exp") {
    bar = { ...bar, exp: bar.exp + amount, exp_percent: Math.round((bar.exp + amount) / 5556.71) / 1 + 0.25 };
    events.push(["exp_received", { amount }], ["exp_progress", { amount, across_gap: false }]);
  } else if (kind === "mesos") events.push(["mesos_gained", { amount }]);
  else events.push(["item_gained", { item, count: amount, id, category }]);
  shown = [line(kind, amount, item, category), ...shown.map((one) => (one ? { ...one, strength: Math.max(one.strength - 0.25, 0) } : one))].filter((one) => one.strength > 0);
  step(scene, 6, { read: { ...play(HUNT), gain_lines: shown }, areas: { ...BAR, ...GAINS }, events });
});
hunting(12, "a hunt");
bar = { level: 48, exp: 9421, exp_percent: 1.55, hp: 1540, hp_max: 1540, mp: 1290, mp_max: 1290 };
step("a level-up", 1, { read: play(HUNT), areas: BAR, events: [["level_up", { old: 47, new: 48 }], ["exp_progress", { amount: 1200, across_gap: false }]] });
step("a level-up", 0.5, { read: play(HUNT), areas: BAR });
bar = { ...bar, hp: 0, exp: 8309, exp_percent: 1.37 };
step("a death", 4, { read: play(HUNT), areas: { ...BAR, mp_text: [335, 737, 90, 12, "covered"] }, events: [["exp_progress", { amount: -1112, across_gap: false }], ["died", { exp_lost: 1112 }]] });
bar = { ...bar, hp: 1540 };
step("after the death", 3, { read: play(TOWN), areas: BAR, events: [["revived", {}]] });
step("the session is ended", 1, { read: play(TOWN), areas: BAR, send: [click(TRACKER, "End")] });
step("the session is ended", 0.5, { ...look("etc", { ...etc, 0: thing("Leaf", 94, 4000011) }) });
step("the session is ended", 0.5, { read: play(TOWN), areas: BAR, send: [click(TRACKER, "Finish")] });
step("the session is ended", 3, { read: play(TOWN), areas: BAR });

// ============================================================ the game's window is minimised
const gone = { reading: ["no_picture", "minimized", null], taken: false, over: true };
step("the game is minimised", 2, { ...gone, events: [["capture_paused", { reason: "minimized" }]] });
step("the game is minimised", 5, gone);
const set = (owner, name, value) => ({ type: "setting", owner, name, value });
step("a notice of LeafPeek's", 1, { read: play(TOWN), areas: BAR, events: [["problem", { text: "A made-up problem that LeafPeek tells the player." }]] });
step("a notice of LeafPeek's", 0.5, { read: play(TOWN), areas: BAR });
// The two limits meet, which the Market Analyzer's card says in red until they are right again
step("the player changes settings", 1, {
  read: play(TOWN), areas: BAR, events: [["problem_ended", {}]],
  send: [set("market_analyzer", "good_deal_percent", 0), set("market_analyzer", "bad_deal_percent", 0), set(TRACKER, "away_after_minutes", 3)],
});
step("the player changes settings", 1, { read: play(TOWN), areas: BAR, send: [set("market_analyzer", "good_deal_percent", -15), set("market_analyzer", "bad_deal_percent", 12)] });
step("in town", 1, { read: play(TOWN), areas: BAR, events: [["capture_resumed", { reason: "minimized" }]] });

// ============================================================ a party quest, with a party that a page hands over
const count = (held, age, more = {}) => ({ item: 4001024, count: held, age, how: "read", at_least: false, ...more });
const party = { party: { ends_in: 3600, members: [{ name: HERO, you: true, counts: [] }, { name: "Ann", you: false, counts: [count(12, 3)] }, { name: "Ben", you: false, counts: [count(5, 80, { how: "typed" })] }, { name: "Cem", you: false, counts: [] }] }, note: "" };
step("a party quest", 1, { read: play(QUEST), areas: BAR });
step("a party quest", 0.5, { read: play(QUEST), areas: BAR, hand: [["party_quester", party]] });
const dusts = { 0: thing("Leaf", 90, 4000011), 3: { count: 12, could_be: DUSTS }, 4: { count: 15, could_be: DUSTS } };
const dust = { read: { ...play(QUEST), inventory: inventory("etc", dusts), inventory_part: "whole" }, areas: { ...BAR, ...BAG } };
times(2, () => step("a party quest, the inventory is open", 0.5, dust));
const pointed = [{ name: "Glowing Dust", improved: 0, gender: null, id: 4001024, equipment: null, place: [0, 0, 224, 60], at_edge: false }];
// The description's corner is where the game puts it for the mouse on the fourth slot
times(3, () => step("a party quest, the mouse on an item", 0.5, { read: { ...dust.read, descriptions: pointed }, areas: { ...dust.areas, descriptions: [930, 156, 300, 200] } }));
times(2, () => step("a party quest, the inventory is open", 0.5, dust));
step("a party quest, a number that is not new", 90, { read: play(QUEST), areas: BAR });
step("a party quest, nothing in hand", 0.5, { read: play(QUEST), areas: BAR, send: [click("party_quester", "none 4001024")] });
step("a party quest, nothing in hand", 0.5, { read: play(QUEST), areas: BAR, hand: [["party_quester", { ...party, note: "The party's server does not answer." }]] });
step("another party quest", 0.5, { read: play(KERNING), areas: BAR, hand: [["party_quester", {}]] });
step("another party quest", 0.5, { read: play(KERNING), areas: BAR });

// ============================================================ a picture with two pixels for each of the interface, and a session that goes on to the end
const twice = (areas) => Object.fromEntries(Object.entries(areas).map(([name, [x, y, width, height, ...reason]]) => [name, [2 * x, 2 * y, 2 * width, 2 * height, ...reason]]));
const large = ({ areas, ...more }) => ({ ...more, picture: [2732, 1536], scale: 2, areas: twice(areas) });
step("a large picture", 2, large({ read: play(HUNT), areas: BAR, send: [click(TRACKER, "Start session")] }));
times(2, () => step("a large picture, the inventory", 0.5, large(look("etc", { ...etc, 0: thing("Leaf", 94, 4000011) }))));
times(2, () => step("a large picture, a player's shop", 0.5, large({ read: { ...play(MARKET), player_shop: shop("Seller E", wares, wide), ...hovered }, areas: { ...BAR, ...SHOP, ...OVER_SHOP } })));
hunting(5, "a hunt whose session still runs");
const windowOpen = { read: { ...play(HUNT), channel_window: { server: "Windia", channel: 3 } }, areas: { ...BAR, change_channel: [360, 100, 400, 300] } };
step("the window for the channels", 1, windowOpen);
step("the end", 12, { read: play(HUNT), areas: BAR, events: [["exp_progress", { amount: 240, across_gap: false }]] });
step("the end", 0.5, { read: play(HUNT), areas: BAR });

console.log(steps.map((one) => JSON.stringify(one)).join("\n"));
