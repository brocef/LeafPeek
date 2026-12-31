// The script of a plugin's frame. Built by `npm run build:shut-in`: never change it by hand.
// 8c0e25596993dc735b103ea85387e8e561a6549874e20f6de73a895400ef772d tools/made-of.mjs
// 3c8ce39e80acd1a92dd24c927865be08c23b7247941d02b1553b96e4a318838d web/library/src/reader/plugins/handed.ts
// 21d38fd64348a98da383d8bc8c539ff8ca7b97ecd1a369d25534e3f32356e32c web/plugin-kit/scripts/shut-in.mjs
// c5f39da70570d15dce369c0554ba79b38467f0fbba89c6b7495cfc891d3ab400 web/plugin-kit/src/shut-in/browser.ts
// 4a07587065248386bff8a8c90c8d0b6bddc2b17f2e95b4e1ebd6d9f81b5fb927 web/plugin-kit/src/shut-in/frame-script.ts
// 463ab908c10febaacef91c5f191359b729cc33118691449740a50d06f555476b web/plugin-kit/src/shut-in/frame.ts
// 2577c9e8dfa0a08e5968837825ea61746f4189212ec592a3cbf3a20807b5fe45 the rest of this file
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
		const { guard, plugin } = data ?? {}, tables = plugin?.given?.tables;
		return ports.length === 1 && typeof guard === "string" && (plugin === null || plugin?.kit instanceof ArrayBuffer && typeof tables === "object" && tables !== null && Object.values(tables).every((one) => one instanceof ArrayBuffer));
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
