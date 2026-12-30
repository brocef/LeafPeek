// The guard of a plugin. Built by `npm run build:shut-in`: never change it by hand.
// 8c0e25596993dc735b103ea85387e8e561a6549874e20f6de73a895400ef772d tools/made-of.mjs
// 5eac08a7c672a59c5120cb3361bb1ec33ade38573341940525723f9366b4a078 web/library/src/reader/plugins/allowed.ts
// d2ae54775ef3a6a577f464c403bbd8b01d83bc1b58e0f4c2d20fa01effd2641e web/plugin-kit/scripts/shut-in.mjs
// 1df490f872fcf0022a4b3a30a9ba233ffbe101acfe1426b2002755dcd2befb60 web/plugin-kit/src/shut-in/browser.ts
// 79368729de3e37b609eafdb84ccf65c7208c7ce627a7e16cb12d924caa7d943f web/plugin-kit/src/shut-in/guard-script.ts
// d0ace859bcb57f0c5df9af4f58abda4cfc1e0c7ea548daf241504458e7602a81 web/plugin-kit/src/shut-in/guard.ts
// 5af99b4544e90dce3e14ceb46c4d515729c961d32be20da7a3537705a0dbe4d4 the rest of this file
(function() {
	/** The messages of one plugin from its start on. */
	var Allowed = class {
		/** `no`: only its first message is taken. `failed`: that said why the plugin could not start, and nothing may follow. */
		ready = "no";
		#within;
		#now;
		#recent = [];
		#letters = 0;
		/** @param seconds over how many seconds the pace is counted. The guard takes one. The reader takes ten: while it stands still, what an honest plugin said in the meantime waits, and comes all at once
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
			if (this.#recent.length > 200 * this.#within) return "it sent more than 200 messages in a second";
			if (this.#letters > 4e6 * this.#within) return "it sent more than 4,000,000 letters in a second";
			if (this.ready === "yes") return data === "{\"type\":\"ready\"}" ? "it said twice that it is ready" : null;
			if (this.ready === "failed") return "it sent something before it was ready";
			if (data !== "{\"type\":\"ready\"}" && !data.startsWith("{\"type\":\"failed\",")) return "it sent something before it was ready";
			this.ready = data === "{\"type\":\"ready\"}" ? "yes" : "failed";
			return null;
		}
	};
	// src/shut-in/browser.ts
	/** A script that is there as text, as a worker. An ordinary one: Chromium starts no worker of the kind "module" from such text inside the frame. */
	var workerFrom = ({ Worker, Blob, URL }, script, name) => new Worker(URL.createObjectURL(new Blob([script], { type: "text/javascript" })), { name });
	// src/shut-in/guard.ts
	/** @param worker the plugin's, or null for a guard alone, which only answers questions */
	function guard(reader, worker, now) {
		const allowed = new Allowed(1, now);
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
			worker?.postMessage(plugin.given);
		};
	}
	// src/shut-in/guard-script.ts
	guardIn(globalThis);
})();
