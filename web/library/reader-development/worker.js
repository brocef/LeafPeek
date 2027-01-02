// LeafPeek's reader for a web page, for development alone. Built by `npm run build:reader`: never change it by hand.
// 8c0e25596993dc735b103ea85387e8e561a6549874e20f6de73a895400ef772d tools/made-of.mjs
// 32033e191bf538826a03ae2a771708a30132a6f4cb9ebd2795d1e8ab78e63e0f web/library/src/reader/broke.ts
// 4b75c36600bf6807584a497713e741e1007fd6ee24d3875853198337b09a6708 web/library/src/reader/covering.ts
// 125714d5868478b6f7758d7fc90565166f53c63f8c3756811c74590148234938 web/library/src/reader/hold.ts
// 7f674920e2bd11f1e1ba2b531a7698e428356b2cc0089adfc5ea58bc96401365 web/library/src/reader/keeping.ts
// 15c8cdc07b815adf1d33d99186a6225b8fe17ba50b792b1815ac04447e57788e web/library/src/reader/lines.ts
// d45b23bc512f31b281078299d81f3c8ef05ab1866196d00fa253e661f4d4296f web/library/src/reader/pace.ts
// fba4dcd71a345b19275f4d9279f8afbd5ee700c4d040014704dfdc2e23cafc64 web/library/src/reader/pair.ts
// 2cafa3883b5f6123603e1439be2e73dab9e7d04d131740b6169c2cac75bcb342 web/library/src/reader/pixels.ts
// 08aa659ec1c5f4a08600621a0495a1250bd051375301095de731fdf3cda01813 web/library/src/reader/plugins/allowed.ts
// 37abf4e7579d74ba64fc01ba983b282f3aaa915ec61dfd64ab547b419a58977f web/library/src/reader/plugins/between-steps.ts
// 11ce06f1981649f80fffdee673152ade3fa5e295c6868bf198aa624bb4439288 web/library/src/reader/plugins/channels.ts
// 9f2b717aca58cfca3655eab97dd44bbd59e4f5206e8364562b0b8207e9a1faa9 web/library/src/reader/plugins/files.ts
// c0882f290e97e7ae167bf36cbf0be70b513facc4e346bf3ac30992f5071b7544 web/library/src/reader/plugins/handed.ts
// 63be5d8e784d3497d77e0f442cf49c195e6de0133ab9728c3dbd707faf2425da web/library/src/reader/plugins/keeps-apart.ts
// dfc07236195bb776ad48c53a038e8566da064026b508536a662d556e275deeca web/library/src/reader/plugins/loading.ts
// cf20437764f7a7f574dc6cca520968ed1c350dc760b366f69e5674a3a5df5907 web/library/src/reader/plugins/one-line.ts
// 2862a7838c9be3e900ea8ff643e0bdae8edf5bd8356fedb63d1b19edae65b004 web/library/src/reader/plugins/own.ts
// eff07bea34ca4f7bcd46499ef52d8cba4c158db48c2c1e29d53552cf90e72d3b web/library/src/reader/plugins/tables.ts
// 8f598794921c96cd41768e0d090d2ef355bc147ce9401f21cfcca07958878adb web/library/src/reader/plugins/watch.ts
// 186133be94440f7191c676d8172ba137c33a3c586678d11539efd7665d62ec39 web/library/src/reader/reading.ts
// e637ddb01b01ddee8a3d997e4c06118a33889dfd3e74ded9e7f78f09c14d02b7 web/library/src/reader/room.ts
// 60de946c1c053a517da68e68cfc8912704ba3a359f965489f84d7d81a8034dae web/library/src/reader/rust.ts
// 88a6e805fdd2faf1a6505062861ecaa55d6f267d32ee3d8f461cb62c2aeb4cf3 web/library/src/reader/silent.ts
// 561bc1ff629b172ac1cb1c02e835c1c5a7a136ceac1627c4e007d24cde224d91 web/library/src/reader/store.ts
// e561fc91d4901f7c72f736f864701ffaabdc6cab71e6ba1950398926e1709100 web/library/src/reader/work.ts
// 1e5bec9f259805a5f4c8f21d6b999f26521e61042055a425231ec6d01af5c088 web/library/src/share/newest.ts
// 584049e03fd04221fcdfdc34013f5a2cc5a1627e486fb135d3069ce6ddc00596 web/local-app/reader/development/results.ts
// 2fd6a400a01ee1f630af924d1316b448ed7ca00d77606561ba8f7e89a889d1ed web/local-app/reader/development/worker.ts
// 4ddce95ca1c7e2b869667852748a0a61d38029360704f835d8638c1c3218cc0f web/local-app/reader/worker.config.ts
// 6f9c4c5c3176cdac46616b95347ff948ec7b41e92396fefafe24b2f0eca00774 the rest of this file
// ../library/src/reader/broke.ts
/** LeafPeek broke off. Its words name the place in the code and nothing else: what the program itself says of a fault can hold a piece of what it read, such as a player's name. */
var Broke = class extends Error {
	/** @param place a file of the code, with line and column; "" when the program could not say it
	* @param browser what the browser said, such as "unreachable" */
	constructor(place, browser) {
		super(place ? `LeafPeek broke at ${place}.` : `LeafPeek broke (${browser}).`);
	}
};
/** So many times LeafPeek is started again within so many milliseconds. A fault after that ends it: the same thing seems to break it each time. */
var RESTARTS = {
	most: 3,
	within: 3e5
};
/** What `finish()` answers once when LeafPeek broke while it closed: all that it had written is saved then. */
var BROKE_AT_ITS_END = "LeafPeek had a fault while it closed: what it noted in the last seconds can be missing. Everything before that is saved.";
// ../library/src/reader/plugins/allowed.ts
/** The first message of a plugin that runs. The guard knows it by these very letters. */
var READY = "{\"type\":\"ready\"}";
/** Letters of such a text. The kit's longest has some 250. */
var LONGEST_FILE_TEXT = 1e3;
/** Bytes that a plugin's files may have together. The core says it for each plugin that it starts (`ROOM` in rust/web/src/shut_in/own_files.rs), and gives every one the same so far. */
var ROOM = 5e6;
var LEAST = 65536;
/** What it counts. */
var costOf = (bytes) => Math.max(LEAST, bytes);
/** Of one text, in letters as JavaScript counts them. */
var LONGEST$4 = 1e6;
/** Why a plugin was ended for what it sent. */
var WHY = [
	"it sent something that is no text",
	"it handed something along with a message",
	"it sent a text of more than 1,000,000 letters",
	"it sent more than 200 messages a second",
	"it sent more than 4,000,000 letters a second",
	"it sent something before it was ready",
	"it said twice that it is ready",
	"its worker broke",
	"it announced a file and sent something else",
	"it wanted something of its files that nobody can read",
	"it wanted something of its files before the last was done",
	"it handed over more than three times the room of its files within 10 seconds"
];
/** The messages of one plugin from its start on. */
var Allowed = class {
	/** `no`: only its first message is taken. `failed`: that said why the plugin could not start, and nothing may follow. */
	ready = "no";
	/** The number of bytes that have to come next, once a file was announced. */
	awaits = null;
	#room;
	/** What it did with its files lately, and whether the last of it is not answered yet. */
	#files = [];
	#busy = false;
	#within;
	#now;
	#recent = [];
	#letters = 0;
	/** @param seconds over how many seconds the pace is counted
	* @param now a clock in milliseconds that never goes back
	* @param room bytes that the plugin's files may have */
	constructor(seconds, now, room = ROOM) {
		this.#room = room;
		this.#within = seconds;
		this.#now = now;
	}
	/** Why the plugin has to end because of this message, or null when it may pass.
	* @param data what came, as the browser copied it: it holds no function and nothing that runs when it is looked at
	* @param ports how many channels were handed along */
	refuses(data, ports) {
		if (ports > 0) return "it handed something along with a message";
		if (this.awaits !== null) {
			const right = isBytes(data) && data.byteLength === this.awaits;
			this.awaits = null;
			return right ? null : "it announced a file and sent something else";
		}
		if (typeof data !== "string") return "it sent something that is no text";
		if (data.length > 1e6) return "it sent a text of more than 1,000,000 letters";
		if (this.ready !== "failed" && data.startsWith("{\"type\":\"file\",")) return this.#wants(data);
		const at = this.#now();
		this.#recent.push({
			at,
			letters: data.length
		});
		this.#letters += data.length;
		while (this.#recent[0].at <= at - this.#within * 1e3) this.#letters -= this.#recent.shift().letters;
		if (this.#recent.length > 200 * this.#within) return "it sent more than 200 messages a second";
		if (this.#letters > 4e6 * this.#within) return "it sent more than 4,000,000 letters a second";
		if (this.ready === "yes") return data === "{\"type\":\"ready\"}" ? "it said twice that it is ready" : null;
		if (this.ready === "failed") return "it sent something before it was ready";
		if (data !== "{\"type\":\"ready\"}" && !data.startsWith("{\"type\":\"failed\",")) return "it sent something before it was ready";
		this.ready = data === "{\"type\":\"ready\"}" ? "yes" : "failed";
		return null;
	}
	/** The plugin gets an answer: it may want something of its files again. */
	answered() {
		this.#busy = false;
	}
	/** It wants something of its files, which it may also do before it is ready. That counts against a budget of its own and not among the messages: 200 small files one after the other are nothing wrong. */
	#wants(text) {
		const bytes = text.length > LONGEST_FILE_TEXT ? void 0 : bytesIn(text);
		if (bytes === void 0) return "it wanted something of its files that nobody can read";
		if (this.#busy) return "it wanted something of its files before the last was done";
		const at = this.#now(), cost = costOf(bytes ?? 0);
		this.#files = [...this.#files.filter((one) => one.at > at - 1e4), {
			at,
			cost
		}];
		if (this.#files.reduce((sum, one) => sum + one.cost, 0) > 3 * this.#room) return "it handed over more than three times the room of its files within 10 seconds";
		[this.#busy, this.awaits] = [true, bytes];
		return null;
	}
};
/** Bytes of a fixed number. Those that can grow would come with room for more than was announced. */
var isBytes = (data) => data instanceof ArrayBuffer && !data.resizable;
/** How many bytes a text about a file announces: null for none, and undefined where that cannot be read. */
function bytesIn(text) {
	try {
		const { bytes = null } = JSON.parse(text);
		return bytes === null || Number.isSafeInteger(bytes) && bytes >= 0 ? bytes : void 0;
	} catch {
		return;
	}
}
// ../library/src/reader/plugins/own.ts
/** Their names. tests/node/plugin-files.test.mjs holds them to what is built. */
var OWN = [
	"debugger",
	"party_quester",
	"progression_tracker"
];
var fileOf = (name) => `own-${name}.js`;
// ../library/src/reader/rust.ts
var CONSOLE = [
	"log",
	"warn",
	"error"
];
/** Bytes of a file that a plugin writes. LeafPeek refuses more, so they are not even copied. */
var LARGEST = 1e6;
/** Throws unless each is a whole number from 0 to `most`. The program would silently make another number of it: WebAssembly cuts a size or a place to 32 bits. */
function whole(most, ...numbers) {
	for (const number of numbers) if (!Number.isSafeInteger(number) || number < 0 || number > most) throw new RangeError(`${number} is no whole number from 0 to ${most}`);
}
var MOST$1 = 2 ** 32 - 1;
/** One program that runs, with a memory of its own. */
var Running = class {
	offered;
	/** Why the program broke, and then nothing more is asked of the reader: what stands in its memory may be half done. Its files are whole, and can still be read. */
	broken = null;
	place = "";
	stack;
	constructor(module) {
		this.offered = new WebAssembly.Instance(module, {
			worker: {
				now: () => performance.now(),
				date: () => Date.now(),
				ahead: (moment) => -new Date(moment).getTimezoneOffset(),
				say: (how, at, bytes) => console[CONSOLE[how] ?? "error"](this.text(at, bytes)),
				broke: (at, bytes) => void (this.place ||= this.text(at, bytes))
			},
			env: forSqlite(() => this.offered.memory.buffer)
		}).exports;
		this.stack = this.offered.__stack_pointer.value;
	}
	get format() {
		return this.offered.page_format();
	}
	/** Calls a method of `BrowserReader`. */
	call(name, ...given) {
		return this.asked(utf8(JSON.stringify([name, ...given])), () => this.offered.page_call());
	}
	/** What a plugin that runs shut in said. A text can have as many letters as LeafPeek reads bytes, and three times as many bytes. What is more is not even made: LeafPeek refuses a text that is longer. */
	heard(channel, text) {
		if (this.broken) throw this.broken;
		return decoded(this.answer(this.unlessItBreaks(() => {
			const most = Math.min(3 * text.length, LONGEST$4 + 4);
			const { written } = new TextEncoder().encodeInto(text, this.at(this.offered.page_room(most), most));
			this.offered.page_room(written);
			return this.offered.page_heard(channel);
		})));
	}
	/** What such a plugin wants of its files, and the bytes that it hands over for it. */
	fileHeard(channel, text, bytes) {
		const wanted = utf8(text), given = bytes && bytes.byteLength <= LARGEST ? new Uint8Array(bytes) : /* @__PURE__ */ new Uint8Array();
		return this.asked([wanted, given], () => this.offered.page_file_heard(channel, wanted.length));
	}
	/** A plugin's file, which is looked at, or loaded as `asked` says. */
	pluginFile(file, asked) {
		const text = utf8(asked);
		return this.asked([text, new Uint8Array(file).subarray(0, 2000001)], () => this.offered.page_plugin_file(text.length));
	}
	picture(pixels, width, height) {
		return this.asked(pixels, () => this.offered.page_picture(width, height));
	}
	/** Room for a picture that the browser copies. Other calls do not touch it, but one that lets the memory grow makes this view of it empty. */
	room(bytes) {
		if (this.broken) throw this.broken;
		return this.at(this.unlessItBreaks(() => this.offered.page_picture_room(bytes)), bytes);
	}
	copied(width, height) {
		return this.asked(null, () => this.offered.page_picture_copied(width, height));
	}
	/** Text goes into the other room, so the picture stays where it is. */
	asItIs(how) {
		return this.asked(utf8(how), () => this.offered.page_picture_as_it_is());
	}
	offTheLast(how) {
		return this.asked(utf8(how), () => this.offered.page_off_the_last());
	}
	/** A program that broke keeps it: nothing may be asked of that one. */
	forgetRoom() {
		if (!this.broken) this.unlessItBreaks(() => (this.offered.page_forget_room(), 0));
	}
	/** Red, green, blue and alpha of the picture that was read last. */
	lastPicture() {
		if (this.broken) throw this.broken;
		return new Uint8ClampedArray(this.answer(this.unlessItBreaks(() => this.offered.page_last_picture())));
	}
	/** What the program has for its worker beside the view, or null. */
	handedOut() {
		if (this.broken) throw this.broken;
		if (!this.offered.page_handed_out) return null;
		const bytes = this.answer(this.unlessItBreaks(() => this.offered.page_handed_out()));
		return bytes.length > 0 ? bytes.slice().buffer : null;
	}
	/** LeafPeek's files. They can also be had after the program broke. */
	walk() {
		return JSON.parse(decoded(this.answer(this.unlessItBreaks(() => this.offered.page_files()))));
	}
	changed(path, since) {
		whole(Number.MAX_SAFE_INTEGER, since);
		return JSON.parse(decoded(this.answer(this.given([utf8(path)], () => this.offered.page_changed(since)))));
	}
	/** Where it stands in the program. It holds until the next call. */
	piece(path, at) {
		whole(MOST$1, at);
		return this.answer(this.given([utf8(path)], () => this.offered.page_piece(at)));
	}
	take(path, size, at, bytes) {
		whole(MOST$1, size, at);
		const name = utf8(path);
		this.answer(this.given([name, bytes], () => this.offered.page_take(name.length, size, at)));
	}
	letGo() {
		this.unlessItBreaks(() => (this.offered.page_let_go(), 0));
	}
	clear() {
		this.answer(this.unlessItBreaks(() => this.offered.page_clear()));
	}
	/** A program that broke writes nothing more, and the next one is told anew. */
	holdBack(files) {
		if (!this.broken) this.call("hold_back", ...files);
	}
	/** Each piece of a file in its turn, and one without bytes for an empty file. What `take` gets of them holds until the next call. */
	eachPiece(path, take) {
		for (let at = 0;;) {
			const bytes = this.piece(path, at), length = bytes.length;
			if (length > 0 || at === 0) take(at, bytes);
			if (length === 0) return;
			at += length;
		}
	}
	/** The memory can grow with each call, and its buffer is another one then. So it is asked for anew each time. */
	at(address, bytes) {
		return new Uint8Array(this.offered.memory.buffer, address >>> 0, bytes >>> 0);
	}
	text(address, bytes) {
		return decoded(this.at(address, bytes));
	}
	/** Puts something into the program's room and makes a call. */
	given(parts, call) {
		return this.unlessItBreaks(() => {
			const bytes = parts.reduce((all, { length }) => all + length, 0), room = this.at(this.offered.page_room(bytes), bytes);
			let at = 0;
			for (const part of parts) {
				room.set(part, at);
				at += part.length;
			}
			return call();
		});
	}
	/** What the program answered, where it stands. It holds until the next call. */
	answer(length) {
		const answer = this.at(this.offered.page_answer(), length);
		if (!this.offered.page_went_well()) throw new Error(decoded(answer));
		return answer;
	}
	/** Asks the reader. After a fault the reason stays the first one, and nothing is asked. */
	asked(given, call) {
		if (this.broken) throw this.broken;
		return decoded(this.answer(given ? this.given(Array.isArray(given) ? given : [given], call) : this.unlessItBreaks(call)));
	}
	/** Every call that can break goes through this, also those for the files. */
	unlessItBreaks(call) {
		try {
			return call();
		} catch (error) {
			this.offered.__stack_pointer.value = this.stack;
			if (!this.broken) {
				this.broken = new Broke(this.place, error.message);
				this.offered.page_free_spare();
			}
			throw this.broken;
		}
	}
};
var utf8 = (text) => new TextEncoder().encode(text);
var decoded = (bytes) => new TextDecoder().decode(bytes);
/** The four things that SQLite, which is written in C, asks of its surroundings: the names and the numbers are those of Rust's package `sqlite-wasm-rs`. The answer goes to an address in the
* program's memory. rust/web/reader.js, which is only for the comparisons, has the same four. */
function forSqlite(memory) {
	return {
		/** Milliseconds since 1970. */
		sqlite_wasm_now_ms(to) {
			new DataView(memory()).setBigInt64(to >>> 0, BigInt(Date.now()), true);
			return 0;
		},
		/** SQLite waits for a lock of another program. Here the database is in this program's own memory, so nobody else holds one. */
		sqlite_wasm_sleep() {},
		sqlite_wasm_random(to, length) {
			const most = 65536, bytes = new Uint8Array(memory(), to >>> 0, length >>> 0);
			for (let from = 0; from < bytes.length; from += most) crypto.getRandomValues(bytes.subarray(from, from + most));
			return 0;
		},
		/** Seconds that the clock here is ahead of UTC, at a moment in seconds since 1970. */
		sqlite_wasm_tz_offset(moment, to) {
			new DataView(memory()).setInt32(to >>> 0, -(/* @__PURE__ */ new Date(Number(moment) * 1e3)).getTimezoneOffset() * 60, true);
			return 0;
		}
	};
}
/** Loads LeafPeek's program, and with it the files of LeafPeek's own plugins that are not in it. They belong together: when one is missing, nothing of this version runs.
* @param plugins others in their place. They run shut in too
* @param ours the numbers of those among them that come with LeafPeek. All others count as strangers' */
async function rust(loading, plugins, ours = []) {
	loading("leafpeek");
	const here = new URL(".", location.href).href;
	const loaded = async (name) => {
		const answer = await fetch(here + name);
		if (!answer.ok) throw new Error(`${name} could not be loaded (${answer.status}).`);
		return answer;
	};
	const [program, files] = await Promise.all([WebAssembly.compileStreaming(loaded("leafpeek.wasm")), plugins ?? Promise.all(OWN.map(async (name) => (await loaded(fileOf(name))).text()))]);
	return programOf(program, files, plugins ? ours : [...OWN.keys()]);
}
function programOf(module, plugins = [], ours = []) {
	let running = new Running(module), program = 1;
	return {
		format: running.format,
		folder: {
			get program() {
				return program;
			},
			walk: () => running.walk(),
			changed: (path, since) => running.changed(path, since),
			read: (path, at, length) => running.piece(path, at).slice(0, length),
			take: (path, size, at, bytes) => running.take(path, size, at, bytes),
			letGo: () => running.letGo(),
			clear: () => running.clear(),
			holdBack: (files) => running.holdBack(files)
		},
		plugins,
		make: (checking, anew = false) => made(running, checking, plugins, ours, anew),
		anew() {
			const next = new Running(module);
			for (const { path, size } of running.walk().files) running.eachPiece(path, (at, bytes) => next.take(path, size, at, bytes));
			running = next;
			program += 1;
		}
	};
}
function made(running, checking, plugins, ours, anew) {
	running.call("start", "a web page", checking, ...plugins.length > 0 ? [
		plugins,
		ours,
		anew
	] : []);
	return {
		shared_from: (browser, surface) => void running.call("shared_from", browser, surface ?? null),
		picture: (pixels, width, height) => running.picture(pixels, width, height),
		room: (bytes) => running.room(bytes),
		copied: (width, height) => running.copied(width, height),
		as_it_is: (how) => running.asItIs(how),
		off_the_last: (how) => running.offTheLast(how),
		forget_room: () => running.forgetRoom(),
		last_picture: () => running.lastPicture(),
		again: () => running.call("again"),
		step: () => running.call("step"),
		handle: () => running.call("handle"),
		share_over: () => void running.call("share_over"),
		showable: () => running.call("showable"),
		begin: () => running.call("begin"),
		look: () => running.call("look"),
		send: (message) => running.call("send", message),
		hand: (plugin, data) => running.call("hand", plugin, data) === "true",
		may_be_handed: (plugin) => running.call("may_be_handed", plugin) === "true",
		view: () => running.call("view"),
		handed_out: () => running.handedOut(),
		handed_in: (text) => running.call("handed_in", text),
		heard: (channel, text) => running.heard(channel, text),
		file_heard: (channel, text, bytes) => running.fileHeard(channel, text, bytes),
		file(path, size) {
			const whole = new Uint8Array(size);
			running.eachPiece(path, (at, bytes) => whole.set(bytes, at));
			return whole.buffer;
		},
		room_asked: (channel, text) => running.call("room_asked", channel, text),
		goodbye: () => running.call("goodbye"),
		guard_answered: (channel) => void running.call("guard_answered", channel),
		plugin_unstarted: (channel, is) => void running.call("plugin_unstarted", channel, is),
		plugin_gone: (channel, how, why, log, seconds) => running.call("plugin_gone", channel, how, why, log, seconds),
		apart: (does) => void running.call("apart", does),
		plugins_from_files: () => running.call("plugins_from_files"),
		plugin_file: (file, asked = "") => running.pluginFile(file, asked),
		start_kept: (name, agreed) => void running.call("start_kept", name, agreed),
		go_back: (name) => void running.call("go_back", name),
		remove_plugin: (name, data) => void running.call("remove_plugin", name, data),
		close: () => void running.call("close")
	};
}
// ../library/src/reader/covering.ts
/** Makes both pictures. `pixels` becomes the nearly whole one. */
function cover(pixels, width, height, { shown, hidden, cover: colour }) {
	const row = new Uint8ClampedArray(4 * width);
	for (let at = 0; at < row.length; at += 4) row.set([...colour, 255], at);
	const covered = new Uint8ClampedArray(4 * width * height);
	for (let y = 0; y < height; y += 1) covered.set(row, 4 * width * y);
	const each = ([x, y, across, down], work) => {
		for (let line = y; line < y + down; line += 1) work(4 * (width * line + x), 4 * (width * line + x + across));
	};
	for (const place of shown) each(place, (from, to) => covered.set(pixels.subarray(from, to), from));
	for (const place of hidden) each(place, (from, to) => {
		covered.set(row.subarray(0, to - from), from);
		pixels.set(row.subarray(0, to - from), from);
	});
	return {
		width,
		height,
		covered,
		nearlyWhole: pixels,
		found: shown.length > 0
	};
}
// ../library/src/reader/hold.ts
/** How long a reader waits for the lock before it says that another one has it. A worker that was ended in the middle of an endless loop frees its lock only after 2 seconds. */
var PATIENCE$2 = 5e3;
/** How long one that asks for the lock waits before it says that the other one does not answer. */
var ANSWER = 1e4;
/** The name of the lock, and of the channel on which the tabs speak about it. */
var nameOf = (part) => `leafpeek:${part}`;
function browsersLocks() {
	const { locks } = navigator;
	if (!locks) throw new Error("This browser cannot keep two tabs apart: it has no Web Locks, or the page is not at https.");
	return locks;
}
var browsersChannel = (name) => new BroadcastChannel(name);
/** The lock, for the one that holds it. The readers say two words to each other: "let go" by one that wants the part, and "mine" by one that has got it. */
var Hold = class {
	part;
	told;
	locks;
	channel;
	release = null;
	constructor(part, told, locks = browsersLocks(), channel = browsersChannel) {
		this.part = part;
		this.told = told;
		this.locks = locks;
		this.channel = channel;
	}
	/** Settled as soon as it holds the lock, however long that takes. With `asking`, whoever has it is asked to let it go. */
	async take(asking = false) {
		const enough = asking ? await this.alone() : null;
		const late = enough ? this.told.unanswered : this.told.elsewhere;
		if (asking && !enough) this.told.elsewhere();
		const channel = this.channel(nameOf(this.part));
		let mine = false, timer;
		try {
			await new Promise((got, fail) => {
				const tell = () => void heldElsewhere(this.part, this.locks).then((held) => {
					if (held && !mine) late();
				}, () => void 0);
				if (enough || !asking) timer = setTimeout(tell, enough ? ANSWER : PATIENCE$2);
				channel.onmessage = ({ data }) => {
					if (mine && data === "let go") this.told.letGo();
					if (!mine && enough && data === "mine") channel.postMessage("let go");
				};
				this.locks.request(nameOf(this.part), () => {
					mine = true;
					channel.postMessage("mine");
					const until = new Promise((release) => {
						this.release = () => {
							channel.close();
							release();
						};
					});
					got();
					return until;
				}).catch(fail);
				if (enough) channel.postMessage("let go");
			});
		} catch (error) {
			channel.close();
			throw error;
		} finally {
			clearTimeout(timer);
			enough?.();
		}
	}
	/** Lets the lock go. */
	free() {
		this.release?.();
		this.release = null;
	}
	/** Whether no other reader asks for the part now: gives what ends the asking, or null. A lock of its own decides, since two that ask each other over the channel could both give way, or both go on. */
	alone() {
		return new Promise((is, fail) => {
			this.locks.request(`leafpeek-asks:${this.part}`, { ifAvailable: true }, (lock) => {
				if (lock) return new Promise((over) => is(over));
				is(null);
			}).catch(fail);
		});
	}
};
/** Whether a reader of this browser holds this part now, this page's own too. */
async function heldElsewhere(part, locks = browsersLocks()) {
	const { held = [] } = await locks.query();
	return held.some(({ name, mode }) => name === nameOf(part) && mode === "exclusive");
}
// ../library/src/reader/room.ts
/** The rows of the order. The first gives up room first. Those of LeafPeek's own may grow only as long as all of LeafPeek's own files stay within their numbers, as if there were no plugin from a file. */
var ROWS = {
	/** What plugins from files have, their code too, but for LeafPeek's note of what one could not keep. It may grow only as long as **all** files, LeafPeek's own among them, stay within these numbers, and theirs within `FROM_FILES`. */
	"from files": {
		bytes: 18e7,
		files: 1800
	},
	/** The databases of LeafPeek's own plugins, by their names. */
	databases: {
		bytes: 18e7,
		files: 2200
	},
	/** New small pictures of items, by which LeafPeek knows them again. */
	pictures: {
		bytes: 2e8,
		files: 2e3
	},
	/** Settings, sessions and all other files of LeafPeek and its own plugins, whatever their size. Beyond this nothing at all is saved.
	*
	* What one step changes in two files must lie in one row. Else a save could keep one half of it, such as that the running session is gone, and hold back the other, that it is in the list of ended ones. */
	small: {
		bytes: 22e7,
		files: 2200
	}
};
/** What all plugins from files may have together, besides. */
var FROM_FILES = {
	bytes: 5e7,
	files: 200
};
/** The most of everything, whatever its row. The rows do not reach it by themselves: it is there so that a fault in one of them cannot fill the browser without end. */
var ALL = {
	bytes: 27e7,
	files: 2400
};
/** They can hold other players' names, so they are not kept. */
var LOGS = "logs/";
var isKept = (path) => !path.startsWith(LOGS);
/** The sum of LeafPeek's own files, by which its rows are measured. */
var ownOf = (files) => sumOf([...files].filter(([path]) => rowOf(path) !== "from files").map(([, size]) => size));
/** What LeafPeek notes of a plugin from a file: since when nothing of its database was kept (rust/web/src/shut_in.rs). It is LeafPeek's own and stands by itself. Held back with all that the plugin has, it would be missing just where it
* is needed: when there is no room. */
var NOT_KEPT = /^loaded\/[^/]+\/data\.not-kept\.json$/;
var DATABASE = /\.sqlite3(-journal|-wal|-shm)?$/;
var PICTURE = /^items\/.+\.png$/;
var LIST_OF_PICTURES = "items/seen.json";
function rowOf(path) {
	if (path.startsWith("loaded/") && !NOT_KEPT.test(path)) return "from files";
	if (DATABASE.test(path)) return "databases";
	return PICTURE.test(path) ? "pictures" : "small";
}
/** The folder of the plugin that a path lies in, such as `plugin-data/market_analyzer`, or null. */
var folderOf = (path) => /^(?:plugin-data|loaded)\/[^/]+(?=\/)/.exec(path)?.[0] ?? null;
var plus = (one, other) => ({
	bytes: one.bytes + other.bytes,
	files: one.files + other.files
});
var less = (one, other) => ({
	bytes: one.bytes - other.bytes,
	files: one.files - other.files
});
var within = (one, most) => one.bytes <= most.bytes && one.files <= most.files;
var NOTHING$1 = {
	bytes: 0,
	files: 0
};
var sumOf = (sizes) => {
	const sum = { ...NOTHING$1 };
	for (const size of sizes) [sum.bytes, sum.files] = [sum.bytes + size, sum.files + 1];
	return sum;
};
/** What a save may keep. Only sizes are looked at. What does not grow is always kept as it is now, also where there is too much already: whoever takes something away must never be held back.
* @param now the files that LeafPeek has
* @param kept those of the last save */
function plan(now, kept) {
	const wholes = /* @__PURE__ */ new Map();
	for (const path of /* @__PURE__ */ new Set([...now.keys(), ...kept.keys()])) {
		const has = now.get(path), had = kept.get(path), row = rowOf(path), folder = folderOf(path);
		const name = `${row} ${row === "from files" || row === "databases" ? folder : path}`;
		const whole = wholes.get(name) ?? {
			row,
			plugin: folder && folder.slice(folder.indexOf("/") + 1),
			paths: [],
			now: NOTHING$1,
			kept: NOTHING$1
		};
		whole.paths.push(path);
		if (has !== void 0) whole.now = plus(whole.now, {
			bytes: has,
			files: 1
		});
		if (had !== void 0) whole.kept = plus(whole.kept, {
			bytes: had,
			files: 1
		});
		wholes.set(name, whole);
	}
	const all = [...wholes.values()], growing = new Set(all.filter((one) => !within(one.now, one.kept))), strangers = (one) => one.row === "from files";
	const already = (one) => growing.has(one) ? one.kept : one.now, add = (ones) => ones.map(already).reduce(plus, NOTHING$1);
	let own = add(all.filter((one) => !strangers(one))), theirs = add(all.filter(strangers));
	const fits = (row) => {
		const both = plus(own, theirs);
		return within(both, ALL) && (row === "from files" ? within(both, ROWS[row]) && within(theirs, FROM_FILES) : within(own, ROWS[row]));
	};
	const small = [...growing].filter(({ row }) => row === "small").map(({ now, kept }) => less(now, kept)).reduce(plus, NOTHING$1);
	own = plus(own, small);
	const full = !within(small, NOTHING$1) && !fits("small"), held = /* @__PURE__ */ new Map(), heldBack = [];
	const hold = (path) => held.set(path, kept.get(path) ?? null);
	for (const row of [
		"pictures",
		"databases",
		"from files"
	]) for (const one of [...growing].filter((one) => one.row === row).sort((one, other) => one.paths[0] < other.paths[0] ? -1 : 1)) {
		const more = less(one.now, one.kept), before = [own, theirs];
		if (strangers(one)) theirs = plus(theirs, more);
		else own = plus(own, more);
		if (fits(row)) continue;
		[own, theirs] = before;
		one.paths.forEach(hold);
		if (!heldBack.some(({ what, plugin }) => what === row && plugin === one.plugin)) heldBack.push({
			what: row,
			plugin: one.plugin
		});
	}
	if (heldBack.some(({ what }) => what === "pictures")) hold(LIST_OF_PICTURES);
	const files = new Map([...now].filter(([path]) => !held.has(path)));
	for (const [path, size] of held) if (size !== null) files.set(path, size);
	return {
		full,
		files,
		held,
		heldBack
	};
}
// ../library/src/reader/silent.ts
/** Milliseconds for the answer to one question: an opening, a list, the paths. */
var PATIENCE$1 = 1e4;
/** The browser gave no answer to a question. Whether it still will is not known. */
var Silent = class extends Error {
	constructor(milliseconds = PATIENCE$1) {
		super(`the browser gave no answer for ${milliseconds / 1e3} seconds`);
	}
};
var timer = (milliseconds, call) => {
	const id = setTimeout(call, milliseconds);
	return () => clearTimeout(id);
};
/** What was asked, or `Silent` after the time limit. `late` gets an answer that comes after that. */
function answered$2(asked, after, limit = PATIENCE$1, late = () => void 0) {
	return new Promise((done, fail) => {
		let over = false;
		const stop = after(limit, () => {
			over = true;
			fail(new Silent(limit));
		});
		asked.then((what) => {
			if (over) return late(what);
			stop();
			done(what);
		}, (error) => {
			stop();
			fail(error);
		});
	});
}
/** For a file that cannot be read: it counts as not there. But when the browser says nothing any more, nobody knows what is there. */
function unlessSilent(error) {
	if (error instanceof Silent) throw error;
}
// ../library/src/reader/store.ts
/** The bytes of one part, but for a file's last, which has what is left. SQLite's pages have as many. */
var PART = 4096;
/** The most bytes of a file that is not cut into parts. */
var IN_ONE = 65536;
/** The most bytes that the browser is asked for at once, but for one value of version 0.4, which it gives only whole. */
var AT_ONCE = 1048576;
var NAME$1 = "leafpeek:";
/** Before the part's, for an empty database that says that the part's own held something. The version that knew one copy only neither counts nor deletes it. */
var HAD = "leafpeek-had:";
var FILES = "files";
var LIST = "/list";
/** What a count jumps by where the other copy can hold a higher one than is known. */
var FAR_AHEAD = 1e6;
var SECOND = "leafpeek-second";
/** Each bucket that was opened, for as long as this worker lives. When only its `indexedDB` is held, no save into it is ever settled after some 60 MB (Chromium 140 and 159). */
var held = /* @__PURE__ */ new Set();
/** The storages that parts lie in, first the browser's usual one. Each gives its databases, or null when it is not there and must not be made. Only the usual one where the browser has no buckets.
* Nothing else knows them, so whoever opens, counts or deletes what is kept asks here. */
function storages() {
	const { storageBuckets: buckets } = navigator;
	const usual = async () => indexedDB;
	if (!buckets) return [usual];
	return [usual, async (make) => {
		if (!make && !(await buckets.keys()).includes(SECOND)) return null;
		const bucket = await buckets.open(SECOND, { durability: "strict" });
		held.add(bucket);
		return bucket.indexedDB;
	}];
}
/** The places of a part's copies. */
function copiesOf(part) {
	return storages().map((browsers) => {
		const gone = async (name) => {
			const there = await browsers(false);
			if (there) await settledBy(there.deleteDatabase(name));
		};
		return {
			open: async () => openStore(part, await browsers(true)),
			find: async () => {
				const there = await browsers(false);
				return there && findStore(part, there);
			},
			remove: async () => {
				await gone(NAME$1 + part);
				await gone(HAD + part);
			},
			remember: async () => settledBy((await browsers(true)).open(HAD + part, 1)).then((database) => database.close()),
			remembers: async () => (await (await browsers(false))?.databases() ?? []).some(({ name }) => name === HAD + part),
			forget: () => gone(HAD + part)
		};
	});
}
/** How many parts a file of this size has. */
var partsIn = (size) => Math.ceil(size / PART);
/** How many bytes one of them has. */
var lengthOf = (number, size) => Math.min(PART, size - number * PART);
/** The bytes of a file, or null when it is not there whole with this size. */
async function wholeOf(store, path, size) {
	let bytes = null;
	return await store.read(path, size, (at, piece) => (bytes ??= new Uint8Array(size)).set(piece, at)) ? bytes : null;
}
function settledBy(request) {
	return new Promise((done, fail) => {
		request.onsuccess = () => done(request.result);
		request.onerror = () => fail(request.error);
	});
}
/** Opens a part's database, and makes it when there is none. */
async function openStore(part, browsers = indexedDB) {
	return await opened(part, true, browsers);
}
/** Opens a part's database, and gives null when there is none. It makes none. */
function findStore(part, browsers = indexedDB) {
	return opened(part, false, browsers);
}
function opened(part, make, browsers) {
	return new Promise((done, fail) => {
		let none = false;
		const opening = browsers.open(NAME$1 + part, 1);
		opening.onupgradeneeded = () => {
			if (make) return void opening.result.createObjectStore(FILES);
			none = true;
			opening.transaction.abort();
		};
		opening.onerror = () => none ? done(null) : fail(opening.error);
		opening.onsuccess = () => storeOf(opening.result).then(done, fail);
	});
}
/** All keys that are paths. Numbers come before texts in a database, and lists such as a part's key after them. */
var PATHS = () => IDBKeyRange.bound("", [], false, true);
/** The keys of a file's parts from this number on. */
var partsFrom = (path, number) => IDBKeyRange.bound([path, number], [path, 1e400]);
/** The sizes that a list names. Null for no list, or one that is none. */
var sizesIn = (list) => list?.files instanceof Map ? list.files : null;
/** Fails when a save would leave a file that is not whole, before anything of it is put. What it cannot know is that a part has other bytes and was not given.
* @param one the files that lie there as one value
* @param before the sizes of the last confirmed save, or null without one */
function checked(changed, gone, list, one, before) {
	for (const [path, size] of list.files) if (!changed.has(path) && before?.get(path) !== size) throw new Error(`${path} is listed with another size than it has, or is not there`);
	for (const path of gone) if (list.files.has(path)) throw new Error(`${path} is listed and is to go`);
	for (const [path, { size, parts, all }] of changed) {
		const count = partsIn(size), old = before?.get(path);
		if (list.files.get(path) !== size) throw new Error(`${path} is listed with another size than was given`);
		if (all ? parts.size !== count : size <= 65536 || one.has(path) || old === void 0) throw new Error(`${path} was not given whole`);
		if (!all) {
			for (let number = Math.floor(Math.min(size, old) / PART); number < count; number++) if (!parts.has(number) && lengthOf(number, size) !== lengthOf(number, old)) throw new Error(`part ${number} of ${path} has another length and was not given`);
		}
		for (const [number, { length }] of parts) if (!(Number.isInteger(number) && number >= 0 && number < count && length === lengthOf(number, size))) throw new Error(`part ${number} of ${path} does not fit`);
	}
}
/** A small file, as it is stored. */
function joined$1({ size, parts }) {
	const bytes = new Uint8Array(size);
	for (const [number, part] of parts) bytes.set(part, number * PART);
	return bytes;
}
async function storeOf(database) {
	let lost = null;
	database.onclose = () => lost = "closed";
	database.onversionchange = ({ newVersion }) => {
		lost = newVersion === null ? "deleted" : "closed";
		database.close();
	};
	const asked = (ask) => new Promise((done, fail) => {
		const request = ask(database.transaction(FILES, "readonly").objectStore(FILES));
		request.onsuccess = () => done(request.result);
		request.onerror = () => fail(request.error);
	});
	let one, sizes;
	try {
		sizes = sizesIn(await asked((files) => files.get(LIST)));
		one = new Set((await asked((files) => files.getAllKeys(PATHS()))).map(String).filter((path) => path !== LIST));
	} catch (error) {
		database.close();
		throw error;
	}
	return {
		list: async () => await asked((files) => files.get(LIST)) ?? null,
		paths: async () => {
			const paths = (await asked((files) => files.getAllKeys(PATHS()))).map(String).filter((path) => path !== LIST), there = new Set(paths);
			for (let from = IDBKeyRange.lowerBound([]);;) {
				const key = await asked((files) => files.getKey(from));
				if (!key) return [...there];
				there.add(key[0]);
				from = IDBKeyRange.lowerBound([key[0], 1e400], true);
			}
		},
		read: async (path, size, take) => {
			const value = await asked((files) => files.get(path));
			if (value !== void 0) {
				if (!(value instanceof Uint8Array && value.length === size)) return false;
				let at = 0;
				do
					take(at, value.subarray(at, at + AT_ONCE));
				while ((at += AT_ONCE) < size);
				return true;
			}
			const count = partsIn(size), most = AT_ONCE / PART;
			if (count === 0 || await asked((files) => files.count(partsFrom(path, 0))) !== count) return false;
			for (let first = 0; first < count; first += most) {
				const last = Math.min(first + most, count) - 1;
				const parts = await asked((files) => files.getAll(IDBKeyRange.bound([path, first], [path, last])));
				if (parts.length !== last - first + 1) return false;
				const piece = new Uint8Array(Math.min(AT_ONCE, size - first * PART));
				for (const [n, part] of parts.entries()) {
					if (!(part instanceof Uint8Array && part.length === lengthOf(first + n, size))) return false;
					piece.set(part, n * PART);
				}
				take(first * PART, piece);
			}
			return true;
		},
		asOneValue: () => one,
		save: (changed, gone, list) => new Promise((done, fail) => {
			checked(changed, gone, list, one, sizes);
			const next = new Map(list.files);
			const change = database.transaction(FILES, "readwrite", { durability: "strict" });
			let thrown = null;
			/** What went wrong first. When the browser ends the transaction by itself, it keeps its reason there, and the next call throws only that the transaction has finished. When `abort` ends it, there is none. */
			const reason = () => change.error ?? thrown ?? /* @__PURE__ */ new Error("the browser broke off the save");
			change.oncomplete = () => {
				const now = new Set(one);
				for (const [path, { size }] of changed) size <= 65536 ? now.add(path) : now.delete(path);
				for (const path of gone) now.delete(path);
				[one, sizes] = [now, next];
				done();
			};
			change.onabort = () => fail(reason());
			try {
				const files = change.objectStore(FILES);
				for (const [path, file] of changed) {
					const small = file.size <= IN_ONE;
					files.delete(partsFrom(path, small ? 0 : partsIn(file.size)));
					if (small) files.put(joined$1(file), path);
					else {
						files.delete(path);
						for (const [number, part] of file.parts) files.put(part, [path, number]);
					}
				}
				for (const path of gone) {
					files.delete(path);
					files.delete(partsFrom(path, 0));
				}
				files.put(list, LIST);
				change.commit();
			} catch (error) {
				thrown = error;
				try {
					change.abort();
				} catch {
					fail(reason());
				}
			}
		}),
		lost: () => lost,
		other: () => null,
		unread: () => /* @__PURE__ */ new Set(),
		behind: () => false,
		cleared: async () => void 0,
		close: () => database.close()
	};
}
ROWS.small;
ROWS.databases.bytes;
var OPENING = {
	state: "opening",
	why: null,
	lost: [],
	other: null,
	empty: false,
	heldBack: [],
	files: 0,
	bytes: 0,
	savedAt: null
};
var EVERY$1 = 1e3;
var TIMES = 10;
var LONGEST$3 = 3e4;
var STUCK = 3e4;
var AGAIN$2 = 1e4;
/** The reason of a save when the browser takes no file of that size. More room on the disk does not help then, so a page can compare `why` with it. */
var FILE_TOO_LARGE = "a file is too large for this browser";
/** Why something failed, for the player. Chromium gives no words of its own when there is no room, and for what is too large it tells only numbers of bytes. */
var words$1 = (error) => {
	if (typeof error === "string" && error) return error;
	const { name, message } = error ?? {};
	if (name === "QuotaExceededError") return "there is no more room for this site: the disk is nearly full, or the browser allows no more";
	if (error instanceof DOMException && /\btoo (large|big)\b/i.test(message ?? "")) return FILE_TOO_LARGE;
	return message || `the browser gave no reason${name ? ` (${name})` : ""}`;
};
var TAKEN_AWAY = "the browser has deleted what was kept, or lost it";
/** When it could not be loaded, which may be over at the next visit. Whether the browser still has what was kept is not known here. */
var notLoaded = (error) => `${words$1(error).replace(/\.$/, "")}. LeafPeek has changed nothing of what was kept before. Reload the page to try again`;
var Keeping = class {
	stores;
	folder;
	format;
	tell;
	clock;
	date;
	store = null;
	told = OPENING;
	/** What the store holds: of each file the number that the folder had when the state of its last confirmed save was taken. Null for one of which only the path is known, so that it is written anew or taken away. */
	saved = /* @__PURE__ */ new Map();
	/** The files of that save, with their sizes. Of one that is held back it is the size that was kept last. */
	kept = /* @__PURE__ */ new Map();
	/** What the program was told of files that are held back, and which program that was. */
	heldBack = "[]";
	toldTo = 0;
	/** The program whose numbers these are. Those of another one say nothing. */
	program = null;
	/** The save, or the search for a store that was lost, that is under way. */
	saving = null;
	began = 0;
	due = 0;
	/** When a lost store may be looked for. */
	searchDue = 0;
	/** The times in the lists of the saves that failed since the last good one. Any of them can have reached the disk all the same. */
	tried = /* @__PURE__ */ new Set();
	/** Why the last save was not made, when nothing can be kept any more. */
	missed = null;
	answer = null;
	/** What is still being deleted, because somebody has deleted a part of it. */
	clearing = Promise.resolve();
	/** @param stores is used once the lock is held
	* @param format the number of what this LeafPeek keeps
	* @param tell is called with each change */
	constructor(stores, folder, format, tell, clock = () => performance.now(), date = Date.now) {
		this.stores = stores;
		this.folder = folder;
		this.format = format;
		this.tell = tell;
		this.clock = clock;
		this.date = date;
	}
	/** Puts what was kept into the folder. Until it is settled nothing may use the folder. It waits for the player's answer when it must not decide by itself, and never fails.
	* A file that is not whole never comes into the folder. The whole ones are there before the player has answered; when nothing is to be kept, the folder is empty afterwards. */
	async load() {
		let list, paths;
		/** The files that came whole into the folder with the opening, each with its size. */
		const came = /* @__PURE__ */ new Map();
		let takes = true;
		const none = () => {
			takes = false;
			came.clear();
			try {
				this.folder.clear();
			} catch {}
		};
		const stop = (why) => {
			none();
			this.stop(why);
		};
		try {
			this.store = await this.stores.open({
				take: (path, size, at, bytes) => {
					if (!takes) return;
					try {
						this.folder.take(path, size, at, bytes);
						if (at + bytes.length === size) came.set(path, size);
					} catch {
						none();
					}
				},
				none
			});
			takes = false;
			list = await this.store.list();
			if (list && !(list.format <= this.format)) {
				none();
				await this.ask({ state: "newer" });
				return this.stop("what is kept here is from a newer LeafPeek");
			}
			if (!(list?.files instanceof Map)) list = null;
			paths = await this.store.paths();
		} catch (error) {
			return stop(notLoaded(error));
		}
		let listed = list?.files ?? /* @__PURE__ */ new Map(), whole = /* @__PURE__ */ new Map();
		if ([...came].some(([path, size]) => listed.get(path) !== size)) none();
		const unlisted = () => paths.filter((path) => !listed.has(path)), all = listed.size + unlisted().length;
		/** Puts each listed file into the folder that did not come yet, and gives those that are not whole or not listed. */
		const reads = async () => {
			const lost = unlisted();
			for (const [path, size] of listed) {
				if (came.has(path) || await this.loaded(path, size)) {
					whole.set(path, size);
					continue;
				}
				lost.push(path);
				this.folder.letGo();
			}
			return lost;
		};
		let lost;
		try {
			lost = await reads();
		} catch (error) {
			return stop(this.store.lost() === "deleted" ? TAKEN_AWAY : notLoaded(error));
		}
		if (lost.length > 0 && this.store.lost() !== "deleted") {
			const other = this.store.other(), older = other === "did not open" ? null : other, has = lost.filter((path) => older?.files.has(path));
			const told = older && list && has.length > 0 ? {
				savedAt: older.savedAt,
				newest: list.savedAt,
				has
			} : null;
			const answer = await this.ask({
				state: "damaged",
				lost,
				files: all,
				other: other === "did not open" ? other : told
			});
			if (answer === "keep nothing") return stop("you chose so");
			if (answer === "the older copy" && older) {
				const unreadable = () => stop(this.store.lost() === "deleted" ? TAKEN_AWAY : notLoaded("the older copy could not be read"));
				none();
				older.take();
				try {
					[list, paths] = [await this.store.list(), await this.store.paths()];
					[listed, whole] = [list.files, /* @__PURE__ */ new Map()];
					if ((await reads()).length > 0) return unreadable();
				} catch {
					return unreadable();
				}
			}
		}
		if (this.store.lost() === "deleted") return stop(TAKEN_AWAY);
		try {
			const { version } = this.folder.walk();
			this.saved = new Map([...paths, ...listed.keys()].map((path) => [path, whole.has(path) ? version : null]));
			this.kept = whole;
			this.program = this.folder.program;
		} catch (error) {
			return stop(notLoaded(error));
		}
		this.say({
			state: "on",
			lost: [],
			other: null,
			empty: list === null && paths.length === 0,
			savedAt: list?.savedAt ?? null,
			...ownOf(whole)
		});
	}
	/** Puts one file into the folder, and says whether it was there whole. One that cannot be read counts as not whole. But this fails when the folder does not take it, and when the browser has ended the
	* connection: no file is damaged for that. The error can come before `lost()` tells of the end, so the list is asked for once more. */
	async loaded(path, size) {
		let refused = null;
		return await this.store.read(path, size, (at, bytes) => {
			try {
				this.folder.take(path, size, at, bytes);
			} catch (why) {
				refused = { why };
				throw why;
			}
		}).catch(async (error) => {
			if (refused) throw refused.why;
			unlessSilent(error);
			await this.store.list();
			return false;
		});
	}
	/** The player's answer, in the states `newer` and `damaged`. For an older copy that nobody was told of it is none, and the question stays. */
	goOn(answer) {
		if (answer === "the older copy" && (this.told.other === null || this.told.other === "did not open")) return;
		this.answer?.(answer);
		this.answer = null;
	}
	/** Whether the last save was made, and LeafPeek's files are kept. */
	get on() {
		return this.told.state === "on";
	}
	/** Call it between two steps of LeafPeek, as often as you like. It begins a save when something changed and one is due, and does not wait for it.
	* When LeafPeek breaks over its files (`Broke`), this fails with it and nothing is saved. `soon` and `last` do the same. */
	look() {
		if (!this.saves) return;
		if (this.saving) {
			if (this.clock() - this.began >= STUCK) this.say({
				state: "failing",
				why: "the browser has not finished the last save"
			});
			return;
		}
		if (this.store.lost()) {
			if (this.clock() >= this.searchDue) this.search();
		} else if (this.clock() >= this.due) this.save();
	}
	/** As `look`, but does not wait until a save is due. */
	soon() {
		this.due = 0;
		this.look();
	}
	/** Saves whatever is not saved yet, for the last time: LeafPeek must have ended. Null when nothing is left to save, also when nothing was kept before this call, as the page has said then.
	* Null too when somebody has deleted what was kept: that is what was wanted. Else why it could not be. Then it can be called again. */
	async last() {
		const why = await this.lastSave();
		await this.clearing;
		return why;
	}
	async lastSave() {
		if (!this.saves) return this.missed;
		await this.saving;
		if (this.store?.lost() === "closed") {
			this.search();
			await this.saving;
		}
		if (this.store && !this.store.lost()) this.save();
		await this.saving;
		if (this.store?.lost() === "deleted") {
			this.search();
			return null;
		}
		if (!this.saves) this.missed = this.told.why;
		return this.told.state === "on" ? null : this.told.why;
	}
	close() {
		this.store?.close();
		this.store = null;
	}
	get saves() {
		return this.store !== null && [
			"on",
			"failing",
			"full"
		].includes(this.told.state);
	}
	save() {
		const began = this.began = this.clock(), date = this.date(), now = date === this.told.savedAt ? date + 1 : date;
		try {
			const { program } = this.folder, { version, files } = this.folder.walk(), one = this.store.asOneValue(), unread = this.store.unread();
			const found = files.filter(({ path }) => isKept(path)), planned = plan(new Map(found.map(({ path, size }) => [path, size])), this.kept), { held, heldBack } = planned;
			this.tellHeld(planned);
			const size = ownOf(planned.files);
			if (planned.full) {
				this.due = began + EVERY$1;
				return this.say({
					state: "full",
					why: "it holds as much as LeafPeek keeps in a browser",
					heldBack,
					...size
				});
			}
			const changed = /* @__PURE__ */ new Map();
			for (const file of found) {
				if (held.has(file.path)) continue;
				const since = (program === this.program && !unread.has(file.path) ? this.saved.get(file.path) : null) ?? null;
				if (since === null || file.version > since) changed.set(file.path, this.partsOf(file, one.has(file.path) ? null : since));
			}
			const gone = [...this.saved.keys()].filter((path) => !planned.files.has(path));
			if (changed.size === 0 && gone.length === 0 && !this.store.behind()) return this.say({
				state: "on",
				why: null,
				heldBack,
				...size
			});
			const list = {
				format: this.format,
				savedAt: now,
				files: planned.files
			};
			this.tried.add(now);
			this.saving = this.store.save(changed, gone, list).then(() => {
				const before = (path) => (program === this.program ? this.saved.get(path) : null) ?? null;
				this.saved = new Map([...planned.files.keys()].map((path) => [path, held.has(path) ? before(path) : version]));
				this.kept = planned.files;
				this.program = program;
				this.tried.clear();
				const ended = this.clock();
				this.due = Math.max(began + EVERY$1, Math.min(began + TIMES * (ended - began), ended + LONGEST$3));
				this.say({
					state: "on",
					why: null,
					empty: false,
					savedAt: now,
					heldBack,
					...size
				});
			}).catch((error) => this.failed(error)).then(() => void (this.saving = null));
		} catch (error) {
			if (error instanceof Broke) throw error;
			this.failed(error);
		}
	}
	/** A program that is told anew counts these files as they are kept, and not as they lie in its memory. */
	tellHeld({ held }) {
		const files = [...held].sort(([one], [other]) => one < other ? -1 : 1), said = JSON.stringify(files), { program } = this.folder;
		if (said === (program === this.toldTo ? this.heldBack : "[]")) return;
		this.folder.holdBack(files);
		[this.heldBack, this.toldTo] = [said, program];
	}
	/** What a save gets of a file that has changed since this number, with copies of the bytes. Null: all of it, whatever has changed. */
	partsOf({ path, size }, since) {
		const some = since === null || size <= 65536 ? null : this.folder.changed(path, since), all = some?.all ?? true;
		const numbers = all ? Array.from({ length: partsIn(size) }, (_, number) => number) : some.parts;
		return {
			size,
			parts: new Map(numbers.map((number) => [number, this.folder.read(path, number * PART, lengthOf(number, size))])),
			all
		};
	}
	/** The state before stays in the store, whole. */
	failed(error) {
		this.due = this.clock() + AGAIN$2;
		this.say({
			state: "failing",
			why: words$1(error)
		});
	}
	/** The store is lost. If its data are still there, it goes on with them. If they were deleted, nothing is written back: clearing the site's data is how a player removes them. */
	search() {
		if (this.store.lost() === "deleted") return this.stop(TAKEN_AWAY);
		this.began = this.clock();
		this.saving = this.found().then((found) => {
			if (!found) this.stop(TAKEN_AWAY);
		}).catch((error) => {
			this.searchDue = this.clock() + AGAIN$2;
			this.failed(error);
		}).then(() => void (this.saving = null));
	}
	/** Whether the store is there and holds the newest save. Then it takes the place of the lost one. */
	async found() {
		const store = await this.stores.find(), before = this.store;
		let goesOn = false;
		try {
			goesOn = store !== null && await this.isNewest(store);
		} finally {
			if (before.lost() === "deleted") goesOn = false;
			if (!goesOn) store?.close();
		}
		if (!goesOn) return false;
		this.store = store;
		before.close();
		return true;
	}
	async isNewest(store) {
		const list = await store.list(), savedAt = list?.savedAt ?? null;
		if (savedAt === this.told.savedAt) return true;
		if (savedAt === null || !this.tried.has(savedAt)) return false;
		this.saved = new Map((await store.paths()).map((path) => [path, null]));
		this.kept = new Map(list.files);
		this.say({
			empty: false,
			savedAt
		});
		return true;
	}
	ask(told) {
		const answered = new Promise((answer) => this.answer = answer);
		this.say(told);
		return answered;
	}
	/** From here on nothing is kept, and what the store holds stays as it is. */
	stop(why) {
		this.clearing = this.store?.cleared() ?? this.clearing;
		this.close();
		this.say({
			state: "off",
			why,
			lost: [],
			other: null
		});
	}
	say(change) {
		const all = {
			...this.told,
			...change
		};
		const told = all.state === "on" ? all : {
			...all,
			heldBack: []
		};
		if (JSON.stringify(told) === JSON.stringify(this.told)) return;
		this.told = told;
		this.tell(told);
	}
};
// ../library/src/reader/lines.ts
var HOWS = [
	"log",
	"warn",
	"error"
];
/** An error's stack begins with its message in Chrome and Edge, the browsers that can share a window. */
var written = (said) => said instanceof Error ? said.stack ?? String(said) : String(said);
/** Puts a function around each of the console's three, which calls the real one and then tells the page. */
function tellLines(to, tell) {
	for (const how of HOWS) {
		const real = to[how].bind(to);
		to[how] = (...said) => {
			real(...said);
			tell({
				type: "line",
				how,
				text: said.map(written).join(" ")
			});
		};
	}
}
// ../library/src/reader/pair.ts
var AGAIN$1 = 6e4;
var FOR_A_FILE = 3e4;
var FOR_THE_PAGE = 3e3;
var NOTHING = -2;
var Pair = class {
	copies;
	/** When a copy that could not be written may be written again. */
	due = /* @__PURE__ */ new Map();
	/** The older copy, from the moment the player has chosen it until a save is made. The damaged one still has the higher count then, and must not be taken when the copies are looked for again. */
	chosen = null;
	told = false;
	remembered = false;
	marked;
	clock;
	after;
	warn;
	format;
	/** @param copies the first is taken where both are alike. With one alone, this is only that one.
	* @param given `marked` asks the page whether its own mark that something is kept is there now; undefined when it cannot say. `format` is the number of what this LeafPeek keeps. The others are for a test */
	constructor(copies, given = {}) {
		this.copies = copies;
		this.marked = given.marked ?? (async () => void 0);
		this.format = given.format ?? 0;
		this.clock = given.clock ?? (() => performance.now());
		this.after = given.after ?? timer;
		this.warn = given.warn ?? ((line) => console.warn(line));
	}
	/** Makes the copies that are not there, and writes nothing into any. Only what somebody has deleted in the first copy alone is deleted in the second one too. */
	async open(into) {
		return await this.both((copy) => copy.open(), true, into);
	}
	/** Null when there is none. It makes none. */
	find() {
		return this.both((copy) => copy.find());
	}
	/** @param starts whether it is the start of a visit, where it may be that somebody has deleted the first copy alone
	* @param into gets the first copy's files while they are looked at, since that copy is taken nearly always */
	async both(ask, starts = false, into) {
		const get = async (copy, how = ask) => {
			const store = await answered$2(how(copy), this.after, PATIENCE$1, (late) => late?.close());
			return store && this.patient(store);
		};
		/** Surely nothing lies there, as in a browser that refuses buckets. */
		const isMissing = async (copy) => {
			try {
				const store = await get(copy, () => copy.find());
				store?.close();
				return store === null;
			} catch {
				return false;
			}
		};
		if (this.copies.length === 1) return get(this.copies[0]);
		const ones = this.copies.map((copy) => ({
			copy,
			store: null,
			behind: false
		})), [first, second] = ones;
		let one, two, ahead = 0, unseen = false;
		try {
			first.store = await get(first.copy);
			one = await lookAt(first.store, into);
			try {
				second.store = await get(second.copy);
				two = await lookAt(second.store);
			} catch (error) {
				if (second.copy === this.chosen) throw error;
				unseen = !one.whole && !await isMissing(second.copy);
				if (unseen && one.count === NOTHING) throw error;
				second.store?.close();
				second.store = null;
				two = await lookAt(null);
				ahead = FAR_AHEAD;
				this.say(error);
			}
		} catch (error) {
			for (const { store } of ones) store?.close();
			throw error;
		}
		if (starts && one.count === NOTHING && two.count !== NOTHING && await this.wasDeleted(first.copy)) {
			for (const { store } of ones) store?.close();
			await answered$2(second.copy.remove(), this.after);
			await answered$2(first.copy.remove(), this.after);
			return this.both(ask);
		}
		if (starts && one.count === NOTHING && two.count === NOTHING) await answered$2(first.copy.forget(), this.after).catch(() => void 0);
		if (!first.store && !second.store) return null;
		const byTime = one.count >= 0 && two.count >= 0 && one.uncounted !== two.uncounted;
		const newest = ones.find(({ copy, store }) => store && copy === this.chosen) ?? (!first.store || (byTime ? two.savedAt > one.savedAt : two.count > one.count) ? second : first), older = newest === first ? second : first;
		const [its, others] = newest === first ? [one, two] : [two, one];
		const mayStandIn = others.format === its.format || its.format !== void 0 && its.format <= this.format && others.format !== void 0 && others.format < its.format;
		const helps = others.whole && mayStandIn, taken = helps && !its.whole && !byTime && others.count >= its.count - 1 ? older : newest;
		const offer = helps && taken === newest ? {
			savedAt: others.savedAt,
			files: others.files,
			take: () => {
				[older.behind, newest.behind, this.chosen] = [
					false,
					true,
					older.copy
				];
			}
		} : null;
		if (taken !== first) into?.none();
		for (const each of ones) each.behind = each !== taken && !(!byTime && one.count === two.count && (one.whole && two.whole || one.count === NOTHING));
		return this.storeOf(ones, Math.max(one.count, two.count, 0) + ahead, unseen ? "did not open" : offer);
	}
	/** A page of the version that knew one copy only, which was online from 2026-12-23, deletes the first copy and takes the page's mark. That can stand in a tab for long.
	* The mark alone does not tell it from a damage: it reaches the disk only some 5 seconds after a save, so a crash can lose it together with the first copy.
	* What the first copy remembers alone does not either: Chromium 159 can already keep each database in a file of its own (`IdbSqliteBackingStore`, not on yet), and then a damage takes the first copy only.
	* The page is asked only now, after the first copy was found empty: it can have been deleted while this page loaded its reader, and the mark goes after it. */
	async wasDeleted(first) {
		try {
			return await answered$2(first.remembers(), this.after) && await answered$2(this.marked(), this.after, FOR_THE_PAGE) === false;
		} catch {
			return false;
		}
	}
	/** The same store, whose questions have the time limit, and which tries a file that could not be read once more. Once it was silent it is not asked again: with 2,000 files that would take hours. */
	patient(store) {
		let silent = null;
		const within = async (ask) => {
			if (silent) throw silent;
			try {
				return await answered$2(ask(), this.after);
			} catch (error) {
				if (error instanceof Silent) silent = error;
				throw error;
			}
		};
		/** The time begins anew with each piece. After the limit no piece is handed on. */
		const once = (path, size, take) => new Promise((done, fail) => {
			if (silent) return fail(silent);
			let over = false, stop = () => void 0;
			const wait = () => {
				stop();
				stop = this.after(FOR_A_FILE, () => {
					over = true;
					fail(silent = new Silent(FOR_A_FILE));
				});
			};
			wait();
			store.read(path, size, (at, bytes) => {
				if (over) throw silent;
				wait();
				take(at, bytes);
			}).finally(() => stop()).then(done, fail);
		});
		return {
			list: () => within(() => store.list()),
			paths: () => within(() => store.paths()),
			read: (path, size, take) => once(path, size, take).catch(() => once(path, size, take)),
			asOneValue: () => store.asOneValue(),
			save: (changed, gone, list) => store.save(changed, gone, list),
			lost: () => store.lost(),
			other: () => store.other(),
			unread: () => store.unread(),
			behind: () => store.behind(),
			cleared: () => store.cleared(),
			close: () => store.close()
		};
	}
	storeOf(ones, count, other) {
		const there = ones.filter((one) => one.store !== null);
		const newest = () => there.find((one) => !one.behind).store;
		const late = () => there.filter((one) => one.behind && this.clock() >= (this.due.get(one.copy) ?? 0));
		/** What `newest` could not give, until a save has brought all of it. One that was deleted may stay here: if it comes back, it is new, and is given whole anyway. */
		const unread = /* @__PURE__ */ new Set();
		let deleting = null;
		/** Everything, for a copy of which it does not matter what it holds. It can lack a change that the other copy has, so what changed since then is not enough.
		* It fails when a file cannot be read, but only after it has tried all of them: then one save can bring all that are missing. */
		async function whole(into, changed, list) {
			const files = /* @__PURE__ */ new Map(), from = newest(), before = (await from.list())?.files;
			let why = null;
			for (const [path, size] of list.files) {
				const waits = changed.get(path), old = before?.get(path);
				if (waits?.all) {
					files.set(path, waits);
					continue;
				}
				const bytes = old === void 0 ? null : await wholeOf(from, path, old).catch(async (error) => {
					unlessSilent(error);
					await from.list();
					return null;
				});
				if (!bytes) unread.add(path);
				if (!bytes || !waits && old !== size) why ??= /* @__PURE__ */ new Error(`${path} could not be read`);
				else if (!why) files.set(path, laidOver(path, bytes, size, waits?.parts ?? /* @__PURE__ */ new Map()));
			}
			if (why) throw why;
			await into.save(files, (await into.paths()).filter((path) => !list.files.has(path)), list);
		}
		return {
			list: () => newest().list(),
			paths: () => newest().paths(),
			read: (path, size, take) => newest().read(path, size, take),
			asOneValue: () => new Set(there.filter(({ behind }) => !behind).flatMap(({ store }) => [...store.asOneValue()])),
			other: () => other,
			unread: () => unread,
			behind: () => this.chosen !== null || late().length > 0,
			save: async (changed, gone, list) => {
				const next = {
					...list,
					count: ++count
				}, failed = [], done = [];
				let why;
				for (const one of [...late(), ...there.filter(({ behind }) => !behind)]) try {
					await (one.behind ? whole(one.store, changed, next) : one.store.save(changed, gone, next));
					if (one.copy === this.copies[0] && !this.remembered) {
						this.remembered = true;
						await answered$2(one.copy.remember(), this.after).catch(() => void 0);
					}
					done.push(one);
				} catch (error) {
					if (failed.push(one) === 1) why = error;
				}
				if (done.length === 0) throw why;
				this.chosen = null;
				for (const [path, { all }] of changed) if (all) unread.delete(path);
				for (const one of done) one.behind = false;
				for (const one of failed) {
					one.behind = true;
					this.due.set(one.copy, this.clock() + AGAIN$1);
				}
				if (failed.length > 0) this.say(why);
			},
			lost: () => {
				const how = there.map(({ store }) => store.lost());
				if (!how.includes("deleted")) return how.includes("closed") ? "closed" : null;
				if (!deleting) {
					for (const { store } of there) store.close();
					deleting = answered$2(ones.reduceRight((before, { copy }) => before.then(() => copy.remove()), Promise.resolve()), this.after).catch((error) => this.warn(`LeafPeek could not delete a copy of what it kept: ${String(error)}`));
				}
				return "deleted";
			},
			cleared: async () => {
				await deleting;
			},
			close: () => there.forEach(({ store }) => store.close())
		};
	}
	say(error) {
		if (this.told) return;
		this.told = true;
		this.warn(`LeafPeek keeps only one copy of its files in this browser for now, since the other one failed: ${String(error)}`);
	}
};
/** A file of which these parts are new, with all its parts. The old bytes are cut where it is shorter now. */
function laidOver(path, old, size, parts) {
	const all = /* @__PURE__ */ new Map();
	for (let number = 0; number < partsIn(size); number++) {
		const at = number * PART, end = at + lengthOf(number, size), part = parts.get(number) ?? (end <= old.length ? old.slice(at, end) : null);
		if (!part) throw new Error(`part ${number} of ${path} is not known`);
		all.set(number, part);
	}
	return {
		size,
		parts: all,
		all: true
	};
}
/** Fails when the browser has ended the connection: nobody knows then whether the copy is whole, and an older one must not stand in for it. */
async function lookAt(store, into) {
	const list = await store?.list() ?? null, paths = await store?.paths() ?? [];
	if (list === null) return {
		count: paths.length === 0 ? NOTHING : -1,
		uncounted: false,
		savedAt: 0,
		format: void 0,
		whole: false,
		files: /* @__PURE__ */ new Map()
	};
	const files = list.files;
	let whole = files instanceof Map && files.size === paths.length;
	for (const path of whole ? paths : []) whole &&= list.files.has(path) && await store.read(path, list.files.get(path), (at, bytes) => into?.take(path, list.files.get(path), at, bytes)).catch(async (error) => {
		unlessSilent(error);
		await store.list();
		return false;
	});
	return {
		count: list.count ?? 0,
		uncounted: list.count === void 0,
		savedAt: list.savedAt,
		format: list.format,
		whole,
		files: list.files
	};
}
// ../library/src/reader/pixels.ts
var TRIALS = 3;
var ROUNDED = .01;
/** The formats that the program knows, and whether they hold one colour for each block of 2 x 2 pixels. */
var KNOWN = {
	NV12: true,
	I420: true,
	BGRA: false,
	BGRX: false,
	RGBA: false,
	RGBX: false
};
var MATRICES = [
	"bt709",
	"smpte170m",
	"bt470bg"
];
/** Until the colours are compared again, or a copy that failed is tried again: two minutes of the pictures' own time, in its microseconds. A comparison makes one look some 15 ms longer
* (2560 x 1440, Apple M5 Max), which is one look in 120 or more and holds up no other; and wrong colours last about two minutes at most. */
var AGAIN = 12e7;
var SOON = 1e7;
var LATE$2 = 5e3;
var DEARER = 1.5;
var COLOURED = .01;
var PALE = 32;
/** The formats whose colours the graphics chip gave exactly, in a trial of each (tests/browser/pixels.test.mjs). With I420 and I422 it mixes the colours of neighbours, which shows only where they differ. */
var SAME_IN_GRAPHICS = [
	"NV12",
	"BGRA",
	"BGRX",
	"RGBA",
	"RGBX"
];
var penOf = (way, width, height) => new OffscreenCanvas(width, height).getContext("2d", {
	willReadFrequently: way === "plain",
	colorSpace: "srgb"
});
/** What the choice depends on. Another one is another kind of picture, whose choice begins anew. */
var kindOf = (frame) => {
	const { format, displayWidth, displayHeight, visibleRect: seen, colorSpace: { primaries, transfer, matrix, fullRange } } = frame, { rotation, flip } = frame;
	return JSON.stringify([
		format,
		displayWidth,
		displayHeight,
		seen?.x,
		seen?.y,
		seen?.width,
		seen?.height,
		rotation,
		flip,
		primaries,
		transfer,
		matrix,
		fullRange
	]);
};
/** Whether the frame is shown pixel for pixel. The copy neither scales nor turns, as a canvas does, and in the graphics chip each scales in a way of its own. */
function isAsShown(frame) {
	const { visibleRect: seen, displayWidth, displayHeight } = frame, { rotation, flip } = frame;
	return seen?.width === displayWidth && seen.height === displayHeight && !rotation && !flip;
}
function hasColour(pixels) {
	let left = COLOURED * pixels.length / 4;
	for (let at = 0; at < pixels.length && left > 0; at += 4) {
		const red = pixels[at], green = pixels[at + 1], blue = pixels[at + 2];
		if (Math.max(red, green, blue) - Math.min(red, green, blue) >= PALE) left -= 1;
	}
	return left <= 0;
}
/** Whether both hold the same colours. `red` is where a pixel of the second one has its red: 0, or 2 when it begins with blue. */
function sameColours(plain, other, red) {
	if (plain.length !== other.length) return false;
	for (let at = 0; at < plain.length; at += 4) if (plain[at] !== other[at + red] || plain[at + 1] !== other[at + 1] || plain[at + 2] !== other[at + 2 - red]) return false;
	return true;
}
/** What is given for a picture whose share ended while it was copied. Nobody reads it. */
var nothing = () => {
	throw new Error("the share has ended");
};
/** The part to copy. With blocks of colour it begins and ends with whole ones, and has one more on each side where there is one, since their colour reaches over. */
function pieceOf({ format, visibleRect, codedWidth, codedHeight }) {
	const { x, y, width, height } = visibleRect;
	if (!KNOWN[format]) return {
		x,
		y,
		width,
		height
	};
	const [left, top] = [x, y].map((at) => Math.max(0, at - at % 2 - 2));
	const end = (at, most) => Math.min(most, at + at % 2 + 2);
	return {
		x: left,
		y: top,
		width: end(x + width, codedWidth) - left,
		height: end(y + height, codedHeight) - top
	};
}
var Pixels = class {
	reads;
	pen;
	/** The way for this kind of picture; null while it is still tried. */
	way = null;
	/** Whether the program is to smooth the colour: what is still possible. */
	smooths = [];
	inBlocks = false;
	failed = 0;
	off = [0, 0];
	kind = "";
	best = /* @__PURE__ */ new Map();
	tried = 0;
	due = 1e400;
	retried = false;
	pens = /* @__PURE__ */ new Map();
	copying = false;
	lost = false;
	over = false;
	/** @param pen makes a canvas of this size and gives its pen */
	constructor(reads, pen = penOf) {
		this.reads = reads;
		this.pen = pen;
	}
	/** Fetches the pixels. What it gives has the program read them, and must be called before anything else is fetched. The frame is not needed any more then; whoever gave it closes it. */
	async of(frame) {
		this.over = false;
		const kind = kindOf(frame), { displayWidth: width, displayHeight: height } = frame;
		if (kind !== this.kind) {
			this.retried = false;
			this.begin(kind, frame);
		} else if (this.way !== null && frame.timestamp >= this.due) {
			if (this.way === "own") return this.checks(frame);
			this.retried = true;
			this.begin(kind, frame);
		}
		if (this.way === null) return this.tries(frame);
		if (this.way === "own" || this.way === "copy") try {
			if (this.way === "own") {
				const held = await this.hold(frame);
				if (this.over) return nothing;
				if (held) return () => this.reads.as_it_is(JSON.stringify({
					...held,
					smooth: this.smooths[0]
				}));
			} else {
				const copied = await this.copy(frame);
				if (this.over) return nothing;
				if (copied) return () => this.reads.copied(width, height);
			}
		} catch (error) {
			if (this.over) return nothing;
			console.warn("LeafPeek could not copy a picture, and draws it.", error);
			this.way = "plain";
			this.noCopy(frame);
		}
		const pixels = this.draw(frame, this.way === "graphics" ? "graphics" : "plain");
		if (this.way === "own" || this.way === "copy") this.drop("plain");
		return () => this.reads.picture(pixels, width, height);
	}
	/** The share has ended: nothing of its pictures stays here. */
	end() {
		[this.kind, this.way, this.over] = [
			"",
			null,
			true
		];
		for (const way of [...this.pens.keys()]) this.drop(way);
		if (!this.copying && !this.lost) this.reads.forget_room();
	}
	begin(kind, frame) {
		for (const way of [...this.pens.keys()]) this.drop(way);
		[this.kind, this.tried, this.due] = [
			kind,
			0,
			1e400
		];
		const { format, colorSpace: { matrix } } = frame, ways = ["plain"];
		[this.smooths, this.off, this.failed, this.inBlocks] = [
			[],
			[0, 0],
			0,
			false
		];
		if (format && isAsShown(frame)) {
			if (format in KNOWN && typeof frame.copyTo === "function" && !this.lost) this.smooths = !KNOWN[format] ? [false] : MATRICES.includes(matrix ?? "") ? [false, true] : [];
			if (typeof frame.copyTo === "function" && !this.lost) ways.push("copy");
			if (SAME_IN_GRAPHICS.includes(format)) ways.push("graphics");
		}
		this.best = new Map(ways.map((way) => [way, 1e400]));
		this.way = this.best.size > 1 || this.smooths.length > 0 ? null : "plain";
	}
	/** A copy failed. The next one is tried after a while, once. After one that never answered there is none. */
	noCopy({ timestamp }) {
		if (this.lost) {
			this.smooths = [];
			this.best.delete("own");
			this.best.delete("copy");
		}
		this.due = this.lost || this.retried ? 1e400 : timestamp + AGAIN;
	}
	/** Reads one picture from the plain canvas while the program makes the colours otherwise, and sees whether they are still the canvas's. If not, the choice begins anew. */
	async checks(frame) {
		const { displayWidth: width, displayHeight: height, timestamp } = frame;
		this.due = timestamp + AGAIN;
		const plain = this.draw(frame, "plain"), read = () => this.reads.picture(plain, width, height);
		this.drop("plain");
		if (!hasColour(plain)) {
			this.due = timestamp + SOON;
			return read;
		}
		let held;
		try {
			held = await this.hold(frame);
		} catch (error) {
			if (this.over) return nothing;
			console.warn("LeafPeek could not copy a picture, and draws it.", error);
			this.way = "plain";
			this.noCopy(frame);
			return read;
		}
		if (this.over) return nothing;
		return () => {
			const step = read();
			let off = null;
			try {
				off = held && this.offBy(held, this.smooths[0]);
			} catch (error) {
				if (error instanceof Broke) throw error;
			}
			if (off === null) this.due = timestamp + SOON;
			else if (!this.fits(off, this.smooths[0], frame)) {
				console.log(`The browser makes the colours of this share's pictures in another way than before: LeafPeek's were ${off[1]} off at most, in ${(100 * off[0] / (width * height)).toFixed(2)}% of the pixels. LeafPeek chooses its way anew.`);
				this.begin(this.kind, frame);
			}
			return step;
		};
	}
	/** How many pixels the program's own colours are off the picture that was read last, and by how much at most. */
	offBy(held, smooth) {
		return JSON.parse(this.reads.off_the_last(JSON.stringify({
			...held,
			smooth
		})));
	}
	fits([count, most], smooth, { displayWidth, displayHeight }) {
		return count === 0 || smooth && most <= 1 && count <= ROUNDED * displayWidth * displayHeight;
	}
	/** Reads one picture from the plain canvas, and has the program make it from the browser's own bytes as well. */
	async triesOwn(frame) {
		const { displayWidth: width, displayHeight: height } = frame, plain = this.draw(frame, "plain"), read = () => this.reads.picture(plain, width, height);
		if (!hasColour(plain)) return read;
		const began = performance.now();
		let held = null;
		try {
			held = await this.hold(frame);
			this.took("own", performance.now() - began);
		} catch (error) {
			if (this.over) return nothing;
			console.warn("LeafPeek cannot copy this share's pictures as they are.", error);
			this.smooths = [];
			this.noCopy(frame);
		}
		if (this.over) return nothing;
		return held ? () => {
			const step = read();
			this.compare(held, frame);
			return step;
		} : read;
	}
	/** Which way the program makes the same colours as the canvas, whose picture it has just read. */
	compare(held, frame) {
		const { displayWidth: width, displayHeight: height } = frame, left = [];
		try {
			for (const smooth of this.smooths) {
				const off = this.offBy(held, smooth);
				if (!this.fits(off, smooth, frame)) continue;
				left.push(smooth);
				if (smooth) this.off = [Math.max(this.off[0], off[0]), Math.max(this.off[1], off[1])];
			}
		} catch (error) {
			if (error instanceof Broke) throw error;
			this.failed += 1;
			if (this.failed < TRIALS) return;
			left.length = 0;
		}
		this.smooths = left;
		this.tried += 1;
		if (left.length === 0) {
			this.best.delete("own");
			[this.tried, this.way] = [0, this.best.size > 1 ? null : "plain"];
		}
		if (this.tried < TRIALS || left.length !== 1) return;
		const { format } = frame;
		if (KNOWN[format] && !left[0] && this.best.has("copy")) {
			[this.inBlocks, this.smooths, this.tried] = [
				true,
				[],
				0
			];
			return;
		}
		this.way = "own";
		if (KNOWN[format]) this.due = frame.timestamp + AGAIN;
		this.drop("plain");
		const [count, most] = left[0] ? this.off : [0, 0];
		console.log(`LeafPeek gets this share's pictures (${format}, ${width} × ${height}) by "own"${KNOWN[format] ? `, with the colour ${left[0] ? "smoothed" : "in blocks"}` : ""}. A copy took ${(this.best.get("own") ?? 0).toFixed(1)} ms. The colours are ${count ? `${most} off at most, in ${(100 * count / (width * height)).toFixed(2)}% of the pixels` : "the canvas's own"}.`);
	}
	/** One picture by every other way. The plain canvas's pixels are read. */
	async tries(frame) {
		if (this.smooths.length > 0) return this.triesOwn(frame);
		const { displayWidth: width, displayHeight: height } = frame, clock = () => performance.now();
		let began = clock();
		const plain = this.draw(frame, "plain"), took = clock() - began;
		if (hasColour(plain)) {
			this.took("plain", took);
			for (const way of ["copy", "graphics"]) {
				if (!this.best.has(way)) continue;
				began = clock();
				try {
					const other = way === "copy" ? await this.copy(frame) : this.draw(frame, way);
					const ended = clock();
					if (this.over) return nothing;
					if (!other) continue;
					if (sameColours(plain, other, way === "copy" ? 2 : 0)) this.took(way, ended - began);
					else this.best.delete(way);
				} catch (error) {
					if (this.over) return nothing;
					console.warn(`LeafPeek cannot get this share's pictures by "${way}".`, error);
					this.best.delete(way);
					if (way === "copy") this.noCopy(frame);
				}
			}
			if (++this.tried === TRIALS) this.choose(frame);
		}
		return () => this.reads.picture(plain, width, height);
	}
	took(way, milliseconds) {
		this.best.set(way, Math.min(this.best.get(way) ?? 1e400, milliseconds));
	}
	choose({ format, displayWidth, displayHeight, timestamp }) {
		const time = (way) => this.best.get(way) ?? 1e400, copy = time("copy"), graphics = time("graphics"), plain = time("plain");
		this.way = copy <= DEARER * Math.min(graphics, plain) ? "copy" : graphics < plain ? "graphics" : "plain";
		if (this.inBlocks && this.way !== "copy" && !this.lost) [this.way, this.smooths, this.due] = [
			"own",
			[false],
			timestamp + AGAIN
		];
		for (const way of [...this.pens.keys()]) if (way !== this.way) this.drop(way);
		const times = [...this.best].filter(([way]) => way !== "own").map(([way, best]) => `${way} ${best.toFixed(1)} ms`).join(", ");
		console.log(`LeafPeek gets this share's pictures (${format}, ${displayWidth} × ${displayHeight}) by "${this.way}". The ways with the right colours: ${times}.`);
	}
	draw(frame, way) {
		const { displayWidth: width, displayHeight: height } = frame;
		let pen = this.pens.get(way);
		if (!pen) {
			const made = this.pen(way, width, height);
			if (!made) throw new Error("The browser gave no canvas for the picture.");
			this.pens.set(way, pen = made);
		}
		pen.drawImage(frame, 0, 0);
		return pen.getImageData(0, 0, width, height).data;
	}
	/** A canvas goes at once, and not when the browser next tidies up. */
	drop(way) {
		const canvas = this.pens.get(way)?.canvas;
		if (canvas) canvas.width = canvas.height = 1;
		this.pens.delete(way);
	}
	/** Copies the picture as the browser holds it, and says how it lies there. Null when the room went elsewhere meanwhile. */
	async hold(frame) {
		const rect = pieceOf(frame), { visibleRect: seen, format, displayWidth, displayHeight, colorSpace: { matrix, fullRange } } = frame;
		const found = await this.into(frame, frame.allocationSize({ rect }), { rect });
		return found && {
			format,
			layout: found.layout.map(({ offset, stride }) => [offset, stride]),
			size: [rect.width, rect.height],
			shown: [
				seen.x - rect.x,
				seen.y - rect.y,
				displayWidth,
				displayHeight
			],
			matrix: matrix ?? "",
			full: fullRange === true
		};
	}
	/** Has the browser make the colours. The pixels where they lie in the program's room, or null when the room went elsewhere meanwhile. */
	async copy(frame) {
		const { displayWidth: width, displayHeight: height } = frame;
		const found = await this.into(frame, 4 * width * height, {
			format: "BGRX",
			colorSpace: "srgb",
			layout: [{
				offset: 0,
				stride: 4 * width
			}]
		});
		return found && found.bytes;
	}
	async into(frame, bytes, how) {
		if (this.lost) throw new Error("an earlier copy never answered");
		const into = this.reads.room(bytes);
		let timer;
		const late = new Promise((settle) => timer = setTimeout(() => settle(null), LATE$2));
		let layout;
		this.copying = true;
		try {
			layout = await Promise.race([frame.copyTo(into, how), late]);
			if (!layout) this.lost = true;
		} finally {
			clearTimeout(timer);
			this.copying = false;
			if (this.over && !this.lost) this.reads.forget_room();
		}
		if (!layout) throw new Error(`the browser did not finish within ${LATE$2 / 1e3} seconds`);
		return into.length > 0 ? {
			bytes: into,
			layout
		} : null;
	}
};
/** How a line of a plugin's log begins, by these very letters. LeafPeek takes all else for a drawing. */
var LINE = "{\"type\":\"log\",";
/** In the place of each line beyond that. LeafPeek counts it among those that it leaves out, or writes it. */
var LEFT_OUT$1 = `${LINE}"line":"(a line that came with too much else)"}`;
/** Texts up to so many letters always go through, such as the word that it has ended. */
var SHORT = 1e3;
/** What one plugin says. */
var BetweenSteps = class {
	#letters = 0;
	#newest = null;
	/** The text to hand over now, or null for a drawing that waits for the next step. A newer one takes its place. */
	takes(text) {
		this.#letters += text.length;
		const line = text.startsWith(LINE);
		if (this.#letters <= 8e6 || text.length <= SHORT) {
			if (!line) this.#newest = null;
			return text;
		}
		if (line) return LEFT_OUT$1;
		this.#newest = text;
		return null;
	}
	/** Whether one waits. The plugin has answered then, though LeafPeek has not heard it yet. */
	get waits() {
		return this.#newest !== null;
	}
	/** A step begins: the drawing that waited. */
	next() {
		const newest = this.#newest;
		[this.#letters, this.#newest] = [0, null];
		return newest;
	}
};
// ../library/src/reader/plugins/one-line.ts
var ENDS = /[\n\v\f\r\x85\u2028\u2029]/u;
/** What only controls something, and the marks that turn the direction of writing. */
var CONTROLS = /[\p{Cc}\u061c\u200e\u200f\u202a-\u202e\u2066-\u2069]/gu;
/** The same text on one line. With a line's end a plugin could write a line that looks like LeafPeek's own, and with such a mark words that read otherwise than they are. A space stands for a line's end with what is empty around it,
* and for a tab; U+FFFD stands for everything else that is taken out. */
var oneLine = (text) => text.split(ENDS).map((line, at) => at === 0 ? line.trimEnd() : line.trim()).filter((line, at) => at === 0 || line !== "").join(" ").replaceAll("	", " ").replace(CONTROLS, "�");
// ../library/src/reader/plugins/watch.ts
/** Milliseconds between two questions. */
var EVERY = 1e3;
/** A look that comes so much later than it should does not count: the reader itself stood still, and answers may still wait to be heard. */
var LATE$1 = 500;
/** So many questions in a row without an answer, and a new guard is started. */
var LEFT_OUT = 2;
/** Milliseconds without an answer after which it is started in any case, and after which one that does not answer is replaced, however late the looks are. */
var LONGEST_SILENCE = 3e4;
/** How often the new guard has to answer. It is asked with a look, right after the old ones.
*
* It is what a plugin that lives has against being ended with others. Tried with one that stands still once, at some moment up to 3 seconds after two others have ended: for 3.5 seconds none of 2,440 was ended, for 4 seconds 182. */
var ROUNDS = 3;
/** Looks for which a new guard has time to answer, at first and at most. After that another takes its place, with twice as long: the process can end with the new one already in it. One that cannot be loaded uses up the same time, so that the
* site is not asked for its files every second. */
var [FIRST_PATIENCE, LONGEST_PATIENCE] = [3, 30];
/** After so many new guards in a row without an answer it is given up: for a plugin whose guard has never answered, or when the new ones cannot be loaded, after more than a minute, and else after about four. Under a very heavy load a check took up to four. */
var [FEW_GUARDS, GUARDS] = [5, 10];
/** After so many looks that were on time a frame that the browser is done with, and that has not said "ready", does not seem to start. The two come within milliseconds of each other. */
var STARTS_WITHIN = 5;
/** The same for a frame of which the browser has said nothing at all. Firefox and WebKit say nothing when the connection breaks, and no browser does while the site is slow to give out the file. So this is longer. */
var LOADS_WITHIN = 15;
var Watch = class {
	#clock;
	#newGuard;
	#ended;
	#givenUp;
	#seen = /* @__PURE__ */ new Map();
	#trial = null;
	#patience = FIRST_PATIENCE;
	#due = 0;
	#forget = null;
	/** @param newGuard starts a guard without a plugin. `fails`: it could not be started, and why
	* @param ended is told of all that ended together, at once. They are watched no more
	* @param givenUp is told of those that nobody can judge: no new guard answers either. `why` is empty where nobody said why. They are watched no more */
	constructor(clock, newGuard, ended, givenUp) {
		[this.#clock, this.#newGuard, this.#ended, this.#givenUp] = [
			clock,
			newGuard,
			ended,
			givenUp
		];
	}
	add(one) {
		this.#seen.set(one, {
			waits: false,
			leftOut: 0,
			answeredAt: this.#clock.now(),
			spoke: false,
			everSpoke: false,
			guards: 0,
			runs: false,
			left: LOADS_WITHIN
		});
		if (this.#forget === null) this.#next();
	}
	remove(one) {
		this.#seen.delete(one);
		this.#clears(one);
		if (this.#seen.size > 0) return;
		this.#forget?.();
		this.#forget = null;
	}
	/** The browser is done with its frame, whether it shows it or not. */
	loaded(one) {
		const seen = this.#seen.get(one);
		if (seen && !seen.runs && seen.left > 0) seen.left = STARTS_WITHIN;
	}
	/** Its frame runs. What its guard and the plugin make of that is another matter. */
	runs(one) {
		const seen = this.#seen.get(one);
		if (!seen || seen.runs) return;
		seen.runs = true;
		if (seen.left === 0) one.unstarted?.(false);
	}
	/** @param last whether it was the answer to the last question */
	answered(one, last) {
		const seen = this.#seen.get(one);
		if (!seen) return;
		Object.assign(seen, {
			waits: seen.waits && !last,
			leftOut: 0,
			answeredAt: this.#clock.now(),
			spoke: true,
			everSpoke: true,
			guards: 0
		});
		this.#clears(one);
		this.runs(one);
	}
	#next() {
		this.#due = this.#clock.now() + EVERY;
		this.#forget = this.#clock.after(EVERY, () => this.#look());
	}
	#look() {
		const now = this.#clock.now(), counts = now - this.#due <= LATE$1, live = [], silent = [], unstarted = [];
		this.#next();
		for (const [one, seen] of this.#seen) {
			if (counts && seen.waits) seen.leftOut += 1;
			if (counts && seen.spoke) live.push(one);
			if (counts) seen.spoke = false;
			if (counts && !seen.runs && seen.left > 0 && (seen.left -= 1) === 0) unstarted.push(one);
			seen.waits = true;
			one.ask();
			if (seen.leftOut >= LEFT_OUT || now - seen.answeredAt >= LONGEST_SILENCE) silent.push(one);
		}
		if (this.#trial) this.#goesOn(this.#trial, silent, now, counts);
		else if (silent.length > 0) this.#begins(silent, now);
		for (const one of live) one.lives();
		for (const one of unstarted) if (this.#seen.get(one)?.runs === false) one.unstarted?.(true);
	}
	#begins(silent, now) {
		const guard = this.#newGuard(() => this.#answers(trial), (why) => {
			trial.why = why;
			trial.guard.end();
		});
		const trial = {
			guard,
			old: new Set(silent),
			answers: 0,
			began: now,
			goesOn: false,
			looks: 1,
			since: now,
			why: ""
		};
		this.#trial = trial;
		guard.ask();
	}
	/** The old ones have been asked in this look already. So what the new one answers was asked after them. */
	#goesOn(trial, silent, now, counts) {
		for (const one of silent) {
			if (trial.old.has(one) || trial.answers > 0 && this.#seen.get(one).answeredAt >= trial.began) continue;
			trial.old.add(one);
			trial.answers = 0;
		}
		if (trial.goesOn) {
			trial.goesOn = false;
			return trial.guard.ask();
		}
		if (counts) trial.looks += 1;
		if (trial.looks > this.#patience || now - trial.since >= LONGEST_SILENCE) this.#replaces(trial);
	}
	#answers(trial) {
		if (this.#trial !== trial || trial.goesOn) return;
		Object.assign(trial, {
			answers: trial.answers + 1,
			goesOn: true,
			looks: 1,
			since: this.#clock.now()
		});
		this.#patience = FIRST_PATIENCE;
		if (trial.answers >= ROUNDS) this.#judges(trial);
	}
	/** It did not answer, or could not be started. */
	#replaces({ old, why }) {
		this.#patience = Math.min(2 * this.#patience, LONGEST_PATIENCE);
		this.#over();
		const lost = [...old].filter((one) => {
			const seen = this.#seen.get(one);
			return (seen.guards += 1) >= (seen.everSpoke && why === "" ? GUARDS : FEW_GUARDS);
		});
		for (const one of lost) this.remove(one);
		if (lost.length > 0) this.#givenUp(lost, why);
	}
	#judges({ old }) {
		this.#over();
		const now = this.#clock.now(), silent = [...old].map((one) => ({
			one,
			since: now - this.#seen.get(one).answeredAt
		}));
		for (const one of old) this.remove(one);
		this.#ended(silent);
	}
	/** This one lives, or is gone. When no other is silent, nothing has happened. */
	#clears(one) {
		if (this.#trial?.old.delete(one) && this.#trial.old.size === 0) this.#over();
	}
	#over() {
		this.#trial?.guard.end();
		this.#trial = null;
	}
};
// ../library/src/reader/plugins/channels.ts
/** What a page of an older version reads, say, once the site has a new one and the frame's file is gone. */
var NOBODY_ANSWERS = "the browser does not start what it runs in, or that does not answer.";
var [LONGEST_WHY, MOST_LINES] = [2e3, 100];
/** A plugin's reason for not starting, whatever it wrote there. */
function failure(text) {
	const cut = (one) => oneLine(one.slice(0, LONGEST_WHY));
	try {
		const { why, log } = JSON.parse(text);
		if (typeof why === "string") return [cut(why), Array.isArray(log) ? log.slice(0, MOST_LINES).filter((line) => typeof line === "string").map(cut) : []];
	} catch {}
	return ["the plugin could not start, and did not say why", []];
}
/** What the guard itself said, or null when it is nothing that it says. */
function ofGuard(data) {
	if (typeof data !== "object" || data === null) return null;
	if (Object.hasOwn(data, "answer")) {
		const { answer } = data;
		return Number.isSafeInteger(answer) ? { answer } : null;
	}
	if (Object.hasOwn(data, "holds")) {
		const { holds } = data;
		return typeof holds === "string" && holds.startsWith("{\"type\":\"file\",") ? { holds } : null;
	}
	if (Object.hasOwn(data, "held")) {
		const { held } = data;
		return isBytes(held) ? { held } : null;
	}
	if (!Object.hasOwn(data, "ended")) return null;
	const ended = WHY.find((why) => why === data.ended);
	return ended === void 0 ? null : { ended };
}
var Channel = class {
	#port;
	#allowed;
	#hears;
	#answered;
	#ended;
	#over = false;
	/** The numbers of the questions, and how often anything was answered. */
	#asked = 0;
	#answers = 0;
	/** The text that announced the bytes that come next. */
	#announced = "";
	/** How many bytes the guard holds back, and whether they may come. */
	#holds = null;
	constructor(port, hears, now, room, answered, ended) {
		[this.#port, this.#hears, this.#answered, this.#ended] = [
			port,
			hears,
			answered,
			ended
		];
		this.#allowed = new Allowed(20, now, room);
		port.onmessage = ({ data, ports }) => this.#hear(data, ports.length);
		port.onmessageerror = () => this.#stop("it sent something that is no text");
	}
	/** Sends the plugin a message. It waits in the browser until the plugin takes it. */
	send(text) {
		if (!this.#over) this.#port.postMessage(text);
	}
	/** Tells the plugin what came of the last thing that it wanted of its files. `bytes` are gone here afterwards.
	* @param most the most bytes with which its next write may have room. The guard asks before it hands over more */
	answer(text, bytes, most) {
		if (this.#over) return;
		this.#holds = null;
		this.#allowed.answered();
		this.#port.postMessage({
			file: text,
			...bytes && { bytes },
			...most !== void 0 && { most }
		}, bytes ? [bytes] : []);
	}
	/** There is room for what the guard holds back. */
	handOver() {
		if (this.#over || !this.#holds) return;
		this.#holds.may = true;
		this.#port.postMessage({ hand_over: true });
	}
	/** Asks the guard, and not the plugin, for an answer. */
	ask(question) {
		if (this.#over) return;
		this.#asked += 1;
		this.#port.postMessage({ ask: question });
	}
	/** Ends the plugin with its guard and its frame, at once. Nothing more is heard of it, also not what was on its way. */
	end() {
		if (this.#over) return;
		this.#over = true;
		this.#port.onmessage = this.#port.onmessageerror = null;
		this.#port.close();
		this.#ended();
	}
	#stop(why) {
		if (this.#over) return;
		this.end();
		this.#hears.ended(why);
	}
	/** The text counts as if the bytes had come with it. Whatever else the plugin says meanwhile comes between, so the bytes are not waited for as the next message. */
	#asks(text) {
		const why = this.#allowed.refuses(text, 0), bytes = this.#allowed.awaits;
		if (why !== null || bytes === null) return this.#stop(why ?? "it announced a file and sent something else");
		this.#allowed.awaits = null;
		[this.#announced, this.#holds] = [text, {
			bytes,
			may: false
		}];
		this.#hears.asksForRoom?.(text);
	}
	#comes(bytes) {
		if (!this.#holds?.may || this.#holds.bytes !== bytes.byteLength) return this.#stop("it announced a file and sent something else");
		this.#holds = null;
		this.#hears.file?.(this.#announced, bytes);
	}
	#hear(data, ports) {
		if (this.#over) return;
		if (typeof data !== "string" && ports === 0 && !(data instanceof ArrayBuffer)) {
			const said = ofGuard(data);
			if (said === null) this.#stop("it sent something that is no text");
			else if ("ended" in said) this.#stop(said.ended);
			else if ("holds" in said) this.#asks(said.holds);
			else if ("held" in said) this.#comes(said.held);
			else if ((this.#answers += 1) > this.#asked + 1) this.#stop("it sent something that is no text");
			else this.#answered(said.answer);
			return;
		}
		const why = this.#allowed.refuses(data, ports);
		if (why !== null) return this.#stop(why);
		if (typeof data !== "string") return this.#hears.file?.(this.#announced, data);
		const text = data;
		if (text.startsWith("{\"type\":\"file\",")) {
			this.#announced = text;
			if (this.#allowed.awaits === null) this.#hears.file?.(text, null);
		} else if (text === "{\"type\":\"ready\"}") this.#hears.ready();
		else if (this.#allowed.ready === "failed" && text.startsWith("{\"type\":\"failed\",")) {
			this.end();
			this.#hears.failed(...failure(text));
		} else this.#hears.said(text);
	}
};
var COMPUTERS = {
	now: () => performance.now(),
	after(milliseconds, does) {
		const timer = setTimeout(does, milliseconds);
		return () => clearTimeout(timer);
	}
};
/** All plugins of one reader. */
var Channels = class {
	#page;
	#clock;
	#open = /* @__PURE__ */ new Map();
	#watch;
	#last = 0;
	#closed = false;
	/** @param guardAlone what the frame of a guard without a plugin gets. It is asked for only when a guard is silent */
	constructor(page, guardAlone, clock = COMPUTERS) {
		[this.#page, this.#clock] = [page, clock];
		this.#watch = new Watch(clock, (answers, fails) => {
			const broken = () => fails("");
			const guard = this.start(guardAlone(), {
				answered: answers,
				ready: broken,
				said: broken,
				failed: broken,
				notLoaded: fails,
				ended: broken
			});
			let question = 0;
			return {
				ask: () => guard.ask(question += 1),
				lives: () => void 0,
				end: () => guard.end()
			};
		}, (silent) => {
			for (const { one } of silent) one.channel.end();
			for (const { one, since } of silent) one.hears.silent?.(since / 1e3);
		}, (ones, why) => {
			for (const { channel } of ones) channel.end();
			for (const { hears } of ones) hears.notLoaded(why || NOBODY_ANSWERS);
		});
	}
	/** Starts a plugin, or a guard alone, in a frame of its own. The first text that is sent has to be LeafPeek's `hello`: the plugin starts with it, and is ready after it.
	* @param handed may still be loading. The channel is there at once, so what ends all plugins meanwhile ends this one too, and no frame is ever made for it
	* @param room bytes that the plugin's files may have */
	start(handed, hears, room = ROOM) {
		const id = this.#last += 1, { port1, port2 } = new MessageChannel();
		let begun = false, question = 0;
		const channel = new Channel(port1, hears, () => this.#clock.now(), room, (which) => {
			this.#watch.answered(watched, which === question);
			hears.answered?.(which);
		}, () => {
			this.#open.delete(id);
			this.#watch.remove(watched);
			if (begun) this.#page.end(id);
		});
		const watched = {
			channel,
			hears,
			ask: () => channel.ask(question += 1),
			lives: () => hears.lives?.(),
			unstarted: (is) => hears.unstarted?.(is)
		};
		this.#open.set(id, watched);
		handed.then((all) => {
			if (!this.#open.has(id)) return;
			begun = true;
			this.#page.start(id, all, port2);
			if (hears.silent) this.#watch.add(watched);
		}, (error) => {
			if (!this.#open.has(id)) return;
			channel.end();
			hears.notLoaded(error instanceof Error ? error.message : String(error));
		});
		if (this.#closed) channel.end();
		return channel;
	}
	/** What the page says of the frame with this number. One that is over is no longer known. */
	frame(id, is) {
		const watched = this.#open.get(id);
		if (!watched) return;
		if (is === "ready") this.#watch.runs(watched);
		else this.#watch.loaded(watched);
	}
	/** Ends every plugin, also one that still waits for its files. Also when LeafPeek starts anew after a fault: its clock then begins near 0 again, and a plugin that went on would mix the times of two clocks. */
	endAll() {
		for (const { channel } of [...this.#open.values()]) channel.end();
	}
	/** LeafPeek ends for good: ends every plugin, and starts none from now on. */
	close() {
		this.#closed = true;
		this.endAll();
	}
};
// ../library/src/reader/plugins/tables.ts
var TABLE_FILES = {
	items: [
		"items.json",
		"shared-icons.json",
		"pictures.json"
	],
	equipment: ["equipment.json", "items.json"],
	maps: ["maps.json"]
};
/** Each file once. */
var filesOf = (names) => [...new Set(names.flatMap((name) => TABLE_FILES[name]))];
// ../library/src/reader/plugins/files.ts
/** Milliseconds in which a file has to come. The largest table is some MB. */
var LONGEST$2 = 6e4;
/** The page's frame loads this one, and says nothing when it is not there. */
var FRAME = "plugin-frame.html";
/** What a plugin gets besides whose manifest says `database: true`, and no other one: what the kit has for it, and SQLite's program. */
var FOR_A_DATABASE = ["plugin-database.js", "plugin-store.wasm"];
/** Two scripts as one, in which the first is done before the second begins. */
function joined(first, second) {
	const both = new Uint8Array(first.byteLength + 1 + second.byteLength);
	both.set(new Uint8Array(first));
	both[first.byteLength] = 10;
	both.set(new Uint8Array(second), first.byteLength + 1);
	return both.buffer;
}
var textOf = (bytes) => new TextDecoder().decode(bytes);
var PluginFiles = class {
	#folder;
	#load;
	#files = /* @__PURE__ */ new Map();
	/** @param folder the address of the folder, with a slash at its end */
	constructor(folder, load = loaded) {
		[this.#folder, this.#load] = [folder, load];
	}
	/** What a plugin's frame gets.
	* @param tables what the manifest names under `tables` */
	async forPlugin(plugin, tables = []) {
		const files = filesOf(tables);
		const all = (names) => Promise.all(names.map((name) => this.#file(name)));
		const [[guard, kit], its, [script, store]] = await Promise.all([
			all(["plugin-guard.js", "plugin-kit.js"]),
			all(files.map((file) => `table-${file}`)),
			all(plugin.manifest.database ? FOR_A_DATABASE : []),
			this.#frame()
		]);
		return {
			guard: textOf(guard),
			plugin: {
				kit: script ? joined(script, kit) : kit.slice(0),
				given: {
					...plugin,
					tables: Object.fromEntries(files.map((file, at) => [file, its[at].slice(0)])),
					...store && { store: store.slice(0) }
				}
			}
		};
	}
	/** What the frame of a guard alone gets. */
	async forGuard() {
		const [, guard] = await Promise.all([this.#frame(), this.#file("plugin-guard.js")]);
		return {
			guard: textOf(guard),
			plugin: null
		};
	}
	/** Whether the site still has the frame's file: an older version's are gone once the site has a new one. It is asked each time, since the other files are kept here. Without a connection nobody knows, and the browser may still have it. */
	async #frame() {
		try {
			await this.#load(this.#folder + FRAME, true);
		} catch (error) {
			if (!(error instanceof TypeError)) throw error;
		}
	}
	#file(name) {
		const file = this.#files.get(name) ?? this.#load(this.#folder + name, false);
		this.#files.set(name, file);
		file.catch(() => this.#files.delete(name));
		return file;
	}
};
async function loaded(address, anew) {
	const name = address.split("/").at(-1);
	try {
		const answer = await fetch(address, {
			signal: AbortSignal.timeout(LONGEST$2),
			...anew && { cache: "no-store" }
		});
		if (!answer.ok) throw new Error(`${name} could not be loaded (${answer.status}).`);
		return await answer.arrayBuffer();
	} catch (error) {
		if (error.name !== "TimeoutError") throw error;
		throw new Error(`${name} did not come within ${LONGEST$2 / 1e3} seconds.`);
	}
}
// ../library/src/reader/plugins/handed.ts
/** The large ones of what a plugin gets. Whoever passes them on hands them over by this list, so that they are moved and not copied. As texts the reader's page, the frame, the guard and the plugin each kept a copy, and the browser one more
* for each message, for as long as they lived: some 5 MB for the item table. */
var bytesOf = (plugin) => plugin ? [plugin.kit, ...largeIn(plugin.given)] : [];
var largeIn = ({ tables, store }) => [...Object.values(tables), ...store ? [store] : []];
// ../library/src/reader/plugins/keeps-apart.ts
/** Runs in the place of the guard, so in a worker of the very frame that a plugin gets. No storage may open there. In WebKit (Safari) the browser's `caches` do, and they are the same for all plugins: what one wrote there
* another read, also after the browser was started anew. The name is made up each time, and goes again. */
var TRIES = `onmessage = async ({ ports: [reader] }) => {
  const name = "leafpeek-tries-" + Math.random();
  // Only the browser's own refusal counts, or a storage that it does not have. Any other fault says nothing, so it is taken as open. In Firefox even asking for the storage's name is refused,
  // and its cache answers with NS_ERROR_FAILURE in such a frame
  const shut = async (there, opens) => { try { if (!there()) return true; await opens(); return false; } catch (error) { return ["SecurityError", "NS_ERROR_FAILURE"].includes(error?.name); } };
  const asked = (asks) => new Promise((settle, fail) => { asks.onsuccess = () => settle(asks.result); asks.onerror = () => fail(asks.error); });
  const all = await Promise.all([
    shut(() => self.caches, async () => { await caches.open(name); await caches.delete(name).catch(() => {}); }),
    shut(() => self.indexedDB, async () => { (await asked(indexedDB.open(name))).close(); await asked(indexedDB.deleteDatabase(name)).catch(() => {}); }),
    shut(() => navigator.storage?.getDirectory, () => navigator.storage.getDirectory()),
  ]);
  reader.postMessage({ answer: all.every(Boolean) ? 1 : 0 });
};`;
/** Whether a browser describes itself as WebKit, the engine of Safari and of every browser on an iPhone. Chrome and Edge keep WebKit's word in their descriptions too, beside their own.
*
* Elsewhere LeafPeek asks what a browser can do, and not for its name. Here it cannot: in WebKit an endless loop in WebAssembly goes on after its worker has ended, and no page sees that. So this stays a no, also once WebKit keeps
* storage apart, until somebody has measured such loops in that WebKit (tests/browser/plugin-apart.test.mjs says what). */
var isWebKit = (description) => description.includes("AppleWebKit/") && !description.includes("Chrome/");
var LONGEST$1 = 3e4;
/** Tries it in a frame that is made for this and goes again. Without an answer it is a no, so ask anew when the player tries again. Keep the answer nowhere: the browser can be a newer one next time.
* @param description the browser's own of itself */
function keepsPluginsApart(channels, longest = LONGEST$1, description = navigator.userAgent) {
	if (isWebKit(description)) return Promise.resolve(false);
	return new Promise((settle) => {
		const over = (does) => {
			clearTimeout(late);
			channel.end();
			settle(does);
		};
		const no = () => over(false);
		const late = setTimeout(no, longest);
		const channel = channels.start(Promise.resolve({
			guard: TRIES,
			plugin: null
		}), {
			answered: (answer) => over(answer === 1),
			ready: no,
			said: no,
			failed: no,
			notLoaded: no,
			ended: no
		});
	});
}
// ../library/src/reader/plugins/loading.ts
var NOT_THERE = "LeafPeek does not run at the moment.";
var Loading = class {
	keeps;
	changed;
	reader = null;
	does = () => false;
	/** This browser keeps them apart. Only that is kept, and only here: it does not change while this worker lives. A no can be a browser that was too busy, and is asked anew when the player tries again. */
	apart = false;
	finding = null;
	/** @param keeps finds out whether this browser keeps them apart
	* @param changed something is to be saved */
	constructor(keeps, changed) {
		this.keeps = keeps;
		this.changed = changed;
	}
	/** This LeafPeek runs from now on. The one before it, if any, has ended. */
	is(reader, does) {
		this.reader = reader;
		this.does = does;
		this.finding = null;
		if (this.apart) reader.apart(true);
		else if (JSON.parse(reader.plugins_from_files()).plugins.some(({ there }) => there)) this.found();
	}
	/** Finds it out, and tells LeafPeek. */
	async found() {
		for (;;) {
			if (this.apart) return;
			const reader = this.reader, finding = this.finding ??= this.keeps(), apart = await finding;
			if (reader !== this.reader) continue;
			if (this.finding !== finding) return;
			this.finding = null;
			this.apart = apart;
			this.does(() => {
				reader.apart(apart);
				return reader.handle();
			});
			return;
		}
	}
	/** Never fails: a fault of LeafPeek's program is for whoever runs it. */
	async ask(ask, tell) {
		if (!this.reader) return tell({ why: NOT_THERE });
		if (ask.does === "look" || ask.does === "load" || ask.does === "start") await this.found();
		if (!this.does(() => {
			const reader = this.reader;
			let answer;
			try {
				answer = answered$1(reader, ask);
			} catch (error) {
				tell({ why: error.message });
				if (error instanceof Broke) throw error;
				return "";
			}
			tell({ answer });
			if (ask.does === "list" || ask.does === "look") return "";
			const step = reader.handle();
			this.changed();
			return step;
		})) tell({ why: NOT_THERE });
	}
};
function answered$1(reader, ask) {
	if (ask.does === "list") return JSON.parse(reader.plugins_from_files());
	if (ask.does === "look") return JSON.parse(reader.plugin_file(ask.file));
	if (ask.does === "load") reader.plugin_file(ask.file, JSON.stringify({
		checksum: ask.checksum,
		agreed: ask.agreed,
		copy: ask.copy
	}));
	else if (ask.does === "start") reader.start_kept(ask.name, ask.agreed);
	else if (ask.does === "go_back") reader.go_back(ask.name);
	else reader.remove_plugin(ask.name, ask.data);
	return null;
}
// ../library/src/share/newest.ts
/** Reads every picture of a share as it comes, keeps the newest and closes the others: pictures left open would make the browser stop giving new ones.
* When to take one is the reader's affair, so its pace can change during a share. */
var NewestPicture = class {
	reader;
	newest = null;
	over = false;
	/** `arrived` is called after each new picture. `ended` is called once, whatever the end: the share's, `stop()`'s, or an error, which it is given (else null).
	* Neither the page nor the browser learns of an error here: the page then has to stop the share.
	*
	* `ended` can come while a picture that was taken is still being read. So what must not change during the reading waits for three things together: `share.ended` on
	* the page, `ended` here, and the end of the reading under way. A worker that has died tells nothing: the page then ends it itself (`terminate()`), and that stands for the last two. */
	constructor(pictures, on) {
		this.reader = pictures.getReader();
		this.follow(on).then(() => null, (error) => error).then((error) => {
			this.stop();
			on.ended(error);
		});
	}
	/** The newest picture that was not taken yet, or null. Its size is `displayWidth` x `displayHeight`, and can differ from the last one's.
	* Whoever takes it closes it. After the end there is none. */
	take() {
		const picture = this.newest;
		this.newest = null;
		return picture;
	}
	/** Reads no more. The share itself goes on until the page stops it. */
	stop() {
		this.over = true;
		this.take()?.close();
		this.reader.cancel().catch(() => void 0);
	}
	async follow(on) {
		for (;;) {
			const { value: picture, done } = await this.reader.read();
			if (done) return;
			if (this.over) picture.close();
			else {
				this.newest?.close();
				this.newest = picture;
				on.arrived();
			}
		}
	}
};
// ../library/src/reader/pace.ts
var REST = .5;
var MINUTE$1 = 6e4;
/** The milliseconds from one picture to the next from which a computer is slow, when it stays so for a minute: fewer than 1.5 a second, and than 0.5. */
var FEWER = 1e3 / 1.5;
var TOO_SLOW = 2e3;
function median(list) {
	return list.length === 0 ? 0 : [...list].sort((a, b) => a - b)[Math.floor(list.length / 2)];
}
/** The pace of one share. */
var Pace = class {
	/** The most pictures a second that the player wants. It may change at any time and holds at once. */
	perSecond = 2;
	/** Told by the time for a new picture, not by counting them: a window that stands still gives few on every computer. */
	slow = null;
	last = -1e400;
	free = -1e400;
	recent = [];
	fewerSince = null;
	tooSlowSince = null;
	/** How long until the next picture is due; 0 when it is. */
	wait(now) {
		return Math.max(0, this.last + 1e3 / this.perSecond - now, this.free - now);
	}
	/** How long the rest after the last look still takes, whether or not it is the next picture's turn. */
	resting(now) {
		return Math.max(0, this.free - now);
	}
	/** A picture is taken now. The next is counted from when this one was due, so that waiting for one to arrive slows nothing down in the mean;
	* from now, when this one is late by a whole turn. */
	take(now) {
		const turn = 1e3 / this.perSecond, due = this.last + turn;
		this.last = now - due < turn ? due : now;
	}
	/** Nothing else ran for a while, so the pictures of that time still wait in the stream, and the first to arrive is the oldest. For so long none is
	* due: they all arrive meanwhile, and the newest is left. */
	rest(milliseconds, now) {
		this.free = now + milliseconds;
	}
	/** Something else was done for the page after a look. The rest is as long as for a look, and never shorter than it was. */
	alsoTook(milliseconds, now) {
		this.free = Math.max(this.free, now + REST * milliseconds);
	}
	/** A look took so long: at a new picture, or at the last one again, which is often quicker and says nothing of how slow the computer is. */
	took(milliseconds, now, again) {
		this.rest(REST * milliseconds, now);
		if (again) return;
		this.recent = [...this.recent, milliseconds].slice(-5);
		const possible = 1.5 * median(this.recent);
		this.fewerSince = possible > Math.max(FEWER, 1e3 / this.perSecond) ? this.fewerSince ?? now : null;
		this.tooSlowSince = possible > TOO_SLOW ? this.tooSlowSince ?? now : null;
		const long = (since) => since !== null && now - since >= MINUTE$1;
		this.slow = long(this.tooSlowSince) ? "too slow" : long(this.fewerSince) ? "fewer" : null;
	}
};
// ../library/src/reader/reading.ts
var QUIET = 1e3;
var LATE = 250;
var LOADED = 250;
var WINDOW = 1e4;
var MINUTE = 6e4;
var LAST = 1e4;
var BROKEN = 5;
var words = (error) => String(error?.message ?? error).trim().split("\n").at(-1);
var Reading = class {
	tell;
	stepped;
	core = null;
	share = null;
	recovery;
	checking = false;
	looking = false;
	restarts = [];
	handed = /* @__PURE__ */ new Map();
	broken = 0;
	failed = false;
	hidden = false;
	begins = false;
	busy = false;
	turn;
	quiet;
	late;
	viewed = null;
	/** The picture that the page asked for, and when it is due. */
	wanted = null;
	/** @param stepped is called after each step, when nothing of LeafPeek runs. It may fail with `Broke`, as a step can */
	constructor(tell, stepped = () => void 0) {
		this.tell = tell;
		this.stepped = stepped;
	}
	/** LeafPeek is there. A share may have begun before: its older pictures were thrown away meanwhile.
	* @param looking it was made as one that checks, and never begins: it looks at what is kept */
	start(core, recovery, checking = false, looking = false) {
		this.core = core;
		this.recovery = recovery;
		[this.checking, this.looking] = [checking, looking];
		this.tell({ type: "ready" });
		const share = this.share;
		if (share) this.try(() => core.sharedFrom(share.browser, share.surface));
		if (this.begins) this.begin();
		if (looking) this.try(() => this.pass(core.look()));
		this.rest();
		if (share) {
			share.began = share.minute.since = performance.now();
			share.pace.rest(LOADED, share.began);
		}
		this.wake();
	}
	/** Reads a share until it ends. A page hands over one at a time. */
	follow(pictures, browser, surface) {
		const now = performance.now();
		const newest = new NewestPicture(pictures, {
			arrived: () => this.wake(),
			ended: (error) => this.over(error)
		});
		this.share = {
			newest,
			browser,
			surface,
			pace: new Pace(),
			began: now,
			taken: [],
			width: 0,
			height: 0,
			problem: null,
			caught: false,
			minute: {
				since: now,
				count: 0,
				looked: null,
				gap: 0,
				took: [],
				hidden: this.hidden
			}
		};
		if (this.core) this.try(() => this.core.sharedFrom(browser, surface));
	}
	/** Whether this LeafPeek is there and does what it is asked. */
	runs(core) {
		return this.core === core && !this.failed;
	}
	send(ask, message) {
		if (!this.core || this.failed) return;
		this.try(() => {
			let reason;
			try {
				reason = this.core.send(message);
			} catch (error) {
				this.tell({
					type: "answer",
					ask,
					reason: words(error)
				});
				throw error;
			}
			this.tell({
				type: "answer",
				ask,
				reason
			});
			if (reason === null) this.pass(this.core.handle());
		});
	}
	/** Something for a plugin to show, which is drawn at once. The page is told whether the plugin has it. */
	hand(ask, plugin, data) {
		let why = "not running";
		if (this.core && !this.failed) this.try(() => {
			const refused = this.core.hand(plugin, data);
			if (refused === null) this.pass(this.core.handle());
			if (refused === "not running") this.handed.delete(plugin);
			else if (this.recovery) this.handed.set(plugin, data);
			why = refused;
		});
		this.tell({
			type: "handed",
			ask,
			why
		});
	}
	/** Lets the plugins of a reader that checks start: now, or as soon as LeafPeek is there. */
	begin() {
		if (this.failed) return;
		this.begins = true;
		if (!this.core) return;
		this.try(() => this.pass(this.core.begin()));
		this.share?.pace.rest(LOADED, performance.now());
		this.sleep(QUIET);
	}
	/** A picture for somebody else, so many seconds from now. The countdown is here and not in the page, whose timers the browser slows while it is hidden, as it is behind the game. What counts is the
	* moment: it is looked at when the timer fires and with each arriving picture, so the picture can come a little late, and never early. */
	picture(ask, seconds) {
		if (this.failed) return;
		this.unwanted("cancelled");
		this.wanted = {
			ask,
			due: performance.now() + 1e3 * seconds,
			timer: void 0
		};
		if (!this.share) this.unwanted("share over");
		else if (this.share.surface !== "window") this.unwanted("not a window");
		else if (!this.busy) this.take(this.share);
	}
	noPicture(ask) {
		if (this.wanted?.ask === ask) this.unwanted("cancelled");
	}
	unwanted(why) {
		const wanted = this.wanted;
		if (!wanted) return;
		clearTimeout(wanted.timer);
		this.wanted = null;
		this.tell({
			type: "picture",
			ask: wanted.ask,
			picture: null,
			why
		});
	}
	/** Takes the picture that the page asked for, if it is due. Else it sets the timer anew. Says which. */
	take(share) {
		const wanted = this.wanted, now = performance.now();
		clearTimeout(wanted.timer);
		const wait = Math.max(wanted.due - now, share.pace.resting(now));
		if (wait > 0) {
			wanted.timer = setTimeout(() => this.wanted === wanted && !this.busy && this.take(share), Math.ceil(wait));
			return false;
		}
		this.during(() => this.taken(share, wanted));
		return true;
	}
	async taken(share, wanted) {
		const newest = this.core && share.newest.take();
		if (newest) await this.look(share, newest);
		if (this.late !== void 0) await new Promise((settle) => this.viewed = settle);
		if (this.wanted !== wanted) return;
		const began = performance.now();
		this.try(() => {
			const picture = this.core?.covered();
			if (!picture) return;
			this.wanted = null;
			this.tell({
				type: "picture",
				ask: wanted.ask,
				picture
			});
		});
		if (this.wanted === wanted) this.unwanted("none");
		share.pace.alsoTook(performance.now() - began, performance.now());
	}
	setHidden(hidden) {
		this.hidden = hidden;
		if (hidden && this.share) this.share.minute.hidden = true;
	}
	/** Ends the share and LeafPeek, whose plugins save then. Nothing is read or handled any more. Says whether LeafPeek ran, and whether it broke over it: then what the plugins wanted to save last can be missing. */
	async finish() {
		const { core, share } = this;
		if (!core || this.failed) return "did not run";
		this.halt();
		if (share) this.tell({
			type: "ended",
			error: null
		});
		try {
			const plugins = core.goodbye();
			if (plugins) await plugins;
			core.close();
		} catch (error) {
			console.error(error);
			if (error instanceof Broke) this.rescue();
			return "broke";
		}
		return "ended";
	}
	halt() {
		this.unwanted("share over");
		this.failed = true;
		clearTimeout(this.turn);
		clearTimeout(this.quiet);
		this.waitsNoMore();
		this.share?.newest.stop();
		this.share = null;
	}
	/** Ends everything that goes on here. The page is told why. */
	fail(error) {
		if (this.failed) return;
		this.halt();
		console.error("LeafPeek's reader has failed.", error);
		const tell = (more = "") => this.tell({
			type: "failed",
			why: words(error) + more
		});
		if (error instanceof Broke && this.recovery) this.last().then((why) => tell(why === null ? "" : ` The last save could not be made: ${why}.`));
		else tell();
	}
	last() {
		let late;
		const waited = new Promise((settle) => late = setTimeout(() => settle("the browser has not finished it"), LAST));
		return Promise.race([this.recovery.last().catch(words), waited]).finally(() => clearTimeout(late));
	}
	rescue() {
		try {
			this.recovery?.rescue();
		} catch (error) {
			console.error(error);
		}
	}
	/** LeafPeek broke off. It goes on from what it had written, unless it broke too often. What broke it, such as a picture or a click, is not given to it again. */
	anew(broke) {
		for (let error = broke;;) {
			this.waitsNoMore();
			this.rescue();
			const now = performance.now();
			this.restarts = this.restarts.filter((at) => at > now - RESTARTS.within);
			if (!this.recovery || this.restarts.length >= RESTARTS.most) return this.fail(error);
			this.restarts.push(now);
			try {
				const core = this.core = this.recovery.make(this.looking || this.checking && !this.begins);
				if (this.looking) this.pass(core.look());
				if (this.share) core.sharedFrom(this.share.browser, this.share.surface);
				this.pass(core.step());
				for (const [plugin, data] of this.handed) core.hand(plugin, data);
				if (this.handed.size > 0) this.pass(core.handle());
				return this.tell({ type: "restarted" });
			} catch (again) {
				if (!(again instanceof Broke)) return this.fail(again);
				console.error(again);
				error = again;
			}
		}
	}
	/** One picture at a time. What came while its pixels were fetched is looked at after it. */
	async during(work) {
		this.busy = true;
		try {
			await work();
		} finally {
			this.busy = false;
		}
		this.wake();
	}
	/** Called after each picture, by each arriving one, and by a timer for one that came too early. If the browser holds the timer back, the next picture is there first. */
	wake() {
		clearTimeout(this.turn);
		const share = this.share;
		if (!share || !this.core || this.failed || this.busy) return;
		if (this.wanted && this.take(share)) return;
		const wait = share.pace.wait(performance.now());
		if (wait > 0) {
			this.turn = setTimeout(() => this.wake(), Math.ceil(wait));
			return;
		}
		const picture = share.newest.take();
		if (picture) this.during(() => this.look(share, picture));
	}
	/** One look at the shared window: at a new picture, or at the last one again. */
	async look(share, picture) {
		const began = performance.now(), core = this.core;
		if (picture) {
			share.pace.take(began);
			share.taken = [...share.taken.filter((at) => at > began - WINDOW), began];
			[share.width, share.height, share.problem] = [
				picture.displayWidth,
				picture.displayHeight,
				null
			];
		}
		try {
			let read = () => core.again();
			if (picture) {
				read = await core.picture(picture);
				if (this.share !== share || this.core !== core) return;
			}
			const step = read();
			this.pass(step);
			share.problem = step.error ?? step.refused ?? (share.caught ? null : share.problem);
			share.caught = step.error !== null;
			this.broken = 0;
		} catch (error) {
			share.problem = words(error);
			console.error(error);
			if (this.core !== core || this.failed) return;
			if (this.isBroken(error) || this.share !== share) return;
		} finally {
			picture?.close();
		}
		const now = performance.now(), took = now - began;
		share.pace.took(took, now, picture === null);
		this.tell({
			type: "look",
			width: share.width,
			height: share.height,
			took,
			perSecond: this.rate(share, now),
			again: picture === null,
			slow: share.pace.slow,
			problem: share.problem
		});
		this.line(share, began, took, now);
		this.sleep(Math.max(QUIET, share.pace.wait(now) + LATE));
	}
	/** Nothing new came: ages, notices and what was sent go on all the same. */
	rest() {
		if (!this.core || this.failed) return;
		if (this.busy) return this.sleep(QUIET);
		if (this.share && this.share.taken.length > 0) {
			this.look(this.share, null);
			return;
		}
		this.try(() => this.pass(this.core.step()));
		this.sleep(QUIET);
	}
	sleep(milliseconds) {
		clearTimeout(this.quiet);
		if (!this.failed) this.quiet = setTimeout(() => this.rest(), milliseconds);
	}
	/** The share has ended. No reading is under way: each is finished before anything else here runs. Pixels may still be fetched, and are dropped then (`look`). */
	over(error) {
		clearTimeout(this.turn);
		if (this.failed) return;
		this.unwanted("share over");
		this.share = null;
		if (this.core) this.try(() => this.core.shareOver());
		this.tell({
			type: "ended",
			error: error === null ? null : words(error)
		});
	}
	pass(step) {
		if (this.share) this.share.pace.perSecond = step.per_second;
		this.show(step);
		this.stepped();
	}
	/** Something came from outside of LeafPeek, as a plugin's drawing does. That for a LeafPeek which has ended, or in whose place another one was made, is dropped.
	* @param asks tells it, and gives what follows for the page, or null for nothing */
	heard(core, asks) {
		if (this.core !== core || this.failed) return;
		try {
			const step = asks();
			if (step) this.show(step);
		} catch (error) {
			console.error(error);
			this.isBroken(error);
		}
	}
	/** Tells the page the view. When it waits for plugins, it is asked for after `WAITS` at the latest, counted from the first step that waits. */
	show({ view, waits }) {
		if (view !== null) this.tell({
			type: "view",
			view
		});
		if (!waits) return this.waitsNoMore();
		const core = this.core;
		this.late ??= setTimeout(() => {
			this.late = void 0;
			this.heard(core, () => core.view());
			this.nobodyWaits();
		}, 50);
	}
	waitsNoMore() {
		clearTimeout(this.late);
		this.late = void 0;
		this.nobodyWaits();
	}
	nobodyWaits() {
		this.viewed?.();
		this.viewed = null;
	}
	try(work) {
		try {
			work();
			this.broken = 0;
		} catch (error) {
			console.error(error);
			this.isBroken(error);
		}
	}
	isBroken(error) {
		if (error instanceof Broke) this.anew(error);
		else if (++this.broken >= BROKEN) this.fail(error);
		return this.failed;
	}
	rate(share, now) {
		const since = Math.max(share.began, now - WINDOW);
		return share.taken.filter((at) => at >= since).length / (Math.max(1e3, now - since) / 1e3);
	}
	/** One line a minute in the browser's console. */
	line(share, began, took, now) {
		const minute = share.minute;
		minute.gap = Math.max(minute.gap, began - (minute.looked ?? began));
		minute.looked = began;
		minute.count += 1;
		minute.took.push(took);
		if (now - minute.since < MINUTE) return;
		const seconds = (now - minute.since) / 1e3;
		console.log(`${(/* @__PURE__ */ new Date()).toTimeString().slice(0, 8)} LeafPeek looked ${minute.count} times in ${Math.round(seconds)} seconds, ${(minute.count / seconds).toFixed(2)} a second. The longest gap was ${Math.round(minute.gap)} ms, a look usually took ${Math.round(median(minute.took))} ms, and the page was ${minute.hidden ? "hidden, at least for a while" : "in front"}.`);
		share.minute = {
			since: now,
			count: 0,
			looked: began,
			gap: 0,
			took: [],
			hidden: this.hidden
		};
	}
};
// ../library/src/reader/work.ts
var page = globalThis;
/** The pixels of a picture for the page are handed over and not copied, and so are a plugin's end of its channel, its tables and the kit. */
var tell = (message) => page.postMessage(message, message.type === "picture" && message.picture ? [message.picture.covered.buffer, message.picture.nearlyWhole.buffer] : message.type === "start_plugin" ? [message.port, ...bytesOf(message.handed.plugin)] : []);
/** The plugins that run shut in: those of LeafPeek's own that have a file (plugins/own.ts). The others are in the program. */
var plugins = new Channels({
	start: (id, handed, port) => tell({
		type: "start_plugin",
		id,
		handed,
		port
	}),
	end: (id) => tell({
		type: "end_plugin",
		id
	})
}, () => pluginFiles().forGuard());
/** Those that the player loads. */
var fromFiles = new Loading(() => keepsPluginsApart(plugins), () => keeping?.soon());
var loading = (part) => tell({
	type: "loading",
	part
});
var program;
var more;
/** Hands an answer to the LeafPeek that runs now, which may be another one than the one that asked. */
var answered = () => void 0;
var take;
var asked = new Promise((settle) => take = settle);
var reading = new Reading(tell, () => keeping?.look());
tellLines(console, tell);
/** What goes to the plugins' frames. It lies beside this worker's own file. */
var files;
var pluginFiles = () => files ??= new PluginFiles(new URL("./", location.href).href);
var hold;
var keeping;
/** Settled when no other reader of this browser has the part, and none can get it while this worker lives. */
async function taken(part, asking = false) {
	const says = (state) => () => tell({
		type: "keeping",
		...OPENING,
		state
	});
	hold = new Hold(part, {
		elsewhere: says("elsewhere"),
		unanswered: says("unanswered"),
		letGo
	});
	if (asking) says("asking")();
	await hold.take(asking);
	tell({
		type: "keeping",
		...OPENING
	});
}
/** Another reader asks for the part. The lock is free only when the last save is confirmed. */
function letGo() {
	tell({ type: "leaving" });
	finish();
}
/** Asks the page whether its mark is there now. */
var isMarked = () => new Promise((said) => {
	marked = said;
	tell({ type: "marked" });
});
var marked = () => void 0;
/** Nothing is loaded before the part is held, which takes no time when it is free. Else two tabs that share at once would load the same files at once, and the browser can break off one of
* two downloads of a large file (net::ERR_CACHE_WRITE_FAILURE, where the file is too large for its cache), also that of the reader that has the part.
* One that waits to take over loads first: the other one has long done so, and goes on reading until this one needs only the part.
* The core is made only once what lies there was loaded: it reads and writes there from its first moment on. */
async function load(checking, keep, waits = false) {
	const early = waits ? await program(loading) : null;
	if (waits) await asked;
	if (keep !== void 0) await taken(keep, waits);
	const loaded = early ?? await program(loading);
	if (keep !== void 0) {
		keeping = new Keeping(new Pair(copiesOf(keep), {
			marked: isMarked,
			format: loaded.format
		}), loaded.folder, loaded.format, (told) => tell({
			type: "keeping",
			...told
		}));
		await keeping.load();
	}
	anew = loaded.anew;
	return [coreOf(loaded.make(checking), loaded.plugins), loaded.anew && {
		rescue() {
			plugins.endAll();
			pixels?.end();
			loaded.anew();
			keeping?.soon();
		},
		make: (checks) => coreOf(loaded.make(checks, true), loaded.plugins),
		async last() {
			ended = true;
			plugins.close();
			pixels?.end();
			return keeping ? await saved$1(keeping) : null;
		}
	}];
}
var anew;
/** The last save. Whoever asks for it while one is under way gets that one: two at a time would mix. When the program breaks over it, another one with its files takes its place, and it is tried once more. */
function saved$1(keeping) {
	return saving ??= keeping.last().catch((error) => {
		if (!(error instanceof Broke) || !anew) throw error;
		console.error(error);
		anew();
		return keeping.last();
	}).finally(() => saving = null);
}
var saving = null;
/** LeafPeek ends for its page or for another reader, and the page is told how that went. One answer is for both when they ask at once, since two last saves at a time would mix. */
async function finish() {
	if (finishing) return;
	finishing = true;
	const why = await lastSave().catch((error) => error.message);
	finishing = false;
	tell({
		type: "finished",
		why
	});
	if (why === null) self.close();
}
var finishing = false;
/** Milliseconds that plugins which run shut in have to save when LeafPeek ends, as when one is turned off (`PATIENCE` in rust/host/src/plugins/running.rs). */
var PATIENCE = 2e3;
/** What is not saved yet is saved. A reader that still loads has nothing. When it fails, the lock stays, and the next call tries that again. */
async function lastSave() {
	const end = await reading.finish();
	plugins.close();
	try {
		pixels?.end();
	} catch (error) {
		console.error(error);
	}
	brokeAtItsEnd ||= end === "broke";
	if (end === "did not run" && !ended || !keeping) return null;
	ended = true;
	const why = await saved$1(keeping);
	if (why !== null) return why;
	const tells = brokeAtItsEnd && keeping.on;
	brokeAtItsEnd = false;
	keeping.close();
	hold.free();
	return tells ? BROKE_AT_ITS_END : null;
}
var ended = false;
var brokeAtItsEnd = false;
/** How the program that runs gets its pictures. */
var pixels;
function coreOf(reader, texts = []) {
	/** The plugins of this LeafPeek that run, by the numbers that it gave them. Another one, made anew, counts from the beginning and has its own. */
	const open = /* @__PURE__ */ new Map();
	/** What each of them says, by the same numbers. */
	const says = /* @__PURE__ */ new Map();
	const steps = (text) => {
		const { plugins: list, ...step } = JSON.parse(text);
		list?.forEach(does);
		if (more) for (let out = reader.handed_out(); out; out = reader.handed_out()) more(out, (text) => answered(text));
		return step;
	};
	/** A step begins. Before it come the drawings that waited for it; the view is the step's. */
	const begins = (asks) => {
		for (const [id, its] of says) {
			const drawing = its.next(), said = drawing === null ? "" : reader.heard(id, drawing);
			if (said !== "") steps(said);
		}
		return steps(asks());
	};
	/** While LeafPeek ends: settles the wait for the plugins, or fails it with what LeafPeek broke over. */
	let ending = null;
	/** Something came from outside of LeafPeek's program. */
	const comes = (asks) => {
		const does = () => {
			const said = asks();
			return said === "" ? null : steps(said);
		};
		if (!ending) return reading.heard(core, does);
		try {
			does();
			if (open.size === 0) ending.over();
			else keeping?.look();
		} catch (error) {
			ending.fails(error);
		}
	};
	function does(one) {
		if ("to" in one) open.get(one.to)?.send(one.text);
		else if ("answers" in one) open.get(one.answers)?.answer(one.text, one.read === void 0 ? void 0 : reader.file(one.read, one.size), one.most);
		else if ("hand_over" in one) open.get(one.hand_over)?.handOver();
		else if ("end" in one) {
			open.get(one.end)?.end();
			open.delete(one.end);
			says.delete(one.end);
		} else {
			const { start: id, name, manifest, tables, room, most } = one;
			const gone = (how, why, log = [], seconds = 0) => {
				open.delete(id);
				says.delete(id);
				comes(() => reader.plugin_gone(id, how, why, log, seconds));
			};
			const its = new BetweenSteps();
			says.set(id, its);
			open.set(id, plugins.start(pluginFiles().forPlugin({
				name,
				file: "kept" in one ? new TextDecoder().decode(reader.file(one.kept, one.size)) : texts[one.file],
				manifest,
				room,
				most
			}, tables), {
				ready: () => comes(() => reader.heard(id, READY)),
				said(text) {
					const now = its.takes(text);
					if (now !== null) comes(() => reader.heard(id, now));
				},
				file: (text, bytes) => comes(() => reader.file_heard(id, text, bytes)),
				asksForRoom: (text) => comes(() => reader.room_asked(id, text)),
				failed: (why, log) => gone("could not start", why, log),
				notLoaded: (why) => gone("not loaded", why),
				ended: (why) => gone("ended", why),
				lives: () => {
					if (!its.waits) comes(() => (reader.guard_answered(id), ""));
				},
				unstarted: (is) => comes(() => (reader.plugin_unstarted(id, is), "")),
				silent: (seconds) => gone("silent", "", [], seconds)
			}, room));
		}
	}
	if (more) answered = (text) => comes(() => reader.handed_in(text));
	const its = pixels = new Pixels(reader);
	let size = null;
	const core = {
		sharedFrom: (browser, surface) => reader.shared_from(browser, surface),
		async picture(picture) {
			const { displayWidth, displayHeight } = picture, read = await its.of(picture);
			return () => {
				size = null;
				const step = begins(read);
				size = [displayWidth, displayHeight];
				return step;
			};
		},
		again: () => begins(() => reader.again()),
		step: () => begins(() => reader.step()),
		handle: () => steps(reader.handle()),
		covered() {
			const places = size && JSON.parse(reader.showable());
			return places ? cover(reader.last_picture(), ...size, places) : null;
		},
		shareOver() {
			reader.share_over();
			size = null;
			its.end();
		},
		begin: () => steps(reader.begin()),
		look: () => steps(reader.look()),
		send: (message) => JSON.parse(reader.send(JSON.stringify(message))),
		hand: (plugin, data) => reader.hand(plugin, data) ? null : reader.may_be_handed(plugin) ? "not running" : "names",
		view: () => steps(reader.view()),
		goodbye() {
			if (open.size === 0) return null;
			let late;
			return new Promise((settle, fail) => {
				ending = {
					over: settle,
					fails: fail
				};
				comes(() => reader.goodbye());
				late = setTimeout(settle, PATIENCE);
				keeping?.soon();
			}).finally(() => clearTimeout(late));
		},
		close: () => reader.close()
	};
	fromFiles.is(reader, (asks) => {
		if (ending || !reading.runs(core)) return false;
		comes(asks);
		return true;
	});
	return core;
}
/** Begins to listen to the page. `gets` loads LeafPeek once the page asks for it. `takes` is only for a program that hands something out: it is given here, in the worker's own code, and no message can bring it. */
function work(gets, takes) {
	[program, more] = [gets, takes];
	page.onmessage = ({ data }) => {
		if (data.type === "load") load(data.checking || data.looking === true, data.keep, data.waits).then(([core, recovery]) => reading.start(core, recovery, data.checking, data.looking)).catch((error) => reading.fail(error));
		else if (data.type === "share") reading.follow(data.pictures, data.browser, data.surface);
		else if (data.type === "begin") reading.begin();
		else if (data.type === "marked") marked(data.is);
		else if (data.type === "go_on") keeping?.goOn(data.answer);
		else if (data.type === "take") take();
		else if (data.type === "finish") finish();
		else if (data.type === "send") reading.send(data.ask, data.message);
		else if (data.type === "hand") reading.hand(data.ask, data.plugin, data.data);
		else if (data.type === "plugins") fromFiles.ask(data.asks, (answer) => tell({
			type: "plugins",
			ask: data.ask,
			answer
		}));
		else if (data.type === "plugin_frame") plugins.frame(data.id, data.is);
		else if (data.type === "picture") reading.picture(data.ask, data.seconds);
		else if (data.type === "no_picture") reading.noPicture(data.ask);
		else reading.setHidden(data.hidden);
	};
}
// reader/development/results.ts
/** The header in which the secret of the site's run goes back to it. */
var SECRET = "X-LeafPeek-Development";
/** The request's own name. A browser sends a request again by itself when its connection ends without an answer, and the site saves only one of each name. The plugin's number begins anew with each page. */
var NAME = "X-LeafPeek-Request";
var LONGEST = 300;
var LIMIT = 9e4;
/** Requests that may be there at once, the one under way among them. Each can hold a whole picture. */
var MOST = 4;
/** What went wrong, in words for the panel. */
var Failed = class extends Error {};
/** The site's reason, unless its answer is a page, as for an address that it does not have. */
var why = async (answer) => /^text\/plain/.test(answer.headers.get("Content-Type") ?? "") && (await answer.text().catch(() => "")).trim().split("\n")[0].slice(0, LONGEST) || `it answered with ${answer.status}`;
/** What the plugin asked for, from the head of the request (rust/keeper/src/speaks.rs). */
function askedFor(request) {
	const length = new DataView(request).getUint32(0, true);
	return JSON.parse(new TextDecoder().decode(new Uint8Array(request, 4, length))).ask;
}
/** The question for the tasks, as the page's program would write it. */
function forTheTasks() {
	const head = new TextEncoder().encode(JSON.stringify({ ask: {
		type: "collect",
		kind: "tasks"
	} })), bytes = new Uint8Array(4 + head.length);
	new DataView(bytes.buffer).setUint32(0, head.length, true);
	bytes.set(head, 4);
	return bytes.buffer;
}
/** Whether the one that was asked for is among the answers. */
var isAnswered = ({ kind, number }, answers) => answers.some((one) => kind === "tasks" ? one?.type === "tasks" && Array.isArray(one.tasks) : one?.type === "collected" && one.number === number);
/** Asks the site, and has `does` read the answer, both within the limit. It is never led to another address. */
async function asks(address, how, does) {
	const limit = new AbortController(), late = setTimeout(() => limit.abort(), LIMIT);
	try {
		return await does(await fetch(address, {
			...how,
			cache: "no-store",
			redirect: "error",
			signal: limit.signal
		}));
	} finally {
		clearTimeout(late);
	}
}
/** The keeper's answer to one request, as text. It fails with `Failed` alone. */
async function saved(address, request) {
	const as = (sentence) => (error) => {
		throw error instanceof Failed ? error : new Failed(sentence);
	};
	const secret = await asks(address, {}, async (answer) => {
		if (!answer.ok) throw new Failed(`Nothing was saved: the local site refused it (${await why(answer)}).`);
		return (await answer.text()).trim();
	}).catch(as("Nothing was saved: the local site does not answer."));
	return asks(address, {
		method: "POST",
		headers: {
			[SECRET]: secret,
			[NAME]: crypto.randomUUID(),
			"Content-Type": "application/octet-stream"
		},
		body: request
	}, async (answer) => {
		if (answer.status >= 500) throw new Failed(`The local site failed (${await why(answer)}): it may still have been saved.`);
		if (!answer.ok) throw new Failed(`Nothing was saved: the local site refused it (${await why(answer)}).`);
		const text = await answer.text(), unclear = "The local site's answer cannot be understood: it may still have been saved.";
		const told = await Promise.resolve(text).then((its) => JSON.parse(its)).catch(as(unclear));
		if (typeof told?.failed === "string") throw new Failed(told.failed);
		if (typeof told?.wrong === "string") throw new Failed(`Nothing was saved: ${told.wrong}.`);
		if (!Array.isArray(told?.answers) || !isAnswered(askedFor(request), told.answers)) throw new Failed(unclear);
		return text;
	}).catch(as("The connection to the local site broke: it may still have been saved."));
}
/** The answer that the plugin gets when none came from the keeper. To its question for the tasks it is told that nothing can be saved, and why: else it would wait for them for ever. Without a list the panel keeps the one it has. */
function failed(request, text) {
	const { kind, task = "", number } = askedFor(request);
	const answer = kind === "tasks" ? {
		type: "tasks",
		collects: false,
		why: `${text} Turn this plugin off and on again to try once more.`
	} : {
		type: "collected",
		task,
		kind,
		status: "failed",
		name: "",
		text,
		...number !== void 0 && { number }
	};
	return JSON.stringify({ answers: [answer] });
}
/** Sends each request to this address, and hands back what came of it. */
function resultsTo(address) {
	let before = Promise.resolve(), there = 0;
	return (request, answer) => {
		if (there >= MOST) return answer(failed(request, "Nothing was saved: earlier requests still wait."));
		there += 1;
		before = before.then(async () => {
			let why;
			answer(await saved(address, request).catch((error) => {
				why = error instanceof Failed ? error.message : `It may not have been saved: ${String(error)}.`;
				return failed(request, why);
			}));
			const tasks = why !== void 0 && askedFor(request).kind !== "tasks" && await saved(address, forTheTasks()).catch(() => void 0);
			if (tasks) answer(tasks);
		}).catch((error) => console.error(error)).finally(() => {
			there -= 1;
		});
	};
}
// reader/development/worker.ts
work(rust, resultsTo(new URL("development-results", location.href).href));
