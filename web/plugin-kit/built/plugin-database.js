// The database of a plugin that keeps one, before the kit in its worker. Built by `npm run build:shut-in`: never change it by hand.
// 8c0e25596993dc735b103ea85387e8e561a6549874e20f6de73a895400ef772d tools/made-of.mjs
// 289786be405616f93a7983b4c47258cd0e8333fe8204dc08c955a8d1952a87be web/plugin-kit/scripts/shut-in.mjs
// e5322a6387c010d1137b99ba075297015c5f3a30c1ffb4300351b9e9e6070d75 web/plugin-kit/src/database-error.ts
// 8199f4d6a3eda47e7884b43200bb3ae0fe502ba241ab7e3a1af6da6387e2621a web/plugin-kit/src/database-opening.ts
// c9faaf627a2aebebb02b40c400f3faafed6bd313b460fb17b219889e469eec9a web/plugin-kit/src/database-program.ts
// 857c15ecc9256544c4018f66129308d151501eeb9c503b3be4b34d62103c485d web/plugin-kit/src/database-saving.ts
// 3aace5642627f1c4a9e4095cfd7933d9f1edf4cacbbb4a9149a121ac581af5ca web/plugin-kit/src/database.ts
// 34efd61bb7f65fe54de4e2a1a73e777a87751438535f5d2ae69f6b2e00bfaf3c web/plugin-kit/src/events.ts
// dc14f47b0b711701f297b7ffb453099c14cb92d172155b136b13f119ba5ed0b3 web/plugin-kit/src/fields.ts
// 733701559a40aee2debfcc5d023fbada2530aee2810ec135a7dac29bb9ca1c70 web/plugin-kit/src/files.ts
// 3ff54204ae5de721084221ea538e0c78003c548b45399dd08d0a6f1a4b3c9380 web/plugin-kit/src/manifest.ts
// feb825cb5f2190803243f9941aa66621562839495d25ce5d406038282a61e1e0 web/plugin-kit/src/missing.ts
// 52f0158d5fade7bd3c4863441152b14d6d889401703a2c5a96df95c032b04009 web/plugin-kit/src/panels.ts
// 60cb1861a58208ba498bb3b971864e13923d3e04ea641d42da3f2dbfe49126ec web/plugin-kit/src/shut-in/database-script.ts
// 34493536168ed3ea45962b79806be21e3e1c26d0b89e8b9cd9cce152dfde8831 web/plugin-kit/src/words.ts
// 0b08e74c792e303da005ebf8e15cd589ee0cf65d632438b003a8799ff0d05c40 the rest of this file
(function() {
	// src/database-error.ts
	/** An error for the plugin: the sentence for its author, and the kind for the plugin itself. */
	var databaseError = (kind, sentence, cause) => Object.assign(new Error(sentence, cause === void 0 ? void 0 : { cause }), { kind });
	var isDatabaseError = (error) => error instanceof Error && "kind" in error;
	// src/words.ts
	function kindOf(value) {
		if (value === null) return "null";
		if (Array.isArray(value)) return "a list";
		if (typeof value === "number" && !Number.isFinite(value)) return String(value);
		return {
			boolean: "true or false",
			object: "an object",
			string: "a text",
			number: "a number",
			function: "a function",
			undefined: "undefined"
		}[typeof value] ?? `a ${typeof value}`;
	}
	/** How many letters have to be put in, taken out, changed or turned round to make one of the other. */
	function apart(one, other) {
		let [older, before] = [[], Array.from({ length: other.length + 1 }, (_, at) => at)];
		for (let row = 1; row <= one.length; row += 1) {
			const now = [row];
			for (let at = 1; at <= other.length; at += 1) {
				const same = one[row - 1] === other[at - 1];
				now[at] = Math.min(before[at] + 1, now[at - 1] + 1, before[at - 1] + (same ? 0 : 1));
				if (row > 1 && at > 1 && one[row - 1] === other[at - 2] && one[row - 2] === other[at - 1]) now[at] = Math.min(now[at], older[at - 2] + 1);
			}
			[older, before] = [before, now];
		}
		return before[other.length];
	}
	/** The known name that this one most likely is, or undefined. */
	function nearest(name, known) {
		const [first] = known.map((one) => [one, apart(name.toLowerCase(), one.toLowerCase())]).sort(([, one], [, other]) => one - other);
		return first && first[1] <= Math.min(3, Math.max(1, Math.floor(name.length / 3))) ? first[0] : void 0;
	}
	/**
	* That there is nothing of this name. The name itself can be another player's, and this goes into the log: so only the known name that is nearest is said. With `toDeveloper`, for what is wrong in a test or a manifest and
	* reaches no player's log, it is said too.
	*/
	function noSuch(what, name, known, toDeveloper = false) {
		const near = typeof name === "string" ? nearest(name, known) : void 0;
		if (near === void 0) return `there is no ${what} of this name. ${known.length > 0 ? `There are ${known.join(", ")}` : "There are none"}`;
		return toDeveloper ? `there is no ${what} "${String(name)}". Did you mean "${near}"?` : `there is no such ${what}; did you mean "${near}"?`;
	}
	// src/database-program.ts
	/** These are the browser's and Node's, and are taken before a plugin's names go. */
	var { WebAssembly, TextEncoder: TextEncoder$1, TextDecoder: TextDecoder$1, crypto } = globalThis;
	var utf8 = new TextEncoder$1();
	var text = new TextDecoder$1();
	var moduleOf = (bytes) => new WebAssembly.Module(bytes);
	/** Bytes of one part of the file, but for the last one, which can be shorter. */
	var PART = 4096;
	/** Bytes of a file that go in at once: whole pages, whatever their size. */
	var AT_ONCE = 1048576;
	/** Parts in one piece of a hand-over, which with their numbers has at most 1,000,000 bytes. */
	var IN_A_PIECE = 243;
	/** The numbers by which the program says why a call failed. */
	var KINDS = [
		"refused",
		"full",
		"too long",
		"too much",
		"damaged",
		"over"
	];
	var [BEGIN, PAGES, OPEN, CHECK, ASK, CHANGE, RUN, WHOLE, KEEP, TAKE_BACK, MAY_BECOME, LOOK, BYTES, TAKEN, NOT_TAKEN, SIZE] = [
		3,
		4,
		5,
		6,
		7,
		8,
		9,
		10,
		11,
		12,
		13,
		14,
		15,
		16,
		17,
		18
	];
	/** Numbers of four bytes, the lowest first, as every computer has them that runs a browser. */
	var numbers = (...all) => new Uint8Array(Uint32Array.from(all).buffer);
	function joined(pieces) {
		const all = new Uint8Array(pieces.reduce((size, one) => size + one.length, 0));
		let at = 0;
		for (const one of pieces) {
			all.set(one, at);
			at += one.length;
		}
		return all;
	}
	/** A text in UTF-8. Half a letter would become a replacement sign without a word. */
	function encoded$1(what, given) {
		if (!given.isWellFormed()) throw databaseError("refused", `${what} holds half a letter: a text was cut in the middle of a sign such as an emoji. \`[...text]\` cuts between whole signs`);
		return utf8.encode(given);
	}
	/** A statement, which is no more than a text. */
	function statement(sql) {
		if (typeof sql !== "string") throw databaseError("refused", `the statement has to be a text, and not ${kindOf(sql)}`);
		return encoded$1("the statement", sql);
	}
	function value(given, at) {
		const what = `value ${at + 1}`;
		if (given === null) return [Uint8Array.of(0)];
		if (typeof given === "string") {
			const its = encoded$1(what, given);
			return [
				Uint8Array.of(2),
				numbers(its.length),
				its
			];
		}
		if (typeof given === "boolean" || typeof given === "number") {
			const number = Number(given);
			if (!Number.isFinite(number)) throw databaseError("refused", `${what} is ${number}, which a database cannot keep. Give null for "nothing"`);
			if (Number.isInteger(number) && !Number.isSafeInteger(number)) throw databaseError("refused", `${what} is a whole number beyond Number.MAX_SAFE_INTEGER, which JavaScript may have rounded already. Keep it as a text`);
			return [Uint8Array.of(1), new Uint8Array(Float64Array.of(number).buffer)];
		}
		const sort = Object.prototype.toString.call(given);
		if (sort === "[object Date]") throw databaseError("refused", `${what} is a Date. Keep the number that its getTime() gives, or the text of its toISOString()`);
		if (sort === "[object ArrayBuffer]" || ArrayBuffer.isView(given)) throw databaseError("refused", `${what} is bytes, which a plugin's database does not take. Keep them as a text, such as one of hexadecimal digits, or in a file of leafpeek.files`);
		throw databaseError("refused", `${what} is ${kindOf(given)}. A database takes texts, numbers, true, false and null${given === void 0 ? ". Give null for \"nothing\"" : ""}`);
	}
	function question(sql, values) {
		const words = statement(sql);
		if (!Array.isArray(values)) throw databaseError("refused", `the values have to be a list, one for each \`?\`, and not ${kindOf(values)}`);
		return joined([
			numbers(words.length),
			words,
			numbers(values.length),
			...Array.from(values, value).flat()
		]);
	}
	/** One copy of the program, with one database. Every error of it is a `DatabaseError`, whose sentence does not say yet what was called. */
	var Program = class {
		/** Gone once the copy broke or was let go: nothing can call it again. */
		#exports;
		#busy = false;
		/** @param now milliseconds since 1970, for SQL and for how long a statement may take */
		constructor(module, now) {
			const buffer = () => this.#exports.memory.buffer;
			const env = {
				sqlite_wasm_now_ms(to) {
					new DataView(buffer()).setBigInt64(to, BigInt(Math.round(now())), true);
					return 0;
				},
				sqlite_wasm_sleep() {},
				sqlite_wasm_random(to, length) {
					for (let at = 0; at < length; at += 65536) crypto.getRandomValues(new Uint8Array(buffer(), to + at, Math.min(65536, length - at)));
					return 0;
				},
				sqlite_wasm_tz_offset(_moment, to) {
					new DataView(buffer()).setInt32(to, 0, true);
					return 0;
				}
			};
			this.#exports = new WebAssembly.Instance(module, { env }).exports;
		}
		/** Whatever breaks in the middle of a call, the program's memory may be half written. So this copy is let go, and its memory with it. */
		#store(what, bytes = 0) {
			try {
				return this.#exports.store(what, bytes) >>> 0;
			} catch (error) {
				this.#exports = void 0;
				throw databaseError("over", "SQLite's program broke, and nothing more can be asked of it", error);
			}
		}
		/** Lets the copy go, and with it its memory, which can have some 400 MB. Whoever still has this object keeps none of it. */
		letGo() {
			this.#exports = void 0;
		}
		/** Bytes of memory that it has taken. It never gives any back. */
		get memory() {
			return this.#exports?.memory.buffer.byteLength ?? 0;
		}
		/** One call, with what stands in the room. The answer holds until the next one. */
		call(what, given = /* @__PURE__ */ new Uint8Array()) {
			if (!this.#exports) throw databaseError("over", "SQLite's program is gone: it broke, or its database was closed");
			if (this.#busy) throw databaseError("refused", "a clock cannot ask the database");
			this.#busy = true;
			try {
				const room = this.#store(0, given.length);
				if (room === 0) throw databaseError("too much", "there is not enough memory for the question");
				new Uint8Array(this.#exports.memory.buffer, room, given.length).set(given);
				const ended = this.#store(what), at = this.#store(1), length = this.#store(2);
				const answer = new Uint8Array(this.#exports.memory.buffer, at, length);
				if (ended !== 0) throw databaseError(KINDS[ended - 1] ?? "refused", text.decode(answer).replace(/\.$/, "") || "there is not enough memory for this");
				return answer;
			} finally {
				this.#busy = false;
			}
		}
		/** Takes in a whole file, or none for a new database, and has SQLite look through all of it. */
		open(file, most) {
			this.call(BEGIN, numbers(file.length, Math.min(most, 2 ** 32 - 1)));
			for (let at = 0; at < file.length; at += AT_ONCE) this.call(PAGES, file.subarray(at, at + AT_ONCE));
			this.call(OPEN);
			this.call(CHECK);
		}
		ask(sql, values) {
			return JSON.parse(text.decode(this.call(ASK, question(sql, values))));
		}
		change(sql, values) {
			return JSON.parse(text.decode(this.call(CHANGE, question(sql, values))));
		}
		run(sql) {
			this.call(RUN, statement(sql));
		}
		begin() {
			this.call(WHOLE);
		}
		keep() {
			this.call(KEEP);
		}
		takeBack() {
			this.call(TAKE_BACK);
		}
		mayBecome(most) {
			this.call(MAY_BECOME, numbers(Math.min(most, 2 ** 32 - 1)));
		}
		/** Bytes of the file now. */
		get size() {
			return new Uint32Array(this.call(SIZE).slice().buffer)[0];
		}
		/** Pages of the file that nothing stands in, which SQLite uses before the file grows. */
		get freePages() {
			return Number(this.ask("pragma freelist_count", []).values[0]);
		}
		/** What LeafPeek does not have, with a copy of its bytes, or null for nothing. Nothing else runs between the look and the copy. Afterwards `taken` or `notTaken` has to come. */
		look() {
			try {
				const [size, parts, ...changed] = new Uint32Array(this.call(LOOK).slice().buffer);
				const pieces = [];
				for (let from = 0; from < parts; from += IN_A_PIECE) {
					const its = changed.slice(from, from + IN_A_PIECE);
					pieces.push({
						parts: its.length,
						bytes: joined([numbers(its.length, ...its), this.call(BYTES, numbers(from, its.length))])
					});
				}
				return parts === 0 ? null : {
					size,
					parts,
					pieces
				};
			} catch (error) {
				if (this.#exports) this.notTaken();
				throw error;
			}
		}
		taken() {
			this.call(TAKEN);
		}
		notTaken() {
			this.call(NOT_TAKEN);
		}
	};
	// src/database-opening.ts
	var FIRST_LINE = "SQLite format 3\0";
	/** Bytes at the beginning of each database that say what it is. */
	var HEADER = 100;
	/** What SQLite lays beside a database in which it writes. */
	var JOURNALS = ["-journal", "-wal"];
	var STAYS = "It was not opened, and stays as it is. leafpeek.files.move can put it aside, under another name that ends in \".sqlite3\"";
	var damaged = (why, cause) => databaseError("damaged", `the file is no database that can be read: ${why}. ${STAYS}`, cause);
	var notUsable = (why, cause) => databaseError("not usable", `SQLite as it is here cannot use the file, though nothing shows that it is damaged: ${why}. Perhaps a newer SQLite or another program made it. ${STAYS}`, cause);
	var journal = (why) => databaseError("journal", `${why}. The file was not opened, and stays as it is`);
	/** Whether there is a journal with something in it. Then the file alone may be half written. */
	function lookForJournals(name, files) {
		if (files.some((file) => file.size > 0 && JOURNALS.some((ending) => file.name === name + ending))) throw journal("a journal lies beside this file, so the file alone may be half written: another program, such as version 0.4.0 of LeafPeek, may have been stopped while it wrote. Open it there once more, by which SQLite puts it right. Some programs keep their journal all the same: `pragma journal_mode = delete` there takes it away");
	}
	/** What the file's own first bytes say, against what there is. */
	function lookAtHeader(file) {
		const header = new DataView(file.buffer, file.byteOffset, file.byteLength);
		if (file.length < HEADER || [...FIRST_LINE].some((letter, at) => file[at] !== letter.charCodeAt(0))) throw damaged("it does not begin as one of SQLite does");
		const two = header.getUint16(16), page = two === 1 ? 65536 : two;
		if (page < 512 || (page & page - 1) !== 0) throw damaged("the size of its pages is none that SQLite has");
		if (file[18] === 2 || file[19] === 2) throw journal("another program keeps the changes of this file in a second one (SQLite calls that WAL), which cannot be done here. `pragma journal_mode = delete` in that program puts them into the file");
		if (file.length % page !== 0) throw damaged("it ends in the middle of a page");
		const pages = header.getUint32(28);
		if (pages > 0 && header.getUint32(24) === header.getUint32(92) && pages * page !== file.length) throw damaged(`it has ${file.length / page} pages, and says itself that it has ${pages}`);
	}
	/** A new copy of SQLite's program with this file in it. An empty one counts as a new database, as for SQLite. */
	function opened(module, { bytes, mayBecome }, now) {
		const file = bytes ?? /* @__PURE__ */ new Uint8Array();
		if (file.length > 0) lookAtHeader(file);
		const program = new Program(module, now);
		try {
			program.open(file, mayBecome);
		} catch (error) {
			if (isDatabaseError(error) && error.kind === "damaged") throw damaged(error.message, error);
			if (isDatabaseError(error) && error.kind === "refused") throw notUsable(error.message, error);
			throw error;
		}
		return program;
	}
	// src/database-saving.ts
	/** Milliseconds from a change, or from the last hand-over, to the next one, where the place says nothing else. */
	var EVERY = 1e3;
	/** Milliseconds until it is tried again after one that was refused. A change that is made meanwhile, and `saved()`, do not wait for it. */
	var AGAIN = 1e4;
	/** What LeafPeek's side answers once the plugin ends and has handed over as much as LeafPeek takes in a while (shut-in/files.ts). */
	var AT_THE_END = "at the end";
	/** The words by which LeafPeek says that there is no room. */
	var NO_ROOM = ["no room", "too many"];
	var Saving = class {
		#of;
		#version;
		#most;
		/** How many changes were made, and how many of them LeafPeek has. */
		#made = 0;
		#kept = 0;
		#sent = null;
		#isFull = false;
		/** Who waits until so many changes are kept. `tried`: since then a hand-over has begun, or the question how the file stands. Only what began after a call can fail for it. */
		#waits = [];
		#goes = false;
		#asks = false;
		#over = false;
		/** What the time was last set for. Only the newest counts. */
		#timer = null;
		/** Whether the log says already that the last changes were not taken. */
		#told = false;
		/** Pages that there were for more when a change failed for want of room. Until there are more than these, there is still none for it. */
		#lacks = null;
		/** Why the last hand-over was not taken, where that is known and it was not for want of room. */
		#why = "LeafPeek could not take them";
		constructor(of) {
			this.#of = of;
			this.#version = of.version;
			this.#most = of.mayBecome;
		}
		get most() {
			return this.#most;
		}
		/** LeafPeek had no room for the last changes. Until it has, or the database is opened again, no other change is taken. */
		get isFull() {
			return this.#isFull;
		}
		get hasUnsaved() {
			return this.#made > this.#kept;
		}
		/** How many changes there were. */
		get made() {
			return this.#made;
		}
		/** For a log: why the last changes are lost. */
		get why() {
			return this.#isFull ? "there was no room for them" : this.#why;
		}
		/** Something was changed, and is committed. */
		changed() {
			this.#made += 1;
			if (!this.#goes && !this.#timer?.soon) this.#plan(this.#every(), true);
		}
		/** Is kept once LeafPeek has all that was changed so far. */
		saved() {
			if (!this.hasUnsaved) return Promise.resolve();
			const waits = new Promise((kept, fails) => this.#waits.push({
				made: this.#made,
				tried: false,
				kept,
				fails
			}));
			this.#go();
			return waits;
		}
		/** A change had no room, and nothing of it is there any more. Perhaps LeafPeek has some by now; if not, it tells the player. */
		async lacksRoom() {
			this.#does(() => {
				this.#lacks = this.#pagesLeft();
			});
			if (this.#asks) return;
			this.#asks = true;
			await null;
			const wants = this.#over ? void 0 : this.#stillWants();
			const stands = wants === void 0 ? null : await this.#stands(wants);
			this.#asks = false;
			if (stands && !this.#over) this.#mayBecome(stands.mayBecome);
		}
		#pagesLeft() {
			const { size, freePages } = this.#of.program;
			return Math.floor((this.#most - size) / PART) + freePages;
		}
		/** Bytes that the file would need for the change that failed, or nothing once there is more room than then. */
		#stillWants() {
			if (this.#lacks === null) return void 0;
			this.#does(() => {
				if (this.#pagesLeft() > this.#lacks) this.#lacks = null;
			});
			return this.#lacks === null ? void 0 : this.#most + PART;
		}
		/** Ends all of it at once. Nothing more is handed over, not even the rest of a hand-over that has begun. */
		end(error) {
			if (this.#over) return;
			this.#over = true;
			for (const { fails } of this.#waits.splice(0)) fails(error);
		}
		#every() {
			return this.#of.place.every?.() ?? EVERY;
		}
		/** @param soon whether this is the usual time. A change does not wait for any other */
		#plan(milliseconds, soon) {
			const mine = this.#timer = { soon };
			this.#of.place.after(() => {
				if (this.#timer === mine) this.#go();
			}, milliseconds);
		}
		async #go() {
			if (this.#goes || this.#over) return;
			this.#goes = true;
			this.#timer = null;
			let well = await this.#once();
			while (!this.#over && this.#waits.length > 0) well = await this.#once();
			this.#goes = false;
			if (!this.#over && this.hasUnsaved) this.#plan(well ? this.#every() : AGAIN, well);
		}
		/** One hand-over, or the question what became of the last. False when LeafPeek did not take it. Whoever waited when it began is told of that. */
		async #once() {
			for (const one of this.#waits) one.tried = true;
			if (this.#sent) {
				const became = await this.#findOut(this.#sent);
				if (became !== "not taken") return became === "taken";
			}
			if (this.#isFull && !await this.#hasRoomNow()) return false;
			if (this.#over) return false;
			const made = this.#made;
			let look;
			try {
				look = this.#of.program.look();
			} catch (error) {
				return this.#fails(error);
			}
			if (!look) return this.#has(made);
			const { size, parts, pieces } = look, wants = this.#stillWants();
			if (this.#over) return false;
			this.#why = "LeafPeek could not take them";
			const sent = this.#sent = {
				number: this.#of.next(),
				rests: this.#version,
				size,
				made,
				noRoom: false
			};
			for (let before = 0, piece = pieces.shift(); piece; before += piece.parts, piece = pieces.shift()) {
				const came = await this.#hands(sent, parts, before, piece.bytes, wants);
				if (this.#over) return false;
				if (pieces.length === 0 && came?.version !== void 0) return this.#taken(sent, came.version, came.mayBecome);
				if (!came || came.refused !== void 0) {
					sent.noRoom = NO_ROOM.includes(came?.refused ?? "");
					this.#why = came?.refused === AT_THE_END ? "the plugin ended just after it had handed over as much as LeafPeek takes in 10 seconds" : came?.refused ? `LeafPeek refused them ("${came.refused}")` : "LeafPeek gave no answer that could be read";
					break;
				}
			}
			const became = await this.#findOut(sent);
			return became === "not taken" ? this.#fails(null, sent.noRoom) : became === "taken";
		}
		/** null where no answer came, or one that says only that something failed. */
		async #hands({ number, rests: version, size }, parts, before, bytes, wants) {
			try {
				return await this.#of.place.change({
					name: this.#of.name,
					number,
					version,
					size,
					parts,
					before,
					...wants !== void 0 && { wants },
					bytes
				});
			} catch {
				return null;
			}
		}
		async #stands(wants) {
			try {
				return await this.#of.place.stands(this.#of.name, wants);
			} catch {
				return null;
			}
		}
		/** What became of a hand-over that did not end with a clear yes. */
		async #findOut(sent) {
			const stands = await this.#stands(sent.noRoom ? sent.size : void 0);
			if (this.#over) return "unknown";
			if (!stands) {
				this.#fails(null);
				return "unknown";
			}
			const { version, mayBecome, taken } = stands;
			if (taken?.number === sent.number && version === taken.version) return this.#taken(sent, version, mayBecome) ? "taken" : "unknown";
			if (taken?.number === sent.number || version !== sent.rests) {
				this.#somebodyElse();
				return "unknown";
			}
			this.#sent = null;
			if (!this.#does(() => this.#of.program.notTaken())) return "unknown";
			this.#mayBecome(mayBecome);
			if (sent.noRoom) this.#isFull = mayBecome < sent.size;
			return this.#over ? "unknown" : "not taken";
		}
		/** After one that had no room: whether the file as it is now would have some. */
		async #hasRoomNow() {
			let size = 0;
			if (!this.#does(() => {
				size = this.#of.program.size;
			})) return false;
			const stands = await this.#stands(size);
			if (this.#over) return false;
			if (stands && stands.version !== this.#version) return this.#somebodyElse();
			if (!stands || stands.mayBecome < size) return this.#fails(null, true);
			this.#isFull = false;
			this.#mayBecome(stands.mayBecome);
			return true;
		}
		#taken(sent, version, mayBecome) {
			this.#sent = null;
			this.#version = version;
			if (!this.#does(() => this.#of.program.taken())) return false;
			if (mayBecome !== void 0) this.#mayBecome(mayBecome);
			return this.#has(sent.made);
		}
		#mayBecome(most) {
			this.#most = most;
			this.#does(() => this.#of.program.mayBecome(most));
		}
		/** LeafPeek has so many changes. */
		#has(made) {
			this.#kept = made;
			this.#told = false;
			const told = this.#waits.filter((one) => one.made <= made);
			this.#waits = this.#waits.filter((one) => one.made > made);
			for (const { kept } of told) kept();
			if (!this.hasUnsaved) this.#of.allKept();
			return true;
		}
		#somebodyElse() {
			this.#ends(databaseError("over", `somebody else changed the file of ${this.#of.name}, so it is not written over${this.hasUnsaved ? ", and the last changes of this plugin are lost" : ""}. leafpeek.database.open opens it as it is now`));
			return false;
		}
		#ends(error) {
			this.#of.log(`leafpeek.database: ${error.message}`);
			this.end(error);
			this.#of.over(error);
		}
		/** LeafPeek does not have these changes. They stay in the database, and go with the next hand-over. */
		#fails(error, noRoom = false) {
			if (isDatabaseError(error) && error.kind === "over") {
				this.#ends(error);
				return false;
			}
			const said = noRoom ? databaseError("full", `${NO_ROOM_LEFT(this.#of.name)}. It is asked again every 10 seconds`) : databaseError("not saved", `LeafPeek could not take the last changes of ${this.#of.name}. They stay in the open database, and go with the next ones${isDatabaseError(error) ? `. SQLite says: ${error.message}` : ""}`, error ?? void 0);
			if (!this.#told) this.#of.log(`leafpeek.database: ${said.message}`);
			this.#told = true;
			const told = this.#waits.filter(({ tried }) => tried);
			this.#waits = this.#waits.filter(({ tried }) => !tried);
			for (const { fails } of told) fails(said);
			return false;
		}
		/** Something of the program's that needs no memory. False when the program broke over it. */
		#does(call) {
			try {
				call();
			} catch (error) {
				if (isDatabaseError(error) && error.kind === "over") this.#ends(error);
			}
			return !this.#over;
		}
	};
	/** Said for as long as a hand-over waits for room. */
	var NO_ROOM_LEFT = (name) => `LeafPeek had no room for the last changes of ${name}, so they are not kept yet, and it takes no others until there is room`;
	// src/panels.ts
	/** The values of which a change is told, as `value_changed`. */
	var ANNOUNCED = [
		"level",
		"exp",
		"exp_percent",
		"exp_format",
		"hp",
		"hp_max",
		"mp",
		"mp_max",
		"character_name",
		"job",
		"map"
	];
	/** The same for each reader that says what does not read. */
	var PANELS_OF_READERS = {
		level_badge: [],
		exp_text: [],
		hp_text: [],
		mp_text: [],
		name_text: [],
		name_folded_text: [],
		job_text: [],
		gain_lines: ["gain_messages"],
		shop: ["shop"],
		player_shop: ["player_shop"],
		inventory: ["inventory"],
		inventory_part: ["inventory"],
		descriptions: ["descriptions"],
		minimap: [],
		change_channel: [],
		to_sell: ["to_sell"],
		dragged_item: ["dragged_item"],
		character_info: ["character_info"]
	};
	// src/events.ts
	/** The fields of each kind's `data`. @internal */
	var FIELDS = {
		stint_started: ["size"],
		stint_ended: ["reason", "character_name"],
		game_window_found: ["size"],
		game_window_lost: [],
		capture_paused: ["reason"],
		capture_resumed: ["reason", "length"],
		identity_check_started: [],
		identity_check_ended: ["outcome"],
		problem: ["text", "panel"],
		problem_ended: ["text", "panel"],
		events_dropped: ["kinds"],
		value_changed: [
			"old",
			"new",
			"first",
			"across_gap"
		],
		whereabouts_changed: [
			"server",
			"channel",
			"since"
		],
		level_up: [
			"old",
			"new",
			"across_gap"
		],
		exp_progress: [
			"amount",
			"estimated",
			"reason",
			"across_gap",
			"gained",
			"lost",
			"net"
		],
		died: ["exp_lost", "across_gap"],
		death_updated: ["exp_lost"],
		revived: [],
		exp_received: ["amount", "party_bonus"],
		mesos_gained: ["amount"],
		item_gained: [
			"item",
			"count",
			"category",
			"id",
			"ids"
		],
		item_not_in_table: [
			"item",
			"count",
			"category"
		],
		new_item: [
			"item",
			"category",
			"seen_in"
		]
	};
	// src/missing.ts
	/**
	* What the language, Node and programs for tests ask of any object, to learn what it is: `JSON.stringify` for "toJSON", `await` for "then", Node's `console.log` and `assert` for "href", and vitest and
	* Jest for the others and for names that begin with $$, @@ or _. No field of LeafPeek's has such a name.
	*/
	var ASKED_ANYWAY = /^(?:toJSON|then|href|asymmetricMatch|nodeType|tagName|hasAttribute|(?:\$\$|@@|_).*)$/s;
	var made = /* @__PURE__ */ new WeakSet();
	/**
	* What stands behind an object, as its prototype: reading a name that the object does not have comes here. The object itself is an ordinary one, so that `structuredClone` can copy it. It refuses a Proxy.
	*
	* `answers`: what is given for a symbol. `set`: what happens where something is written to a name that is not there. Without it the name is made, as on any object.
	*/
	function behind(missing, { answers = {}, set } = {}) {
		const its = new Proxy({}, {
			get: (_, name) => {
				if (typeof name === "symbol") return answers[name];
				if (name in Object.prototype) return Reflect.get(Object.prototype, name);
				return ASKED_ANYWAY.test(name) ? void 0 : missing(name);
			},
			...set && { set }
		});
		made.add(its);
		return its;
	}
	// src/fields.ts
	/** One kind of object. @internal */
	var Kind = class {
		#fields;
		#others;
		#behind;
		/**
		* `what`: the object in words, for an error. `fields`: what each holds, with null for what has no fields of its own; for a list it is what its entries are. `noun`: what a field is called here. `others`: what
		* a field holds that is in no list.
		*/
		constructor(what, fields, noun = "field", others = null) {
			this.#fields = new Map(Object.entries(fields));
			this.#others = others;
			const names = [...this.#fields.keys()];
			this.#behind = behind((name) => {
				if (this.#fields.has(name)) return void 0;
				throw new TypeError(`${what}: ${noSuch(noun, name, names)}`);
			});
		}
		/** A copy of what LeafPeek sent, in which a misspelt name is an error, and so in all that it holds. */
		of(given) {
			if (Array.isArray(given)) return given.map((one) => this.of(one));
			if (typeof given !== "object" || given === null) return given;
			const fields = Object.entries(given).map(([name, one]) => {
				const its = this.#fields.has(name) ? this.#fields.get(name) : this.#others;
				return [name, its ? its.of(one) : one];
			});
			return this.alone(Object.fromEntries(fields));
		}
		/** The same object, in which a misspelt name is an error. What it holds stays as it is. */
		alone(given) {
			return Object.setPrototypeOf(given, this.#behind);
		}
	};
	/** A list that lacks a field of the type, or has another one, is an error of TypeScript's. */
	var kind = () => (what, fields) => new Kind(what, fields);
	/** All of these names, with nothing inside of them. */
	var open = (names) => Object.fromEntries(names.map((name) => [name, null]));
	var MAP = kind()("a map", {
		id: null,
		name: null,
		street: null,
		region: null,
		town: null,
		ids: null
	});
	var SLOT = kind()("a slot of the inventory", {
		name: null,
		count: null,
		id: null,
		empty: null,
		place: null,
		covered: null,
		could_be: null
	});
	var SHOP_ITEM = kind()("a row of an NPC's shop", {
		name: null,
		price: null,
		count: null,
		id: null,
		place: null
	});
	var SHOP_ROW = kind()("a row of a player's shop", {
		name: null,
		id: null,
		category: null,
		count: null,
		per_bundle: null,
		price: null,
		sold: null,
		place: null
	});
	var STAT = kind()("a stat", {
		name: null,
		total: null,
		added: null
	});
	var EQUIPMENT = kind()("the equipment of a description", {
		type: null,
		attack_speed: null,
		requirements: null,
		jobs: null,
		stats: STAT,
		enhancements: null
	});
	/** What each value holds. */
	var VALUES = {
		level: null,
		exp: null,
		exp_percent: null,
		exp_format: null,
		hp: null,
		hp_max: null,
		mp: null,
		mp_max: null,
		job: null,
		character_name: null,
		character_name_folded: null,
		server: null,
		channel: null,
		channel_window: kind()("the value of channel_window", {
			server: null,
			channel: null
		}),
		map: MAP,
		minimap_edge: null,
		minimap_bottom: null,
		gain_lines: kind()("a line of gain_lines", {
			kind: null,
			amount: null,
			item: null,
			category: null,
			strength: null,
			drawn: null
		}),
		gain_unread: null,
		shop: kind()("the value of shop", {
			stock: SHOP_ITEM,
			own: SHOP_ITEM,
			own_tab: null,
			buy_back: null,
			mesos: null,
			covered: null
		}),
		player_shop: kind()("the value of player_shop", {
			title: null,
			seller: null,
			rows: SHOP_ROW,
			covered: null,
			price_end_covered: null,
			text_in_view: null,
			first_row_visible: null,
			last_row_visible: null,
			scroll_position: null,
			own_open: null,
			buy_item: null,
			seller_unread: null,
			seller_letters: null,
			seller_info: null
		}),
		to_sell: kind()("the value of to_sell", {
			bundle: null,
			room: null
		}),
		character_info: kind()("the value of character_info", {
			seller: null,
			answer: null
		}),
		dragged_item: kind()("the value of dragged_item", {
			hand: null,
			mouse: null,
			tab: null,
			part: null,
			description: null,
			described: null,
			fits: kind()("an entry of fits", {
				slot: null,
				picture: null
			}),
			unknown: null,
			near: null,
			at_description: null
		}),
		inventory: kind()("the value of inventory", {
			tab: null,
			slots: SLOT,
			mesos: null
		}),
		inventory_part: null,
		descriptions: kind()("a description", {
			name: null,
			improved: null,
			gender: null,
			id: null,
			equipment: EQUIPMENT,
			place: null,
			at_edge: null
		}),
		equipment_numbers: kind()("an entry of equipment_numbers", {
			stats: STAT,
			enhancements: null,
			type: null,
			name: null,
			improved: null,
			gender: null,
			place: null,
			at_edge: null,
			mouse: null
		})
	};
	var reading = (what, value) => kind()(what, {
		value,
		read_at: null,
		visible: null
	});
	reading("a value of state.values", null);
	new Map(Object.entries(VALUES).map(([name, value]) => [name, reading(`state.values.${name}`, value)]));
	var AREA = kind()("an area", {
		x: null,
		y: null,
		width: null,
		height: null,
		reason: null,
		scale: null
	});
	/** An area has the name of what is read there. */
	var AREAS = new Kind("state.areas", Object.fromEntries(Object.keys(PANELS_OF_READERS).map((name) => [name, AREA])), "area", AREA);
	/** The facts are others for each code. */
	var UNREAD = kind()("an entry of state.unread", {
		reader: null,
		part: null,
		code: null,
		facts: null,
		place: null
	});
	kind()("the state", {
		time: null,
		values: null,
		areas: AREAS,
		scale: null,
		text_size: null,
		picture_time: null,
		new_picture_time: null,
		unread: UNREAD,
		look: null
	});
	var changed = new Kind("the event value_changed", Object.fromEntries(ANNOUNCED.map((name) => [name, VALUES[name]])), "value whose change is told");
	/** Of the fields in an event's data those that hold something with fields of its own. */
	var WITHIN = {
		value_changed: {
			old: changed,
			new: changed
		},
		events_dropped: { kinds: new Kind("the kinds of events_dropped", open(Object.keys(FIELDS)), "event") }
	};
	new Map(Object.entries(FIELDS).map(([name, fields]) => [name, new Kind(`the event ${name}`, {
		...open(fields),
		...WITHIN[name]
	}, "field in its data")]));
	kind()("an event", {
		kind: null,
		stint: null,
		time: null,
		sequence: null,
		data: null
	});
	kind()("an item", {
		name: null,
		category: null,
		ids: null,
		id: null,
		sub_category: null,
		sub_categories: null,
		cash: null,
		one_item: null,
		npc_price: null
	}), kind()("a piece of equipment", {
		id: null,
		name: null,
		gender: null,
		kind: null,
		slots: null,
		stats: null
	}), kind()("a scroll", {
		name: null,
		kind: null,
		tier: null,
		success: null,
		destroy: null,
		adds: null
	}), kind()("a map", {
		id: null,
		name: null,
		street: null,
		region: null,
		town: null
	});
	kind()("a silence", {
		start: null,
		end: null,
		sign: null,
		away: null
	}), kind()("a row's place in the shop", {
		number: null,
		certain: null
	}), kind()("a spot", {
		page: null,
		row: null
	}), kind()("a row of RememberedShop", {
		entry: null,
		readAt: null,
		coveredSince: null,
		left: null,
		byBar: null,
		remembered: null
	}), kind()("a place of covered.remember", {
		entry: null,
		place: null,
		readAt: null,
		remembered: null
	}), kind()("what covered.remember gives", {
		memory: null,
		places: null
	}), kind()("what compareLetters gives", {
		agree: null,
		against: null
	});
	/** An object of the kit itself, in which a misspelt name is an error, and which nobody can change. @internal */
	function own(what, given) {
		return Object.freeze(new Kind(what, open(Object.keys(given))).alone(given));
	}
	// src/manifest.ts
	/** The names that Windows takes for devices, also with an ending. @internal */
	var OF_WINDOWS = /^(con|prn|aux|nul|(com|lpt)[1-9])$/;
	// src/files.ts
	/** Why nothing came of it. LeafPeek's core has the same words, but for "open" and "at the end", which the kit says by itself. */
	var WHY = {
		"no name": "a file's name is one word with an ending, such as \"list.json\": it has the letters a to z, digits, _ and -, begins with a letter or a digit, and has at most 100 letters. It has no capital letters, since Windows and a Mac take \"List.json\" and \"list.json\" for one file, and no folder",
		"name of Windows": "Windows keeps this name for itself, also with an ending, as con, nul and com1",
		"a database": "a name that ends in \".sqlite3\" is kept for databases, also with \"-journal\", \"-wal\" or \"-shm\" behind it. Nothing is written into such a file here, and no file gets or loses this ending when it is moved. Nothing has changed",
		"too large": "a file has at most 1,000,000 bytes, and this one would have more. The old one is still there",
		"no room": "there is no room for it: a plugin's files have at most 5,000,000 bytes together, and all that LeafPeek keeps in a browser has a limit too. Remove what is no longer needed. Nothing has changed",
		"too many": "a plugin has at most 200 files, and there is no room for another. Remove what is no longer needed",
		"not there": "there is no file of this name",
		"there already": "there is a file of the new name already, and it stays as it is",
		"open": "the plugin has this database open. Wait for its close() first. Nothing has changed",
		"other capitals": "there is a file already whose name differs from this one only in capital letters, which Windows and a Mac take for the same. Nothing has changed",
		"at the end": "it was given up: LeafPeek ends, and the plugin has saved as much as LeafPeek takes in 10 seconds. Nothing has changed",
		"failed": "LeafPeek could not do it. Nothing has changed"
	};
	var sentenceOn = (why) => WHY[why];
	var LONGEST_NAME = 100;
	/** Why this can be no name of a file, or null. */
	function wrongName(name) {
		if (typeof name !== "string" || name.length > LONGEST_NAME || !/^[a-z0-9][a-z0-9_-]*(\.[a-z0-9_-]+)+$/.test(name)) return "no name";
		return OF_WINDOWS.test(name.slice(0, name.indexOf("."))) ? "name of Windows" : null;
	}
	/** These two are the browser's and Node's, and are taken before a plugin's names go. */
	var { TextEncoder, TextDecoder } = globalThis;
	new TextEncoder();
	new TextDecoder("utf-8", {
		fatal: true,
		ignoreBOM: true
	});
	// src/database.ts
	/** Bytes that SQLite's program has beyond the size of the file, after which a new start of the plugin is worth it. */
	var TOO_MUCH = 1e8;
	/** Milliseconds without a change before LeafPeek is asked for that. A plugin that changes its tables in steps would else be ended between two of them, and what it then has to hand over at the goodbye can be more than LeafPeek takes. */
	var QUIET = 5e3;
	/** After these SQLite may have taken back a whole by itself. */
	var TAKES_BACK = [
		"full",
		"too long",
		"too much"
	];
	var isPromise = (given) => typeof given?.then === "function";
	/** What the author is told to do, behind what SQLite says or in its place.
	* @param from what was called */
	function inWords({ kind, message }, name, { most, isFull }, from, isWithin) {
		const [back, less] = [isWithin ? " The whole was taken back." : from === "ask" ? "" : " Nothing of it was kept.", from === "ask" ? "Ask for less at once" : "Change fewer rows at once"];
		switch (kind) {
			case "full": return isFull ? `${NO_ROOM_LEFT(name)}. close() and a new open() go back to what LeafPeek has, without those changes, and there rows can be deleted` : `there is no room for this: ${name} may have ${most.toLocaleString("en-US")} bytes now.${back} Delete rows that are no longer needed: the room that this frees is used again`;
			case "too long": return `the statement took longer than 5 seconds, and was ended.${back} ${less}, or make an index for it`;
			case "too much": {
				const [what, helps = less] = message.split(/\. (?=[A-Z])/);
				return `${what}.${back} ${helps}`;
			}
			case "over": return `${message}. What LeafPeek had taken before is kept. leafpeek.database.open opens it again`;
			default: return message;
		}
	}
	/** All databases of one run of a plugin. */
	var DatabasesOfPlugin = class {
		#of;
		#module;
		#current = null;
		#ended = false;
		/** Of the whole run, also over several databases: by it LeafPeek can say which hand-over was the last. */
		#number = 0;
		/** Databases that were closed with changes for which there was no room. */
		#gaveUp = /* @__PURE__ */ new Set();
		constructor(of) {
			this.#of = of;
		}
		databases = own("leafpeek.database", { open: (name) => this.#open(name) });
		/** Whether the kit has this file open, or is about to. */
		isOpen(name) {
			return this.#current?.name === name;
		}
		/** The plugin ends: hands over what is left. What fails then stands in the log. */
		async end() {
			this.#ended = true;
			await this.#current?.opening?.catch(() => void 0);
			await this.#current?.close?.().catch(() => void 0);
		}
		async #open(name) {
			const { place } = this.#of;
			const refuses = (why) => databaseError("refused", `leafpeek.database.open: ${why}`);
			if (!place) throw refuses("the plugin has no place for files here, and so none for a database");
			const wrong = wrongName(name);
			if (wrong) throw refuses(sentenceOn(wrong));
			if (!name.endsWith(".sqlite3")) throw refuses("the name of a database ends in \".sqlite3\", as in \"scans.sqlite3\"");
			if (this.#ended) throw refuses("the plugin ends, and nothing is opened any more");
			if (this.#current) throw refuses(`${this.#current.name} is open, and a plugin has one open at a time. Wait for its close() first`);
			const current = this.#current = { name };
			const opening = this.#opens(current, place);
			current.opening = opening;
			try {
				return await opening;
			} catch (error) {
				if (this.#current === current) this.#current = null;
				if (isDatabaseError(error)) throw databaseError(error.kind, `leafpeek.database.open: ${error.message}`, error.cause);
				throw databaseError("refused", `leafpeek.database.open: LeafPeek could not read ${name}. It was not opened, and stays as it is`, error);
			}
		}
		async #opens(current, place) {
			const { name } = current, { files: { files, inTurn }, now } = this.#of;
			if (this.#gaveUp.has(name)) await this.#tellsGaveUp(name, place);
			lookForJournals(name, await files.list());
			const lies = await inTurn(() => place.read(name));
			this.#module ??= moduleOf(await place.program());
			return this.#database(current, place, lies, opened(this.#module, lies, now));
		}
		/** Only the player's notice hangs on it, and not the database. Where it fails, the next `open` tells it. */
		async #tellsGaveUp(name, place) {
			this.#gaveUp.add(name);
			await this.#of.files.inTurn(() => place.gaveUp(name)).then(() => this.#gaveUp.delete(name), () => void 0);
		}
		#database(current, place, { version, mayBecome }, program) {
			const { name } = current, { files: { inTurn }, log } = this.#of;
			/** Why no statement is taken any more. */
			let over = null;
			/** Within `whole`. `back`: why all of it is taken back, whatever the function does then. */
			let whole = null;
			let closing;
			const ends = (error) => {
				over = error;
				program.letGo();
				if (this.#current === current) this.#current = null;
			};
			const saving = new Saving({
				name,
				program,
				version,
				mayBecome,
				next: () => this.#number += 1,
				log,
				over: ends,
				allKept: () => looksAtMemory(),
				place: {
					after: (call, milliseconds) => place.after(call, milliseconds),
					every: place.every?.bind(place),
					change: (piece) => inTurn(() => place.change(piece)),
					stands: (its, wants) => inTurn(() => place.stands(its, wants))
				}
			});
			/** Whether LeafPeek was told that the plugin has too much memory, since the last change: each hand-over takes that back. "never": it has started it anew before, and does so once. */
			let told = "no";
			/** Whether it is waited for that the plugin changes nothing for a while. */
			let waits = false;
			/** Whether the plugin has too much memory, and LeafPeek has everything. Nothing hangs on it but a new start, so a failure of the program's here is no answer to anybody. */
			function hasTooMuch() {
				try {
					return told === "no" && !over && !whole && program.memory > TOO_MUCH && !saving.hasUnsaved && program.memory - program.size > TOO_MUCH;
				} catch {
					return false;
				}
			}
			/** What a large change or question took stays with SQLite's program for as long as the plugin runs. So LeafPeek is asked to start it anew, once everything is kept and nothing was changed for a while. */
			function looksAtMemory() {
				if (waits || !hasTooMuch()) return;
				waits = true;
				const { made } = saving;
				place.after(() => {
					waits = false;
					if (saving.made !== made) return looksAtMemory();
					if (!hasTooMuch()) return;
					told = "yes";
					inTurn(async () => over !== null || saving.made !== made || place.startAnew(name)).then((will) => {
						if (!will) told = "never";
					}, () => {
						if (told === "yes") told = "no";
					});
				}, QUIET);
			}
			/** An error anew each time, so that its trace leads to the call that failed. */
			const fails = (from, { kind, message, cause }) => databaseError(kind, `database.${from}: ${message}`, cause);
			/** Calls the program for the plugin. */
			function does(from, call) {
				if (over) throw fails(from, over);
				if (whole?.back) throw fails(from, databaseError("refused", `the whole was taken back already, after an error of the kind "${whole.back.kind}". Nothing more can be done within it`));
				try {
					return call();
				} catch (error) {
					if (!isDatabaseError(error)) throw error;
					const said = databaseError(error.kind, inWords(error, name, saving, from, whole !== null), error.cause);
					if (said.kind === "over") {
						log(`leafpeek.database: ${name}: ${said.message}${saving.hasUnsaved ? ". The changes since then are lost" : ""}`);
						saving.end(said);
						ends(said);
					}
					if (said.kind === "full" && !saving.isFull) {
						if (whole) whole.lacks = true;
						else saving.lacksRoom();
					}
					if (whole && TAKES_BACK.includes(said.kind)) whole.back = said;
					throw fails(from, said);
				} finally {
					looksAtMemory();
				}
			}
			const changed = () => {
				if (told === "yes") told = "no";
				saving.changed();
			};
			/** The same for what changes something. */
			const changes = (from, call) => does(from, () => {
				if (saving.isFull) throw databaseError("full", "");
				const given = call();
				if (whole) whole.changes = true;
				else changed();
				return given;
			});
			const notWithin = (from) => {
				if (whole) throw fails(from, databaseError("refused", "this cannot be called within `whole`, whose changes are not kept yet. Call it afterwards"));
			};
			function inWhole(given) {
				const from = "whole";
				notWithin(from);
				if (typeof given !== "function") throw fails(from, databaseError("refused", "it takes a function: db.whole(() => { … })"));
				const waits = "Wait for what you need before you call `whole`";
				if (Object.prototype.toString.call(given) === "[object AsyncFunction]") throw fails(from, databaseError("refused", `the function is async, and a whole waits for nothing. So it did not even begin. ${waits}`));
				does(from, () => program.begin());
				const its = whole = {
					back: null,
					changes: false,
					lacks: false
				};
				/** All of it is taken back. Only now it can be told how much room there is without it. */
				const takesBack = () => {
					if (over) return;
					does(from, () => program.takeBack());
					if (its.lacks) saving.lacksRoom();
				};
				let gave;
				try {
					gave = given();
					if (isPromise(gave)) {
						gave.then(void 0, () => void 0);
						throw fails(from, databaseError("refused", `the function gives a promise, and a whole waits for nothing: it is over already. What it had changed by then was taken back. What it changes after an \`await\` is kept, each change by itself. ${waits}`));
					}
					if (its.back) throw fails(from, its.back);
				} catch (error) {
					whole = null;
					takesBack();
					throw error;
				}
				whole = null;
				if (over) throw fails(from, over);
				try {
					does(from, () => program.keep());
				} catch (error) {
					its.lacks ||= isDatabaseError(error) && error.kind === "full";
					takesBack();
					throw error;
				}
				if (its.changes) changed();
				else looksAtMemory();
				return gave;
			}
			async function close() {
				const error = over;
				if (error) {
					if (saving.hasUnsaved) throw fails("close", error);
					return;
				}
				over = databaseError("over", `${name} was closed. leafpeek.database.open opens it again`);
				try {
					await saving.saved();
				} catch (error) {
					const why = error;
					if (why.kind !== "over") log(`leafpeek.database: ${name} was closed, and its last changes are lost: ${saving.why}`);
					if (why.kind === "full") await tellsGaveUp();
					throw fails("close", databaseError(why.kind, why.kind === "over" ? why.message : `${name} is closed, and its last changes are lost: ${saving.why}`, why.cause));
				} finally {
					saving.end(over);
					ends(over);
				}
			}
			const tellsGaveUp = () => this.#tellsGaveUp(name, place);
			const closes = () => closing ??= close();
			current.close = closes;
			return own("the database", {
				ask(sql, values = []) {
					return does("ask", () => rowsOf(program.ask(sql, values)));
				},
				change: (sql, values = []) => changes("change", () => program.change(sql, values)),
				run: (sql) => changes("run", () => program.run(sql)),
				whole: inWhole,
				async saved() {
					notWithin("saved");
					if (over) throw fails("saved", over);
					await saving.saved().catch((error) => {
						throw fails("saved", error);
					});
				},
				async close() {
					notWithin("close");
					await closes();
				},
				get size() {
					return does("size", () => program.size);
				},
				get most() {
					return does("most", () => saving.most);
				}
			});
		}
	};
	/** An object for each row. */
	function rowsOf({ columns, values }) {
		const rows = [];
		for (let at = 0; at < values.length;) {
			const row = {};
			for (const column of columns) if (column === "__proto__") Object.defineProperty(row, column, {
				value: values[at++],
				enumerable: true,
				configurable: true,
				writable: true
			});
			else row[column] = values[at++];
			rows.push(row);
		}
		return rows;
	}
	// src/shut-in/database-script.ts
	var script = (place) => (needs) => new DatabasesOfPlugin({
		...needs,
		place
	});
	globalThis.leafpeekDatabases = script;
})();
