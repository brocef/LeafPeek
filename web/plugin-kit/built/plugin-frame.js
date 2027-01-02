// The script of a plugin's frame. Built by `npm run build:shut-in`: never change it by hand.
// 8c0e25596993dc735b103ea85387e8e561a6549874e20f6de73a895400ef772d tools/made-of.mjs
// c0882f290e97e7ae167bf36cbf0be70b513facc4e346bf3ac30992f5071b7544 web/library/src/reader/plugins/handed.ts
// 289786be405616f93a7983b4c47258cd0e8333fe8204dc08c955a8d1952a87be web/plugin-kit/scripts/shut-in.mjs
// c5f39da70570d15dce369c0554ba79b38467f0fbba89c6b7495cfc891d3ab400 web/plugin-kit/src/shut-in/browser.ts
// 4a07587065248386bff8a8c90c8d0b6bddc2b17f2e95b4e1ebd6d9f81b5fb927 web/plugin-kit/src/shut-in/frame-script.ts
// 2bf0548f09e68cacbb838f11c420b0a30343f5b2f104867b42e15c372f64e2ea web/plugin-kit/src/shut-in/frame.ts
// 57df26d9ad395823864020209b5b4ed9bb4854f1fb0cd5661a3ef633aa4765b6 the rest of this file
(function() {
	// ../library/src/reader/plugins/handed.ts
	/** The large ones of what a plugin gets. Whoever passes them on hands them over by this list, so that they are moved and not copied. As texts the reader's page, the frame, the guard and the plugin each kept a copy, and the browser one more
	* for each message, for as long as they lived: some 5 MB for the item table. */
	var bytesOf = (plugin) => plugin ? [plugin.kit, ...largeIn(plugin.given)] : [];
	var largeIn = ({ tables, store }) => [...Object.values(tables), ...store ? [store] : []];
	// src/shut-in/browser.ts
	/** A script that is there as text or its bytes, as a worker. An ordinary one: Chromium starts no worker of the kind "module" from such text inside the frame. */
	var workerFrom = ({ Worker, Blob, URL }, script, name) => new Worker(URL.createObjectURL(new Blob([script], { type: "text/javascript" })), { name });
	// src/shut-in/frame.ts
	/** Whether this is what the frame waits for: the scripts, and one channel. Something else in the page, such as an extension of the browser, may send its windows other messages. */
	function isHanded(data, ports) {
		const { guard, plugin } = data ?? {}, { tables, store } = plugin?.given ?? {};
		return ports.length === 1 && typeof guard === "string" && (plugin === null || plugin?.kit instanceof ArrayBuffer && typeof tables === "object" && tables !== null && [...Object.values(tables), ...store === void 0 ? [] : [store]].every((one) => one instanceof ArrayBuffer));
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
