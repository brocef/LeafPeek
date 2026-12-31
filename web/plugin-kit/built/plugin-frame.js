// The script of a plugin's frame. Built by `npm run build:shut-in`: never change it by hand.
// 8c0e25596993dc735b103ea85387e8e561a6549874e20f6de73a895400ef772d tools/made-of.mjs
// 21d38fd64348a98da383d8bc8c539ff8ca7b97ecd1a369d25534e3f32356e32c web/plugin-kit/scripts/shut-in.mjs
// 812ee02be01815d8e968c9ad118920cae12a221f6cfd868a8ea6759a83931752 web/plugin-kit/src/shut-in/browser.ts
// 4a07587065248386bff8a8c90c8d0b6bddc2b17f2e95b4e1ebd6d9f81b5fb927 web/plugin-kit/src/shut-in/frame-script.ts
// eeb9bb0b3940ee2e54c3ca1552f4260bd60c44b681f04074f0b600ede18418d4 web/plugin-kit/src/shut-in/frame.ts
// 5dc6101b7f7b25d677bc5e33614374133cf4fcb99033ebdb7c37d100b13f56bb the rest of this file
(function() {
	// src/shut-in/browser.ts
	/** A script that is there as text, as a worker. An ordinary one: Chromium starts no worker of the kind "module" from such text inside the frame. */
	var workerFrom = ({ Worker, Blob, URL }, script, name) => new Worker(URL.createObjectURL(new Blob([script], { type: "text/javascript" })), { name });
	// src/shut-in/frame.ts
	/** Whether this is what the frame waits for: the texts of the scripts, and one channel. Something else in the page, such as an extension of the browser, may send its windows other messages. */
	function isHanded(data, ports) {
		const { guard, plugin } = data ?? {};
		return ports.length === 1 && typeof guard === "string" && (plugin === null || typeof plugin?.kit === "string" && typeof plugin.given === "object");
	}
	function frame(window) {
		if (window.origin !== "null") return;
		const { parent } = window;
		const hear = ({ source, data, ports }) => {
			if (source !== parent || !isHanded(data, ports)) return;
			window.removeEventListener("message", hear);
			workerFrom(window, data.guard, "LeafPeek's guard").postMessage(data.plugin, [ports[0]]);
		};
		window.addEventListener("message", hear);
		parent.postMessage("ready", "*");
	}
	// src/shut-in/frame-script.ts
	frame(globalThis);
})();
