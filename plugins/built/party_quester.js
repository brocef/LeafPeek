/* leafpeek-plugin
name: party_quester
title: Party Quester
short_title: Party
version: 1.0.0
kit: 1
events: [stint_ended]
reads: [inventory, shop, descriptions]  # the pictures of items get their names from NPC shops and descriptions
tables: [items]
*/
// LeafPeek's plugin party_quester (plugins/party_quester/). Built by `npm run build:plugins`: never change it by hand.
// 4cca2509b315f03e436edf3b1fadf361f80bf974cec3bd584a6c03b050099cf2 plugins/party_quester/index.ts
// cadf14db63cb90e73ed0899d3fb034b195328e9f177fc869e7d1a7e53ef423e5 plugins/party_quester/party.ts
// 7571c23b56a84f47e60e160f7eb7ff744a3f9f6779c30b12582188642c34b301 plugins/party_quester/stacks.ts
// 55f29e5a8bcc16f0d4aa6da8ac08ca0d9b6b4982059a1726b5a7da3341f04526 plugins/party_quester/words.ts
// 252ac58da1ff136840d2e96c2336553ec497cdb3950c0ecec3f638197c769c57 plugins/scripts/build.mjs
// 8c0e25596993dc735b103ea85387e8e561a6549874e20f6de73a895400ef772d tools/made-of.mjs
// 3cfb288a1205312c317bd56db87718e3855cd707b1c4712cb903fca496f66e55 plugins/tsconfig.json
// 03cf2eb03c9664dd4cd8fb5c8f1033c7a000e7e6467655745db7442a2aa8b023 the rest of this file
// party_quester/words.ts
/** The whole number that somebody typed: one to six digits, with a comma before the last three or without, and nothing else but blanks around it. Otherwise null. */
function typed(text) {
	const [, digits] = /^[ \t\n\r\v\f]*(\d{1,3},\d{3}|\d{1,6})[ \t\n\r\v\f]*$/.exec(text) ?? [];
	return digits === void 0 ? null : Number(digits.replace(",", ""));
}
/** How long ago that was. */
function ago(seconds) {
	if (seconds < 1) return "just now";
	return seconds < 60 ? `${Math.floor(seconds)} s ago` : `${(seconds - seconds % 60) / 60} min ago`;
}
// party_quester/party.ts
var MOST = 9999;
/** How many members, and letters of a name and of a sentence of the page's. */
var [MEMBERS, NAME, NOTE] = [
	4,
	20,
	200
];
/** How many numbers of one member are looked at. */
var COUNTS = 10;
/** Letters of a name on the game, as many as the game's own names have. */
var SHORT = 12;
/** Seconds that a party can last, and that a number can be old. */
var LONGEST = 86400;
/** Seconds up to which a number counts as new. */
var CURRENT$1 = 60;
var LARGEST_ID = 2 ** 31;
var fieldOf = (value, name) => typeof value === "object" && value !== null && Object.hasOwn(value, name) ? value[name] : void 0;
var listOf = (value) => Array.isArray(value) ? value : null;
/** A whole number from 0 to `most`, or null for anything else. */
var whole = (value, most) => typeof value === "number" && Number.isInteger(value) && value >= 0 && value <= most ? value : null;
var lettersOf = (text) => [...text];
/** A text without line breaks and what nobody sees or what turns the direction of writing; nothing for what is no text. */
function plain(text, longest) {
	if (typeof text !== "string") return "";
	return lettersOf(lettersOf(text.slice(0, 8 * longest)).slice(0, 4 * longest).filter((letter) => letter === " " || !/[\p{C}\p{Z}\p{Default_Ignorable_Code_Point}\u2800]/u.test(letter)).join("").trim()).slice(0, longest).join("");
}
function memberOf(one) {
	const given = listOf(fieldOf(one, "counts"));
	if (!given) return null;
	const counts = /* @__PURE__ */ new Map();
	for (const its of given.slice(0, COUNTS)) {
		const [item, count, age] = [
			whole(fieldOf(its, "item"), LARGEST_ID),
			whole(fieldOf(its, "count"), MOST),
			whole(fieldOf(its, "age"), LONGEST)
		];
		if (item !== null && count !== null && age !== null) counts.set(item, {
			count,
			age,
			typed: fieldOf(its, "how") === "typed",
			atLeast: fieldOf(its, "at_least") !== false
		});
	}
	return {
		name: plain(fieldOf(one, "name"), NAME) || "?",
		you: fieldOf(one, "you") === true,
		counts
	};
}
/** What the page handed over last. */
var Handed = class {
	/** None without a party. */
	#members;
	/** What the page has to say of it, or nothing. */
	note;
	/** When it was handed over, and when the party is over. */
	#at;
	#until;
	/** `data`: as it came from the page. */
	constructor(data = null, now = 0) {
		const party = fieldOf(data, "party");
		const left = whole(fieldOf(party, "ends_in"), LONGEST);
		const members = left === null ? [] : listOf(fieldOf(party, "members")) ?? [];
		this.#members = members.slice(0, MEMBERS).flatMap((one) => memberOf(one) ?? []);
		this.note = plain(fieldOf(data, "note"), NOTE);
		this.#at = now;
		this.#until = now + (this.#members.length > 0 ? left ?? 0 : 0);
	}
	/** Each member's numbers as old as they are by now; none once the party is over. The player's own are those that LeafPeek has at this moment. */
	members(now, own) {
		if (now >= this.#until) return [];
		const old = Math.max(0, now - this.#at);
		const aged = (counts) => new Map([...counts].map(([item, count]) => [item, {
			...count,
			age: count.age + old
		}]));
		return this.#members.map(({ name, you, counts }) => ({
			name,
			counts: you ? own : aged(counts)
		}));
	}
};
function said(count, grouped) {
	if (!count) return "no number yet";
	const number = `${count.atLeast ? "at least " : ""}${grouped(count.count)}`;
	if (count.typed) return `${number}, typed ${ago(count.age)}`;
	return count.age > CURRENT$1 ? `${number}, ${ago(count.age)}` : number;
}
/** `Ann`, `Ann and Ben`, `Ann, Ben and Cem`. */
var listed = (names) => names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names.join("");
function short(name, narrow) {
	const letters = lettersOf(name);
	return narrow && letters.length > 13 ? `${letters.slice(0, SHORT).join("")}…` : name;
}
/** The sum, and all that speaks against it: a plain number only when every member has a new and certain one. */
function total(members, item, narrow, grouped) {
	const known = members.flatMap(({ counts }) => counts.get(item) ?? []);
	if (known.length === 0) return "no number yet";
	const sum = grouped(known.reduce((all, { count }) => all + count, 0));
	const old = known.some(({ age }) => age > CURRENT$1) ? ", not all of it new" : "";
	const without = members.filter(({ counts }) => !counts.has(item)).map(({ name }) => short(name, narrow));
	return `${known.some(({ atLeast }) => atLeast) ? "at least " : ""}${sum}${old}${without.length > 0 ? `, no number from ${listed(without)}` : ""}`;
}
/** Whether some of it can stand in two members' numbers, as after handing it over: when at least two of them have some. */
var canCountTwice = (members, item) => members.filter(({ counts }) => (counts.get(item)?.count ?? 0) > 0).length > 1;
/**
* The members with a column for each item, and below it a total of each but `noTotal`. The totals are rows of text, since they can be long, and a table cuts what does not fit.
*
* `narrow`, for the card on the game: a table for each item, and long names cut, so that there is room for the numbers.
*/
function table(members, items, { noTotal, narrow, grouped }) {
	if (members.length === 0) return [];
	return (narrow ? items.map((item) => [item]) : [items]).flatMap((columns) => [{
		type: "table",
		columns: ["Member", ...columns.map(({ name }) => name)],
		rows: members.map(({ name, counts }) => ({ cells: [short(name, narrow), ...columns.map(({ id }) => said(counts.get(id), grouped))] }))
	}, ...columns.filter(({ id }) => id !== noTotal).map(({ id, name }) => ({
		type: "row",
		pieces: [{ text: `Total ${name}: ${total(members, id, narrow, grouped)}` }],
		wrap: true
	}))]);
}
/** How many slots a tab shows when all of it is in sight. */
var SLOTS = 30;
var NEVER = [-1e400, -1e400];
var together = (one, other) => one[0] < other[1] && other[0] < one[1];
var same = (one, other) => one.length === other.length && one.every((name, at) => name === other[at]);
var shownOf = (slots) => new Map(slots.flatMap((slot, n) => slot.kinds === null ? [] : [[n, {
	...slot,
	kinds: slot.kinds
}]]));
var canBe = (place, name) => place.kinds.includes(name) && place.name !== name;
/** Whether both can have changed at the same time, as when two items change places, and one of the changes came into sight in this look. */
var swapped = (one, other, now) => (one.changed[1] === now || other.changed[1] === now) && together(one.changed, other.changed);
/** Nobody knows any more which place holds this item, nor which of those that look like it hold the others. */
function unname(name, places) {
	for (const place of places.values()) if (place.kinds.includes(name)) place.name = null;
}
/** What can be the item ends that there is none of it. */
function endOfNone(item, slots) {
	if (slots.some(({ name, kinds }) => (name === null || name === item.name) && kinds?.includes(item.name))) item.noneAt = null;
}
/** Follows the Etc tab, state by state. */
var Etc = class {
	#table;
	#names;
	#now = 0;
	#items = [];
	#parts = /* @__PURE__ */ new Map();
	/** The one in sight in the last look that said it. */
	#part = null;
	/** Whether the tab was out of sight since. */
	#away = false;
	/** When the last look was taken, and its newest reading. */
	#taken = -1e400;
	#readAt = -1e400;
	#pointed = null;
	/** The look in which the part in sight came into sight, or an earlier one that waits in `#pointed`. */
	#since = -1e400;
	/** Its slots that have not read since. */
	#unread = /* @__PURE__ */ new Set();
	/** `table`: the game's items. `names`: those of the quests. */
	constructor(table, names) {
		[this.#table, this.#names] = [table, names];
		this.forget();
	}
	/** Everything ends: what was pointed at, read and typed. */
	forget() {
		this.#items = this.#names.map((name) => ({
			name,
			part: null,
			lost: false,
			noneAt: null,
			typed: null
		}));
		this.#parts = /* @__PURE__ */ new Map();
		[this.#part, this.#away, this.#pointed] = [
			null,
			false,
			null
		];
		this.#taken = this.#readAt = this.#since = -1e400;
		this.#unread = /* @__PURE__ */ new Set();
	}
	/** The names of the items of the tab that look like this one, its own among them. */
	alike(name) {
		const found = this.#table.lookAlikes(name, "etc");
		return found.length > 0 ? found : [name];
	}
	/** Called with every state; null while the inventory is not in sight. */
	see(now, open) {
		this.#now = now;
		if (open?.tab === null) return;
		if (open?.tab !== "etc") return this.#leave();
		if (open.lookedAt <= this.#taken) {
			for (const place of this.#inSight()) if (place.readAt === this.#readAt) place.readAt = open.readAt;
			for (const item of this.#items) if (item.noneAt === this.#readAt) item.noneAt = open.readAt;
			this.#readAt = open.readAt;
			return;
		}
		[this.#taken, this.#readAt] = [open.lookedAt, open.readAt];
		const slots = open.slots.map((slot) => ({
			name: slot.name || null,
			number: slot.count,
			covered: slot.covered,
			kinds: this.#kinds(slot)
		}));
		if (open.part === null) this.#withoutBar(slots);
		else this.#look(open.part, slots, open.described);
	}
	/** The places of the part in sight. */
	#inSight() {
		return (this.#part === null ? void 0 : this.#parts.get(this.#part))?.values() ?? [];
	}
	#leave() {
		if (!this.#away) for (const place of this.#inSight()) place.settled = place.seen === this.#taken;
		[this.#away, this.#pointed] = [true, null];
	}
	/** Only what the mouse is on is kept, until a look says which part of the tab it is in. */
	#withoutBar(slots) {
		this.#openedElsewhere(null);
		for (const item of this.#items) endOfNone(item, slots);
		const names = this.#underMouse(slots);
		if (names.size > 0) this.#pointed = {
			names,
			slots: shownOf(slots),
			taken: this.#taken
		};
		else if (this.#pointed && !this.#fits(this.#pointed, shownOf(slots))) this.#pointed = null;
	}
	#look(part, slots, described) {
		const [cameBack, now] = [this.#away || this.#part !== part, this.#taken];
		[this.#part, this.#away] = [part, false];
		this.#openedElsewhere(part);
		const places = this.#parts.get(part) ?? /* @__PURE__ */ new Map();
		this.#parts.set(part, places);
		if (cameBack) {
			this.#since = this.#pointed?.taken ?? now;
			this.#unread = new Set(slots.keys());
			for (const place of places.values()) place.fromBefore = place.name !== null;
		}
		const couldBe = new Map(this.#names.map((name) => [name, new Set([...places].filter(([, place]) => canBe(place, name)).map(([n]) => n))]));
		for (const [n, slot] of slots.entries()) this.#note(places, n, slot, now);
		const all = [...places.values()];
		if (all.some((one) => one.moved[1] === now && all.some((other) => other !== one && together(one.moved, other.moved)))) for (const place of all) place.name = null;
		for (const [name, before] of couldBe) if (all.some((place) => place.name === name && place.fromBefore) && [...places].some(([n, place]) => before.has(n) || canBe(place, name))) unname(name, places);
		const read = shownOf(slots);
		for (const n of read.keys()) this.#unread.delete(n);
		if (this.#unread.size === 0) for (const place of all) place.fromBefore = false;
		this.#name(part, places, slots, read);
		const hidden = slots.some((slot, n) => !read.has(n) && (described || slot.covered === true));
		for (const [name, before] of couldBe) {
			const can = [...places].filter(([n, place]) => before.has(n) || place.kinds.includes(name)).map(([, place]) => place);
			const held = can.filter((place) => place.name === name);
			if (held.some((one) => can.some((other) => other !== one && swapped(one, other, now)))) {
				unname(name, places);
				continue;
			}
			const sure = !hidden && can.every((place) => place.counted === now);
			for (const place of held) if (place.counted === now && (sure || place.number === place.count)) [place.count, place.readAt] = [place.number, this.#readAt];
		}
		for (const item of this.#items) {
			if (item.part === part && !all.some((place) => place.name === item.name)) [item.part, item.lost] = [null, true];
			endOfNone(item, slots);
			if (part === "whole" && this.#without(item.name, slots)) [item.noneAt, item.lost] = [this.#readAt, false];
		}
	}
	/** The window is open and this part is in sight, or an unknown one: the items of the others can be moved about from now on, unseen. */
	#openedElsewhere(part) {
		for (const [other, places] of this.#parts) if (other !== part) for (const place of places.values()) place.settled = false;
	}
	#note(places, n, { kinds, number }, now) {
		const place = places.get(n);
		if (kinds === null) {
			if (place) place.settled = false;
			return;
		}
		if (!place) {
			places.set(n, {
				kinds,
				number,
				seen: now,
				counted: now,
				changed: [this.#since, now],
				moved: NEVER,
				name: null,
				count: null,
				readAt: -1e400,
				fromBefore: false,
				settled: false
			});
			return;
		}
		if (!same(kinds, place.kinds)) {
			if (!place.settled) place.changed = place.moved = [place.seen, now];
			[place.kinds, place.name, place.number, place.counted] = [
				kinds,
				null,
				number,
				now
			];
		} else if (number !== null) {
			if (number !== place.number && !place.settled) place.changed = [place.counted, now];
			[place.number, place.counted] = [number, now];
		}
		[place.seen, place.settled] = [now, false];
	}
	/** What the mouse is on now, or was on when the scroll bar did not read, if nothing has changed since. */
	#name(part, places, slots, shown) {
		const named = this.#underMouse(slots);
		const pointed = this.#pointed;
		if (pointed) {
			const fits = this.#fits(pointed, shown);
			const isSeen = [...pointed.names.keys()].every((n) => shown.has(n));
			if (!fits || isSeen) this.#pointed = null;
			if (fits && isSeen) {
				for (const [n, name] of pointed.names) if (!named.has(n)) named.set(n, name);
			}
		}
		for (const [n, name] of named) {
			const place = places.get(n);
			if (place) {
				if (place.name !== name) [place.name, place.count] = [name, null];
				place.fromBefore = false;
			}
			const item = this.#item(name);
			if (!item) continue;
			if (item.part !== part) {
				for (const old of this.#itsPart(item)) if (old.name === name) old.name = null;
			}
			[item.part, item.lost, item.noneAt] = [
				part,
				false,
				null
			];
		}
	}
	/** The slots that have the name of a quest's item, or of one that looks like it. Only the mouse on it gives such an item its name. */
	#underMouse(slots) {
		const found = /* @__PURE__ */ new Map();
		for (const [n, { name }] of slots.entries()) {
			if (name === null) continue;
			const alike = this.alike(name);
			if (this.#names.some((its) => alike.includes(its))) found.set(n, name);
		}
		return found;
	}
	/** The names that the item in this slot can have; null where something covers it. */
	#kinds(slot) {
		if (slot.empty) return [];
		if (slot.name) return this.alike(slot.name);
		if (slot.could_be.length > 0) return [...new Set(slot.could_be)].sort();
		return slot.covered === false ? [""] : null;
	}
	/** Whether each slot that reads in both looks shows the same item, and the same number where it can be one that was pointed at. */
	#fits(pointed, shown) {
		const its = new Set([...pointed.names.values()].flatMap((name) => this.alike(name)));
		return [...pointed.slots].every(([n, before]) => {
			const after = shown.get(n);
			if (!after) return true;
			return same(before.kinds, after.kinds) && (!after.kinds.some((name) => its.has(name)) || before.number === null || after.number === null || before.number === after.number);
		});
	}
	/** Whether each slot of the tab reads, and none can be this item. An item whose picture LeafPeek does not know cannot be ruled out. */
	#without(name, slots) {
		const isAnother = ({ name: its, kinds }) => kinds !== null && !kinds.includes("") && (!kinds.includes(name) || its !== null && its !== name);
		return slots.length >= SLOTS && this.#table.pictureKnown(name) && slots.every(isAnother);
	}
	type(name, count) {
		const item = this.#item(name);
		if (item) [item.typed, item.lost] = [{
			count,
			readAt: this.#now,
			typed: true,
			atLeast: false
		}, false];
	}
	/** The newest of what was read and what was typed. A typed number that is older than one that was read is forgotten here, so that it never comes back. */
	number(name) {
		const item = this.#item(name);
		if (!item) return null;
		const read = this.#counted(name) ?? (item.noneAt === null ? null : {
			count: 0,
			readAt: item.noneAt,
			typed: false,
			atLeast: false
		});
		if (item.typed && (read === null || read.readAt <= item.typed.readAt)) return item.typed;
		item.typed = null;
		return read;
	}
	/** What was read in its places, or null while one of them has no number that counts. */
	#counted(name) {
		const places = this.#places(name);
		const counts = places.flatMap(({ count }) => count ?? []);
		if (places.length === 0 || counts.length < places.length) return null;
		return {
			count: counts.reduce((all, one) => all + one, 0),
			readAt: Math.min(...places.map(({ readAt }) => readAt)),
			typed: false,
			atLeast: this.#looksTheSame(name)
		};
	}
	/** Whether a place is known to hold it, also while its number does not read. */
	pointedAt(name) {
		return this.#places(name).length > 0;
	}
	lost(name) {
		return this.#item(name)?.lost === true;
	}
	/** Whether another place can be this item too, beside those that are known to be, and was not pointed at. */
	#looksTheSame(name) {
		return this.#itsPart(this.#item(name)).some((place) => place.name === null && place.kinds.includes(name));
	}
	#item(name) {
		return this.#items.find((item) => item.name === name);
	}
	/** Every place of the part of the tab in which this item counts. */
	#itsPart(item) {
		return item === void 0 || item.part === null ? [] : [...this.#parts.get(item.part)?.values() ?? []];
	}
	#places(name) {
		return this.#itsPart(this.#item(name)).filter((place) => place.name === name);
	}
};
// party_quester/index.ts
/** The items that a quest asks for, with their names in the game. */
var DUST = {
	id: 4001024,
	name: "Glowing Dust"
};
var COUPON = {
	id: 4001001,
	name: "Coupon"
};
var PASS = {
	id: 4001002,
	name: "Pass"
};
var ITEMS = [
	DUST,
	COUPON,
	PASS
];
var WHERE = ["Forgotten Hollow's party quest: The Dimlit Path (Glowing Dust)", "Kerning City's party quest: the first and the last stage (Coupon and Pass)"];
/** Seconds after which the card asks to open the tab again. */
var RENEW = 60;
/** Seconds within which a number that has just gone out of sight shows no age yet. */
var CURRENT = 1;
/** The same while it reads in the newest picture. At 1 picture a second, the fewest a player can choose, they come a little more than 1 second apart. */
var STILL = 3;
/** Where `leafpeek run` shows this, since it sends nothing itself. */
var ELSEWHERE = "The party's counts are on leafpeek.app, which passes them between players.";
/** On the card, where it takes one line. */
var TWICE = "Just handed over? Then it can count twice for a while";
var WRONG = "Type a whole number from 0 to 9,999";
var MOVE_AWAY = "Move the inventory away from the edge, then point again";
/** What a map's stage asks for, by the map's ID. */
function stageOf(map) {
	if (map === 80004400) return [DUST];
	return map === 8e7 || map === 80000400 ? [COUPON, PASS] : [];
}
/** Whether the map is one of a quest's: Kerning City's, and Forgotten Hollow's. */
var inAQuest = (map) => map !== null && (map >= 8e7 && map <= 80000600 || map >= 80004e3 && map <= 80004900);
var row = (text, tone) => ({
	type: "row",
	pieces: [{ text }],
	wrap: true,
	...tone && { tone }
});
var PartyQuester = class {
	#leafpeek;
	#etc;
	/** The stage's items; null while no map was read. */
	#asked = null;
	#character = null;
	/** The item for which something was typed that is no number. */
	#wrong = null;
	#now = 0;
	/** When the newest picture was taken. */
	#picture = null;
	#atEdge = false;
	#handed = new Handed();
	constructor(leafpeek) {
		this.#leafpeek = leafpeek;
		this.#etc = new Etc(leafpeek.items, ITEMS.map(({ name }) => name));
	}
	/** Called before anything is told or drawn of a state. With the same state once more it changes nothing. */
	see(state) {
		const { map, character_name_folded: character } = state.values;
		[this.#now, this.#picture] = [state.time, state.picture_time];
		if (map) {
			this.#asked = stageOf(map.value.id);
			if (!inAQuest(map.value.id)) this.forget();
		}
		if (character && character.value !== this.#character) {
			if (this.#character !== null) this.forget();
			this.#character = character.value;
		}
		this.#etc.see(state.time, this.#open(state));
		this.#atEdge = this.#pointsFromTheEdge(state);
	}
	forget() {
		this.#etc.forget();
		this.#wrong = null;
	}
	/** What the page has of the party. It is dropped by what the page hands over next, and when the party is over. */
	hand(data) {
		this.#handed = new Handed(data, this.#now);
	}
	#type(item, text) {
		const count = typed(text);
		const isRight = count !== null && count <= 9999;
		this.#wrong = isRight ? null : item;
		if (isRight) this.#etc.type(item.name, count);
	}
	/** The inventory of a state, if it is in sight. */
	#open(state) {
		const { inventory, inventory_part: part, descriptions } = state.values;
		const lookedAt = this.#leafpeek.helpers.lookedAt(state, "inventory");
		if (!inventory?.visible || lookedAt === null) return null;
		return {
			tab: inventory.value.tab,
			slots: inventory.value.slots,
			readAt: inventory.read_at,
			lookedAt,
			part: part?.visible && part.read_at >= inventory.read_at ? part.value : null,
			described: descriptions?.visible === true && descriptions.value.length > 0
		};
	}
	/** Whether the mouse is on one of the stage's items, or on one that looks like it, and the game moved the description away from it, so that it does not say which slot is meant. */
	#pointsFromTheEdge({ values: { inventory, descriptions } }) {
		const first = descriptions?.visible ? descriptions.value[0] : void 0;
		if (!first?.at_edge || !inventory?.visible || inventory.value.tab !== "etc") return false;
		return this.#stage.some(({ name }) => this.#etc.alike(name).includes(first.name));
	}
	/** The stage's items; none also while no map was read. */
	get #stage() {
		return this.#asked ?? [];
	}
	/**
	* The panel: on the game, in the stages that ask for items alone. The party stands first: a card shows 14 lines, and what the player is asked to do takes up to 8 of them in Kerning City.
	*/
	card() {
		return [...this.#party(this.#stage, true), ...this.#own(true)];
	}
	/** The player's own numbers of the stage. With the party's table beside them, only those of which there is more to say than stands in it. */
	#own(buttons) {
		const inAParty = this.#members().length > 0;
		return this.#stage.flatMap((item) => {
			const rows = this.#rows(item, buttons);
			return inAParty && rows.length === 1 && this.#etc.number(item.name) ? [] : rows;
		});
	}
	#members() {
		const own = /* @__PURE__ */ new Map();
		for (const { id, name } of ITEMS) {
			const held = this.#etc.number(name);
			if (held) own.set(id, {
				count: held.count,
				age: Math.floor(this.#age(held)),
				typed: held.typed,
				atLeast: held.atLeast
			});
		}
		return this.#handed.members(this.#now, own);
	}
	/** The party's numbers of these items, and what the page says of the party. That dust can count twice stands on the card too, where there is one table; the two of Kerning City leave no room for it. */
	#party(items, narrow) {
		if (items.length === 0) return [];
		const members = this.#members();
		const found = table(members, items, {
			noTotal: COUPON.id,
			narrow,
			grouped: this.#leafpeek.format.number
		});
		if (narrow && items.length === 1 && items[0] === DUST && canCountTwice(members, DUST.id)) found.push(row(TWICE));
		if (this.#handed.note !== "") found.push(row(this.#handed.note, "warning"));
		return found;
	}
	/** The card on a web page's Overview. */
	glance() {
		if (this.#stage.length === 0) return ["Its card appears in these stages:", ...WHERE].map((line) => row(line));
		return [...this.#own(false), ...this.#party(this.#stage, false)];
	}
	/** The plugin's own page. Where no map reads, as from a browser with the game at normal size, it offers all three items. */
	page() {
		const items = this.#stage.length > 0 ? this.#stage : ITEMS;
		const party = this.#party(items, false);
		if (this.#members().length > 0) party.push(row("The numbers stand here as each player's LeafPeek says. What was handed over can count twice until both have looked at their inventory again."));
		const first = party.length > 0 ? [{
			type: "section",
			title: "Your party",
			parts: party
		}] : [];
		const last = this.#leafpeek.where === "page" ? [] : [row(ELSEWHERE)];
		if (this.#asked?.length === 0) return [
			...first,
			...this.glance(),
			...last
		];
		return [
			...first,
			...items.map((item) => this.#section(item)),
			row("A number that is read takes the place of the one you typed."),
			...last
		];
	}
	#section(item) {
		const input = {
			type: "input",
			id: `typed ${item.id}`,
			button: "Set",
			placeholder: `How many you hold: ${item.name}`,
			action: (text) => this.#type(item, text)
		};
		const none = {
			type: "row",
			pieces: [{ text: this.#wrong === item ? WRONG : "" }, this.#none(`no ${item.id}`, item)],
			wrap: true
		};
		return {
			type: "section",
			title: item.name,
			parts: [
				...this.#rows(item, false),
				input,
				none
			]
		};
	}
	#none(id, item) {
		return {
			button: "I have none",
			id,
			action: () => this.#type(item, "0")
		};
	}
	/** `button`: with the button "I have none", where there is no number. */
	#rows(item, button) {
		const { name } = item;
		const held = this.#etc.number(name);
		if (!held) {
			if (this.#etc.pointedAt(name)) return [row(`${name}: open the Etc tab with the mouse off the inventory, so that its number can be read`)];
			const asks = row(this.#asks(name), "warning");
			return button ? [asks, {
				type: "row",
				pieces: [this.#none(`none ${item.id}`, item)],
				wrap: true
			}] : [asks];
		}
		const [old, said] = [this.#age(held), `${name}: ${this.#leafpeek.format.number(held.count)}`];
		const found = held.typed ? [row(`${said}, typed ${ago(this.#now - held.readAt)}`, "remembered")] : old > 0 ? [row(`${said}, seen ${ago(old)}`, "remembered")] : [{
			type: "row",
			pieces: [{ text: said }],
			tone: "neutral"
		}];
		if (!held.typed && old > RENEW) found.push(row("Open the Etc tab to renew"));
		if (held.atLeast) found.push(row(this.#atEdge ? MOVE_AWAY : "Another item looks the same. Point at it too", "warning"));
		return found;
	}
	/** What the player is to do so that the number of this item can be read. */
	#asks(name) {
		if (this.#atEdge) return MOVE_AWAY;
		if (!this.#leafpeek.items.pictureKnown(name)) {
			if (this.#leafpeek.where === "page") return `Type how many you hold on Party Quester's page: ${name}`;
			return `Open the Etc tab and point at your ${name}, or type how many you hold on Party Quester's page`;
		}
		if (this.#etc.lost(name)) return `Not sure any more which is your ${name}. Point at it again and hold the mouse still`;
		return `Open the Etc tab, point at your ${name} and hold the mouse still`;
	}
	/** How many seconds ago the number was read or typed; 0 while it reads. It grows also when no more pictures come. */
	#age(held) {
		const old = Math.max(0, this.#now - held.readAt);
		return old >= (!held.typed && this.#picture !== null && held.readAt >= this.#picture ? STILL : CURRENT) ? old : 0;
	}
	/**
	* Each item's number as it is on the card, with its age in whole seconds and whether it can be more; `count` null means that there is none. The form is fixed, with the order of its fields: players with LeafPeek 0.3
	* are in one party with those who have this one.
	*/
	told() {
		const counts = ITEMS.map(({ id, name }) => {
			const held = this.#etc.number(name);
			if (!held) return {
				item: id,
				name,
				count: null,
				age: null,
				how: null,
				at_least: false
			};
			return {
				item: id,
				name,
				count: held.count,
				age: Math.floor(this.#age(held)),
				how: held.typed ? "typed" : "read",
				at_least: held.atLeast
			};
		});
		return { party_quest: {
			asked: this.#asked?.map(({ id }) => id) ?? null,
			counts
		} };
	}
};
var plugin = (leafpeek) => {
	const quester = new PartyQuester(leafpeek);
	leafpeek.on("stint_ended", ({ data }) => {
		if (data.reason.startsWith("character")) quester.forget();
	});
	leafpeek.handed((data) => quester.hand(data));
	leafpeek.data((state) => {
		quester.see(state);
		return quester.told();
	});
	leafpeek.draw((state) => {
		quester.see(state);
		return quester.card();
	});
	leafpeek.webPanel(() => quester.page());
	leafpeek.overview(() => quester.glance());
};
export { plugin as default };
