// The guard of a plugin. Built by `npm run build:shut-in`: never change it by hand.
// 8c0e25596993dc735b103ea85387e8e561a6549874e20f6de73a895400ef772d tools/made-of.mjs
// 08aa659ec1c5f4a08600621a0495a1250bd051375301095de731fdf3cda01813 web/library/src/reader/plugins/allowed.ts
// 21d38fd64348a98da383d8bc8c539ff8ca7b97ecd1a369d25534e3f32356e32c web/plugin-kit/scripts/shut-in.mjs
// 812ee02be01815d8e968c9ad118920cae12a221f6cfd868a8ea6759a83931752 web/plugin-kit/src/shut-in/browser.ts
// 79368729de3e37b609eafdb84ccf65c7208c7ce627a7e16cb12d924caa7d943f web/plugin-kit/src/shut-in/guard-script.ts
// ab2aa417e5d14593055f90a6783791a8ead9f847617dc8393d594011d759869a web/plugin-kit/src/shut-in/guard.ts
// 8a21be850b50c0d428bf80fdbf10829c72bdb6f9eda43390b0ce82e1bc060cb3 the rest of this file
(function() {
	/** Letters of such a text. The kit's longest has some 250. */
	var LONGEST_FILE_TEXT = 1e3;
	/** Bytes that a plugin's files may have together. The core says it for each plugin that it starts (`ROOM` in rust/web/src/shut_in/own_files.rs), and gives every one the same so far. */
	var ROOM = 5e6;
	var LEAST = 65536;
	/** What it counts. */
	var costOf = (bytes) => Math.max(LEAST, bytes);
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
	// src/shut-in/browser.ts
	/** A script that is there as text, as a worker. An ordinary one: Chromium starts no worker of the kind "module" from such text inside the frame. */
	var workerFrom = ({ Worker, Blob, URL }, script, name) => new Worker(URL.createObjectURL(new Blob([script], { type: "text/javascript" })), { name });
	// src/shut-in/guard.ts
	/** @param worker the plugin's, or null for a guard alone, which only answers questions
	* @param room bytes that the plugin's files may have */
	function guard(reader, worker, now, room) {
		const allowed = new Allowed(10, now, room);
		const tell = (said) => reader.postMessage(said);
		let over = false;
		const stop = () => {
			over = true;
			worker?.terminate();
		};
		const end = (why) => {
			if (over) return;
			stop();
			tell({ ended: why });
		};
		if (worker) {
			worker.onmessage = ({ data, ports }) => {
				if (over) return;
				const why = allowed.refuses(data, ports.length);
				if (why !== null) return end(why);
				reader.postMessage(data, typeof data === "string" ? [] : [data]);
				if (allowed.ready === "failed") stop();
			};
			worker.onmessageerror = () => end("it sent something that is no text");
			worker.onerror = (event) => {
				event.preventDefault();
				end("its worker broke");
			};
		}
		reader.onmessage = ({ data }) => {
			if (typeof data === "string") {
				if (!over) worker?.postMessage(data);
			} else if ("ask" in data) tell({ answer: data.ask });
			else if (!over) {
				const { bytes } = data;
				allowed.answered();
				worker?.postMessage(data, bytes ? [bytes] : []);
			}
		};
	}
	/** Waits for what the frame hands over, once. */
	function guardIn(scope) {
		scope.onmessage = ({ data, ports }) => {
			scope.onmessage = null;
			const plugin = data, worker = plugin && workerFrom(scope, plugin.kit, "LeafPeek plugin");
			guard(ports[0], worker, () => scope.performance.now(), plugin?.given.room);
			worker?.postMessage(plugin.given);
		};
	}
	// src/shut-in/guard-script.ts
	guardIn(globalThis);
})();
