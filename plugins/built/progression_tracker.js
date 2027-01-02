/* leafpeek-plugin
name: progression_tracker
title: Progression Tracker
short_title: Tracker
version: 1.0.0
kit: 1
events: [stint_started, exp_progress, died, death_updated, mesos_gained, item_gained, capture_paused, capture_resumed, game_window_lost, game_window_found]
reads: [gain_messages, inventory, shop, descriptions]  # the pictures of items get their names from NPC shops and descriptions
tables: [items]
settings:
  only_while_fighting: {type: boolean, default: true, description: "Time counts only while you fight: EXP that you gain, MP or HP that falls. After 20 seconds without one the session waits. Turn it off to fight a boss without MP, or where no EXP is read."}
*/
// LeafPeek's plugin progression_tracker (plugins/progression_tracker/). Built by `npm run build:plugins`: never change it by hand.
// a323fd18ceeb66e5899b367b64f33b4b73f0ac64e150c665928a429ab20a805a plugins/progression_tracker/bag/compare.ts
// 0ebf995673bb21f8254f245774eb631e554e0490a2b06d5e76c36365defbd85b plugins/progression_tracker/bag/counts.ts
// 0462e9bf1d9312747aa357c6eb55f7a8063ded65c959d92fddac12e6e51e6a78 plugins/progression_tracker/bag/index.ts
// 36c5efefa07580b1e8da196b6475429ac585ffde22915bd5a10615c554199034 plugins/progression_tracker/bag/look.ts
// 84d4fa53a306fb6d7e4bf44df0da62e47d8f6a35b1f36efba289ccdeab31525a plugins/progression_tracker/bag/places.ts
// 4f53bed0842f19c8b573192c790f841c049a94f421763edc60a1311a149924b5 plugins/progression_tracker/bag/stretch.ts
// c80739157926e5ced51c3d3cdbcdaf0122973a3bc7b5bf801605a2353637e18f plugins/progression_tracker/bag/told.ts
// 8729cfdba7b813b3efae8ab7e739daa706606f1ae5cbc258a60b5aed35eb15d3 plugins/progression_tracker/card.ts
// fb52f4cb436bbf86ff2fbd83ae73b5b8aa87fbdf2b6e69b76ddba7ecb68e371b plugins/progression_tracker/fighting.ts
// 388869d24879f28373f3e58c40e0ea0010392a9711d17ab358d21849e085b240 plugins/progression_tracker/index.ts
// e0b767a017ccd6375952093a97363b2e117c493c6e4420c259d2a947710cd701 plugins/progression_tracker/kept.ts
// fa3ea296320fde5b996477857df0c1d5555ceef74dc5d7b8e35a2c1a65db5547 plugins/progression_tracker/looks.ts
// 82afbb8eba908d7f13745433b6aa7517eb8eea9d8e3dbaed9c7f5405276cb1a9 plugins/progression_tracker/panel.ts
// d9e07f677b8ee161cbc60b3284f254dc6428b27fdffd1a269b3dd92b8d2378dc plugins/progression_tracker/saving.ts
// 2c4d36f9ca17498485234378ce34b1b19f755138e49f5d783a4074d35a4fd014 plugins/progression_tracker/session.ts
// 87a4fb9162032d2878d4e1ff4125155636b7fefe2dce12de3e377dbf1cd28eae plugins/progression_tracker/texts.ts
// 8cd79c5f7173ca30d330bdd81ec0320caf857053fe46763cf072838599dbad8f plugins/progression_tracker/things.ts
// a2edab3f2e635848a460d249b176e4d24cd601ca205b79aa49ac683309c01f29 plugins/progression_tracker/tracker.ts
// 252ac58da1ff136840d2e96c2336553ec497cdb3950c0ecec3f638197c769c57 plugins/scripts/build.mjs
// 8c0e25596993dc735b103ea85387e8e561a6549874e20f6de73a895400ef772d tools/made-of.mjs
// 3cfb288a1205312c317bd56db87718e3855cd707b1c4712cb903fca496f66e55 plugins/tsconfig.json
// 120f162f0882d537b1cc1b882430da495f7765afffa39b04cf8117bc7c6adbf2 the rest of this file
// progression_tracker/bag/places.ts
/** Seconds: what goes at once, as with one shot, may be as much as in this time. */
var A_SHOT = .5;
var isThing = (place) => typeof place === "object";
/** Whether both are things of one name. */
var same = (old, now) => isThing(old) && isThing(now) && old.name === now.name;
/** Whether both places hold just the same. */
var equal = (one, other) => one === other || isThing(one) && isThing(other) && one.name === other.name && one.count === other.count;
/** How many of a thing left its place. */
function fewer(old, now) {
	if (!isThing(old)) return 0;
	return isThing(now) && old.name === now.name ? old.count - now.count : old.count;
}
/**
* Each of these names once, in the order of their letters' codes, which is the same on every computer. Where a message with a shortened name could be of two things that rose at once, the first of them gets it, so the
* order in which the names were met must not count.
*/
var inOrder$1 = (names) => [...new Set(names)].sort();
var adds = (counts, name, count) => {
	counts.set(name, (counts.get(name) ?? 0) + count);
};
/** The smallest of these, or nothing when there is none. */
var least = (numbers) => numbers.length === 0 ? void 0 : numbers.reduce((one, other) => Math.min(one, other));
var sum = (one, other) => [one[0] + other[0], one[1] + other[1]];
// progression_tracker/bag/counts.ts
/** Whether this can be the thing that a message names only in part ("Overall Armor DE..."), as the game does where the line is too long. The game's letters have the straight apostrophe alone. */
var begins = (name, short) => short.endsWith("...") && name.replaceAll("’", "'").startsWith(short.slice(0, -3));
/** The new ones that were told between the first look at an item and the newest one. */
function toldBetween(stretch, looks, name) {
	const newest = looks.newest.get(name);
	return newest ? stretch.toldNew(name, looks.firstOf(name).at, newest.at) : 0;
}
/** How the bag changed in one part of the tab, and how many more were gained than was told, for an item whose rise in the bag is not all that was gained. Null for an item that this part never had. */
function atLeast(stretch, looks, name) {
	const difference = looks.difference(name);
	return difference === null ? null : {
		difference,
		more: Math.max(0, difference - toldBetween(stretch, looks, name))
	};
}
/** By how many a part of the use tab has fewer. What was picked up again since its newest look is back. */
function fallen(stretch, name, looks, difference) {
	const newest = looks.newest.get(name);
	return 0 - difference - (newest ? stretch.back(name, newest.at) : 0);
}
var stretches = (bag) => [...bag.over, bag.stretch];
function count(bag, name) {
	const could = bag.short.has(name) ? fits(bag, name) : [];
	if (could.length === 1) return [0, 0];
	let [gained, used] = own(bag, name, could);
	for (const short of onlyFor(bag, name)) {
		[gained, used] = sum([gained, used], own(bag, short, [name]));
		for (const stretch of stretches(bag)) {
			const [, left] = untold(bag, stretch, short, [name]), whole = stretch.sights.get("whole");
			if (!whole) continue;
			if (!bag.collected) used += left;
			else if (!whole.fell.has(name)) gained -= left;
		}
	}
	return [gained, used];
}
/** The shortened names that fit this thing and no other in the bag. */
function onlyFor(bag, name) {
	return [...bag.short].filter((short) => {
		if (!begins(name, short)) return false;
		const could = fits(bag, short);
		return could.length === 1 && could[0] === name;
	});
}
var toldOf = (bag, name) => [name, ...onlyFor(bag, name)].reduce((all, one) => all + (bag.messages.get(one) ?? 0), 0);
/** What was told by this very name, set right by the bag. `could`: for a shortened name, the things that it could be. */
function own(bag, name, could) {
	const [more, used] = bag.kept.get(name) ?? [0, 0], gained = (bag.messages.get(name) ?? 0) + more;
	if (could.length > 0) return [gained - stretches(bag).reduce((all, stretch) => all + untold(bag, stretch, name, could)[0], 0), used];
	const before = bag.over.at(-1);
	const [all, gone] = [
		longOver(bag, name),
		before ? correction(bag, before, name) : [0, 0],
		correction(bag, bag.stretch, name)
	].reduce(sum, [gained, used]);
	return [all, Math.max(0, gone)];
}
/** The things of all looks that a shortened name could be. */
function fits(bag, short) {
	let found = bag.fitting.get(short);
	if (!found) bag.fitting.set(short, found = [...bag.seen].filter((name) => begins(name, short)));
	return found;
}
/** Of the messages with a shortened name between the looks: how many the bag shows as a rise of the things that they could be, and so are counted there; and how many are left. */
function untold(bag, stretch, short, could) {
	const looks = [...stretch.sights.values()].flatMap((sight) => could.flatMap((name) => {
		const newest = sight.looks.newest.get(name);
		return newest ? [{
			first: sight.looks.firstOf(name).at,
			newest: newest.at
		}] : [];
	}));
	if (looks.length === 0) return [0, 0];
	const told = stretch.told(short, least(looks.map(({ first }) => first)), Math.max(...looks.map(({ newest }) => newest)));
	const shown = Math.min(told, could.reduce((all, name) => all + Math.max(0, correction(bag, stretch, name)[0]), 0));
	return [shown, told - shown];
}
/** Whether the whole tab was seen soon after Start and before any message, and comparing did not begin anew since. */
function fromTheStart(bag) {
	const whole = bag.stretch.sights.get("whole");
	return whole !== void 0 && whole.began <= bag.start + 60 && bag.firstMessage > whole.firstAt;
}
function checked(bag, name) {
	const { stretch } = bag, whole = stretch.sights.get("whole"), newest = whole?.looks.newest.get(name);
	if (!whole || !newest) return false;
	const first = whole.looks.firstOf(name);
	if (bag.tab !== "etc" || bag.nameless || bag.several.has(name) || !whole.settled || whole.changed || whole.fell.has(name) || whole.unsure.has(name)) return false;
	if (newest.at < whole.at - 10 || ofParts(bag, stretch, name, whole.before)[0] !== 0) return false;
	if (!fromTheStart(bag) || first.at > whole.firstAt) return false;
	const names = bag.toldAs(name), saysMore = (sight) => sight.fell.has(name) || (atLeast(stretch, sight.looks, name)?.more ?? 0) !== 0;
	if ([...stretch.sights.values()].some((sight) => sight.at > whole.at && saysMore(sight)) || names.some((told) => stretch.told(told, newest.at, 1e400) !== 0)) return false;
	return newest.count - first.count >= names.reduce((all, told) => all + stretch.told(told, first.at, newest.at), 0);
}
/** What to add to the messages of this stretch, and how many were used or are gone. */
function correction(bag, stretch, name) {
	const [more, used] = found(bag, stretch, name);
	return [more - stretch.back(name, -1e400), used - (stretch.returned.get(name) ?? 0)];
}
/** The same for all stretches but the last two, together. There can be many shops in a session, so each is added once, when it is over; a message can still come for the one before the last. */
function longOver(bag, name) {
	let counts = bag.longOver.get(name);
	if (!counts) bag.longOver.set(name, counts = bag.over.slice(0, -1).map((stretch) => correction(bag, stretch, name)).reduce(sum, [0, 0]));
	return counts;
}
/** How many more were gained than was told, without what was only picked up again; and how many were used or are gone. */
function found(bag, stretch, name) {
	const whole = stretch.sights.get("whole");
	if (!whole) return ofParts(bag, stretch, name, [...stretch.sights.values()].map(({ looks }) => looks));
	let [gained, used] = ofParts(bag, stretch, name, whole.before);
	const newest = whole.looks.newest.get(name), its = atLeast(stretch, whole.looks, name);
	if (its && newest) {
		const told = toldBetween(stretch, whole.looks, name), risen = bag.collected && !whole.fell.has(name) ? its.difference - told : its.more;
		gained += risen;
		if (!bag.collected) used += Math.max(0, told + risen - its.difference - stretch.back(name, newest.at));
	}
	const since = newest?.at ?? whole.at, wholeGained = gained;
	for (const [part, sight] of stretch.sights) {
		const its = part !== "whole" && sight.at > whole.at ? atLeast(stretch, sight.looks, name) : null;
		if (!its) continue;
		if (its.more !== 0) gained = Math.max(gained, its.more + (sight.looks.firstOf(name).at >= since ? wholeGained : 0));
		if (!bag.collected) used = Math.max(used, fallen(stretch, name, sight.looks, its.difference));
	}
	return [gained, used];
}
/** The same from parts of a larger tab, of which the one that says the most counts. */
function ofParts(bag, stretch, name, parts) {
	let [gained, used] = [0, 0];
	for (const looks of parts) {
		const its = atLeast(stretch, looks, name);
		if (!its) continue;
		gained = Math.max(gained, its.more);
		if (!bag.collected) used = Math.max(used, fallen(stretch, name, looks, its.difference));
	}
	return [gained, used];
}
// progression_tracker/bag/told.ts
/** A tenth of them, and no part of one. */
var tenth = (count) => Math.floor(count / 10);
/** How many make a stack of this many: some of it can be used or gained in the same moment. */
var mostOf = (count) => count - tenth(count);
/** A stack is picked up at once. Give or take a tenth: some can be used or gained in the same moment. */
var asMany = (told, went) => Math.abs(told - went) <= tenth(went);
/** How many of these times, which are in order, are not after this one. */
function until(times, time) {
	let [from, to] = [0, times.length];
	while (from < to) {
		const middle = from + to >> 1;
		if (times[middle] <= time) from = middle + 1;
		else to = middle;
	}
	return from;
}
var gone = (at, count) => ({
	at,
	count,
	earlier: false,
	stack: false,
	came: 0
});
/** How many of a message of this many were these. */
function partOf({ stack, count: went }, count) {
	if (stack) return asMany(count, went) ? count : 0;
	return count > 1 === went > 1 ? Math.min(count, went) : 0;
}
/** Whether they still lay on the ground at this time. */
var stillLies = ({ at }, now) => now <= at + 180;
var NONE$1 = [0, 0];
/** The messages of one name in the order of their times, with running sums, so that a long session takes no longer to ask than a short one. */
var Told = class {
	#times = [];
	#messages = [];
	/** The sums of the messages up to each one and with it. */
	#sums = [];
	add(time, count, again) {
		const at = until(this.#times, time);
		this.#times.splice(at, 0, time);
		this.#messages.splice(at, 0, [count, again]);
		this.#sumFrom(at);
	}
	/** The sum of the first so many messages. */
	#sum(messages) {
		return this.#sums[messages - 1] ?? NONE$1;
	}
	#sumFrom(first) {
		this.#sums.length = Math.min(this.#sums.length, first);
		let [told, back] = this.#sum(first);
		for (const [count, again] of this.#messages.slice(first)) this.#sums.push([told += count, back += again]);
	}
	/** How many were told after the one time and by the other, and how many of them had only been picked up again. */
	between(after, by) {
		const [first, end] = [until(this.#times, after), until(this.#times, by)];
		if (first >= end) return NONE$1;
		const [before, all] = [this.#sum(first), this.#sum(end)];
		return [all[0] - before[0], all[1] - before[1]];
	}
	/** Gives up to `most` of the gains told after `to` and by `by` the time `to`. Returns how many. */
	bringForward(to, by, most) {
		let [at, moved] = [until(this.#times, to), 0];
		while (moved < most) {
			const [time, message] = [this.#times[at], this.#messages[at]];
			if (time === void 0 || !message || time > by) break;
			const [count, again] = message, take = Math.min(count, most - moved), its = Math.min(again, take);
			if (take === count) {
				this.#times.splice(at, 1);
				this.#messages.splice(at, 1);
			} else this.#messages[at] = [count - take, again - its];
			this.add(to, take, its);
			at += 1;
			moved += take;
		}
		return moved;
	}
	/** Finds the messages, by this time, that told of what went. Returns how many are still on the ground. */
	payBack(went, by) {
		let left = went.count;
		const end = until(this.#times, Math.min(by, went.at + 180));
		for (let at = until(this.#times, went.at); at < end; at += 1) {
			const [count, again] = this.#messages[at];
			const back = left === 0 ? 0 : partOf({
				...went,
				count: left
			}, count - again);
			if (back === 0) continue;
			this.#messages[at] = [count, again + back];
			this.#sumFrom(at);
			left = went.stack ? 0 : Math.max(0, left - back);
		}
		return left;
	}
};
// progression_tracker/bag/stretch.ts
var NO_LOOK = {
	at: 0,
	count: 0,
	unnamed: 0
};
/** As when none of it was there at this time. */
var noneAt = (at) => ({
	...NO_LOOK,
	at
});
/** What each item is compared with, and how it was in the newest look. */
var Compared = class {
	first;
	newest;
	constructor(from) {
		[this.first, this.newest] = [new Map(from?.first), new Map(from?.newest)];
	}
	firstOf(name) {
		return this.first.get(name) ?? NO_LOOK;
	}
	/** Changes by how many the first look had of an item. Nothing for one that has no first look. */
	addToFirst(name, count) {
		const look = this.first.get(name);
		if (look) this.first.set(name, {
			...look,
			count: look.count + count
		});
	}
	/** How the bag changed between the first look and the newest one. Null for an item that it never had. */
	difference(name) {
		const newest = this.newest.get(name);
		if (!newest) return null;
		const first = this.firstOf(name);
		return first.count !== 0 || newest.count !== 0 ? newest.count - first.count : null;
	}
};
/** What one part of the tab showed since comparing began in it. */
var Sight = class {
	began;
	visit;
	/** What lay on the ground at the first look and is not back yet. */
	lying = /* @__PURE__ */ new Map();
	/** When the oldest empty place of the first look was read: from then on a thing that was not there is new. */
	start = 0;
	/** The first look, once it has settled. */
	firstAt = 0;
	/** The newest look. */
	at = 0;
	/** Which time that the tab came into sight, for the newest look. */
	opening = 0;
	/** It took what lies under a resting hand as it was. */
	besideTheHand = false;
	/** Items of which more may lie under that hand. */
	unsure = /* @__PURE__ */ new Set();
	/** For a tab that is whole only since its top and end were laid together: its parts as they were by then. */
	before = [];
	/** The first look is no longer replaced by newer ones. */
	settled = false;
	/** Something came or went while it settled. */
	changed = false;
	places = [];
	looks = new Compared();
	/** The places whose thing has no name now, with the name that it had there. */
	lost = /* @__PURE__ */ new Map();
	/** Items of which some were seen to go, or whose rise is not wholly a gain. */
	fell = /* @__PURE__ */ new Set();
	/** @param visit which time that a part came into sight, for the first look */
	constructor(began, visit) {
		this.began = began;
		this.visit = visit;
	}
};
/** The looks and the messages between two times at which comparing began anew. */
var Stretch = class {
	gone;
	/** In the order in which the parts were first seen. */
	sights = /* @__PURE__ */ new Map();
	messages = /* @__PURE__ */ new Map();
	/** What went in the last looks, with the time of the look. */
	noted = /* @__PURE__ */ new Map();
	/** What was picked up again of that which had gone in the stretches before. */
	returned = /* @__PURE__ */ new Map();
	/** @param gone what still lies on the ground */
	constructor(gone = /* @__PURE__ */ new Map()) {
		this.gone = gone;
	}
	add(name, time, count, again) {
		let messages = this.messages.get(name);
		if (!messages) this.messages.set(name, messages = new Told());
		messages.add(time, count, again);
	}
	told(name, after, until) {
		return this.#between(name, after, until)[0];
	}
	/** Without those that had only been picked up again. */
	toldNew(name, after, until) {
		const [told, back] = this.#between(name, after, until);
		return told - back;
	}
	/** How many of those told after this time had been seen to go before, and so are no gain. */
	back(name, after) {
		return this.#between(name, after, 1e400)[1];
	}
	#between(name, after, until) {
		return this.messages.get(name)?.between(after, until) ?? [0, 0];
	}
	bringForward(name, to, until, most) {
		return this.messages.get(name)?.bringForward(to, until, most) ?? 0;
	}
	/** Some were seen to go. Their message can have come before that was certain. */
	went(name, gone, now) {
		this.noted.set(name, [...(this.noted.get(name) ?? []).filter((one) => stillLies(one, now)), {
			...gone,
			at: now
		}]);
		const left = this.messages.get(name)?.payBack(gone, now) ?? gone.count;
		if (left !== 0) this.gone.set(name, [...(this.gone.get(name) ?? []).filter((one) => stillLies(one, now)), {
			...gone,
			count: left
		}]);
	}
	/** How many of a message's things had been seen to go before. */
	payBack(name, time, count) {
		let found = 0;
		const waiting = [];
		for (const gone of this.gone.get(name) ?? []) {
			const lies = stillLies(gone, time), back = gone.at < time && lies ? partOf(gone, count - found) : 0;
			found += back;
			if (gone.earlier) adds(this.returned, name, back);
			if (lies && back < gone.count && !(back !== 0 && gone.stack)) waiting.push({
				...gone,
				count: gone.count - back
			});
		}
		if (waiting.length > 0) this.gone.set(name, waiting);
		else this.gone.delete(name);
		return found;
	}
};
// progression_tracker/bag/compare.ts
var bits = /* @__PURE__ */ new DataView(/* @__PURE__ */ new ArrayBuffer(8));
/** The next larger number that there is. For times, which are not below 0. */
function nextUp(number) {
	bits.setFloat64(0, number);
	bits.setBigUint64(0, bits.getBigUint64(0) + 1n);
	return bits.getFloat64(0);
}
var all = (names, count) => names.reduce((sum, name) => sum + count(name), 0);
/** @param alone the items of which this look says nothing */
function compare(bag, time, part, places, alone) {
	bag.changes += 1;
	const now = /* @__PURE__ */ new Map(), read = /* @__PURE__ */ new Map();
	for (const { what, at } of places) {
		if (!isThing(what)) continue;
		adds(now, what.name, what.count);
		read.set(what.name, Math.min(read.get(what.name) ?? at, at));
	}
	const empty = least(places.filter(({ what }) => what === "empty").map(({ at }) => at)) ?? time;
	const unnamed = places.filter(({ what }) => what === "unnamed").length;
	bag.unnamed = unnamed;
	const { stretch } = bag, known = stretch.sights.get(part), sight = known ?? new Sight(time, bag.visit);
	if (sight.visit !== bag.visit || time > sight.began + 2) sight.settled = true;
	if (!sight.settled) {
		sight.fell.clear();
		if (part === "whole") sight.before = [...stretch.sights].filter(([one]) => one !== part).map(([, other]) => new Compared(other.looks));
	}
	const isIts = (left) => left.part === part && (places[left.place]?.at ?? -1e400) >= left.gone.at;
	const left = bag.left.filter(isIts);
	bag.left = bag.left.filter((one) => !isIts(one));
	const hadUnnamed = sight.places.some(({ what }) => what === "unnamed");
	const changed = changedIn(sight, places);
	const arrived = /* @__PURE__ */ new Map(), named = /* @__PURE__ */ new Set();
	for (const [old, its] of changed) {
		if (!isThing(its)) continue;
		if (old === "unnamed" || part !== "whole" || hadUnnamed && old !== "empty") adds(arrived, its.name, its.count);
		if (old === "unnamed") named.add(its.name);
	}
	const countNow = (name) => now.get(name) ?? 0;
	const unsure = changed.some(([old]) => old === "unnamed") && changed.some(([old, its]) => its === "empty" || isThing(old) && its !== "unnamed") || bag.tab === "equip" && (sight.opening === bag.openings || [...sight.looks.newest].some(([name, { count }]) => countNow(name) < count));
	const every = inOrder$1([
		...now.keys(),
		...sight.looks.newest.keys(),
		...sight.settled ? [] : [...stretch.gone.keys(), ...left.map(({ name }) => name)]
	]);
	for (const name of every) {
		if (alone.has(name)) continue;
		const old = sight.looks.newest.get(name), asOf = old ? Math.max(bag.asOf, old.at) : bag.asOf;
		let look = {
			at: Math.min(read.get(name) ?? empty, asOf),
			count: countNow(name),
			unnamed
		};
		if (old && sight.settled && look.at <= sight.looks.firstOf(name).at) look = {
			...look,
			at: nextUp(sight.looks.firstOf(name).at)
		};
		const names = bag.toldAs(name), here = {
			part,
			time,
			names
		};
		const itsLeft = left.filter((one) => one.name === name).map((one) => one.gone);
		const before = old ?? (sight.places.length > 0 ? noneAt(sight.start) : void 0);
		if (!before) {
			goneBefore(bag, stretch, name, itsLeft, time);
			first(stretch, sight, name, look, here);
			sight.looks.newest.set(name, look);
			continue;
		}
		const risen = look.count - before.count;
		if (risen < 0 && unnamed > before.unnamed && sight.settled) continue;
		const notTold = risen - all(names, (told) => stretch.told(told, before.at, look.at));
		const again = risen - notTold - all(names, (told) => stretch.toldNew(told, before.at, look.at));
		const fallen = old ? sight.looks.firstOf(name).count - before.count : 0;
		const more = notTold + again - Math.max(0, Math.min(again, fallen));
		const lying = sight.lying.get(name) ?? 0, back = Math.max(0, Math.min(more, lying));
		sight.lying.set(name, lying - back);
		const came = old || !hadUnnamed ? arrived.get(name) ?? 0 : look.count;
		let noGain = Math.max(0, Math.min(came, more - back));
		let [untold, backUntold] = [Math.min(notTold, more - back - noGain), Math.max(0, back - again)];
		thrownDown(bag, stretch, name, itsLeft, -untold, time);
		const carried = part !== "whole" && ((bag.less.get(name) ?? -1e400) > before.at || untold > 5 + 2 * (risen - untold));
		if (sight.settled && untold > 0 && (unsure || named.has(name) || carried)) {
			noteRise(bag, name, time, look.at, untold + backUntold, part);
			noGain += untold;
			[untold, backUntold] = [0, 0];
			sight.fell.add(name);
		}
		untold += backUntold;
		if (untold > 0 && (sight.settled || !bag.collected || untold <= 5)) {
			for (const told of names) untold -= stretch.bringForward(told, look.at, time, untold);
			noteRise(bag, name, time, look.at, untold, null);
		}
		if (sight.settled) goOn(bag, stretch, sight, name, old, look, noGain + back, here);
		else {
			sight.changed ||= risen !== 0;
			first(stretch, sight, name, look, here);
		}
		sight.looks.newest.set(name, look);
	}
	const seen = bag.seen.size;
	for (const name of sight.looks.newest.keys()) bag.seen.add(name);
	if (bag.seen.size > seen) bag.fitting.clear();
	if (!sight.settled) [sight.start, sight.firstAt] = [empty, time];
	const lost = /* @__PURE__ */ new Map();
	for (const [i, { what: old }] of sight.places.entries()) {
		const name = isThing(old) ? old.name : sight.lost.get(i);
		if (places[i]?.what === "unnamed" && name !== void 0) lost.set(i, name);
	}
	[sight.lost, sight.places, sight.at, sight.opening, sight.besideTheHand] = [
		lost,
		places,
		time,
		bag.openings,
		false
	];
	for (const name of sight.unsure) if (!alone.has(name)) sight.unsure.delete(name);
	if (!known) stretch.sights.set(part, sight);
}
/** What a picture had before the first look, and what did not only go to another place. */
function goneBefore(bag, stretch, name, left, now) {
	for (const one of left) if (mostOf(one.count) > (bag.came.get(name) ?? 0)) stretch.went(name, one, now);
}
/**
* `missing` is by how many the tab has fewer than it had and was told. What left a stack here, or in another part of the tab, was thrown down if that is as many, give or take a tenth. When the stack was only moved or read
* wrong, only what was used meanwhile is missing.
*/
function thrownDown(bag, stretch, name, left, missing, now) {
	const down = (one) => {
		if (missing < mostOf(one.count)) return false;
		stretch.went(name, one, now);
		missing -= one.count;
		return true;
	};
	for (const one of left) down(one);
	bag.left = bag.left.filter((one) => one.name !== name || !down(one.gone));
}
/** Sets what the item is compared with from now on, and notes what went. */
function goOn(bag, stretch, sight, name, old, look, noGain, now) {
	if (!old) sight.looks.first.set(name, noneAt(sight.start));
	if (noGain !== 0) {
		sight.looks.addToFirst(name, noGain);
		sight.fell.add(name);
	}
	if (!old) return;
	if (look.count < old.count) {
		sight.fell.add(name);
		if (now.part !== "whole") stretch.sights.get("whole")?.fell.add(name);
	}
	if (!bag.collected) return;
	let missing = old.count - look.count - (stretch.noted.get(name) ?? []).filter(({ at }) => at > sight.at).reduce((sum, { count }) => sum + count, 0);
	if (now.part === "whole") missing += all(now.names, (told) => stretch.told(told, sight.at, look.at));
	if (missing <= 0) return;
	const [times, count] = bag.tab === "equip" ? [missing, 1] : [1, missing];
	for (let time = 0; time < times; time += 1) if (look.count < old.count) stretch.went(name, gone(look.at, count), now.time);
	else stretch.messages.get(name)?.payBack(gone(sight.at, count), now.time);
}
/** @param unsure the part of the tab that took the rise for no gain */
function noteRise(bag, name, seen, at, count, unsure) {
	const rise = bag.rises.find((one) => one.name === name && one.seen === seen);
	if (rise) {
		[rise.count, rise.at] = [Math.max(rise.count, count), Math.min(rise.at, at)];
		if (unsure !== null) rise.unsure.push(unsure);
		return;
	}
	bag.rises = bag.rises.filter((one) => one.count !== 0 && seen <= one.seen + 4);
	if (count !== 0) bag.rises.push({
		stretch: bag.stretch,
		name,
		seen,
		at,
		count,
		unsure: unsure === null ? [] : [unsure]
	});
}
/** For each place that has another thing than in the last look: what lay there, and what lies there now. A thing that has the name again which it lost in that place is the same one. */
function changedIn(sight, places) {
	return sight.places.flatMap(({ what: old }, i) => {
		const now = places[i].what;
		if (old === now || same(old, now) || old === "unnamed" && isThing(now) && sight.lost.get(i) === now.name) return [];
		return [[old, now]];
	});
}
function first(stretch, sight, name, look, now) {
	sight.looks.first.set(name, look);
	const lying = (stretch.gone.get(name) ?? []).filter((one) => stillLies(one, now.time));
	if (lying.length > 0) {
		sight.lying.set(name, lying.reduce((sum, { count }) => sum + count, 0));
		sight.fell.add(name);
	}
	if (now.names.some((told) => stretch.told(told, look.at, now.time) !== 0)) {
		sight.fell.add(name);
		sight.changed = true;
	}
}
// progression_tracker/bag/look.ts
/** One new picture with the tab in it. */
function look(bag, time, part, places) {
	if (bag.part !== part) {
		if (bag.part === null) bag.openings += 1;
		bag.closed();
		[bag.part, bag.opened] = [part, time];
		bag.visit += 1;
	}
	const changes = take(bag, time, part, places);
	bag.before = [...places];
	if (changes.length > 0) forgetCovered(bag, time, changes);
	bag.asOf = least(bag.places.flatMap((placed, i) => {
		const now = bag.now[i];
		return placed && now && now.at === time && now.what !== "unnamed" && !equal(now.what, placed.what) ? [placed.at] : [];
	})) ?? time;
	const all = bag.places.filter((placed) => placed !== null);
	if (all.length === 30) {
		compare(bag, time, part, all, /* @__PURE__ */ new Set());
		join(bag, time, part);
	} else if (bag.ending && time - bag.opened >= 2) lookBesideTheHand(bag, time, part);
}
/** Takes in each place on which this picture and the last agree. Returns what changed. */
function take(bag, time, part, places) {
	const changes = [], lacking = [], { before } = bag;
	for (const [i, place] of places.entries()) {
		if (place === null) continue;
		const now = bag.now[i];
		if (now && place !== "unnamed" && !equal(now.what, place)) changedPlace(bag, time, part, i, now, place);
		bag.now[i] = {
			what: place,
			at: time
		};
		const [held, last, earlier] = [
			bag.places[i],
			bag.last[i],
			before?.[i]
		];
		if (!earlier || !equal(earlier, place)) {
			bag.last[i] = last ?? place;
			continue;
		}
		if (place === "unnamed" && held && isThing(held.what) && time - held.at <= 2) continue;
		if (last && !equal(last, place)) {
			changes.push([last, place]);
			lacking.push(i);
		}
		[bag.places[i], bag.last[i]] = [{
			what: place,
			at: time
		}, place];
		bag.nameless ||= place === "unnamed";
	}
	for (const i of lacking) {
		const left = bag.left.find((one) => one.part === part && one.place === i);
		if (left && (bag.came.get(left.name) ?? 0) === left.gone.came) left.gone = {
			...left.gone,
			at: time
		};
	}
	return changes;
}
/** A place has something else than when it was last read: notes what left it and what came. */
function changedPlace(bag, time, part, i, { what, at }, place) {
	const went = fewer(what, place), most = bag.collected ? 0 : 10 * Math.max(A_SHOT, time - at);
	if (isThing(what) && went > most) {
		const { name } = what, left = {
			part,
			place: i,
			name,
			gone: {
				...gone(time, went),
				stack: !bag.collected,
				came: bag.came.get(name) ?? 0
			}
		};
		const its = bag.left.findIndex((one) => one.part === part && one.place === i);
		if (its >= 0) bag.left[its] = left;
		else bag.left.push(left);
		bag.less.set(name, time);
		bag.moved = time;
	} else if (what !== "empty" && !namedAgain(bag, i, what, place)) bag.moved = time;
	if (isThing(place)) adds(bag.came, place.name, Math.max(0, fewer(place, what)));
}
/** Whether the thing in this place only got a name, or the one again that it had here. */
function namedAgain(bag, i, now, place) {
	if (same(now, place)) return true;
	const held = bag.places[i];
	return now === "unnamed" && isThing(place) && (!held || held.what === "unnamed" || same(held.what, place));
}
/** What is remembered of a covered place ends when a stack may have been moved, and for an item whose count changed. */
function forgetCovered(bag, time, changes) {
	const moved = changes.some(([old, now]) => !(same(old, now) && fewer(old, now) <= 0));
	const touched = new Set(changes.flat().filter(isThing).map(({ name }) => name));
	for (const [i, held] of bag.places.entries()) if (held && held.at !== time && (moved || isThing(held.what) && touched.has(held.what.name))) bag.places[i] = null;
}
/**
* After End a hand that rests over the tab must not keep it from being seen. What it covers is taken as it lay in the look before, unless something may have been moved since. The things under it are left alone, as nobody
* sees all of them. An empty place under it can hold more of anything by now, so beside one a look only raises counts.
*/
function lookBesideTheHand(bag, time, part) {
	const sight = bag.stretch.sights.get(part);
	if (!sight) return;
	const covered = sight.places.filter((_, i) => !bag.places[i]).map(({ what }) => what);
	if (covered.length > 10) return;
	const under = new Set(covered.filter(isThing).map(({ name }) => name)), emptyUnder = covered.includes("empty"), unnamedUnder = covered.includes("unnamed");
	const onlyEmpty = emptyUnder && !unnamedUnder && under.size === 0;
	for (const [i, { what: old }] of sight.places.entries()) {
		const now = bag.places[i]?.what;
		if (now === void 0 || equal(now, old) || same(old, now)) continue;
		const hidden = now === "empty" ? emptyUnder : now === "unnamed" ? !onlyEmpty : under.has(now.name);
		if (old !== "empty" || unnamedUnder || hidden) return;
	}
	const places = sight.places.map((was, i) => bag.places[i] ?? was);
	const alone = under, more = /* @__PURE__ */ new Set();
	if (emptyUnder) {
		const now = /* @__PURE__ */ new Map();
		for (const { what } of places) if (isThing(what)) adds(now, what.name, what.count);
		for (const name of inOrder$1([...now.keys(), ...sight.looks.newest.keys()])) {
			const before = sight.looks.newest.get(name) ?? noneAt(sight.start);
			((now.get(name) ?? 0) - before.count > bag.toldAs(name).reduce((all, one) => all + bag.stretch.told(one, before.at, time), 0) ? more : alone).add(name);
		}
	}
	compare(bag, time, part, places, alone);
	sight.besideTheHand = true;
	for (const name of more) if (!alone.has(name)) sight.unsure.add(name);
}
/** The top and the end of a tab, seen soon after each other, make one look at the whole tab when they fit in just one way. */
function join(bag, time, part) {
	if (part !== 15 && part !== 166) return;
	const [top, end] = [bag.stretch.sights.get(15), bag.stretch.sights.get(166)];
	if (!top || !end || top.besideTheHand || end.besideTheHand) return;
	const older = Math.min(top.at, end.at);
	if (older < time - 10 || older <= bag.moved) return;
	const fits = (bag.rows === null ? Array.from({ length: 5 }, (_, row) => row + 1) : [bag.rows]).flatMap((rows) => {
		const landed = overlap(bag, top.places, end.places, rows);
		return landed === null ? [] : [{
			rows,
			landed
		}];
	});
	const [only] = fits;
	if (fits.length !== 1 || !only || only.landed !== 0) return;
	const cut = only.rows * 5;
	const both = top.places.slice(cut).map((one, i) => better(one, end.places[i]));
	bag.rows = only.rows;
	compare(bag, time, "whole", [
		...top.places.slice(0, cut),
		...both,
		...end.places.slice(30 - cut)
	], /* @__PURE__ */ new Set());
}
/**
* How many things landed in places of both between their readings, or null when they do not fit. They fit when no place differs in its item, no stack changed by more than comes or goes in that time, and enough different
* names are in common. A thing without a name may be any.
*/
function overlap(bag, top, end, rows) {
	const names = /* @__PURE__ */ new Set();
	let landed = 0;
	for (const [i, one] of top.slice(rows * 5).entries()) {
		const other = end[i], [old, now] = other.at < one.at ? [other, one] : [one, other];
		if (isThing(old.what) && isThing(now.what)) {
			if (old.what.name !== now.what.name) return null;
			const risen = now.what.count - old.what.count;
			if (risen < (bag.collected ? 0 : -5) || risen > 5 + bag.stretch.told(now.what.name, old.at, now.at)) return null;
			names.add(now.what.name);
		} else if (old.what === "empty") landed += now.what === "empty" ? 0 : 1;
		else if (now.what === "empty") return null;
	}
	return names.size >= 3 ? landed : null;
}
/** The newer reading of a place in both halves, but never one without the name that the other has. */
function better(one, other) {
	if (one.what === "unnamed" !== (other.what === "unnamed")) return one.what === "unnamed" ? other : one;
	return other.at > one.at ? other : one;
}
// progression_tracker/bag/index.ts
var nothing = () => Array(30).fill(null);
/** One tab. The other files here work on its fields, and everybody else uses its functions alone, besides `start`, `ending`, `changes` and `unnamed`. */
var Bag = class {
	tab;
	start;
	/** After End, when the player only shows the tab once more. */
	ending = false;
	/** Goes up whenever a count or a mark may be another one. */
	changes = 0;
	/** How many things of the newest look have no name here. */
	unnamed = 0;
	/** Whether its things are only collected; else they are also used up. */
	collected;
	/** All that was told. */
	messages = /* @__PURE__ */ new Map();
	/** The names among them that the game shortened and that could be several things. */
	short = /* @__PURE__ */ new Set();
	/** The names of which a message told more than one. */
	several = /* @__PURE__ */ new Set();
	/** Of a kept session: what its bag had more than the messages, and what was used. */
	kept = /* @__PURE__ */ new Map();
	/** All but the last. */
	over = [];
	/** The last one, in which comparing goes on. */
	stretch = new Stretch();
	/** What was found for all stretches but the last two, until one of them changes. */
	longOver = /* @__PURE__ */ new Map();
	rises = [];
	firstMessage = 1e400;
	/** Which part is in sight, or null. */
	part = null;
	/** When it came into sight. */
	opened = 0;
	/** The last picture. */
	before = null;
	places = nothing();
	/** What each place had, also if it was read only once or is forgotten since. */
	last = nothing();
	/** What each place had when it was last read in any picture, and when that was. */
	now = nothing();
	/**
	* Of which thing several left a stack from one picture to the next, until a look shows whether the tab lacks them: thrown down, handed in, moved or read wrong. In the use tab only when they are more than anybody uses in
	* that time. In the order in which each place first had one.
	*/
	left = [];
	/** The names of all looks. */
	seen = /* @__PURE__ */ new Set();
	/** Which things of all looks a shortened name could be, until there is another name. */
	fitting = /* @__PURE__ */ new Map();
	/** How many more of a thing the places have than when this part came into sight, without those that left. */
	came = /* @__PURE__ */ new Map();
	/** When some of a thing were last seen to leave a place: moved, put onto others, or gone. */
	less = /* @__PURE__ */ new Map();
	/** When something was last seen to leave its place. */
	moved = -1e400;
	/** Up to when the newest look knows the tab. */
	asOf = 1e400;
	/** How often the tab came into sight, in whichever part. */
	openings = 0;
	visit = 0;
	/** Whether anything in the tab had no name at any time, longer than for a moment. */
	nameless = false;
	/** How many rows further down the end of a larger tab lies than its top, once that is known. */
	rows = null;
	/** @param start when the session began, or last went on */
	constructor(tab, start) {
		this.tab = tab;
		this.start = start;
		this.collected = tab !== "use";
	}
	/** Counts from before, of a session that was kept. No look of that time is known, so there is no mark from here on. */
	keep(name, gained, used, messages) {
		this.changes += 1;
		this.kept.set(name, sum(this.kept.get(name) ?? [0, 0], [gained - messages, used]));
		this.#tell(name, messages);
		this.firstMessage = -1e400;
	}
	#tell(name, count) {
		adds(this.messages, name, count);
		if (name.endsWith("...")) this.short.add(name);
	}
	/** A message. One of a gain that the bag showed already, a moment before, belongs to that look. */
	told(time, name, count) {
		this.changes += 1;
		this.#tell(name, count);
		if (count > 1) this.several.add(name);
		this.firstMessage = Math.min(this.firstMessage, time);
		this.rises = this.rises.filter((rise) => rise.count !== 0 && time <= rise.seen + 4);
		if (this.collected && count > 1) {
			const isCertain = (left) => left.name === name && asMany(count, left.gone.count), certain = this.left.filter(isCertain);
			this.left = this.left.filter((left) => !isCertain(left));
			for (const left of certain) this.stretch.went(name, left.gone, time);
		}
		let again = this.stretch.payBack(name, time, count);
		for (const rise of this.rises) {
			if (count === 0) break;
			if (rise.name !== name && !begins(rise.name, name)) continue;
			const matched = Math.min(count, rise.count), { stretch } = rise;
			rise.count -= matched;
			stretch.add(name, Math.min(time, rise.at), matched, Math.min(again, matched));
			for (const part of rise.unsure) stretch.sights.get(part)?.looks.addToFirst(rise.name, -matched);
			if (time > rise.seen + 2) stretch.sights.get("whole")?.unsure.add(rise.name);
			count -= matched;
			again -= Math.min(again, matched);
			if (stretch !== this.stretch && stretch !== this.over.at(-1)) this.longOver.clear();
		}
		if (count !== 0) this.stretch.add(name, time, count, again);
	}
	/** One new picture with the tab in it. `part` is null when it cannot be told; such a picture says nothing. Of `places` each that was not read is null. */
	look(time, part, places) {
		if (part === null) this.before = null;
		else look(this, time, part, places);
	}
	/** The tab, or this part of it, is out of sight. */
	closed() {
		[this.part, this.before] = [null, null];
		[this.places, this.last, this.now] = [
			nothing(),
			nothing(),
			nothing()
		];
		this.came.clear();
	}
	/** Comparing begins anew: what happens to the bag now is no gain and no loss. What was found stays. `another`: it may be another character's, whose tab can be of another size. */
	forget(another) {
		this.closed();
		this.changes += 1;
		if (another) this.rows = null;
		if (this.stretch.sights.size > 0) {
			const before = this.over.at(-1);
			if (before) for (const [name, found] of this.longOver) this.longOver.set(name, sum(found, correction(this, before, name)));
			const gone = another ? [] : [...this.stretch.gone].map(([name, its]) => [name, its.map((one) => ({
				...one,
				earlier: true
			}))]);
			this.over.push(this.stretch);
			this.stretch = new Stretch(new Map(gone));
		}
		this.firstMessage = -1e400;
	}
	/** The names by which messages may tell of this thing. */
	toldAs(name) {
		return [name, ...inOrder$1(this.short).filter((short) => begins(name, short))];
	}
	/** The names of all that was seen or told, in their order. */
	names() {
		return inOrder$1([...this.seen, ...this.messages.keys()]);
	}
	/** Whether any look was made, also before comparing began anew. */
	wasSeen() {
		return [...this.over, this.stretch].some(({ sights }) => sights.size > 0);
	}
	/**
	* How many were gained, and how many were used or are gone (0 for a tab whose things are only collected). What was told by a shortened name counts with the one thing in the bag that it fits; where it fits several, it has
	* a count of its own.
	*/
	count(name) {
		return count(this, name);
	}
	/** How many of this thing's count were told. */
	toldOf(name) {
		return toldOf(this, name);
	}
	/** For each part of the tab that was seen since comparing began: when it was last seen. */
	looked() {
		return [...this.stretch.sights].map(([part, { at }]) => [part, at]);
	}
	/** Whether the whole tab was seen soon after Start and before any message, and comparing did not begin anew since. */
	fromTheStart() {
		return fromTheStart(this);
	}
	/**
	* Whether the count is the difference between two looks at the whole tab, the first soon after Start and before any message. A thing without a name can be more of anything, so there is none once one was seen, also if it
	* has a name by now or lies elsewhere. Nor is there one after a message of several: what is collected drops one at a time, so they had been thrown down, or were given.
	*/
	checked(name) {
		return checked(this, name);
	}
};
// progression_tracker/looks.ts
/** The places of an NPC's shop and a player's, as in the state. */
var SHOPS = ["shop", "player_shop"];
/** Seconds after a shop was last seen in which it still counts as open. While the mouse covers the coin by which a shop is found, it looks closed, and what is sold or bought then would count as used or gained. */
var STILL_OPEN = 5;
/** Seconds after which a single thing that nobody can tell is covered or not is taken to be in plain view. */
var ALONE = 2;
/** The inventory's tabs in which drops are counted, as the inventory's value names them. */
var TABS = [
	"equip",
	"use",
	"etc"
];
var newBags = () => TABS.map((tab) => new Bag(tab, 0));
var bagOf = (bags, tab) => bags.find((bag) => bag.tab === tab);
/** Which of them were seen of this tab after a time, since comparing began. */
function ends(bag, since) {
	const looked = bag.looked(), was = (part) => looked.some(([one, at]) => one === part && at > since);
	return [
		was("whole"),
		was(15),
		was(166)
	];
}
function seen(bag) {
	const [whole, top, end] = ends(bag, -1e400);
	if (whole || top && end) return "all";
	if (top) return "not its end";
	return bag.looked().length > 0 ? "a part" : "nothing";
}
var Looks = class {
	/** When the last picture that was given on was looked at. */
	#taken = -1e400;
	#shopSeen = -1e400;
	#unsure = null;
	#lookedAt;
	constructor(lookedAt) {
		this.#lookedAt = lookedAt;
	}
	shopOpen(now) {
		return now - this.#shopSeen <= STILL_OPEN;
	}
	/** Called before each drawing. `counts`: whether the session runs. While it does not, only a shop is noticed. */
	see(bags, state, counts) {
		if (SHOPS.some((shop) => Object.hasOwn(state.areas, shop))) this.#shopSeen = state.time;
		if (!counts) return;
		if (this.shopOpen(state.time)) {
			for (const bag of bags) bag.forget(false);
			return;
		}
		const { inventory, inventory_part: part } = state.values, looked = this.#lookedAt(state, "inventory");
		if (!inventory?.visible || looked === null) {
			close(bags, null);
			return;
		}
		if (!part || looked <= this.#taken) return;
		this.#taken = looked;
		const { tab, slots } = inventory.value;
		if (tab === null) return;
		close(bags, tab);
		const bag = bagOf(bags, tab);
		if (!bag) return;
		const here = part.visible && part.read_at >= inventory.read_at ? part.value : null;
		bag.look(looked, here, this.#places(tab, here, slots, looked));
	}
	#places(tab, part, slots, now) {
		const places = slots.map((slot) => placeOf(tab, slot)), unread = places.flatMap((place, at) => place === null ? [at] : []);
		const [place] = unread, slot = unread.length === 1 ? slots[place] : void 0;
		if (place === void 0 || !slot || slot.name || typeof slot.covered === "boolean") this.#unsure = null;
		else if (this.#unsure?.tab !== tab || this.#unsure.part !== part || this.#unsure.place !== place) this.#unsure = {
			tab,
			part,
			place,
			since: now
		};
		else if (now - this.#unsure.since >= ALONE) places[place] = "unnamed";
		return places.length === 30 ? places : Array(30).fill(null);
	}
};
/** Every tab but this one is out of sight. */
function close(bags, but) {
	for (const bag of bags) if (bag.tab !== but) bag.closed();
}
/** What a slot holds, or null when it was not read. */
function placeOf(tab, { empty, name, count, covered }) {
	if (empty) return "empty";
	if (name) {
		const its = tab === "equip" ? 1 : count;
		return its === null ? null : {
			name,
			count: its
		};
	}
	return covered === false ? "unnamed" : null;
}
// progression_tracker/texts.ts
/** To the nearest whole number, and halves to the even one. Never -0. */
function rounded(number) {
	const below = Math.floor(number), over = number - below;
	return (over < .5 || over === .5 && below % 2 === 0 ? below : below + 1) + 0;
}
/** How often `of`, which is above 0, goes into the number, and what is left: down also below 0. */
function divided(number, of) {
	const over = number % of, rest = over < 0 ? over + of : over;
	return [Math.round((number - rest) / of), rest];
}
var two = (number) => String(number).padStart(2, "0");
/** "1 h 05 min", and below an hour "5 min 09 s". */
function duration(seconds) {
	const [minutes, rest] = divided(seconds, 60);
	if (minutes < 60) return `${minutes} min ${two(Math.trunc(rest))} s`;
	return `${Math.floor(minutes / 60)} h ${two(minutes % 60)} min`;
}
/** The same without the seconds, which on the card would change all the time in the first hour. */
var inMinutes = (seconds) => seconds >= 3600 ? duration(seconds) : `${divided(seconds, 60)[0]} min`;
/** A whole number with a comma after each three digits. */
var grouped = (number) => String(number).replace(/\B(?=(\d{3})+$)/g, ",");
/** The same for any number, rounded to a whole one. What was below 0 keeps its sign, also as "-0". */
function groupedWhole(number) {
	return `${number < 0 || Object.is(number, -0) ? "-" : ""}${grouped(Math.abs(rounded(number)))}`;
}
// progression_tracker/panel.ts
/** Seconds for which the panel asks for the inventory. */
var ASK_FOR = 300;
/**
* EXP is counted from the EXP and its percentage, without the level (docs/design.md, section 7.2). While the level is not read, the EXP still waits at times: below 0.5% at the start of a stint or after a level-up, and while
* a change is held or the character is checked. The panel says so once the EXP has read without being counted for `WAIT` seconds, since the mouse pointer can rest on the level for a moment. The EXP may go unread for
* `EXP_GAP` seconds meanwhile.
*/
var WAIT = 5;
var EXP_GAP = 1;
/** It is counted, in one lump if need be, once it can be told again. */
var WAITS = "EXP waits: level not read";
/** @internal */
var ASKS = "Open your inventory and show equip, use and etc. Scroll each to its end, and show it again before you sell.";
/** @internal */
var ASKS_AGAIN = "Show equip, use and etc again, so that new drops are checked";
/** On the card each stands on one line with its button, also in a window of 1,280 pixels and with Windows' own letters. @internal */
var ASKS_SHORT = "Show your equip, use and etc tabs, each to its end ";
/** @internal */
var ASKS_AGAIN_SHORT = "Show equip, use and etc again, to check new drops ";
/** What the player reads while the session waits. It goes on by itself, which a paused one does not. @internal */
var WAITS_FOR_A_FIGHT = "waiting for a fight";
/** What a session does, in words that stand alone. */
var inWords = (status) => status === "waits" ? WAITS_FOR_A_FIGHT : status;
/** The time is that of fighting alone while the switch is on, and the numbers' names say so. */
var perHourOf = (isOnlyFighting) => isOnlyFighting ? "per fighting hour" : "per hour";
/** While a click on "Start session" or "Clear" waits for the files. @internal */
var SAVING = "saving the last session…";
/** A row whose letters stand under each other, as all of this panel did before there were parts. */
var row = (text) => ofPieces([{ text }]);
var ofPieces = (pieces) => ({
	type: "row",
	pieces,
	mono: true,
	mark: "none",
	tone: "neutral"
});
var bad = (text) => ({
	...row(text),
	tone: "bad"
});
var wrapped = (...pieces) => ({
	type: "row",
	pieces,
	wrap: true
});
/** "equip, use and etc". @internal */
var named = (tabs) => tabs.length < 2 ? tabs.join("") : `${tabs.slice(0, -1).join(", ")} and ${tabs.at(-1)}`;
/** A thing's row, once a tab of the inventory was seen. `inTwoTabs`: another row has the same name. */
function said({ name, tab, gained, used, checked }, inTwoTabs) {
	const its = inTwoTabs && tab !== "" ? `${name} (${tab})` : name;
	if (checked) return `${its}: ${grouped(gained)} (checked in your bag)`;
	if (used === 0) return `${its}: at least ${grouped(gained)}`;
	return `${its}: ${gained === 0 ? "" : `at least ${grouped(gained)} gained, `}at least ${grouped(used)} used or gone`;
}
/** How many things in the inventory have no name, so that nobody can tell how many came. */
function nameless({ things }) {
	const found = things.bags.filter(({ unnamed }) => unnamed !== 0), [first] = found;
	if (!first) return null;
	if (found.length > 1) return wrapped({ text: `Things without a name here: ${found.map(({ tab, unnamed }) => `${tab} ${unnamed}`).join(", ")}. Their drops count only from messages` });
	const { tab, unnamed } = first;
	return wrapped({ text: unnamed === 1 ? `${tab}: 1 thing has no name here, so its drops count only from messages` : `${tab}: ${unnamed} things have no name here, so their drops count only from messages` });
}
/** How many items were gained, and "at least " before it where a tab of the inventory was seen and the count is not sure. */
function allItems({ things }) {
	const all = (counts) => counts.reduce((sum, one) => sum + one, 0);
	if (!things.looked()) return ["", all(things.mostFirst().map(([, count]) => count))];
	const counts = things.counts();
	return [counts.every(({ checked }) => checked) && things.bags.every((bag) => bag.fromTheStart()) ? "" : "at least ", all(counts.map(({ gained }) => gained))];
}
/** Once a tab of the inventory was seen, each count says how sure it is. */
function items(session) {
	const { things } = session, [atLeast, total] = allItems(session), first = row(`items                   ${atLeast}${grouped(total)}`);
	if (!things.looked()) return [first, ...things.mostFirst().map(([name, count]) => row(`${grouped(count).padStart(5)} × ${name}`))];
	const counts = things.counts(), times = /* @__PURE__ */ new Map();
	for (const { name } of counts) times.set(name, (times.get(name) ?? 0) + 1);
	return [
		first,
		...counts.map((count) => wrapped({ text: said(count, times.get(count.name) > 1) })),
		nameless(session)
	];
}
/** How many seconds until the next level. From the EXP and its percentage, since there is no table of the EXP each level needs yet. */
function toLevel({ values: { exp, exp_percent: percent } }, perHour) {
	return perHour && percent?.value && exp ? (exp.value * 100 / percent.value - exp.value) / perHour * 3600 : null;
}
/** Those of the session as it is now, on the panel and on the card. */
function buttons({ session, ended, press }) {
	const start = {
		button: "Start session",
		action: press.start
	};
	if (!session) return [start];
	if (ended) return [start, {
		button: "Clear",
		action: press.clear
	}];
	return [session.runningSince === null ? {
		button: "Resume",
		action: press.resume
	} : {
		button: "Pause",
		action: press.pause
	}, {
		button: "End",
		action: press.end
	}];
}
var SEEN_SO_FAR = {
	all: (tab) => tab,
	"not its end": (tab) => `${tab} (not its end)`,
	"a part": (tab) => `${tab} (only a part)`,
	nothing: () => null
};
var Panel = class {
	/** Of the last drawing with a session. Without one the card asks for nothing of it. */
	found = {
		unread: null,
		request: [],
		exp: null,
		mesos: null,
		toLevel: null
	};
	#tracker;
	#isInAPage;
	/** Since when the level is not read, and when the accepted EXP was read then. */
	#unreadSince = null;
	/** The last drawing at which the EXP read. */
	#expRead = null;
	constructor(tracker, isInAPage) {
		this.#tracker = tracker;
		this.#isInAPage = isInAPage;
	}
	rows(state) {
		const tracker = this.#tracker;
		tracker.takeIn(state);
		const { session, now, notice } = tracker, its = notice === "" ? null : bad(notice);
		if (!session) return [ofPieces(buttons(tracker)), its];
		const [exp, mesos] = session.perHour(now), unread = this.#levelUnread(state), { asks, request } = this.#asks(state.scale);
		this.found = {
			unread,
			request,
			exp,
			mesos,
			toLevel: toLevel(state, exp)
		};
		const status = tracker.status(), of = perHourOf(tracker.isOnlyFighting()), perHour = (what, rate) => `${`${what} ${of}`.padEnd(24)}${rate ? groupedWhole(rate) : "-"}`;
		return [
			ofPieces(buttons(tracker)),
			...asks,
			its,
			tracker.isSlow() && row("saving the last session…"),
			row(`${(status === "waits" ? WAITS_FOR_A_FIGHT : `session ${status}`).padEnd(24)}${duration(session.length(now))}`),
			row(`EXP gained              ${grouped(session.exp)}${session.lost === 0 ? "" : `   lost ${grouped(session.lost)}`}`),
			unread === null ? null : bad(unread),
			row(perHour("EXP", exp)),
			row(`time to level           ${this.found.toLevel === null ? "-" : duration(this.found.toLevel)}`),
			row(`mesos                   ${grouped(session.mesos)}`),
			row(perHour("mesos", mesos)),
			...items(session)
		];
	}
	/** What asks the player to show the inventory, if anything: for the panel, and in the card's shorter words. */
	#asks(scale) {
		const tracker = this.#tracker, { session, now, asksSince, press } = tracker, nothing = {
			asks: [],
			request: []
		};
		const tabs = tracker.stillWaitsFor();
		if (tabs) {
			const onceMore = [{ text: `Show ${named(tabs)} once more, or click ` }, {
				button: "Finish",
				action: press.finish
			}];
			return {
				asks: [wrapped(...onceMore)],
				request: onceMore
			};
		}
		if (!session || session.runningSince === null || asksSince === null) return nothing;
		if (session.things.looks.shopOpen(now) || this.#isInAPage && scale === 1) return nothing;
		const shown = session.things.bags.map((bag) => ({
			tab: bag.tab,
			seen: seen(bag)
		}));
		if (now - asksSince >= ASK_FOR || shown.every(({ seen }) => seen === "all")) {
			tracker.asksSince = null;
			return nothing;
		}
		const soFar = shown.map(({ tab, seen }) => SEEN_SO_FAR[seen](tab)).filter((one) => one !== null), notNow = {
			button: "Not now",
			action: press.notNow
		};
		const second = soFar.length > 0 ? [{ text: `seen: ${soFar.join(", ")}   ` }, notNow] : [notNow];
		return {
			asks: [wrapped({ text: tracker.asksAgain ? ASKS_AGAIN : ASKS }), wrapped(...second)],
			request: [{ text: tracker.asksAgain ? ASKS_AGAIN_SHORT : ASKS_SHORT }, notNow]
		};
	}
	/**
	* What to say under EXP gained when the EXP waits because the level is not read, or null. That is so while the EXP reads, the level does not, and the accepted EXP is not refreshed (it is read anew whenever a change is
	* accepted, with or without a level). Called at every drawing of a session, so that it starts again.
	*/
	#levelUnread({ time, areas, values }) {
		const { session, ended } = this.#tracker, areaOf = (name) => Object.hasOwn(areas, name) ? areas[name] : void 0;
		const exp = areaOf("exp_text"), level = areaOf("level_badge"), expReads = exp?.reason === "";
		if (expReads) this.#expRead = time;
		const isGap = !expReads && this.#unreadSince !== null && this.#expRead !== null && time - this.#expRead <= EXP_GAP;
		if (ended || session?.runningSince == null || level?.reason === "" || expReads && !level || !expReads && !isGap) {
			this.#unreadSince = null;
			return null;
		}
		const expReadAt = values.exp?.read_at ?? null;
		if (this.#unreadSince?.expReadAt !== expReadAt) this.#unreadSince = expReads ? {
			time,
			expReadAt
		} : null;
		return this.#unreadSince && time - this.#unreadSince.time >= WAIT ? WAITS : null;
	}
};
// progression_tracker/card.ts
/** Seconds: its numbers per hour are made anew at most so often, all at once. At every drawing they changed several times a second. */
var NEW_NUMBERS = 10;
/** Seconds: the time to the next level is left out from here on: in town it rises to days, which tells nothing. */
var FAR = 36e3;
/** A figure on the card always has a line below it, so that nothing moves when one comes or goes. */
var NOTHING_BELOW = "\xA0";
var NONE = {
	text: "–",
	note: NOTHING_BELOW
};
var Card = class {
	#tracker;
	#panel;
	#leafpeek;
	#numbers = null;
	constructor(tracker, panel, leafpeek) {
		[this.#tracker, this.#panel, this.#leafpeek] = [
			tracker,
			panel,
			leafpeek
		];
	}
	/** From the drawing just made: always the same six parts, so that nothing on the page moves. It changes nothing that the panel or the kept session shows. */
	parts() {
		const tracker = this.#tracker, { session, now, notice } = tracker, says = (text) => [{ text }];
		if (!session) return this.#card("no session", [
			NONE,
			NONE,
			NONE,
			NONE
		], says(notice || "A session counts the EXP, mesos and items that you gain"));
		const numbers = this.#made(), { unread, request } = this.#panel.found;
		const exp = {
			number: session.exp,
			note: unread ?? (session.lost === 0 ? NOTHING_BELOW : `lost ${grouped(session.lost)}`)
		};
		const figures = [
			unread === null ? exp : {
				...exp,
				tone: "warning"
			},
			this.#anHour(numbers.exp, numbers.expAverage),
			{
				number: session.mesos,
				note: NOTHING_BELOW
			},
			this.#anHour(numbers.mesos, numbers.mesosAverage)
		];
		const gained = () => {
			const [atLeast, items] = allItems(session), { toLevel } = numbers;
			return `${atLeast}${grouped(items)} item${items === 1 ? "" : "s"} gained${toLevel !== null && toLevel >= 0 && toLevel < FAR ? `, level in ${duration(toLevel)}` : ""}`;
		};
		const last = notice ? says(notice) : tracker.isSlow() ? says(SAVING) : request.length > 0 ? request : says(gained());
		return this.#card(`${inWords(tracker.status())}, ${inMinutes(Math.max(0, session.length(now)))}`, figures, last);
	}
	#card(status, figures, last) {
		const of = perHourOf(this.#tracker.isOnlyFighting());
		return [
			{
				type: "row",
				pieces: [...buttons(this.#tracker), { text: `  ${status}` }],
				wrap: true,
				tone: "neutral"
			},
			...[
				"EXP gained",
				`EXP ${of}`,
				"Mesos gained",
				`Mesos ${of}`
			].map((label, at) => ({
				type: "stat",
				label,
				value: figures[at]
			})),
			{
				type: "row",
				pieces: last,
				wrap: true,
				mark: "auto",
				tone: this.#tracker.notice === "" ? "neutral" : "bad"
			}
		];
	}
	/** A figure per hour in a session: large the rate of the last 10 minutes, below it the average, both to three figures, and exact when pointed at. */
	#anHour(rate, average) {
		const { price } = this.#leafpeek.format;
		const exact = [[rate, "in the last 10 minutes"], [average, "over the session"]].flatMap(([number, of]) => number === null ? [] : [`${groupedWhole(number)} ${of}`]);
		return {
			text: rate === null ? "–" : price(rate),
			unit: "last 10 min",
			note: average === null ? NOTHING_BELOW : `${price(average)} over the session`,
			...exact.length > 0 && { hint: `Per hour: ${exact.join(", ")}` }
		};
	}
	/** Those of the last drawing in which they were made, until `NEW_NUMBERS` seconds have passed or the session began, paused, went on or ended, or the game went or came back. Not at each sign of fighting, which would be several times a second. */
	#made() {
		const { session, sessionNumber, ended, now } = this.#tracker, { found } = this.#panel;
		const of = [
			sessionNumber,
			session.runningSince,
			session.isHeldSince,
			ended
		].join(), kept = this.#numbers;
		if (kept?.of === of && now >= kept.made && now - kept.made < NEW_NUMBERS) return kept;
		const seconds = session.length(now), average = (gained) => seconds >= this.#leafpeek.helpers.RateTracker.shortest ? gained * 3600 / seconds : null, [exp, mesos] = session.inItsTime;
		return this.#numbers = {
			of,
			made: now,
			exp: found.exp,
			mesos: found.mesos,
			expAverage: average(exp),
			mesosAverage: average(mesos),
			toLevel: found.toLevel
		};
	}
};
// progression_tracker/kept.ts
/** The first number that 64 bits cannot hold. */
var BEYOND = 2 ** 63;
var isFields$1 = (value) => typeof value === "object" && value !== null && !Array.isArray(value);
var isWhole = Number.isSafeInteger;
var isText = (value) => typeof value === "string";
/** Whether it is missing or of this kind. null is not missing. */
var mayBe = (value, is) => value === void 0 || is(value);
var isPart = (part) => isFields$1(part) && mayBe(part.tab, isText) && mayBe(part.used, isWhole) && mayBe(part.by_messages, isWhole) && isWhole(part.count);
function isItem(item) {
	if (!isFields$1(item) || !isText(item.name) || !isWhole(item.count) || !(item.game_id === null || mayBe(item.game_id, isWhole))) return false;
	const parts = item.tabs === void 0 ? [item] : item.tabs;
	return Array.isArray(parts) && parts.length > 0 && parts.every(isPart);
}
/** Whether every value is of the right kind. */
function isKept(saved) {
	if (!isFields$1(saved) || !isText(saved.started) || ![saved.ended, saved.time].every((text) => mayBe(text, isText)) || ![saved.exp_apart, saved.mesos_apart].every((apart) => mayBe(apart, isWhole))) return false;
	const { seconds, exp, exp_lost: lost, mesos, items } = saved;
	return typeof seconds === "number" && Math.abs(seconds) < BEYOND && isWhole(exp) && isWhole(lost) && isWhole(exp - lost) && isWhole(mesos) && Array.isArray(items) && items.every(isItem);
}
// progression_tracker/saving.ts
var [CURRENT, LIST] = ["current.json", "sessions.jsonl"];
/** A list that became full, with its number. */
var FULL_LIST = /^sessions-(\d{1,15})\.jsonl$/;
/** Bytes that LeafPeek lets one file have. */
var LARGEST = 1e6;
var [LINE_FEED, RETURN] = [10, 13];
/** What the player reads. Each is one line. */
var KEPT = "kept from before; click Resume to go on";
var NOT_SAVED = "could not save the session: ";
var COPY_IS_LEFT = "the last session is saved, but its copy (current.json) could not be removed yet";
var reasonOf = (error) => error?.reason;
var notSaved = (error) => NOT_SAVED + (reasonOf(error) === "no room" ? "there is no room" : "LeafPeek could not write the file");
/** Whether this notice is about saving, and goes once that works again. */
var isAboutSaving = (notice) => notice.startsWith(NOT_SAVED) || notice === COPY_IS_LEFT;
var Saving = class {
	#files;
	#says;
	/** False when current.json could not be opened, or was damaged and could not be moved aside, so it must not be touched. */
	#keeps = true;
	/** Is kept once all that was begun is done. One thing is done after the other. */
	#last = Promise.resolve();
	/** The save of current.json that has not begun, with the newest text for it. So only one waits, however long a file gives no answer. */
	#waiting = null;
	#owes = false;
	/** What is to be done with a current.json whose session is in the list. One whose values are not those of its line is never removed. */
	#copy = null;
	/** An ended session that was found in current.json at the start, as it lies there, until it is put away. Nothing changes it any more. */
	#found = null;
	/** @param says takes a notice for the player, or "" when saving went well */
	constructor(files, says) {
		this.#files = files;
		this.#says = says;
	}
	/** Whether the last write of the session that goes on was refused. */
	get owes() {
		return this.#owes;
	}
	/** Whether current.json still has a session that is in the list. */
	get copyIsLeft() {
		return this.#copy !== null;
	}
	/** Does this once all that was begun before is done. */
	#inTurn(does) {
		const comes = this.#last.then(does);
		this.#last = comes.catch(() => void 0);
		return comes;
	}
	/** The session that was kept, if there is one to show. A damaged one is set aside. One with an end is still to be put away. */
	async open() {
		let text = "";
		try {
			text = await this.#files.read(CURRENT);
		} catch (error) {
			if (reasonOf(error) !== "no text") {
				this.#keeps = false;
				this.#says("the kept session could not be opened (LeafPeek could not read the file); it is not written over this run");
				return null;
			}
		}
		if (text === null) return null;
		const kept = valueOf(text);
		if (!isKept(kept)) {
			try {
				this.#says(`the kept session could not be read; it is kept as ${await this.#setAside("current-damaged")}`);
			} catch {
				this.#keeps = false;
				this.#says("the kept session could not be read or moved aside (LeafPeek could not move the file); it is not written over this run");
			}
			return null;
		}
		if (kept.ended) {
			this.#found = kept;
			return kept;
		}
		const length = (session) => typeof session.seconds === "number" ? Math.max(0, session.seconds) : -1;
		if (await this.#isInALList((line) => line.started === kept.started && length(line) >= length(kept)).catch(() => false)) {
			this.#copy = "move";
			await this.clean();
			return null;
		}
		this.#says(KEPT);
		return kept;
	}
	/** Moves current.json to the first of these names that is free, for a person to look at. Gives that name. */
	async #setAside(as) {
		const names = (await this.#files.list()).map(({ name }) => name);
		for (let number = 1;; number += 1) {
			const name = `${as}${number === 1 ? "" : `-${number}`}.json`;
			if (names.includes(name)) continue;
			await this.#files.move(CURRENT, name);
			return name;
		}
	}
	/** The names of the lists that became full, with their numbers. */
	async #fullLists() {
		return (await this.#files.list()).flatMap(({ name }) => {
			const number = FULL_LIST.exec(name)?.[1];
			return number === void 0 ? [] : [{
				name,
				number: Number(number)
			}];
		});
	}
	/** Whether a line of a list is such a one. A full list that cannot be read is passed over. That sessions.jsonl cannot be read is an error, since it can have the line. */
	async #isInALList(isIt) {
		const has = async (name) => (await this.#linesOf(name)).some((text) => {
			const line = valueOf(text.replace(/^\ufeff/, ""));
			return isFields(line) && isIt(line);
		});
		if (await has(LIST)) return true;
		for (const { name } of await this.#fullLists()) if (await has(name).catch(() => false)) return true;
		return false;
	}
	/** The lines of a list. In one that is no text, those that are none are passed over. */
	async #linesOf(name) {
		try {
			return (await this.#files.read(name) ?? "").split(/[\r\n]/);
		} catch (error) {
			if (reasonOf(error) !== "no text") throw error;
		}
		return linesIn(await this.#files.readBytes(name) ?? /* @__PURE__ */ new Uint8Array());
	}
	/** Writes the session that goes on, so that a crash does not lose it. It takes the place of one that still waits. */
	keep(session) {
		if (!this.#keeps) return;
		const text = JSON.stringify(session);
		if (this.#waiting) {
			this.#waiting.text = text;
			return;
		}
		const save = this.#waiting = { text };
		this.#inTurn(async () => {
			const { text } = save;
			if (text === null) return;
			this.#waiting = null;
			try {
				await this.#files.write(CURRENT, text);
			} catch (error) {
				this.#owes = true;
				this.#says(notSaved(error));
				return;
			}
			[this.#owes, this.#copy] = [false, null];
			this.#says("");
		});
	}
	/**
	* Puts an ended session away. Gives whether its line is in the list now. If not, nothing is lost, and it can be tried again: each time from the beginning, since a message that came late can have changed the session.
	*
	* What is given to `keep` before this is over is written after it.
	*/
	putAway(ended) {
		if (this.#waiting) this.#waiting.text = null;
		this.#waiting = null;
		return this.#inTurn(async () => {
			try {
				if (!this.#found) await this.#writeTheEnd(ended);
				const there = this.#found && await this.#isThere(this.#found, ended);
				if (there) this.#copy = there;
				else await this.#add(ended);
			} catch (error) {
				this.#says(notSaved(error));
				return false;
			}
			this.#found = null;
			if (this.#keeps) this.#copy ??= "remove";
			await this.#clean();
			return true;
		});
	}
	/** So that the next start finds the session with its end if LeafPeek stops before the line is there, and knows it again if it stops after that. When it is refused, the line is added all the same. */
	async #writeTheEnd(ended) {
		if (!this.#keeps) return;
		try {
			await this.#files.write(CURRENT, JSON.stringify(ended));
			this.#copy = null;
		} catch {}
	}
	/**
	* What is to be done with the copy of a session from the start when a list has it already, or null. A line is its own as it lies in current.json, or as this version writes it, which can have more in it.
	*
	* One with the same beginning and the same end but other values is its own too: version 0.4.0 wrote current.json at the click on End and added the line up to a minute later, with what was told and seen meanwhile.
	*/
	async #isThere(found, ended) {
		const its = [found, ended].map(inOrder);
		let isNewer = false;
		return await this.#isInALList((line) => {
			if (line.started !== found.started) return false;
			if (line.ended === found.ended) isNewer = true;
			return its.includes(inOrder(line));
		}) ? "remove" : isNewer ? "move" : null;
	}
	/** Adds the line. A list that would become too large for it gets the next number first, and a new one begins. */
	async #add(ended) {
		const line = `${JSON.stringify(ended)}\n`, list = await this.#files.readBytes(LIST);
		if (!list || list.length === 0) return this.#files.append(LIST, line);
		const text = list.at(-1) === LINE_FEED ? line : `\n${line}`;
		if (list.length + sizeOf(text) <= LARGEST) return this.#files.append(LIST, text);
		const highest = Math.max(0, ...(await this.#fullLists()).map(({ number }) => number));
		await this.#files.move(LIST, `sessions-${highest + 1}.jsonl`);
		return this.#files.append(LIST, line);
	}
	/** Tries once more to get the copy of a session that is in the list out of the way. */
	clean() {
		return this.#inTurn(() => this.#clean());
	}
	/** Also says that all went well when there is none. */
	async #clean() {
		try {
			if (this.#copy === "remove") await this.#files.remove(CURRENT);
			if (this.#copy === "move") await this.#setAside("current-in-the-list");
		} catch {
			this.#says(COPY_IS_LEFT);
			return;
		}
		this.#copy = null;
		this.#says("");
	}
	/** Is kept once all that was begun is done. */
	async done() {
		await this.#last;
	}
};
var isFields = (value) => typeof value === "object" && value !== null && !Array.isArray(value);
/** The value of JSON, or undefined when it is none. */
function valueOf(text) {
	try {
		return JSON.parse(text);
	} catch {
		return;
	}
}
/** A text that is the same for the same value, in whatever order its fields stand. */
var inOrder = (value) => JSON.stringify(value, (_, one) => isFields(one) ? Object.fromEntries(Object.entries(one).sort(([name], [other]) => name < other ? -1 : 1)) : one);
/** The bytes of a text of JSON.stringify, which never has the half of a letter in it. */
var sizeOf = (text) => encodeURIComponent(text).replace(/%../g, "%").length;
/** The lines that are text. */
function linesIn(bytes) {
	const lines = [];
	for (let from = 0, at = 0; at <= bytes.length; at += 1) {
		if (at < bytes.length && bytes[at] !== LINE_FEED && bytes[at] !== RETURN) continue;
		try {
			lines.push(decodeURIComponent(Array.from(bytes.subarray(from, at), (byte) => `%${byte.toString(16).padStart(2, "0")}`).join("")));
		} catch {}
		from = at + 1;
	}
	return lines;
}
// progression_tracker/fighting.ts
/** Seconds: readings of the EXP are usually no further apart. */
var APART = 5;
/** Seconds: for so much time without a reading of the EXP a gain stands at most. Pictures of a page that is hidden come up to about a minute apart. After more, one kill proves nothing of the time before it. */
var REACH = 90;
var atOnce = (at, words) => ({
	at,
	from: at,
	readAt: at,
	words
});
/** Give it every state and every event. What it remembers is of one character, and of a time in which it was given all of them: after any other, such as a pause, take a new one. */
var Fighting = class {
	/** The last reading of the EXP. */
	#exp = null;
	/** The last reading before a time without one, after which a state had another EXP, until the event of that change comes. */
	#before = null;
	#mp = null;
	#hp = null;
	hear({ kind, time, data }) {
		if (kind === "stint_started") {
			[this.#exp, this.#before, this.#mp, this.#hp] = [
				null,
				null,
				null,
				null
			];
			return null;
		}
		if (kind !== "exp_progress") return null;
		const readAt = this.#before ?? this.#exp?.readAt ?? time;
		this.#before = null;
		if (this.#exp) this.#exp.readAt = Math.max(this.#exp.readAt, time);
		if (data.amount === null || data.amount <= 0) return null;
		const unread = time - readAt;
		return unread <= APART ? atOnce(time, "EXP") : {
			at: time,
			from: unread <= REACH ? readAt : time,
			readAt,
			words: "EXP"
		};
	}
	see({ values: { exp, mp, hp } }) {
		const isToBeTold = exp !== void 0 && this.#exp !== null && exp.value !== this.#exp.value && exp.read_at - this.#exp.readAt > APART;
		if (isToBeTold) this.#before = this.#exp.readAt;
		if (exp) this.#exp = {
			value: exp.value,
			readAt: exp.read_at
		};
		const fell = [];
		if (mp?.visible) {
			if (this.#mp !== null && mp.value < this.#mp) fell.push(atOnce(mp.read_at, "MP"));
			this.#mp = mp.value;
		}
		if (hp?.visible) {
			if (this.#hp !== null && hp.value < this.#hp) fell.push(atOnce(hp.read_at, "HP"));
			this.#hp = hp.value;
		}
		return isToBeTold ? null : fell[0] ?? null;
	}
};
// progression_tracker/things.ts
/** The order of the letters' codes, which is the same on every computer. */
var byCode = (one, other) => one < other ? -1 : one > other ? 1 : 0;
var Things = class {
	bags = newBags();
	looks;
	#items;
	/** What no tab of `TABS` holds, counted from the messages alone, by tab and name. The tab is empty where nobody told it, as in sessions that were kept before the tabs were. */
	#others = /* @__PURE__ */ new Map();
	/** Goes up with each change of `others`. */
	#changes = 0;
	/** The names as they came, for things with equal counts: each with its place. */
	#order = /* @__PURE__ */ new Map();
	/** The last answer of `counts`, and what it was made from. */
	#counted = null;
	/** Whether the inventory was seen before the session was kept. */
	#keptLooks = false;
	/** The game's IDs (docs/game-data.md). */
	#ids = /* @__PURE__ */ new Map();
	/** @param items the game's table. It is read when something in it is first asked for, so it is not touched before */
	constructor(items, lookedAt) {
		this.#items = items;
		this.looks = new Looks(lookedAt);
	}
	#came(name) {
		if (!this.#order.has(name)) this.#order.set(name, this.#order.size);
	}
	#toOthers(tab, name, count) {
		const names = this.#others.get(tab) ?? /* @__PURE__ */ new Map();
		this.#others.set(tab, names.set(name, (names.get(name) ?? 0) + count));
		this.#changes += 1;
	}
	/** What a message told. */
	gained(time, name, count, tab, id) {
		this.#came(name);
		if (tab !== "") this.#give(name, tab);
		const bag = bagOf(this.bags, tab);
		if (bag) bag.told(time, name, count);
		else this.#toOthers(tab, name, count);
		if (id !== null) this.#ids.set(name, id);
	}
	/** An item that was kept without its tab gets it. Nothing happens to any other. */
	#give(name, tab) {
		const loose = this.#others.get(""), count = loose?.get(name);
		if (!loose || count === void 0) return;
		loose.delete(name);
		this.#changes += 1;
		const bag = bagOf(this.bags, tab);
		if (bag) bag.keep(name, count, 0, count);
		else this.#toOthers(tab, name, count);
	}
	/** What the picture shows of the inventory. `counts`: whether the session runs. */
	see(state, counts) {
		this.looks.see(this.bags, state, counts);
		const loose = this.#others.get("");
		if (!loose?.size || !this.looked()) return;
		for (const name of [...loose.keys()].sort()) {
			const [only, ...more] = this.#items().allNamed(name);
			if (only && more.length === 0) this.#give(name, only.category.toLowerCase());
		}
	}
	/** Whether a tab of the inventory was seen in this session. */
	looked() {
		return this.#keptLooks || this.bags.some((bag) => bag.wasSeen());
	}
	/** What was gained or used, the most first. A name that is a thing in two tabs is there twice. Worked out only after something changed, since a drawing asks several times and comes several times a second. */
	counts() {
		const of = [this.#changes, ...this.bags.map(({ changes }) => changes)].join();
		if (this.#counted?.of !== of) this.#counted = {
			of,
			counts: this.#count()
		};
		return this.#counted.counts;
	}
	#count() {
		const found = [...this.#others].flatMap(([tab, names]) => [...names].map(([name, count]) => ({
			name,
			tab,
			gained: count,
			used: 0,
			checked: false,
			byMessages: count
		})));
		for (const bag of this.bags) for (const name of bag.names()) {
			const [gained, used] = bag.count(name);
			if (gained > 0 || used > 0) found.push({
				name,
				tab: bag.tab,
				gained: Math.max(0, gained),
				used,
				checked: bag.checked(name),
				byMessages: bag.toldOf(name)
			});
		}
		for (const name of found.map(({ name }) => name).sort()) this.#came(name);
		return found.sort((one, other) => other.gained - one.gained || this.#inOrder(one.name, other.name) || byCode(one.tab, other.tab));
	}
	#inOrder(one, other) {
		return this.#order.get(one) - this.#order.get(other);
	}
	/** How many of each name were gained, the most first, and those with as many in the order in which they came. */
	mostFirst() {
		const gained = /* @__PURE__ */ new Map();
		for (const count of this.counts()) gained.set(count.name, (gained.get(count.name) ?? 0) + count.gained);
		return [...gained].filter(([, count]) => count !== 0).sort(([one, its], [other, others]) => others - its || this.#inOrder(one, other));
	}
	/** Each name once, with its whole count, as the versions before read it. A name that is a thing in two tabs has both under `tabs`. */
	saved() {
		const looked = this.looked(), named = new Map(this.mostFirst().map(([name, total]) => [name, {
			total,
			parts: []
		}]));
		for (const { name, tab, gained, used, byMessages } of this.counts()) {
			const its = named.get(name) ?? {
				total: 0,
				parts: []
			};
			named.set(name, its);
			its.parts.push({
				count: gained,
				...tab !== "" && { tab },
				...looked && TABS.includes(tab) && {
					used,
					by_messages: byMessages
				}
			});
		}
		return [...named].map(([name, { total, parts }]) => ({
			name,
			game_id: this.#ids.get(name) ?? null,
			count: total,
			...parts.length === 1 ? parts[0] : { tabs: parts }
		}));
	}
	/** The items of a kept session, which `isKept` has looked through. */
	keep(saved) {
		for (const item of saved) {
			const { name, game_id: id } = item;
			this.#came(name);
			for (const { tab = "", count, used = 0, by_messages: told } of item.tabs ?? [item]) {
				this.#keptLooks ||= told !== void 0;
				const bag = bagOf(this.bags, tab);
				if (bag) bag.keep(name, count, used, told ?? count);
				else this.#toOthers(tab, name, count);
			}
			if (typeof id === "number") this.#ids.set(name, id);
		}
	}
};
/** Seconds without a sign from which on the log tells of it, so that evenings of play show whether `HOLDS` is right. */
var WORTH_A_LINE = 10;
var Session = class Session {
	/** All that does not count since it was first resumed: pauses by hand ("pause"), the time without the game ("game") and the time without fighting ("idle"). The last is open from each
	* sign of fighting until the next, so the length is always that up to the last sign and never goes back. The length and both rates rest on it. */
	leftOut;
	things;
	/** EXP lost in deaths. */
	lost = 0;
	mesos = 0;
	/** null while it is paused, or over. */
	runningSince = null;
	#leafpeek;
	/** The date, as in the file. */
	#started;
	/** Kept from before LeafPeek was started again. */
	#seconds = 0;
	/** When it was first resumed since then. */
	#first = null;
	/** EXP gained less lost; a misread that is corrected later adds nothing. */
	#net = 0;
	/** When the EXP last fell, and by how much. */
	#fall = null;
	#expRate;
	#mesoRate;
	#resumedAt = null;
	#pausedAt = null;
	/** Looks for signs of fighting, or null where all time counts. */
	#fighting = null;
	/** The last sign since it was resumed. */
	#sign = null;
	/** Since when the time runs without a wait. */
	#runsSince = null;
	/** Gained while the time stood still, so in the sums and not in the numbers per hour. */
	#apart = {
		exp: 0,
		mesos: 0
	};
	/** Whether some of the time was counted by fighting, and whether some was not. */
	#counted = {
		fighting: false,
		otherwise: false
	};
	/** When the accepted EXP, and which one, was read as the session was resumed, if it was not up to date, until it is known from when the next gain counts. */
	#oldExp = null;
	/** @param date the time now, as the file has it */
	constructor(leafpeek, date) {
		const { Stretches, RateTracker, lookedAt } = leafpeek.helpers;
		this.#leafpeek = leafpeek;
		this.#started = date;
		this.leftOut = new Stretches();
		[this.#expRate, this.#mesoRate] = [new RateTracker({ leftOut: this.leftOut }), new RateTracker({ leftOut: this.leftOut })];
		this.things = new Things(() => leafpeek.items, lookedAt);
	}
	/** A session that was running or paused when the plugin stopped. It is paused, since nobody knows what happened in between. */
	static ofKept(leafpeek, { started, seconds, exp, exp_lost: lost, mesos, items, time, exp_apart: expApart = 0, mesos_apart: mesosApart = 0 }) {
		const session = new Session(leafpeek, started);
		session.#seconds = Math.max(0, seconds);
		session.#net = exp - lost;
		[session.lost, session.mesos] = [lost, mesos];
		session.things.keep(items);
		Object.assign(session.#apart, {
			exp: expApart,
			mesos: mesosApart
		});
		Object.assign(session.#counted, {
			fighting: time !== void 0,
			otherwise: time !== "fighting"
		});
		return session;
	}
	/** All that was gained. */
	get exp() {
		return this.#net + this.lost;
	}
	/** `isOnlyFighting`: whether only the time counts in which the player fights. `pictures`: whether the game is in sight. No time counts before it is. `oldExp`: the accepted EXP when it is not up to date. The next gain is counted from it, so it began before the click. */
	resume(now, oldExp, pictures, isOnlyFighting) {
		if (!pictures) this.leftOut.begin("game", now);
		this.leftOut.end("idle", now);
		this.leftOut.end("pause", now);
		this.#first ??= now;
		for (const bag of this.things.bags) bag.start = now;
		[this.runningSince, this.#resumedAt, this.#pausedAt, this.#oldExp] = [
			now,
			now,
			null,
			oldExp
		];
		[this.#fighting, this.#sign, this.#runsSince] = [
			null,
			null,
			null
		];
		if (isOnlyFighting) this.#standsStill(now);
		else this.#counted.otherwise = true;
	}
	/** From here on no time counts until the next sign. */
	#standsStill(now) {
		this.#fighting = new Fighting();
		this.#counted.fighting = true;
		this.leftOut.begin("idle", now);
	}
	/**
	* What happens to the inventory from now on, until it is seen again, is no gain and no loss. Not part of `pause`: End pauses too, and the inventory shown just after it still counts. `another`: it can be another
	* character's.
	*/
	forget(another) {
		for (const bag of this.things.bags) bag.forget(another);
	}
	pause(now) {
		if (this.runningSince === null) return;
		this.leftOut.begin("pause", now);
		[this.runningSince, this.#pausedAt] = [null, now];
	}
	/** How long it ran: all the time since it began, but for what is left out. */
	length(now) {
		const first = this.#first;
		return first !== null && now > first ? this.#seconds + now - first - this.leftOut.seconds(first, now) : this.#seconds;
	}
	/** Looks for signs of fighting in what was just drawn. `isOnlyFighting`: as in `resume`. The player can change it while the session runs. */
	watch(state, isOnlyFighting) {
		if (this.runningSince === null) return;
		const { time } = state;
		if (!isOnlyFighting && this.#fighting) {
			if (this.waits(time)) this.leftOut.end("idle", time);
			else this.leftOut.cancel("idle");
			[this.#fighting, this.#sign, this.#runsSince, this.#counted.otherwise] = [
				null,
				null,
				null,
				true
			];
		} else if (isOnlyFighting && !this.#fighting) {
			this.#standsStill(time);
			[this.#sign, this.#runsSince] = [time, time];
		}
		const sign = this.#fighting?.see(state);
		if (sign) this.#fights(sign);
	}
	/** The time between two signs counts where it is no longer than `HOLDS`, and no other time does. */
	#fights({ at, from, words }) {
		const last = this.#sign, resumed = this.#resumedAt;
		if (resumed === null || at < resumed || last !== null && at <= last || this.runningSince === null && this.#pausedAt !== null && at > this.#pausedAt) return;
		const begins = Math.max(from, resumed), silence = last === null ? null : begins - last;
		if (silence !== null && silence <= 20) this.leftOut.cancel("idle");
		else {
			this.leftOut.end("idle", begins);
			this.#runsSince = begins;
			for (const rate of [this.#expRate, this.#mesoRate]) rate.add(begins, 0);
		}
		this.leftOut.begin("idle", at);
		this.#sign = at;
		if (silence !== null && silence > WORTH_A_LINE) this.#leafpeek.log(`no sign of fighting for ${rounded(silence)} s, then ${words}`);
	}
	/** Whether the time ran then, as far as is known yet: since the last sign for as long as that holds. */
	#runsAt(time) {
		return this.#sign !== null && this.#runsSince !== null && time >= this.#runsSince && time - this.#sign <= 20;
	}
	/** Whether the time ran throughout while the gain of this sign can have come. Else a rate would have the gain without its time. */
	#ranFor({ at, readAt }) {
		return this.#runsSince !== null && this.#runsSince <= readAt && this.#runsSince < at;
	}
	/** Whether the session waits for a fight. */
	waits(now) {
		return this.#fighting !== null && this.runningSince !== null && (this.#sign === null || now - this.#sign > 20);
	}
	/** Since when the time stands still for a pause or without the game, or null. */
	get isHeldSince() {
		const held = [this.leftOut.begun("pause"), this.leftOut.begun("game")].filter((time) => time !== null);
		return held.length > 0 ? Math.min(...held) : null;
	}
	/** A picture taken then: the game is in sight. An event says so too, but a click can come between it and the picture's state. */
	picture(time) {
		const since = this.leftOut.begun("game");
		if (since !== null && time > since) this.#gameIsBack(time);
	}
	/** What fell or rose while it was gone is no sign. */
	#gameIsBack(time) {
		this.leftOut.end("game", time);
		if (this.#fighting) this.#fighting = new Fighting();
	}
	/** The same the other way round, for a session that began after the event, or that no event reached. */
	noPicture(now) {
		this.leftOut.begin("game", now);
	}
	/** The accepted EXP at each drawing. When the old one was read again unchanged, nothing was gained before that reading, so the next gain counts. A different EXP says nothing yet: the event of its gain can still be on its way. */
	expRead(exp) {
		if (this.#oldExp && exp.value === this.#oldExp.value && exp.read_at > this.#oldExp.read_at) this.#oldExp = null;
	}
	/** Whether this is the gain counted from the old EXP. Only the first one is. A new stint starts from an EXP of its own. */
	#isOfTheOldExp({ kind, time }) {
		if (kind !== "exp_progress" && kind !== "stint_started" || !this.#oldExp || time <= this.#oldExp.read_at) return false;
		this.#oldExp = null;
		return true;
	}
	add(event) {
		const { kind, time, data } = event;
		if (kind === "capture_paused" || kind === "game_window_lost") this.leftOut.begin("game", time);
		if (kind === "capture_resumed" || kind === "game_window_found") this.#gameIsBack(time);
		const sign = this.#fighting?.hear(event) ?? null;
		const isOfTheOldExp = this.#isOfTheOldExp(event);
		if (sign) this.#fights(isOfTheOldExp ? {
			...sign,
			from: sign.at
		} : sign);
		const isTooLate = this.runningSince === null && this.#pausedAt !== null && time > this.#pausedAt;
		if (this.#resumedAt === null || time < this.#resumedAt || isTooLate) return;
		const before = this.exp;
		switch (kind) {
			case "exp_progress": {
				const { amount } = data;
				if (amount === null || isOfTheOldExp) return;
				this.#net += amount;
				if (amount < 0) this.#fall = {
					at: time,
					by: -amount
				};
				break;
			}
			case "died":
			case "death_updated":
				if (this.#fall?.at === time) {
					this.lost += this.#fall.by;
					this.#fall = null;
				}
				break;
			case "mesos_gained":
				this.mesos += data.amount;
				if (this.#fighting && !this.#runsAt(time)) this.#apart.mesos += data.amount;
				else this.#mesoRate.add(time, data.amount);
				break;
			case "item_gained": this.things.gained(time, data.item, data.count, data.category.toLowerCase(), data.id);
		}
		if (sign && !this.#ranFor(sign)) this.#apart.exp += this.exp - before;
		else if (this.exp !== before) this.#expRate.add(time, this.exp - before);
	}
	/** What of the sums was gained in time that counts. */
	get inItsTime() {
		return [this.exp - this.#apart.exp, this.mesos - this.#apart.mesos];
	}
	/** EXP and mesos per hour over the last minutes. They stand still while no time counts. */
	perHour(now) {
		return [this.#expRate.perHour(now), this.#mesoRate.perHour(now)];
	}
	asKept(now) {
		const { exp, mesos } = this.#apart, { fighting, otherwise } = this.#counted;
		return {
			started: this.#started,
			seconds: rounded(this.length(now)),
			exp: this.exp,
			exp_lost: this.lost,
			mesos: this.mesos,
			items: this.things.saved(),
			...fighting && { time: otherwise ? "mixed" : "fighting" },
			...exp !== 0 && { exp_apart: exp },
			...mesos !== 0 && { mesos_apart: mesos }
		};
	}
};
// progression_tracker/tracker.ts
/** Seconds, also until what was refused is tried again. */
var SAVE_EVERY = 10;
/** Seconds for which events from before the click on End may still arrive. */
var LATE = 2;
/** Seconds after End in which the inventory can be shown once more. */
var WAIT_FOR = 60;
/** Seconds after which the player is told that a click waits for the files. */
var PATIENCE = 2;
var Tracker = class {
	session = null;
	/** Counts the sessions, so that one is told from the next. */
	sessionNumber = 0;
	ended = true;
	/** The time of the last state. */
	now = 0;
	/** What the player has to know of the files. */
	notice = "";
	/** When the panel began to ask for the inventory. */
	asksSince = null;
	/** Whether some of it had been shown by then. */
	asksAgain = false;
	press = {
		start: () => this.#leaves("start"),
		clear: () => this.#leaves("clear"),
		pause: () => this.#pause(),
		resume: () => {
			this.notice = "";
			this.#goOn(this.isOnlyFighting());
		},
		end: () => this.#end(),
		finish: () => this.#finish(),
		notNow: () => {
			[this.asksSince, this.#notNow] = [null, true];
		}
	};
	#leafpeek;
	#saving;
	/** The accepted EXP at the last drawing, if it was not up to date. */
	#oldExp = null;
	/** Whether pictures of the game arrived at the last drawing. The events do not tell it to a plugin that started later than they came. */
	#pictures = true;
	/** The time of the last state that was taken in. */
	#takenAt = 0;
	#savedAt = 0;
	/** When an ended session is added to the list, or null. */
	#writeAt = null;
	/** Is kept once the ended session is put away or that was refused. null while nothing of it goes on. */
	#putting = null;
	/**
	* Takes in the events and states that came meanwhile, in their order. Which session they belong to is known only then. None is left out, also where it shows nothing new: what an event means goes by the pictures before it.
	* Nothing here bounds them. They are few, since LeafPeek in a browser answers a use of a file at once, or stands still itself and sends no states either.
	*/
	#later = [];
	/** The last click that waits for it. */
	#click = null;
	/** When the copy of a session that is in the list is tried to be removed again. */
	#cleanAt = -1e400;
	/** The click on End. */
	#endedAt = 0;
	/** The same as a date, for the file. */
	#endedDate = "";
	/** After End: the tabs to be shown once more, with their ends that were seen before. */
	#waitsFor = [];
	/** After End: whether what is shown of the inventory still counts. */
	#looksOn = false;
	/** Whether the player clicked "Not now" in this session. */
	#notNow = false;
	constructor(leafpeek) {
		this.#leafpeek = leafpeek;
		this.#saving = new Saving(leafpeek.files, (notice) => {
			if (notice !== "" || isAboutSaving(this.notice)) this.notice = notice;
		});
	}
	/** A session that was kept goes on, paused. */
	async open() {
		const kept = await this.#saving.open();
		if (!kept) return;
		this.#beginWith(Session.ofKept(this.#leafpeek, kept));
		if (!kept.ended) return;
		[this.ended, this.#endedDate, this.#writeAt] = [
			true,
			kept.ended,
			0
		];
		this.#leaves("clear");
		await this.#isOver();
	}
	#beginWith(session) {
		this.sessionNumber += 1;
		[this.session, this.ended] = [session, false];
	}
	/** The end of the plugin. Puts an ended session away, and keeps another for the next time, paused. One that is paused already was kept then, unless that was refused. */
	async close() {
		this.#click = null;
		await this.#isOver();
		this.#write();
		if (!this.ended && this.session?.runningSince != null) this.#pause();
		await this.#isOver();
		await this.#saving.done();
		if (!this.ended && this.#saving.owes) this.#keep();
		if (this.ended) this.#clean();
		await this.#saving.done();
	}
	/** "Start session" or "Clear": the ended session leaves the screen once it is put away. Until then it stays, so that it cannot be lost. */
	#leaves(does) {
		if (!this.ended) return;
		const click = {
			does,
			date: this.#leafpeek.clock.date(),
			now: this.now,
			oldExp: this.#oldExp,
			pictures: this.#pictures,
			isOnlyFighting: this.isOnlyFighting(),
			after: this.#later.length
		};
		this.#write();
		if (this.#putting) {
			this.#click = click;
			return;
		}
		this.#clean();
		this.#does(click);
	}
	#does({ does, date, now, oldExp, pictures, isOnlyFighting }) {
		if (does === "clear") {
			this.session = null;
			return;
		}
		[this.now, this.#oldExp, this.#pictures, this.#notNow] = [
			now,
			oldExp,
			pictures,
			false
		];
		this.#beginWith(new Session(this.#leafpeek, date));
		this.#goOn(isOnlyFighting);
		if (this.#saving.copyIsLeft) this.#keep();
	}
	/** The session runs from now on. */
	#goOn(isOnlyFighting) {
		this.session?.resume(this.now, this.#oldExp, this.#pictures, isOnlyFighting);
		this.#ask();
	}
	#pause() {
		if (!this.session) return;
		this.session.pause(this.now);
		this.session.forget(false);
		this.#keep();
	}
	/** Not again in this session once the player said "Not now" and never showed a tab: they do not want to. */
	#ask() {
		this.asksAgain = this.session?.things.looked() ?? false;
		this.asksSince = this.#notNow && !this.asksAgain ? null : this.now;
	}
	#end() {
		const { session } = this;
		if (!session || this.ended) return;
		session.pause(this.now);
		this.#waitsFor = session.things.bags.map((bag) => [bag.tab, ends(bag, -1e400)]).filter(([, before]) => before.includes(true));
		for (const bag of session.things.bags) bag.ending = true;
		[this.ended, this.notice] = [true, ""];
		[this.#endedAt, this.#endedDate] = [this.now, this.#leafpeek.clock.date()];
		this.#looksOn = this.#waitsFor.length > 0;
		this.#writeAt = this.now + (this.#looksOn ? WAIT_FOR : LATE);
		this.#keep();
	}
	/** Ends the wait for the inventory after End. */
	#finish() {
		if (this.#waitsFor.length === 0) return;
		this.#waitsFor = [];
		this.#writeAt = Math.max(this.#endedAt + LATE, this.now);
	}
	/** The tabs whose ends were not all seen once more. A tab that then fitted the window can need scrolling now, and the other way round. null when it does not wait for any. */
	stillWaitsFor() {
		if (this.#waitsFor.length === 0) return null;
		const isDone = (tab, before) => {
			const bag = this.session && bagOf(this.session.things.bags, tab);
			if (!bag) return false;
			const now = ends(bag, this.#endedAt), [whole, top, end] = now;
			return whole || top && end || before.every((was, at) => !was || now[at]);
		};
		return this.#waitsFor.filter(([tab, before]) => !isDone(tab, before)).map(([tab]) => tab);
	}
	/** Begins to put an ended session away, unless that goes on already. */
	#write() {
		const ended = this.#writeAt === null ? null : this.#keptNow();
		if (!ended) return;
		[this.#waitsFor, this.#looksOn, this.#writeAt] = [
			[],
			false,
			null
		];
		this.#putting = this.#saving.putAway(ended).then((isPutAway) => this.#wasPut(isPutAway));
	}
	/** The ended session is in the list, or that was refused. Then it stays, and a click that waited is forgotten. */
	#wasPut(isPutAway) {
		const click = this.#click;
		[this.#putting, this.#click, this.#cleanAt] = [
			null,
			null,
			this.now + SAVE_EVERY
		];
		if (!isPutAway) this.#writeAt = this.now + SAVE_EVERY;
		else if (click) {
			this.#later.splice(0, click.after);
			this.#does(click);
		}
		while (!this.#putting) {
			const next = this.#later.shift();
			if (!next) return;
			try {
				next();
			} catch (error) {
				this.#leafpeek.log(`what came while a session was saved could not be taken in: ${String(error)}`);
			}
		}
	}
	/** Is kept once no ended session is being put away. */
	async #isOver() {
		while (this.#putting) await this.#putting;
	}
	/** Tries once more to get the copy of a session out of the way that is in the list already. Not once another has ended: that one is written over it. */
	#clean() {
		if (!this.#saving.copyIsLeft || this.#writeAt !== null) return;
		this.#cleanAt = this.now + SAVE_EVERY;
		this.#saving.clean();
	}
	#keptNow() {
		const kept = this.session?.asKept(this.now);
		return kept ? {
			...kept,
			...this.ended && { ended: this.#endedDate }
		} : null;
	}
	/** So that a crash does not lose the session. */
	#keep() {
		this.#savedAt = this.now;
		const kept = this.#keptNow();
		if (kept) this.#saving.keep(kept);
	}
	add(event) {
		if (this.#putting) {
			this.#later.push(() => this.add(event));
			return;
		}
		const { session } = this;
		if (!session || this.ended && this.#writeAt === null) return;
		if (event.kind === "stint_started") {
			session.forget(true);
			this.#looksOn = false;
			this.#ask();
			this.#finish();
		}
		session.add(event);
	}
	/** Whether only the time counts in which the player fights, as the settings are now. */
	isOnlyFighting() {
		return this.#leafpeek.settings.only_while_fighting === true;
	}
	/** What of a state changes the session, before anything is drawn of it. `isOnlyFighting`: as the settings were when it came, which can be long ago for one that waited. */
	takeIn(state, isOnlyFighting = this.isOnlyFighting()) {
		const { time, picture_time: picture, values } = state, { exp } = values;
		this.now = time;
		this.#pictures = picture !== null || Object.values(values).some(({ visible }) => visible);
		this.#oldExp = exp && !(picture === null ? exp.visible : exp.read_at >= picture) ? exp : null;
		if (this.#putting) {
			this.#later.push(() => this.takeIn(state, isOnlyFighting));
			return;
		}
		const passed = Math.max(0, time - this.#takenAt);
		this.#takenAt = time;
		if (this.ended && time >= this.#cleanAt) this.#clean();
		const { session } = this;
		if (!session) return;
		if (this.#pictures) session.picture(picture ?? time);
		else session.noPicture(time);
		if (exp) session.expRead(exp);
		const isRunning = session.runningSince !== null;
		session.watch(state, isOnlyFighting);
		if (session.waits(time) && this.asksSince !== null) this.asksSince = Math.min(time, this.asksSince + passed);
		session.things.see(state, isRunning || this.#looksOn);
		if (session.things.looks.shopOpen(time)) {
			this.#finish();
			this.#ask();
		}
		if (this.stillWaitsFor()?.length === 0) this.#finish();
		if ((!this.ended && (isRunning || this.#saving.owes) || this.#waitsFor.length > 0) && time - this.#savedAt >= SAVE_EVERY) this.#keep();
		if (this.#writeAt !== null && time >= this.#writeAt) this.#write();
	}
	/** The session for programs and web pages. */
	data() {
		return this.session && {
			...this.session.asKept(this.now),
			status: this.status()
		};
	}
	/** Whether a click on "Start session" or "Clear" has waited for so long that the player has to know why nothing happens. */
	isSlow() {
		return this.#click !== null && this.now - this.#click.now > PATIENCE;
	}
	status() {
		if (this.ended) return "ended";
		if (this.session?.runningSince == null) return "paused";
		return this.session.waits(this.now) ? "waits" : "running";
	}
};
// progression_tracker/index.ts
/** Those of the manifest. */
var EVENTS = [
	"stint_started",
	"exp_progress",
	"died",
	"death_updated",
	"mesos_gained",
	"item_gained",
	"capture_paused",
	"capture_resumed",
	"game_window_lost",
	"game_window_found"
];
var plugin = async (leafpeek) => {
	const tracker = new Tracker(leafpeek), panel = new Panel(tracker, leafpeek.where === "page"), card = new Card(tracker, panel, leafpeek);
	for (const kind of EVENTS) leafpeek.on(kind, (event) => tracker.add(event));
	leafpeek.data(() => tracker.data());
	leafpeek.draw((state) => panel.rows(state));
	leafpeek.overview(() => card.parts());
	leafpeek.end(() => tracker.close());
	await tracker.open();
};
export { plugin as default };
