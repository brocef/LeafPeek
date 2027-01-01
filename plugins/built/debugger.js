/* leafpeek-plugin
name: debugger
title: Debugger
short_title: Debugger
version: 1.0.0
kit: 1
events: [level_up, died, death_updated, revived, stint_started, stint_ended, identity_check_started, identity_check_ended, game_window_found, game_window_lost, capture_paused, capture_resumed, problem, new_item, whereabouts_changed]
reads: all  # it shows everything that LeafPeek reads
tables: [items]  # so that a name which was misread is not taken for another item
every_picture: true  # it only shows, so it is drawn from every picture, also those that nothing is counted from
on: false  # until the player turns it on: most players do not need it
groups:  # what a display can hide; the Debugger always draws all of it
  inventory: {description: "Each item in the inventory outlined, with what it is."}
  shops: {description: "Each item in an NPC shop outlined, with what it is and its price."}
  player_shops: {description: "Each row of a player's shop outlined, with its item, price and count, or why it does not read."}
  descriptions: {description: "The item description under the mouse outlined, with what was read in it, and why a part does not read."}
  gain_messages: {description: "What was read in each gain message, beside it at the bottom right."}
  read_areas: {description: "A box around every other area LeafPeek reads, with its value or why it was not read."}
  recent_events: {description: "The last things LeafPeek noticed, such as level-ups and deaths, in the Debugger's panel."}
*/
// LeafPeek's plugin debugger (plugins/debugger/). Built by `npm run build:plugins`: never change it by hand.
// e2fe30ddf123e826f555ab84c1c7000baa0cc623d7e806b73309b689db409f8f plugins/debugger/areas.ts
// 59d52032aa8c0c2f2d5133cb26c2acf4afef7c4ff4f05cc5211dcbc180a07714 plugins/debugger/between.ts
// dd947f8e6b97de7708220823953d9eec53fbfd5f51dc4994dae7ee557263c4bd plugins/debugger/geometry.ts
// f7c303e1bc391fb5d0930e7f56f5745aa88c09541be375a14b6abe72dc9cfddf plugins/debugger/index.ts
// 8246ca7e7ef4000f9176b8d72f30e7b539dba44f24f6e46acd960ad846c9000a plugins/debugger/items.ts
// ae99b5e9707f8f46991cfe28fb90523e4d4e403d4011a86d0e61152dc8c59e0d plugins/debugger/memory.ts
// 89977940c8db0288c395a06c890d1a9fc6d013f6882ca08b09e938a775e1e12b plugins/debugger/rows.ts
// 54f390419b1df997e3d6312209ed3298ad1ea39144fb03158b9228ab83ee18ac plugins/debugger/unread.ts
// 29eb7783c800797c18bd604615e2a22fcfdfe0b06d0f0e7d5178058791c15f41 plugins/debugger/words.ts
// 252ac58da1ff136840d2e96c2336553ec497cdb3950c0ecec3f638197c769c57 plugins/scripts/build.mjs
// 8c0e25596993dc735b103ea85387e8e561a6549874e20f6de73a895400ef772d tools/made-of.mjs
// 3cfb288a1205312c317bd56db87718e3855cd707b1c4712cb903fca496f66e55 plugins/tsconfig.json
// 103d822ef4f984145bc8770475671726782684864608894ea43a9ed4643fdfe7 the rest of this file
// debugger/geometry.ts
var outline = (x, y, width, height, tone) => ({
	shape: "outline",
	x,
	y,
	width,
	height,
	tone
});
/** `right`: x is the text's right end. */
var label = (x, y, text, tone, size, right = false) => ({
	shape: "label",
	x,
	y,
	text,
	tone,
	mark: "none",
	size,
	...right && { anchor: "top-right" }
});
/** A line of the panel. */
var row = (text, tone) => ({
	type: "row",
	pieces: [{ text }],
	tone,
	mark: "none",
	mono: true
});
/** A line of the panel on parts that do not read, as long as it is. LeafPeek need not say them too. */
var explaining = (text, explains) => ({
	...row(text, "bad"),
	wrap: true,
	...explains && explains.length > 0 && { explains }
});
var isOutline = (item) => "shape" in item && item.shape === "outline";
var isLabel = (item) => "shape" in item && item.shape === "label";
/**
* How wide a letter is, for the text's size, since a plugin cannot measure a text. Each width is at least that of the Mac's font at 15 pixels; Windows' font is narrower. Any other letter
* is as wide as the widest.
*/
var WIDTHS = new Map([
	[.28, " ijl|"],
	[.32, "',./:;I\\"],
	[.36, "!"],
	[.4, "()[]ft{}"],
	[.44, "r"],
	[.48, "*-"],
	[.52, "\"`"],
	[.56, "?_acsvxyz"],
	[.6, "EFJLehknou"],
	[.65, "#$+0123456789<=>Tbdgpq~"],
	[.69, "BKPRSVYZ"],
	[.72, "&ACX^"],
	[.76, "DGHNU"],
	[.8, "OQ"],
	[.84, "w"],
	[.88, "M"],
	[.92, "@m…"],
	[1, "%W"]
].flatMap(([width, letters]) => [...letters].map((letter) => [letter, width])));
/** Below 15 pixels the font is set wider, by so much a letter for each pixel. */
var SMALLER = .0065;
/** A label's two sides, for its size. */
var SIDES = .85;
/** A label's height, for its size. */
var LINE = 4 / 3;
/** At least the width of a text's label, and at most about a seventh more. */
function wide(text, size) {
	let [total, lost, many] = [
		0,
		0,
		0
	];
	for (const letter of text) {
		const width = WIDTHS.get(letter) ?? 1;
		const next = total + width;
		lost += total >= width ? total - next + width : width - next + total;
		total = next;
		many += 1;
	}
	return (total + lost + Math.max(15 - size, 0) * SMALLER * many + SIDES) * size;
}
/** Where a text is drawn at most. */
function rect(x, y, text, size, right = false) {
	const width = wide(text, size);
	return [
		right ? x - width : x,
		y,
		right ? x : x + width,
		y + size * LINE
	];
}
/** Whether a text can stand there: all of it in the picture, and over nothing that is there already. */
function free([left, top, right, bottom], end, taken) {
	if (left < 0 || top < 0 || right > end[0] + .01 || bottom > end[1] + .01) return false;
	return !taken.some((one) => left < one[2] - .01 && one[0] < right - .01 && top < one[3] - .01 && one[1] < bottom - .01);
}
var edges = ([x, y, width, height]) => [
	x,
	y,
	x + width,
	y + height
];
var edgesOf = ({ x, y, width, height }) => edges([
	x,
	y,
	width,
	height
]);
/** Where the texts among these are, over which no other may lie. */
var textsOf = (items) => items.filter(isLabel).map(({ x, y, text, size, anchor }) => rect(x, y, text, size, anchor === "top-right"));
// debugger/words.ts
/** A field, or null where the value has none: a part of a state that an older LeafPeek wrote can lack it. */
function field(value, name) {
	return value && Object.hasOwn(value, name) ? value[name] ?? null : null;
}
/** Whether there is something in it: not null, false, 0, or an empty text, list or object. */
function filled(value) {
	if (typeof value !== "object" || value === null) return Boolean(value);
	return (Array.isArray(value) ? value : Object.keys(value)).length > 0;
}
/** A text as it stands inside of a list. Of the letters that cannot be seen only these three can come: LeafPeek reads no others. */
function quoted(text) {
	const quote = text.includes("'") && !text.includes("\"") ? "\"" : "'";
	const letters = text.replace(/[\\\n\r\t]/g, (letter) => ({
		"\\": "\\\\",
		"\n": "\\n",
		"\r": "\\r",
		"	": "\\t"
	})[letter] ?? letter);
	return quote + (quote === "'" ? letters.replaceAll("'", "\\'") : letters) + quote;
}
var inside = (value) => typeof value === "string" ? quoted(value) : shown(value);
/** Any value. A number of less than 0.0001 would be written in another way than in the old texts, but the game shows two digits after the point at most. */
function shown(value) {
	if (value === null || value === void 0) return "None";
	if (typeof value === "boolean") return value ? "True" : "False";
	if (Array.isArray(value)) return `[${value.map(inside).join(", ")}]`;
	if (typeof value === "object") return `{${Object.entries(value).map(([name, one]) => `${quoted(name)}: ${inside(one)}`).join(", ")}}`;
	return String(value);
}
/** The value, or "?" where there is nothing in it. */
var either = (value) => filled(value) ? shown(value) : "?";
/** With a comma after each thousand. */
function grouped(value) {
	const text = shown(value);
	const sign = text.startsWith("-") ? "-" : "";
	const digits = text.slice(sign.length);
	return sign + [...digits].map((digit, at) => at > 0 && (digits.length - at) % 3 === 0 ? `,${digit}` : digit).join("");
}
/** With its sign. */
function signed(value) {
	const text = shown(value);
	return text.startsWith("-") ? text : `+${text}`;
}
/** With so many digits after the point. What lies exactly in the middle goes to the even digit: 0.5 is 0 and 1.5 is 2. */
function fixed(number, digits = 0) {
	const up = number.toFixed(digits);
	const [whole, rest = ""] = Math.abs(number).toFixed(digits + 30).split(".");
	const middle = /^50*$/.test(rest.slice(digits));
	const last = digits === 0 ? whole.at(-1) : rest[digits - 1];
	if (!middle || Number(last) % 2 === 1) return up;
	return `${number < 0 ? "-" : ""}${whole}${digits > 0 ? `.${rest.slice(0, digits)}` : ""}`;
}
/** A number that has a fraction in LeafPeek, also where it is whole now: JavaScript cannot tell 100.0 from 100. */
var fraction = (number) => Number.isInteger(number) ? `${String(number)}.0` : shown(number);
/** How long ago that was. */
var age = (now, readAt) => `${fixed(Math.max(now - readAt, 0))} s ago`;
/** "a", "a and b", "a, b and c". */
var listed = (words) => words.length > 1 ? `${words.slice(0, -1).join(", ")} and ${words.at(-1)}` : words.join("");
/** How many letters a text has. An emoji is one. */
function lettersIn(text) {
	let many = 0;
	for (const _ of text) many += 1;
	return many;
}
/** The first letters of a text. */
var start = (text, longest) => text.length <= longest ? text : [...text].slice(0, longest).join("");
/** The text with no more letters than that, the last of which then says that it was longer. */
var cut = (text, longest) => text.length <= longest || lettersIn(text) <= longest ? text : `${start(text, longest - 1)}…`;
// debugger/memory.ts
var isEmpty = (entry) => "empty" in entry && entry.empty === true;
var alike = (one, other) => one === other || typeof one === "object" && JSON.stringify(one) === JSON.stringify(other);
/** All of an entry but where it stands. */
var fieldsOf = (entry) => Object.entries(entry).filter(([name]) => name !== "place");
/** Whether two entries are the same where both are known: a count that the pointer hides is no difference. */
function same(one, other) {
	const [fields, then] = [fieldsOf(one), new Map(fieldsOf(other))];
	return fields.length === then.size && fields.every(([name, value]) => then.has(name) && (value === null || then.get(name) === null || alike(value, then.get(name))));
}
/** The entry with what it lacks now taken from the one remembered, or null where nothing is added. */
function complete(now, then) {
	const before = new Map(fieldsOf(then));
	const more = fieldsOf(now).filter(([name, value]) => value === null && (before.get(name) ?? null) !== null).map(([name]) => [name, before.get(name)]);
	return more.length > 0 ? {
		...now,
		...Object.fromEntries(more)
	} : null;
}
var Remembered = class Remembered {
	#helpers;
	#isItem;
	#lists = /* @__PURE__ */ new Map();
	/** It knows that the bar of a player's shop turns whole pages, and by itself when the shop is closed. */
	shop;
	/** Numbers the rows of a player's shop by their true place in it. */
	slots;
	/** `isItem`: whether an item has this name. A row of a player's shop is forgotten once the mouse shows that another item stands there. */
	constructor(helpers, isItem) {
		this.#helpers = helpers;
		this.#isItem = isItem;
		this.shop = new helpers.RememberedShop({ isItem });
		this.slots = new helpers.ShopSlots();
	}
	/** Another one that knows the same, to draw a picture with that nothing may be remembered of. */
	copy() {
		const other = new Remembered(this.#helpers, this.#isItem);
		other.#lists = new Map(this.#lists);
		other.shop = this.shop.copy();
		other.slots = this.slots.copy();
		return other;
	}
	/** Takes every state, also those without a shop. */
	follow(state) {
		this.shop.follow(state);
		this.slots.follow(state);
	}
	/**
	* The places of a list as they can be shown. The rule is that of the kit's `covered.remember`, with four of the Debugger's own, since these lists have no title and change under the cover:
	*
	* - while the tab does not read, or no item does, nothing old is drawn: the memory waits, unless the picture speaks against it;
	* - what else is in the key counts from when each was last read: one that is covered now and then reads otherwise is a change;
	* - empty places that agree do not say that the list stood still;
	* - a place in plain view that does not read never shows what was there, which is forgotten.
	*/
	keep(name, { key, places, inView, readAt, shifts }) {
		const { covered } = this.#helpers;
		let memory = this.#lists.get(name) ?? null;
		this.#lists.delete(name);
		if (memory) {
			const then = memory.key;
			if (key.some((now, at) => now !== null && (then[at] ?? null) !== null && !alike(now, then[at])) || memory.places.length !== places.length || !covered.pairs(memory.places, places).every(([now, before]) => same(now, before))) memory = null;
		}
		const noTab = key[0] === null;
		if (memory) key = key.map((now, at) => now ?? memory?.key[at] ?? null);
		const isHidden = (at) => inView[at] === true && places[at]?.entry === null;
		let kept;
		if (noTab || memory && !places.some(({ entry }) => entry !== null && !isEmpty(entry))) {
			kept = places.map(({ entry, place }) => ({
				entry,
				place,
				readAt,
				remembered: false
			}));
			if (!memory) return kept;
			memory = {
				...memory,
				key
			};
		} else {
			if (memory && covered.pairs(memory.places, places).every(([now]) => isEmpty(now))) memory = null;
			const taken = covered.remember(memory, key, places, readAt, {
				same,
				complete,
				shifts: shifts ?? null
			});
			memory = taken.memory;
			kept = taken.places.map((one, at) => isHidden(at) ? {
				...one,
				entry: null,
				readAt,
				remembered: false
			} : one);
		}
		this.#lists.set(name, {
			key: memory.key,
			places: memory.places.map((one, at) => isHidden(at) ? {
				...one,
				entry: null
			} : one)
		});
		return kept;
	}
	/** Called for a value whenever it is not drawn, so that no other shop or inventory takes what was in this one. */
	forget(value) {
		for (const name of [...this.#lists.keys()]) if (name.split(".")[0] === value) this.#lists.delete(name);
	}
};
/** A row of a player's shop as it is read, where nothing of it is remembered. */
var asRead = (entry) => ({
	entry,
	readAt: null,
	coveredSince: null,
	left: false,
	byBar: false,
	remembered: false
});
/** Whether an entry of the inventory was read: it is empty, or has a name. */
var slotReads = (slot) => Boolean(field(slot, "empty")) || Boolean(field(slot, "name"));
// debugger/items.ts
/** The inventory's slots in a row: it scrolls by whole rows. */
var COLUMNS = 5;
/** Seconds after which items are not shown. During an identity check LeafPeek keeps the last ones that it accepted. */
var OLD = 2;
/** Said of a place of a player's shop that was seen empty before. */
var PAST_THE_END = "the list ended before it when last seen";
/** Of a remembered row that can have changed, or be another shop's with the same title. */
var LEFT = ", page perhaps left since";
/** The values that are drawn as items. Descriptions are last, since they come and go with the mouse. */
var ITEMS = [
	"inventory",
	"shop",
	"player_shop",
	"descriptions"
];
var isItemValue = (name) => ITEMS.includes(name);
/** The group of each reader's area. Each kind of item has its own, also when it was not read; every other area is one of the read areas. */
var GROUPS = /* @__PURE__ */ new Map([
	["inventory", "inventory"],
	["shop", "shops"],
	["player_shop", "player_shops"],
	["descriptions", "descriptions"],
	["gain_lines", "gain_messages"]
]);
var groupOf = (reader) => GROUPS.get(reader) ?? "read_areas";
/** An outline at a place of an area, and in its corner the number. */
function framed(area, place, tone, number) {
	if (!place) return [];
	const { scale } = area;
	const [x, y] = [area.x + place[0] * scale, area.y + place[1] * scale];
	return [outline(x, y, place[2] * scale, place[3] * scale, tone), ...number === void 0 ? [] : [label(x + scale, y + scale, number, tone, 8 * scale)]];
}
var numbered = (id) => id === null ? "" : ` #${shown(id)}`;
function itemInWords(entry) {
	const count = field(entry, "count");
	return `${count === null ? "" : `${shown(count)} × `}${shown(field(entry, "name"))}${numbered(field(entry, "id"))}`;
}
function mesosOf(value) {
	const mesos = field(value, "mesos");
	return mesos === null ? "? mesos" : `${grouped(mesos)} mesos`;
}
/** What is added to a remembered entry's row: its age, and which of its fields are remembered when it is read in part now. */
function since(raw, entry, now, readAt) {
	const taken = Object.entries(entry).filter(([name, value]) => name !== "place" && value !== null && raw !== null && field(raw, name) === null).map(([name]) => name);
	return `, ${taken.length > 0 ? `${taken.join(" and ")} ` : ""}from ${age(now, readAt)}`;
}
/** What is said of something that does not read, by whether the mouse is over it, or neither can be told. */
var notRead = (covered, inView) => covered === true ? "covered" : covered === false ? inView : `${inView} or covered`;
/** `kept`: each slot as the memory gives it; null where the value was not read in the newest picture. `part`: which part of the tab is in sight, null where that does not read. */
function inventory(area, value, kept, now, part) {
	const found = [row(`inventory: ${either(field(value, "tab"))}, ${mesosOf(value)}${part === null ? "" : `, part ${shown(part)}`}`, "good")];
	for (const [at, slot] of (field(value, "slots") ?? []).entries()) {
		const number = at + 1;
		const place = field(slot, "place");
		const one = kept?.[at];
		if (one?.remembered) {
			if (!one.entry || filled(field(one.entry, "empty"))) continue;
			const old = since(slotReads(slot) ? slot : null, one.entry, now, one.readAt);
			found.push(...framed(area, place, "remembered", String(number)), row(`${String(number).padStart(3)}. ${itemInWords(one.entry)}${old}`, "remembered"));
		} else if (!filled(field(slot, "empty"))) {
			const named = filled(field(slot, "name"));
			const tone = named ? "good" : "bad";
			found.push(...framed(area, place, tone, String(number)), row(`${String(number).padStart(3)}. ${named ? itemInWords(slot) : notRead(field(slot, "covered"), "unknown")}`, tone));
		}
	}
	return found;
}
/** What a shop's value says of each of its rows: whether the mouse covers it. */
function coveredOf(value, rows) {
	const said = field(value, "covered") ?? [];
	return said.length === rows ? said : Array(rows).fill(null);
}
var rowsOf = (value) => [...field(value, "stock") ?? [], ...field(value, "own") ?? []];
/** An NPC's shop. A row that does not read has a number and no outline. `kept`: the rows of the stock and then the player's own, as `inventory` has them. */
function shop(area, value, kept, now) {
	const buyBack = field(value, "buy_back");
	const found = [row(`shop: ${buyBack === null ? "?" : buyBack ? "buy back" : "stock"} and own ${either(field(value, "own_tab"))}, ${mesosOf(value)}`, "good")];
	const rows = rowsOf(value);
	const covered = coveredOf(value, rows.length);
	for (const [at, raw] of rows.entries()) {
		const number = String(at + 1);
		const one = kept?.[at] ?? {
			entry: raw,
			place: field(raw, "place"),
			readAt: 0,
			remembered: false
		};
		if (!one.entry) {
			found.push(row(`${number.padStart(3)}. ${notRead(covered[at], "unreadable")}`, "bad"));
			continue;
		}
		const tone = one.remembered ? "remembered" : "good";
		const old = one.remembered ? since(raw, one.entry, now, one.readAt) : "";
		found.push(...framed(area, one.place, tone, number), row(`${number.padStart(3)}. ${itemInWords(one.entry)}, ${grouped(field(one.entry, "price"))} mesos${old}`, tone));
	}
	return found;
}
/** What of the list the scroll bar shows. */
function partInSight(value) {
	const [first, last, position] = [
		field(value, "first_row_visible"),
		field(value, "last_row_visible"),
		field(value, "scroll_position")
	];
	const part = first === null || last === null ? "part of the list unknown" : `${first && last ? "start and end" : first ? "start" : last ? "end" : "middle"} of the list shown`;
	return position === null ? part : `${part}, scroll bar at ${shown(position)} of 186`;
}
/**
* A player's shop. Each row's number is its slot in the shop. A row that does not read has a number here, and its outline and reason from rows.ts. The player's own shop says so, and has another
* colour. An empty slot is grey, and drawn only from a picture that read the shop.
*/
function playerShop(area, value, player, isRead, now, { shop: kept, slots }, { sameName, shopWindow }) {
	const isOwn = sameName(field(value, "seller"), player) === true;
	const own = isOwn ? "info" : "good";
	const found = [row(`${isOwn ? "your shop" : "player shop"}: ${either(field(value, "title"))} by ${either(field(value, "seller"))}, ${slots.pageText()}, ${partInSight(value)}`, own)];
	const raw = field(value, "rows") ?? [];
	const covered = coveredOf(value, raw.length);
	const rows = isRead ? kept.rows : raw.map(asRead);
	for (const at of raw.keys()) {
		const number = slots.rowText(at);
		const one = rows[at];
		if (!one?.entry) {
			found.push(row(`${number.padStart(3)}. ${notRead(covered[at], "unreadable")}${one ? "" : `; ${PAST_THE_END}`}`, "bad"));
			continue;
		}
		const { entry, remembered, readAt, left } = one;
		const tone = remembered ? "remembered" : own;
		const old = remembered && readAt !== null ? `, from ${age(now, readAt)}${left ? LEFT : ""}` : "";
		const stock = entry.sold ? "sold" : `${entry.count} left`;
		found.push(...framed(area, entry.place, tone, number), row(`${number.padStart(3)}. ${entry.name}${numbered(entry.id)}, ${entry.per_bundle} for ${grouped(entry.price)} mesos, ${stock}${old}`, tone));
	}
	if (isRead && raw.length < shopWindow.rows) {
		const empty = Array.from({ length: shopWindow.rows - raw.length }, (_, at) => raw.length + at);
		const { x, y, width, height } = shopWindow.firstRow;
		for (const at of empty) found.push(...framed(area, [
			x,
			y + at * shopWindow.pitch,
			width,
			height
		], "unknown", `${slots.rowText(at)} empty`));
		found.push(row(`${listed(empty.map((at) => slots.rowText(at)))}: empty`, "unknown"));
	}
	return found;
}
/** A stat's line, as the item details and `equipment_numbers` have it. */
function statLine(stat) {
	const added = field(stat, "added");
	return row(`     ${shown(field(stat, "name"))} ${shown(field(stat, "total"))}${filled(added) ? ` (${signed(added)})` : ""}`, "good");
}
/** Whose details these are, by their place in the list. */
var whose = (at) => at > 0 ? "worn" : "under the mouse";
function descriptions(area, value) {
	const found = [];
	for (const [at, item] of value.entries()) {
		const [gender, improved, equipment] = [
			field(item, "gender"),
			field(item, "improved"),
			field(item, "equipment")
		];
		const name = `${shown(field(item, "name"))}${filled(gender) ? ` (${shown(gender)})` : ""}${filled(improved) ? ` (+${shown(improved)})` : ""}`;
		found.push(...framed(area, field(item, "place"), "good"), row(`${whose(at)}: ${name}${numbered(field(item, "id"))}`, "good"));
		if (!equipment || !filled(equipment)) continue;
		const needs = (field(equipment, "requirements") ?? []).filter(([, amount]) => filled(amount)).map(([need, amount]) => `${need} ${shown(amount)}`).join(", ");
		const speed = field(equipment, "attack_speed");
		found.push(row(`     ${shown(field(equipment, "type"))}${filled(speed) ? `, ${shown(speed)}` : ""}, ${shown(field(equipment, "enhancements"))} enhancements left`, "good"), row(`     for ${(field(equipment, "jobs") ?? []).join(", ")}; needs ${needs || "nothing"}`, "good"), ...(field(equipment, "stats") ?? []).map(statLine));
	}
	return found;
}
/** Each entry that reads, and where it is, for the memory. */
var placesOf$1 = (entries) => entries.map((entry) => ({
	entry,
	place: field(entry, "place")
}));
/** The rows of a shop as the memory gives them, the stock's first. The two lists scroll separately. */
function keptShop(value, readAt, memory) {
	const [stock, own] = [field(value, "stock") ?? [], field(value, "own") ?? []];
	const inView = coveredOf(value, stock.length + own.length).map((covered) => covered === false);
	return [...memory.keep("shop.stock", {
		key: [field(value, "buy_back")],
		places: placesOf$1(stock),
		inView: inView.slice(0, stock.length),
		readAt
	}), ...memory.keep("shop.own", {
		key: [field(value, "own_tab"), field(value, "mesos")],
		places: placesOf$1(own),
		inView: inView.slice(stock.length),
		readAt
	})];
}
function keptInventory(value, readAt, part, memory) {
	const slots = field(value, "slots") ?? [];
	const byRows = Array.from({ length: Math.max(0, 2 * slots.length - 1) }, (_, at) => at + 1 - slots.length).filter((shift) => shift % COLUMNS === 0);
	return memory.keep("inventory", {
		key: [field(value, "tab"), part],
		places: placesOf$1(slots.map((slot) => slotReads(slot) ? slot : null)).map((one, at) => ({
			...one,
			place: field(slots[at], "place")
		})),
		inView: slots.map((slot) => field(slot, "covered") === false),
		readAt,
		shifts: byRows
	});
}
/** Whether one of `ITEMS` is drawn, and where: when it was read in the newest picture, or not long before. */
function drawn(state, name) {
	const area = field(state.areas, name);
	const found = state.values[name];
	return area && found && area.reason === "" && state.time - found.read_at < OLD ? [area, found] : null;
}
/**
* Whether a value was accepted from the newest picture, the rule that the web pages use too. `visible` says only that it was read: an EXP can be read and refused, and a level accepted without
* being read. It is what is left without a `picture_time`.
*/
var isCurrent = ({ picture_time: picture }, { read_at, visible }) => picture === null ? visible : read_at >= picture;
/** What is drawn of a whole value that was not read in the last picture: all that is known of it is remembered, each row with its age. What was not known stays red. */
function allRemembered(items, old) {
	return items.map((item) => {
		if (item.tone === "bad") return item;
		return isOutline(item) || isLabel(item) ? {
			...item,
			tone: "remembered"
		} : row(`${item.pieces.map((piece) => piece && "text" in piece ? piece.text : "").join("")}, from ${old}`, "remembered");
	});
}
function itemsOf(state, name, area, memory, helpers) {
	const { time, values } = state;
	const isRead = values[name]?.visible === true;
	const readAt = values[name]?.read_at ?? time;
	if (name === "inventory" && values.inventory) {
		const part = values.inventory_part && isCurrent(state, values.inventory_part) ? values.inventory_part.value : null;
		const { value } = values.inventory;
		return inventory(area, value, isRead ? keptInventory(value, readAt, part, memory) : null, time, part);
	}
	if (name === "shop" && values.shop) return shop(area, values.shop.value, isRead ? keptShop(values.shop.value, readAt, memory) : null, time);
	if (name === "player_shop" && values.player_shop) return playerShop(area, values.player_shop.value, values.character_name_folded?.value ?? null, isRead, time, memory, helpers);
	return values.descriptions ? descriptions(area, values.descriptions.value) : [];
}
/**
* An outline around each item, and what is known about it in the panel, each kind in its group. A place that something covers is drawn as it was read before, as remembered and with its age: in a
* player's shop as long as the shop shows its page, elsewhere while the list has surely not moved. There a value that is not drawn is forgotten.
*/
function items(state, memory, helpers) {
	memory.follow(state);
	return ITEMS.flatMap((name) => {
		const found = drawn(state, name);
		if (!found) {
			memory.forget(name);
			return [];
		}
		const [area, { visible, read_at }] = found;
		const its = itemsOf(state, name, area, memory, helpers);
		return [{
			name: groupOf(name),
			items: visible ? its : allRemembered(its, age(state.time, read_at))
		}];
	});
}
// debugger/unread.ts
/** Lines on the game for one reader. */
var MOST_LABELS = 6;
/** Outlines of one line, and of all lines. */
var MOST_OUTLINES = 60;
/** Letters of all lines, on the game and in the panel; LeafPeek takes 20,000 in a whole drawing. */
var MOST_LETTERS = 9e3;
/** Different values of one fact in one line. */
var MOST_NAMED = 6;
/** Letters of a fact, of a line's words and of a line; LeafPeek takes 500 in one text. */
var LONGEST_FACT = 40;
var LONGEST_WORDS = 360;
var LONGEST_LINE = 480;
/** Letters: a line cut to fewer says nothing. */
var SHORTEST = 24;
/** Between a box and its lines, in pixels of the interface, and where a letter stands between them. */
var GAP = 4;
/** Of a box of item details: from its last line to its end, and from its name to there where the lines do not say it. */
var FOOT = 6;
var TALLEST = 265;
/** How far such a box goes to the left of its white line, and to the right of its width. */
var SIDE = 4;
var RIM = 3;
/** LeafPeek takes no shape farther from 0, nor a larger one. */
var FARTHEST = 2e4;
/** The rows of such a box above its name, how far apart its lines are, and how wide it is, equipment's and any other. */
var ABOVE_NAME = 13;
var PITCH = 16;
var WIDTH = 224;
var WIDEST = 282;
var BOX = /* @__PURE__ */ new Map([
	["covered", "the pointer lies on the place of the name's dot: nothing reads"],
	["no_dot", "no dot is found before the name: nothing reads"],
	["gave_up", "too many places look like an item's details: none is read"],
	["normal_size", "item details are not read in a browser's picture with the game's interface at its normal size"]
]);
var NAME = /* @__PURE__ */ new Map([
	["covered", "the pointer lies on its line"],
	["no_ink", "nothing white or orange where it begins"],
	["letters_unread", "the known letters do not fit all of it"],
	["several_texts", "it reads in more than one way"],
	["no_such_item", "it reads, but LeafPeek's list has no such item"],
	["wrong_colour", "it reads, but is orange without a (+N), or white with one"],
	["end_hidden", "it reads, but something right after it may hide another word"]
]);
var STAT = /* @__PURE__ */ new Map([
	["label_unread", "label not read"],
	["no_value", "nothing white in it, so no value; label not tried"],
	["value_unread", "label read, value not"],
	["change_unread", "label and value read, what stands after them not"],
	["sum_differs", "all read, but the value is not the sum of what is in brackets"],
	["word_unread", "label read, no known word after it"]
]);
var NEEDS = /* @__PURE__ */ new Map([
	["level", "level"],
	["str", "STR"],
	["dex", "DEX"],
	["int", "INT"],
	["luk", "LUK"],
	["fame", "fame"]
]);
var ROW = /* @__PURE__ */ new Map([
	["covered", "covered"],
	["in_view", "in plain view, but not read"],
	["perhaps_covered", "not read, perhaps covered"]
]);
var SHORT_ROW = /* @__PURE__ */ new Map([
	["covered", "covered"],
	["in_view", "not read"],
	["perhaps_covered", "perhaps covered"]
]);
var CAME = /* @__PURE__ */ new Map([
	["read", "read"],
	["not_read", "not read"],
	["not_known", "fits no item, or several"]
]);
var NO_OUTLINE = "outside the picture as far as is known, or of size 0, so perhaps without an outline to see";
/** What is read of a shop's row. */
var OF_A_ROW = [
	"name",
	"price",
	"count"
];
var factOf = (one, name) => Object.hasOwn(one.facts, name) ? one.facts[name] : null;
function factWord(one, name) {
	const fact = factOf(one, name);
	return typeof fact === "string" ? fact : null;
}
function factNumber(one, name) {
	const fact = factOf(one, name);
	return typeof fact === "number" ? fact : null;
}
/** Which description a part is of: 1 is the item under the mouse. Only LeafPeek's own reader means that by its fact `box`. */
function boxOf(one) {
	const found = one.reader === "descriptions" ? factNumber(one, "box") : null;
	return found !== null && found >= 1 ? found : null;
}
/** Whether LeafPeek takes an outline there. */
var drawable = (place) => place !== null && Math.abs(place[0]) <= FARTHEST && Math.abs(place[1]) <= FARTHEST && place[2] >= 0 && place[2] <= FARTHEST && place[3] >= 0 && place[3] <= FARTHEST;
/** The smallest number, and the largest; null of none. A list can be too long to be given to Math.min at once. */
var least = (numbers) => numbers.length > 0 ? numbers.reduce((one, other) => Math.min(one, other)) : null;
var most = (numbers) => numbers.length > 0 ? numbers.reduce((one, other) => Math.max(one, other)) : null;
/** A fact that is a count or a number of a line, or null where it is anything else. */
function countOf(one, name) {
	const found = factNumber(one, name);
	return found !== null && found >= 0 && found < 1e3 ? found : null;
}
var factInWords = (fact) => typeof fact === "string" ? cut(fact, LONGEST_FACT) : String(fact);
var spaced = (name) => name.replaceAll("_", " ");
/** A part or code without words here: the part by its own name, and its facts, so that one of a newer reader or of others is told too. */
function other(parts) {
	const values = /* @__PURE__ */ new Map();
	for (const one of parts) for (const [name, value] of Object.entries(one.facts)) {
		if (name === "box" && boxOf(one) !== null) continue;
		const found = values.get(name);
		if (found) found.add(factInWords(value));
		else values.set(name, /* @__PURE__ */ new Set([factInWords(value)]));
	}
	const facts = [...values].map(([name, found]) => `${spaced(name)} ${[...found].slice(0, MOST_NAMED).join(", ")}${found.size > MOST_NAMED ? ` and ${found.size - MOST_NAMED} more` : ""}`);
	return [`${spaced(parts[0].part)} does not read${parts.length > 1 ? ` in ${parts.length} places` : ""}`, ...facts].join("; ");
}
/** The words for parts of one box that fail for one reason, and what the panel adds; null where there are none. `names`: whether they name the stats. */
function description(parts, names) {
	const [first] = parts;
	const { part, code } = first;
	const lines = countOf(first, "lines");
	const plain = (words) => words ? [words, ""] : null;
	switch (part) {
		case "box": return plain(BOX.get(code));
		case "name": return plain(NAME.has(code) ? `name: ${NAME.get(code)}` : null);
		case "stat": {
			const [words, numbers] = [STAT.get(code), parts.map((one) => countOf(one, "line"))];
			if (!words || numbers.includes(null)) return null;
			const its = parts.map((one, at) => {
				const stat = names ? factOf(one, "stat") : null;
				return `${numbers[at]}${stat === null ? "" : ` (${factInWords(stat)})`}`;
			});
			const read = countOf(first, "read");
			return [`line${its.length > 1 ? "s" : ""} ${listed(its)}${lines === null ? "" : ` of ${lines} found`}: ${words}`, lines === null || read === null ? "" : `${read} of the ${lines} read`];
		}
		case "stats":
			if (lines === null) return null;
			if (code === "no_type") return plain(`stats: none of the ${lines} lines found is the Type`);
			return plain(code === "no_last_line" ? `stats: the last of the ${lines} lines found is not Remaining Enhancements, so some can be missing` : null);
		case "requirement": {
			const needs = parts.map((one) => NEEDS.get(factWord(one, "need") ?? ""));
			return plain(code === "unread" && needs.every((need) => need !== void 0) ? `the ${listed(needs)} it needs: not read` : null);
		}
		case "jobs": return plain(code === "unread" ? "the row of its jobs: not read" : null);
		default: return null;
	}
}
/** Why a row of a player's shop does not read, and how far the reading came. */
function rowWords(one) {
	const reason = one.part === "row" ? ROW.get(one.code) : void 0;
	if (!reason) return cut(other([one]), LONGEST_WORDS);
	const came = /* @__PURE__ */ new Map();
	for (const name of OF_A_ROW) {
		const fact = factOf(one, name);
		if (fact === null) continue;
		const how = (typeof fact === "string" ? CAME.get(fact) : void 0) ?? factInWords(fact);
		came.set(how, [...came.get(how) ?? [], name]);
	}
	if (one.code === "covered" && came.size === 1 && came.get("not read")?.join() === "name,price") return "covered, nothing read";
	return came.size === 0 ? reason : `${reason}: ${[...came].map(([how, names]) => `${listed(names)} ${how}`).join(", ")}`;
}
/** Whether no outline can be seen there, as far as is known. */
var isHidden = ([left, top, right, bottom], end) => right <= 0 || bottom <= 0 || left >= end[0] || top >= end[1] || left === right && top === bottom;
/** The lines for one reader's parts, the hovered item's box first, and from the top down. `outlines`: how many places may be drawn at most. */
function said$1(unread, outlines, end) {
	const together = /* @__PURE__ */ new Map();
	for (const one of unread) {
		const box = boxOf(one) ?? 0;
		const key = `${box}\n${one.part}\n${one.code}`;
		const its = together.get(key);
		if (its) its.parts.push(one);
		else together.set(key, {
			box,
			parts: [one]
		});
	}
	const sorted = [...together.values()].map((its) => ({
		...its,
		top: least(its.parts.flatMap(({ place }) => drawable(place) ? [place[1]] : [])) ?? 0
	})).sort((one, two) => one.box - two.box || one.top - two.top);
	let room = outlines;
	return sorted.map(({ parts }) => {
		const [first] = parts;
		const own = first.reader === "descriptions" ? description(parts, true) : null;
		const words = own?.[0] ?? other(parts);
		const many = parts.filter(({ place }) => place !== null).length;
		const places = parts.flatMap(({ place }) => drawable(place) ? [edges(place)] : []).slice(0, Math.min(MOST_OUTLINES, room));
		room -= places.length;
		const adds = own?.[1] ? [own[1]] : [];
		if (places.length < many) adds.push(`${many - places.length} of its ${many} place${many > 1 ? "s" : ""} not outlined`);
		const unseen = places.filter((place) => isHidden(place, end)).length;
		if (unseen > 0) adds.push(many > 1 ? `${unseen} of its ${many} places ${NO_OUTLINE}` : `its place ${NO_OUTLINE}`);
		const short = (own && description(parts, false)?.[0]) ?? words;
		return {
			parts,
			words: cut(words, LONGEST_WORDS),
			more: adds.join("; "),
			short,
			places,
			reader: first.reader,
			code: `${first.part} ${first.code}`,
			ofBox: boxOf(first)
		};
	});
}
/** A line's letter, from 0. */
var tagOf = (number) => number < 26 ? String.fromCharCode(97 + number) : `z${number - 25}`;
var whoseIs = ({ ofBox }) => ofBox === null ? "" : ofBox === 1 ? "under the mouse, " : ofBox === 2 ? "worn, " : `box ${ofBox}, `;
/** A line with all that is known, for the panel. */
var inPanel = (number, line) => cut(`${tagOf(number)}. ${whoseIs(line)}${line.words}${line.more ? ` (${line.more})` : ""} [${line.reader} ${line.code}]`, LONGEST_LINE);
/** The first of these lines that have no more letters than that, on the game and in the panel together, each as the panel has it; and how many letters are left. */
function within(lines, letters) {
	const rows = [];
	let left = letters;
	for (const line of lines) {
		const text = inPanel(rows.length, line);
		const after = left - 2 * lettersIn(text);
		if (after < 0) break;
		left = after;
		rows.push(text);
	}
	return [rows, left];
}
/** How far the picture goes at least to the right and down: a plugin is not told its size, but every area lies in it. Without an area nothing is known of it. */
function pictureEnd(state) {
	const areas = Object.values(state.areas);
	return [most(areas.map(({ x, width }) => x + width)) ?? FARTHEST, most(areas.map(({ y, height }) => y + height)) ?? FARTHEST];
}
/**
* Where the open item details lie, the hovered item's box first. Where its stats do not read, a line of them that has its place tells where the box ends, and without one it is taken at its tallest. A box of
* which nothing reads is known by its own part.
*/
function openDetails(state) {
	const [area, end, numbers] = [
		field(state.areas, "descriptions"),
		pictureEnd(state),
		state.values.equipment_numbers
	];
	const its = state.unread.flatMap((one) => one.reader === "descriptions" && drawable(one.place) ? [{
		one,
		place: one.place,
		box: boxOf(one)
	}] : []);
	if (!area || !numbers?.visible) {
		const scale = area?.scale ?? state.scale;
		return its.filter(({ one }) => one.part === "box").map(({ place: [x, y, width, height] }) => [
			x,
			y,
			x + width,
			Math.min(y + TALLEST * scale, Math.max(end[1], y + height))
		]);
	}
	const { scale } = area;
	/** Where the stats of this box end, by the last of its lines that has its place. */
	const endsAt = (box) => its.flatMap(({ one, place, box: of }) => {
		const [lines, line] = of === box ? [countOf(one, "lines"), countOf(one, "line")] : [null, null];
		return lines === null || line === null ? [] : [place[1] + (lines - line + 1) * PITCH * scale];
	}).at(-1);
	const isEquipment = (box) => its.some(({ one, box: of }) => one.part !== "name" && of === box);
	const entries = numbers.value.filter((one) => field(one, "place") !== null);
	return entries.map((one, at) => {
		const [[x, y, width, height], hasStats, box] = [
			one.place,
			field(one, "stats") !== null,
			at + 1
		];
		const [left, top] = [area.x + x * scale, area.y + y * scale];
		const foot = hasStats ? top + height * scale : endsAt(box) ?? top + 259 * scale;
		const narrowest = hasStats || entries.length > 1 || isEquipment(box) ? WIDTH : WIDEST;
		return [
			left,
			top,
			Math.max(Math.min(left + Math.max(width, narrowest) * scale, end[0]), left),
			Math.max(Math.min(foot + FOOT * scale, end[1]), top)
		];
	});
}
/** The open item details with their margins, over which no line may lie. */
var withMargins = (around, unit) => around.map(([left, top, right, bottom]) => [
	left - SIDE * unit,
	top - ABOVE_NAME * unit,
	right + RIM * unit,
	bottom
]);
/** At which height each text stands: from the top down, each below the one before, and up again where they go past the picture's end. */
function levelsOf(wanted, count, step, lowest) {
	const order = [...wanted.keys()].sort((one, two) => wanted[one] - wanted[two]);
	const levels = Array(count);
	for (let at = wanted.length; at < count; at += 1) order.push(at);
	let low = 0;
	for (const at of order) {
		if (at < wanted.length) low = Math.max(wanted[at], low);
		levels[at] = low;
		low += step;
	}
	let high = lowest;
	for (const at of order.reverse()) {
		levels[at] = Math.min(levels[at], high);
		high = levels[at] - step;
	}
	return levels;
}
/**
* The text cut to that width, or whole where less than SHORTEST letters of it would be left. Of two that are cut the longer one is the wider one, so half of what is left is ruled out with each try; the whole text can be
* narrower than both, where "…" is wider than what it stands for.
*/
function fitting(text, size, room) {
	let [low, high] = [SHORTEST, lettersIn(text) - 1];
	if (high < low || wide(text, size) <= room || wide(cut(text, low), size) > room) return text;
	while (low < high) {
		const middle = Math.ceil((low + high) / 2);
		if (wide(cut(text, middle), size) <= room) low = middle;
		else high = middle - 1;
	}
	return cut(text, low);
}
/**
* The best place in which the texts fit: right of all that they are about, level with it, then left, then as a list below or above. On each side the whole texts come before the short ones, and at last the
* list is cut to the picture's width: a line without room gives way to its one of `cuttable`.
*/
function placeFor({ full, plain, cuttable, wanted }, every, aboutBoxes, unit, size, end, fits) {
	const inside = (value, farthest) => Math.min(Math.max(value, 0), farthest);
	const [left, right, bottom] = [
		inside(every[0], end[0]),
		inside(every[2], end[0]),
		inside(every[3], end[1])
	];
	const top = inside(every[1], end[1]) - (aboutBoxes ? ABOVE_NAME * unit : 0);
	const step = size * LINE + unit;
	const levels = levelsOf(wanted, full.length, step, end[1] - size * LINE);
	for (const [side, x] of [["right", right + 18 * unit], ["left", left - GAP * unit]]) for (const texts of [full, plain]) {
		const column = texts.map((text, at) => [
			x,
			levels[at],
			text
		]);
		if (fits(side, column)) return [side, column];
	}
	const asList = (texts) => {
		const widest = most(texts.map((text) => wide(text, size))) ?? 0;
		const x = Math.max(0, Math.min(left, end[0] - widest));
		for (const first of [bottom + GAP * unit, top - GAP * unit - full.length * step]) {
			const column = texts.map((text, at) => [
				x,
				first + at * step,
				text
			]);
			if (fits("list", column)) return ["list", column];
		}
		return null;
	};
	return asList(full) ?? asList(plain) ?? asList(plain.map((text, at) => wide(text, size) <= end[0] ? text : fitting(cuttable[at], size, end[0])));
}
/** A part's letter, at its height: right of its box, else right of the part, else left of the box, smaller where it must be. null without room: the outline stands alone then. */
function letterFor(text, place, own, unit, end, taken) {
	const spots = [
		[own[2] + unit, false],
		[place[2] + unit, false],
		[own[0] - unit, true],
		[place[0] - unit, true]
	];
	for (const size of [8 * unit, 6 * unit]) {
		const y = Math.max(0, Math.min(place[1], end[1] - size * LINE));
		const spot = spots.find(([x, right]) => free(rect(x, y, text, size, right), end, taken));
		if (spot) return label(spot[0], y, text, "bad", size, spot[1]);
	}
	return null;
}
/**
* The lines of one reader on the game: an outline at each place, and the words beside `around`, the boxes they are about. They lie over none of `others`, nor, like the letters, over the texts at `taken`.
* Where there is no room for the words, each part has its letter, and the panel says the rest.
*/
function beside(lines, around, state, others, taken) {
	const unit = state.scale;
	const [size, end] = [10 * unit * state.text_size, pictureEnd(state)];
	const placed = lines.map((line, number) => ({
		line,
		tag: tagOf(number)
	})).filter(({ line }) => line.places.length > 0);
	const found = placed.flatMap(({ line }) => line.places.map(([left, top, right, bottom]) => outline(left, top, right - left, bottom - top, "bad")));
	if (placed.length === 0) return found;
	const all = [...around, ...placed.flatMap(({ line }) => line.places)];
	const every = [
		least(all.map((one) => one[0])) ?? 0,
		least(all.map((one) => one[1])) ?? 0,
		most(all.map((one) => one[2])) ?? 0,
		most(all.map((one) => one[3])) ?? 0
	];
	const shown = placed.length <= MOST_LABELS ? placed : placed.slice(0, 5);
	const areSeveral = around.length > 1 || placed.some(({ line }) => line.ofBox !== placed[0].line.ofBox);
	const textsWith = (words) => [...shown.map(({ line, tag }) => `${tag}. ${areSeveral ? whoseIs(line) : ""}${words(line)}`), ...shown.length < placed.length ? [`${placed.length - shown.length} more in the Debugger's panel`] : []];
	const texts = {
		full: textsWith(({ words, code }) => `${words} [${code}]`),
		plain: textsWith(({ words }) => words),
		cuttable: textsWith(({ short }) => short),
		wanted: shown.map(({ line: { places: [place] } }) => (place[1] + place[3] - size * LINE) / 2)
	};
	const blocked = [
		...others,
		...taken,
		...withMargins(around, unit)
	];
	const fits = (side, column) => column.every(([x, y, text]) => free(rect(x, y, text, size, side === "left"), end, blocked));
	const [side, column] = placeFor(texts, every, around.length > 0, unit, size, end, fits) ?? ["list", []];
	const words = column.map(([x, y, text]) => label(x, y, text, "bad", size, side === "left"));
	found.push(...words);
	const filled = [...taken, ...textsOf(words)];
	for (const [at, { line, tag }] of placed.entries()) {
		const own = around[(line.ofBox ?? 1) - 1] ?? line.places[0];
		const isBeside = side === "right" && own[2] >= every[2] - 1 || side === "left" && own[0] <= every[0] + 1;
		const isLevel = at < shown.length && column.length > 0 && Math.abs(column[at][1] - texts.wanted[at]) <= unit;
		if (line.places.length <= 1 && isBeside && isLevel) continue;
		for (const place of line.places) {
			const letter = letterFor(tag, place, own, unit, end, filled);
			if (letter) {
				filled.push(...textsOf([letter]));
				found.push(letter);
			}
		}
	}
	return found;
}
/** Whether the place can be past the list's end: it was empty when last seen, and nothing reads there now. An empty place in plain view is no unread row. */
var isPerhapsEmpty = ({ one, past }) => past !== null && one.code !== "in_view" && !OF_A_ROW.some((name) => ["read", "not_known"].includes(factWord(one, name) ?? ""));
/** A row's line, whole and ever shorter, each with the reason. Where nothing says that an item is at a place that was empty, each says so. */
function formsOf(shopRow) {
	const { number, one, words: why, since, past } = shopRow;
	const words = `${number}. ${why}${past === null ? "" : `; ${past}`}`;
	if (isPerhapsEmpty(shopRow)) return [
		cut(`${words} [row ${one.code}]`, LONGEST_LINE),
		cut(words, LONGEST_LINE),
		`${number}. perhaps past the list's end`
	];
	const long = since === null ? words : `${words}; ${since}`;
	const failed = OF_A_ROW.flatMap((name) => {
		const how = factWord(one, name);
		return how === "not_read" || how === "not_known" ? [`${name} ${CAME.get(how)}`] : [];
	});
	const reason = ROW.get(one.code);
	const shorter = reason && why.startsWith(reason) && failed.length > 0 ? `${number}. ${SHORT_ROW.get(one.code)}: ${failed.join(", ")}` : null;
	const forms = [
		`${cut(long, LONGEST_WORDS)} [row ${one.code}]`,
		long,
		words,
		...shorter !== null && lettersIn(shorter) < lettersIn(words) ? [shorter] : []
	];
	return [...new Set(forms.map((text) => cut(text, LONGEST_LINE)))];
}
var shortest = (shopRow) => `${shopRow.number}. ${isPerhapsEmpty(shopRow) ? "no item?" : SHORT_ROW.get(shopRow.one.code) ?? "not read"}`;
/** The first of these that there is. */
function firstOf(all, find) {
	for (const one of all) {
		const found = find(one);
		if (found !== null) return found;
	}
	return null;
}
/**
* The words of the rows of a shop, each level with its row and over nothing of `others`: left of the shop's window, since the item details open on the right, else right of it. A line is shortened before it
* changes sides, as long as it keeps its reason. Then comes the short word alone, and at last the row's number, which a remembered row has already.
*/
function rowsBeside(rows, window, state, others) {
	const unit = state.scale;
	const [size, end] = [10 * unit * state.text_size, pictureEnd(state)];
	const [height, small] = [size * LINE, 8 * unit];
	const sides = [[window[0] - GAP * unit, true], [window[2] + GAP * unit, false]];
	return rows.flatMap((shopRow) => {
		const { place, tone } = shopRow;
		const [, top, , bottom] = place;
		const middle = (top + bottom - height) / 2;
		const levels = height < bottom - top ? [
			middle,
			top,
			bottom - height
		] : [middle];
		const near = others.filter((one) => one[1] < Math.max(bottom, middle + height) && one[3] > Math.min(top, middle));
		const standing = (text, [x, right], y, large, taken) => free(rect(x, y, text, large, right), end, taken) ? label(x, y, text, tone, large, right) : null;
		const level = (text, side) => firstOf(levels, (y) => standing(text, side, y, size, near));
		const numberAlone = () => {
			if (shopRow.since !== null) return null;
			const y = Math.max(0, Math.min(top + unit, end[1] - small * LINE));
			return firstOf([
				[place[0] - unit, true],
				...sides,
				[place[2] + unit, false]
			], (spot) => standing(shopRow.number, spot, y, small, others));
		};
		const forms = formsOf(shopRow);
		const found = firstOf(sides, (side) => firstOf(forms, (text) => level(text, side))) ?? firstOf(sides, (side) => level(shortest(shopRow), side)) ?? numberAlone();
		return found ? [found] : [];
	});
}
// debugger/areas.ts
/** Readers whose area is another's, already outlined and labelled: not drawn again. The folded name is shown by the name's label. */
var SAME_PLACE = /* @__PURE__ */ new Set([
	"name_folded_text",
	"inventory_part",
	"dragged_item"
]);
/** The name is below the job in the game, so both are printed above the job. */
var LABELS = new Map(Object.entries({
	level_badge: {
		values: ["level"],
		text: shown
	},
	name_text: {
		values: ["character_name"],
		fixed: 14,
		text: shown
	},
	job_text: {
		values: ["job"],
		lines: 2,
		text: shown
	},
	hp_text: {
		values: ["hp", "hp_max"],
		text: (hp, most) => `${shown(hp)}/${shown(most)}`
	},
	mp_text: {
		values: ["mp", "mp_max"],
		text: (mp, most) => `${shown(mp)}/${shown(most)}`
	},
	exp_text: {
		values: ["exp", "exp_percent"],
		text: (exp, percent) => `${shown(exp)} ${fraction(percent)}%`
	},
	change_channel: {
		values: ["channel_window"],
		text: (found) => `channel ${shown(field(found, "channel"))}`
	},
	minimap: {
		values: ["map"],
		fixed: -80,
		lines: 0,
		text: (map) => `${shown(field(map, "street"))}: ${shown(field(map, "name"))}${filled(field(map, "id")) ? ` #${shown(field(map, "id"))}` : ""}`
	}
}));
/** Whether a label of this state says this value. */
var isLabelled = (state, value) => Object.keys(state.areas).some((reader) => (LABELS.get(reader)?.values)?.includes(value));
/** What the area's values say, and how old the oldest of them is; null where one was never read, or the area has no label. */
function said(state, { values, text }) {
	const found = values.map((name) => state.values[name]).filter((one) => one !== void 0);
	if (found.length < values.length) return null;
	return {
		words: text(...found.map(({ value }) => value)),
		readAt: Math.min(...found.map(({ read_at }) => read_at)),
		isCurrent: found.every((one) => isCurrent(state, one))
	};
}
/** The gain messages, each beside its line in the game. */
function gains(state, area) {
	return (state.values.gain_lines?.value ?? []).flatMap((line, at) => {
		if (!line || !filled(line)) return [];
		const item = field(line, "item");
		const size = Math.min(10 * state.text_size, 11) * area.scale;
		return [label(area.x - 4, area.y + area.height - (12 + 14 * at) * area.scale, `${shown(field(line, "kind"))} ${shown(field(line, "amount"))}${filled(item) ? ` ${shown(item)}` : ""}`, "good", size, true)];
	});
}
/**
* One area's box and label. The label is the value that LeafPeek accepted last: when its area is not read now, or a value of it was not accepted from the newest picture, it is remembered and has
* its age, and the reason where there is one. The box keeps its colour, which says whether the area was read now.
*/
function areaBox(state, name, area) {
	const { x, y, width, height, reason, scale } = area;
	const its = LABELS.get(name);
	const known = its && said(state, its);
	const above = (text, tone) => label(x, y - ((its?.fixed ?? 0) + 14 * (its?.lines ?? 1) * state.text_size) * scale, text, tone, 10 * state.text_size * scale);
	const box = outline(x, y, width, height, reason === "" ? "good" : "bad");
	if (known) {
		const old = `${known.words}, ${age(state.time, known.readAt)}`;
		return [box, reason !== "" ? above(`${old} (${reason})`, "remembered") : known.isCurrent ? above(known.words, "good") : above(old, "remembered")];
	}
	if (reason !== "") return [box, above(reason, "bad")];
	return name === "gain_lines" ? [box, ...gains(state, area)] : [box];
}
/** A box around each area that is read, and what was read there. */
function boxes(state) {
	const named = new Set(state.unread.filter(({ reader, place }) => isItemValue(reader) && drawable(place)).map(({ reader }) => reader));
	const isOwn = ([name, { reason }]) => reason !== "not_needed" && !(isItemValue(name) && reason === "") && !SAME_PLACE.has(name) && !named.has(name);
	return Object.entries(state.areas).filter(isOwn).map(([name, area]) => ({
		name: groupOf(name),
		items: areaBox(state, name, area)
	}));
}
/** The stats and slots of equipment that `descriptions` gives without them, since a name or a word did not read. Only what was read in the newest picture. */
function numbers(state) {
	const { descriptions, equipment_numbers: numbers } = state.values;
	if (!numbers?.visible || !isCurrent(state, numbers)) return [];
	const told = descriptions?.visible && isCurrent(state, descriptions) ? descriptions.value : [];
	return numbers.value.flatMap((item, at) => {
		const stats = field(item, "stats");
		if (!stats || filled(field(told[at], "equipment"))) return [];
		return [row(`${whose(at)}: ${field(item, "name") || "name not read"}, ${field(item, "type") || "Type not read"}, ${shown(field(item, "enhancements"))} enhancements left`, "good"), ...stats.map(statLine)];
	});
}
// debugger/between.ts
/** The value whose items are drawn in this group. */
var VALUES = /* @__PURE__ */ new Map([
	["inventory", "inventory"],
	["shops", "shop"],
	["player_shops", "player_shop"],
	["descriptions", "descriptions"]
]);
/** Seconds that pictures between show a value at most while no look reads it, counted from the look whose value they replaced first. LeafPeek itself has the same for what it shows. */
var LASTS = 1;
var readingsOf = (state) => state.values;
var readingOf = (state, name) => readingsOf(state)[name];
var withReadings = (state, change) => Object.fromEntries(Object.entries(readingsOf(state)).map(([name, one]) => [name, change(name, one)]));
/** Whether the look showed this value, read or not. */
var wasShown = (look, name) => isItemValue(name) ? drawn(look, name) !== null : isLabelled(look, name);
/** Notes the values that this picture between shows newer than the look before it. */
function noteReplaced(replaced, look, now) {
	const taken = look.picture_time;
	if (taken === null) return;
	for (const [name, newer] of Object.entries(readingsOf(now))) {
		const own = readingOf(look, name);
		if (own && newer.read_at > own.read_at && !replaced.has(name)) replaced.set(name, taken);
	}
}
/**
* The look with the values over it that it did not read and `newest`, the picture drawn before it, still showed; null where there are none. LeafPeek tells of the look first and of what is shown right
* after it, so without this an older number would stand there for a moment.
*/
function laidOver(look, newest, replaced) {
	const taken = look.picture_time;
	if (taken === null) return null;
	let isAny = false;
	const values = withReadings(look, (name, own) => {
		const [newer, since] = [readingOf(newest, name), replaced.get(name)];
		if (own.visible || own.value === null || !newer || newer.read_at <= own.read_at || since === void 0 || taken - since >= LASTS) return own;
		isAny = true;
		return {
			...newer,
			visible: false
		};
	});
	return isAny ? {
		...look,
		values
	} : null;
}
var bits = /* @__PURE__ */ new DataView(/* @__PURE__ */ new ArrayBuffer(8));
/** The next smaller number. */
function justBefore(number) {
	if (number === 0) return -Number.MIN_VALUE;
	bits.setFloat64(0, number);
	bits.setBigUint64(0, bits.getBigUint64(0) + (number > 0 ? -1n : 1n));
	return bits.getFloat64(0);
}
/**
* The state with what the newest picture read and where, but with the look's word on what reads and how old it is. What the look did not have is as the newest picture has it, if it read there.
*/
function withTheLooksMarks(now, look) {
	const taken = now.picture_time ?? now.time;
	const values = withReadings(now, (name, found) => {
		const then = readingOf(look, name);
		if (!then || !wasShown(look, name)) return found;
		const { visible } = then;
		return {
			value: found.value,
			visible,
			read_at: isCurrent(look, then) ? Math.max(found.read_at, taken) : Math.min(Math.max(found.read_at, then.read_at), justBefore(taken))
		};
	});
	const areas = {};
	for (const [name, area] of Object.entries(now.areas)) {
		const then = Object.hasOwn(look.areas, name) ? look.areas[name] : null;
		if (then) areas[name] = {
			...area,
			reason: then.reason
		};
		else if (area.reason === "") areas[name] = area;
	}
	for (const [name, then] of Object.entries(look.areas)) if (then.reason !== "" && !Object.hasOwn(now.areas, name)) areas[name] = then;
	return {
		...now,
		values,
		areas,
		unread: look.unread,
		picture_time: taken,
		new_picture_time: taken
	};
}
/** Whether both can be the same slot or row. An outline without a number can be any. */
var isSame = (one, other) => one.at !== null && one.at === other.at && (one.number === other.number || one.number === null || other.number === null);
var isMark = ({ tone }) => tone === "bad" || tone === "remembered";
var isShape = (item) => isOutline(item) || isLabel(item);
/** The shapes of a group, each outline with the number that was written into it. */
function placesOf({ items: its }, area) {
	const { x: left, y: top, scale } = area ?? {
		x: 0,
		y: 0,
		scale: 1
	};
	const found = [];
	/** The outline that came right before. */
	let last = null;
	for (const shape of its.filter(isShape)) {
		if (isOutline(shape)) {
			found.push({
				shapes: [shape],
				at: `${Math.round((shape.x - left) / scale)} ${Math.round((shape.y - top) / scale)}`,
				number: null,
				isMark: isMark(shape)
			});
			last = shape;
			continue;
		}
		const around = found.at(-1);
		if (last && around && !shape.anchor && Math.abs(shape.x - last.x - scale) < 1e-6 && Math.abs(shape.y - last.y - scale) < 1e-6) {
			around.number = shape.text.split(" ")[0];
			around.shapes.push(shape);
		} else found.push({
			shapes: [shape],
			at: null,
			number: null,
			isMark: isMark(shape)
		});
		last = null;
	}
	return found;
}
/** The shapes moved as far as the area went since the look. */
function moved(shapes, from, to) {
	const [right, down] = from && to ? [to.x - from.x, to.y - from.y] : [0, 0];
	return right === 0 && down === 0 ? shapes : shapes.map((shape) => ({
		...shape,
		x: shape.x + right,
		y: shape.y + down
	}));
}
/** Everything to draw from a picture between. `memory`: a copy, which nobody uses again. */
function drawnBetween(now, look, memory, helpers) {
	const state = withTheLooksMarks(now, look.state);
	const read = items(state, memory, helpers);
	const areaOf = (of, group) => {
		const name = VALUES.get(group);
		return name !== void 0 && Object.hasOwn(of.areas, name) ? of.areas[name] : null;
	};
	const kept = look.drawn.map((group) => {
		const { name } = group;
		const [from, to] = [areaOf(look.state, name), areaOf(state, name)];
		const its = read.filter((other) => other.name === name);
		const newest = its.flatMap((other) => placesOf(other, to));
		const staysUnread = (name === "shops" || name === "player_shops") && its.length > 0;
		const stays = (one) => {
			if (one.isMark) return !newest.some((other) => !other.isMark && other.at !== null && other.at === one.at && !isSame(other, one));
			return newest.some((other) => other.isMark && isSame(other, one)) || staysUnread && !newest.some((other) => other.at === one.at);
		};
		return {
			name,
			items: [...moved(placesOf(group, from).filter(stays).flatMap(({ shapes }) => shapes), from, to), ...group.items.filter((item) => !isShape(item))]
		};
	});
	const newer = read.map((group) => {
		const marks = look.drawn.filter(({ name }) => name === group.name).flatMap((other) => placesOf(other, areaOf(look.state, group.name))).filter((one) => one.isMark);
		return {
			name: group.name,
			items: placesOf(group, areaOf(state, group.name)).filter((one) => !one.isMark && !marks.some((mark) => isSame(mark, one))).flatMap(({ shapes }) => shapes)
		};
	});
	return [
		...boxes(state),
		...kept,
		...newer
	];
}
// debugger/rows.ts
/** The row, from 0, and its place, if this is a row of the player's shop that can be drawn. Anything else that its reader says is told as the parts of other readers are. */
function aRow(one, rows) {
	if (one.reader !== "player_shop" || one.part !== "row" || !drawable(one.place)) return null;
	const row = (factNumber(one, "row") ?? 0) - 1;
	return row >= 0 && row < rows ? {
		row,
		place: edges(one.place)
	} : null;
}
/** How old each row of the player's shop is that is drawn though it does not read now; null for the others. */
function shownSince(state, memory) {
	const found = drawn(state, "player_shop")?.[1];
	if (!found) return [];
	if (!found.visible) return (field(found.value, "rows") ?? []).map((row) => row ? `from ${age(state.time, found.read_at)}` : null);
	return memory.shop.rows.map(({ remembered, readAt, left }) => remembered && readAt !== null ? `from ${age(state.time, readAt)}${left ? LEFT : ""}` : null);
}
/** In the panel one line for all rows with the same reason. */
function together({ words, code, numbers, old, parts }) {
	const ages = [...old].map(([how, of]) => `; ${of.join("\n") === numbers.join("\n") ? "" : `${listed(of)} `}${how}`).join("");
	return explaining(`row${numbers.length > 1 ? "s" : ""} ${listed(numbers)}: ${words}${ages} [player_shop row ${code}]`, parts);
}
/**
* Why each row of the player's shop that does not read does not: on the game a line for each row. A row that is remembered keeps its violet outline, and its line says how old it is. `taken`: where other texts
* are, over which these may not lie.
*/
function unreadRows(state, memory, taken, { shopWindow }) {
	const since = shownSince(state, memory);
	const places = drawn(state, "player_shop")?.[1].visible ? Math.min(memory.shop.rows.length, shopWindow.rows) : shopWindow.rows;
	const [found, lines, all] = [
		[],
		[],
		/* @__PURE__ */ new Map()
	];
	for (const one of state.unread) {
		const its = aRow(one, shopWindow.rows);
		if (!its) continue;
		const { row, place } = its;
		const [number, words, how, past] = [
			memory.slots.rowText(row),
			rowWords(one),
			since[row] ?? null,
			row >= places ? PAST_THE_END : null
		];
		const whole = past === null ? words : `${words}; ${past}`;
		const key = `${one.code}\n${whole}`;
		const alike = all.get(key) ?? {
			words: whole,
			code: one.code,
			numbers: [],
			old: /* @__PURE__ */ new Map(),
			parts: []
		};
		all.set(key, alike);
		alike.numbers.push(number);
		alike.parts.push(one);
		if (how !== null) alike.old.set(how, [...alike.old.get(how) ?? [], number]);
		else found.push(outline(place[0], place[1], place[2] - place[0], place[3] - place[1], "bad"));
		lines.push({
			place,
			number,
			one,
			words,
			tone: how === null ? "bad" : "remembered",
			since: how,
			past
		});
	}
	if (lines.length === 0) return found;
	const area = field(state.areas, "player_shop");
	const others = [...withMargins(openDetails(state), state.scale), ...taken];
	return [
		...found,
		...rowsBeside(lines, area ? edgesOf(area) : lines[0].place, state, others),
		...[...all.values()].map(together)
	];
}
/** Why each other part does not read, each reader's in its group: LeafPeek's own item details first, and the others as far as there is room. `taken`: where other texts are, over which no line may lie. */
function unreadParts(state, taken, { shopWindow }) {
	const readers = /* @__PURE__ */ new Map();
	for (const one of state.unread) {
		if (aRow(one, shopWindow.rows)) continue;
		const its = readers.get(one.reader);
		if (its) its.push(one);
		else readers.set(one.reader, [one]);
	}
	const sorted = [...readers].sort(([one], [other]) => Number(one !== "descriptions") - Number(other !== "descriptions"));
	const [around, end] = [openDetails(state), pictureEnd(state)];
	const [others, texts] = [withMargins(around, state.scale), [...taken]];
	let [letters, outlines] = [MOST_LETTERS, 400];
	const found = [];
	/** How many parts of each group have no room. */
	const left = /* @__PURE__ */ new Map();
	for (const [reader, its] of sorted) {
		const [every, name] = [said$1(its, outlines, end), groupOf(reader)];
		let rows;
		[rows, letters] = within(every, letters);
		const [lines, rest] = [every.slice(0, rows.length), every.slice(rows.length)];
		for (const { places } of lines) outlines -= places.length;
		if (rest.length > 0) left.set(name, rest.reduce((many, { parts }) => many + parts.length, left.get(name) ?? 0));
		if (lines.length === 0) continue;
		const shapes = beside(lines, reader === "descriptions" ? around : [], state, others, texts);
		texts.push(...textsOf(shapes));
		found.push({
			name,
			items: [...shapes, ...rows.map((text, at) => explaining(text, lines[at].parts))]
		});
	}
	return [...found, ...[...left].map(([name, many]) => ({
		name,
		items: [explaining(`${many} more parts do not read: too many to show`, [])]
	}))];
}
/**
* The items with the lines of the shop's rows that do not read, and the lines of all other parts that do not. The Debugger's own texts have their fixed places, so they come first; then the lines of the other
* parts, clear of them; then those of the rows, clear of both. `taken`: where still other texts are.
*/
function placed(state, memory, taken, helpers) {
	const found = items(state, memory, helpers);
	if (state.unread.length === 0) return [found, []];
	const texts = [...taken, ...found.flatMap((group) => textsOf(group.items))];
	const others = unreadParts(state, texts, helpers);
	const rows = unreadRows(state, memory, [...texts, ...others.flatMap((group) => textsOf(group.items))], helpers);
	if (rows.length > 0) {
		const at = found.map(({ name }) => name).lastIndexOf("player_shops");
		found.splice(at < 0 ? found.length : at + 1, 0, {
			name: "player_shops",
			items: rows
		});
	}
	return [found, others];
}
// debugger/index.ts
/** The group of the last events. */
var RECENT = "recent_events";
/** How many of the last events are shown, and how many letters of each. */
var EVENTS = 5;
var LONGEST = 60;
/** The events that are told with all their data. `whereabouts_changed` is told in words. */
var KINDS = [
	"level_up",
	"died",
	"death_updated",
	"revived",
	"stint_started",
	"stint_ended",
	"identity_check_started",
	"identity_check_ended",
	"game_window_found",
	"game_window_lost",
	"capture_paused",
	"capture_resumed",
	"problem",
	"new_item"
];
/** An event's kind and data. What is unknown, no, or 0 is left out. */
function told({ kind, data }) {
	const inWords = (value) => typeof value === "number" && (kind === "capture_resumed" || !Number.isInteger(value)) ? fixed(value, 1) : shown(value);
	return `${kind}  ${Object.entries(data).filter(([, value]) => value !== null && value !== false && value !== 0).map(([name, value]) => `${name} ${inWords(value)}`).join(", ")}`;
}
var plugin = (leafpeek) => {
	const { helpers, items } = leafpeek;
	/** The last events, oldest first, each with its time and its words. */
	const last = [];
	const memory = new Remembered(helpers, (name) => items.allNamed(name).length > 0);
	/** The world that the last event `whereabouts_changed` named. */
	let world = null;
	/** The last look, for the pictures between it and the next. */
	let look = null;
	/** What the last message showed, a look or not. */
	let newest = null;
	/** The values that pictures between had newer than the looks, each with the time of the look whose value it replaced first. */
	const replaced = /* @__PURE__ */ new Map();
	const note = (time, words) => {
		last.push([time, words]);
		if (last.length > EVENTS) last.shift();
	};
	for (const kind of KINDS) leafpeek.on(kind, (event) => note(event.time, told(event)));
	leafpeek.on("whereabouts_changed", ({ time, data }) => {
		note(time, helpers.whereaboutsInWords(data, world));
		world = data.server ?? null;
	});
	/** The last events, newest first. Gains are not among them, since they are shown where the game writes them. */
	const noticed = (now) => ({
		name: RECENT,
		items: last.map(([time, words]) => row(start(`${fixed(Math.max(now - time, 0)).padStart(4)} s ago  ${words}`, LONGEST), "good")).reverse()
	});
	/** All that is drawn from a look: the boxes around the areas, and the rest. What is remembered goes by it. */
	const looked = (state) => {
		const around = boxes(state);
		const [found, others] = placed(state, memory, state.unread.length > 0 ? around.flatMap((group) => textsOf(group.items)) : [], helpers);
		return [around, [
			noticed(state.time),
			...found,
			{
				name: "descriptions",
				items: numbers(state)
			},
			...others
		]];
	};
	const groups = (state) => {
		if (state.look === void 0) return looked(state).flat();
		const before = newest;
		newest = state;
		let over = null;
		if (state.look) {
			const [around, rest] = looked(state);
			look = {
				state,
				drawn: rest
			};
			for (const name of [...replaced.keys()]) if (state.values[name]?.visible !== false) replaced.delete(name);
			over = before && laidOver(state, before, replaced);
			if (!over) return [...around, ...rest];
		} else if (look) noteReplaced(replaced, look.state, state);
		if (!look) return [];
		look = {
			...look,
			drawn: look.drawn.map((group) => group.name === RECENT ? noticed(state.time) : group)
		};
		return drawnBetween(over ?? state, look, memory.copy(), helpers);
	};
	leafpeek.draw((state) => groups(state).flatMap(({ name, items }) => items.map((item) => ({
		...item,
		when: { [name]: true }
	}))));
};
export { plugin as default };
