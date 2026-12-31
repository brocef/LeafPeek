// The guard of a plugin. Built by `npm run build:shut-in`: never change it by hand.
// 8c0e25596993dc735b103ea85387e8e561a6549874e20f6de73a895400ef772d tools/made-of.mjs
// 05c4fce96c402072c7a7a7d163564f0095bc503b4c32086a1de5d0badb713261 web/library/src/reader/plugins/allowed.ts
// db4b6bacb096ac392c9df39193d69736938459aa87ef994c2860c51ea5203d24 web/library/src/reader/plugins/handed.ts
// 21d38fd64348a98da383d8bc8c539ff8ca7b97ecd1a369d25534e3f32356e32c web/plugin-kit/scripts/shut-in.mjs
// eb569a5fc813b39289729b90779996355f390a7fb8e9b24eb402642eda7344e3 web/plugin-kit/src/shut-in/browser.ts
// 79368729de3e37b609eafdb84ccf65c7208c7ce627a7e16cb12d924caa7d943f web/plugin-kit/src/shut-in/guard-script.ts
// 477f43a1094fd865fe920c536f28ebf6ee20b692e9f5959f262a5830865a3ce6 web/plugin-kit/src/shut-in/guard.ts
// 74ecef0270198cf50055a1155405ae764ebe5b95c8ea8366b556be073bed35cb the rest of this file
(function() {
	/** The messages of one plugin from its start on. */
	var Allowed = class {
		/** `no`: only its first message is taken. `failed`: that said why the plugin could not start, and nothing may follow. */
		ready = "no";
		#within;
		#now;
		#recent = [];
		#letters = 0;
		/** @param seconds over how many seconds the pace is counted
		* @param now a clock in milliseconds that never goes back */
		constructor(seconds, now) {
			this.#within = seconds;
			this.#now = now;
		}
		/** Why the plugin has to end because of this message, or null when it may pass.
		* @param data what came, as the browser copied it: it holds no function and nothing that runs when it is looked at
		* @param ports how many channels were handed along */
		refuses(data, ports) {
			if (ports > 0) return "it handed something along with a message";
			if (typeof data !== "string") return "it sent something that is no text";
			if (data.length > 1e6) return "it sent a text of more than 1,000,000 letters";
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
	};
	// ../library/src/reader/plugins/handed.ts
	var tablesOf = ({ tables }) => Object.values(tables);
	// src/shut-in/browser.ts
	/** A script that is there as text or its bytes, as a worker. An ordinary one: Chromium starts no worker of the kind "module" from such text inside the frame. */
	var workerFrom = ({ Worker, Blob, URL }, script, name) => new Worker(URL.createObjectURL(new Blob([script], { type: "text/javascript" })), { name });
	// src/shut-in/guard.ts
	/** @param worker the plugin's, or null for a guard alone, which only answers questions */
	function guard(reader, worker, now) {
		const allowed = new Allowed(10, now);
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
				reader.postMessage(data);
				if (allowed.ready === "failed") stop();
			};
			worker.onmessageerror = () => end("it sent something that is no text");
			worker.onerror = (event) => {
				event.preventDefault();
				end("its worker broke");
			};
		}
		reader.onmessage = ({ data }) => {
			if (typeof data !== "string") tell({ answer: data.ask });
			else if (!over) worker?.postMessage(data);
		};
	}
	/** Waits for what the frame hands over, once. */
	function guardIn(scope) {
		scope.onmessage = ({ data, ports }) => {
			scope.onmessage = null;
			const plugin = data, worker = plugin && workerFrom(scope, plugin.kit, "LeafPeek plugin");
			guard(ports[0], worker, () => scope.performance.now());
			worker?.postMessage(plugin.given, tablesOf(plugin.given));
		};
	}
	// src/shut-in/guard-script.ts
	guardIn(globalThis);
})();
