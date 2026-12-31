// The script of a plugin's frame. Built by `npm run build:shut-in`: never change it by hand.
// 8c0e25596993dc735b103ea85387e8e561a6549874e20f6de73a895400ef772d tools/made-of.mjs
// db4b6bacb096ac392c9df39193d69736938459aa87ef994c2860c51ea5203d24 web/library/src/reader/plugins/handed.ts
// 21d38fd64348a98da383d8bc8c539ff8ca7b97ecd1a369d25534e3f32356e32c web/plugin-kit/scripts/shut-in.mjs
// eb569a5fc813b39289729b90779996355f390a7fb8e9b24eb402642eda7344e3 web/plugin-kit/src/shut-in/browser.ts
// 4a07587065248386bff8a8c90c8d0b6bddc2b17f2e95b4e1ebd6d9f81b5fb927 web/plugin-kit/src/shut-in/frame-script.ts
// 067567b63b3bf91749b13d608ac5d364344e6e3c6e901c4f0c2e9bfd61e923db web/plugin-kit/src/shut-in/frame.ts
// 5649275849be325f3b5e2831f6ea8598dbf6bac0556a1a04e1165e419baecf3e the rest of this file
(function() {
	// ../library/src/reader/plugins/handed.ts
	/** The large ones of what a plugin gets. Whoever passes them on hands them over by this list, so that they are moved and not copied. As texts the reader's page, the frame, the guard and the plugin each kept a copy, and the browser one more
	* for each message, for as long as they lived: some 5 MB for the item table. */
	var bytesOf = (plugin) => plugin ? [plugin.kit, ...tablesOf(plugin.given)] : [];
	var tablesOf = ({ tables }) => Object.values(tables);
	// src/shut-in/browser.ts
	/** A script that is there as text or its bytes, as a worker. An ordinary one: Chromium starts no worker of the kind "module" from such text inside the frame. */
	var workerFrom = ({ Worker, Blob, URL }, script, name) => new Worker(URL.createObjectURL(new Blob([script], { type: "text/javascript" })), { name });
	// src/shut-in/frame.ts
	/** Whether this is what the frame waits for: the scripts, and one channel. Something else in the page, such as an extension of the browser, may send its windows other messages. */
	function isHanded(data, ports) {
		const { guard, plugin } = data ?? {};
		return ports.length === 1 && typeof guard === "string" && (plugin === null || plugin?.kit instanceof ArrayBuffer && typeof plugin.given?.tables === "object");
	}
	function frame(window) {
		if (window.origin !== "null") return;
		const { parent } = window;
		const hear = ({ source, data, ports }) => {
			if (source !== parent || !isHanded(data, ports)) return;
			window.removeEventListener("message", hear);
			workerFrom(window, data.guard, "LeafPeek's guard").postMessage(data.plugin, [ports[0], ...bytesOf(data.plugin)]);
		};
		window.addEventListener("message", hear);
		parent.postMessage("ready", "*");
	}
	// src/shut-in/frame-script.ts
	frame(globalThis);
})();
