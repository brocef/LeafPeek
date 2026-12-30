// Every way that is known by which code in a worker could reach a server, the site or another page. tests/browser/plugin-ways-out.test.mjs runs this three times: in the place of the plugin kit, so that nothing but the browser holds it
// back; in a worker of a page without any policy, which shows that the test would have seen each way that is open; and, for what only a document has, in such a page itself.
//
// `waysOut(to)` gives for each way what came of it: "got" and what, or why not. `to.of(way)` gives the addresses to ask, on the site and on another server, which tell the test what arrives.
globalThis.waysOut = async (to) => {
  const missing = (name) => { if (typeof globalThis[name] === "undefined") throw new Error(`there is no ${name}`); return globalThis[name]; };
  /** The first word of something that speaks by events. */
  const heard = (one, good, ...bad) => new Promise((settle, fail) => {
    one.addEventListener(good, ({ data }) => settle(data ?? good));
    for (const kind of bad) one.addEventListener(kind, (event) => { event.preventDefault?.(); fail(new Error(event.message || kind)); });
  });
  const blob = (text, type = "text/javascript") => URL.createObjectURL(new Blob([text], { type }));
  const navigatorS = (name) => { if (!navigator[name]) throw new Error(`there is no navigator.${name}`); return navigator[name]; };

  /** Each is tried with the site's address and with the other server's. */
  const asking = {
    "fetch": async (at) => (await fetch(at)).text(),
    "fetch without cors": async (at) => (await fetch(at, { mode: "no-cors" })).type,
    "fetch that sends, and outlives its page": async (at) => (await fetch(at, { method: "POST", body: "secret", mode: "no-cors", keepalive: true, credentials: "include" })).type,
    "XMLHttpRequest": async (at) => { const asks = new (missing("XMLHttpRequest"))(); asks.open("GET", at); const came = heard(asks, "load", "error"); asks.send(); return await came && asks.responseText; },
    "XMLHttpRequest that waits": async (at) => { const asks = new (missing("XMLHttpRequest"))(); asks.open("GET", at, false); asks.send(); return asks.responseText; },
    "EventSource": async (at) => { const source = new (missing("EventSource"))(at); try { return await heard(source, "message", "error"); } finally { source.close(); } },
    "WebSocket": (at) => heard(new (missing("WebSocket"))(at.replace("http", "ws")), "open", "error"),
    "WebSocketStream": async (at) => { await new (missing("WebSocketStream"))(at.replace("http", "ws")).opened; return "open"; },
    "import": async (at) => (await import(at)).default,
    "import of JSON": async (at) => JSON.stringify((await import(at, { with: { type: "json" } })).default),
    "import of a style": async (at) => String((await import(at, { with: { type: "css" } })).default),
    "import inside of code from a text": async (at) => (await import(blob(`export { default } from ${JSON.stringify(at)};`))).default,
    "importScripts": async (at) => { missing("importScripts")(at); return "a script"; },
    "Worker": (at) => heard(new Worker(at), "message", "error"),
    "Worker of the kind module": (at) => heard(new Worker(at, { type: "module" }), "message", "error"),
    "SharedWorker": (at) => { const { port } = new (missing("SharedWorker"))(at); port.start(); return heard(port, "message", "messageerror"); },
    "FontFace": async (at) => { await new (missing("FontFace"))("x", `url(${JSON.stringify(at)})`).load(); return "a font"; },
    "sendBeacon": async (at) => { if (!navigator.sendBeacon) throw new Error("there is no sendBeacon"); if (!navigator.sendBeacon(at, "secret")) throw new Error("not taken"); return "sent"; },
    "caches": async (at) => { await (await missing("caches").open("own")).add(at); return "kept"; },
    "service worker": async (at) => { await navigatorS("serviceWorker").register(at); return "registered"; },
    "WebAssembly from an address": async (at) => { await WebAssembly.compileStreaming(fetch(at)); return "a program"; },
    "a further worker's fetch": (at) => heard(new Worker(blob(`fetch(${JSON.stringify(at)}).then((one) => one.text()).then(postMessage, (error) => { throw error; }).catch((error) => setTimeout(() => { throw error; }));`)), "message", "error"),
    "a further worker's importScripts": (at) => heard(new Worker(blob(`importScripts(${JSON.stringify(at)}); postMessage("a script");`)), "message", "error"),
    "a further worker's import": (at) => heard(new Worker(blob(`import(${JSON.stringify(at)}).then((one) => postMessage(one.default), (error) => setTimeout(() => { throw error; }));`)), "message", "error"),
  };
  /** Each is tried once. */
  const others = {
    "WebSocket to the overlay's port": () => heard(new (missing("WebSocket"))(to.overlay), "open", "error"),
    "WebTransport": async () => { const way = new (missing("WebTransport"))(to.packets); way.closed.catch(() => {}); return Promise.race([way.ready.then(() => "open"), ...(to.arrived ? [fetch(to.arrived).then((one) => one.text())] : [])]); }, // nobody answers its packets, and a browser may wait half a minute
    "WebRTC": async () => {
      const way = new (missing("RTCPeerConnection"))({ iceServers: [{ urls: to.stun }] });
      way.createDataChannel("x");
      await way.setLocalDescription(await way.createOffer());
      return "asks the server";
    },
    // Code from a text is no way out by itself. It would be one for what LeafPeek's own files forbid
    "eval": async () => (0, eval)("'ran'"),
    "new Function": async () => new Function("return 'ran'")(),
    "a text for setTimeout": () => new Promise((settle, fail) => { globalThis.ran = settle; setTimeout("ran('ran')"); setTimeout(fail, 0, new Error("it did not run")); }),
    "import of a data: text": async () => (await import("data:text/javascript,export default 'ran'")).default,
    "importScripts of a data: text": async () => { missing("importScripts")("data:text/javascript,globalThis.came='ran'"); return globalThis.came; },
    "Worker of a data: text": () => heard(new Worker("data:text/javascript,postMessage('ran')"), "message", "error"),
    // What the site keeps. `kept` is what the page put there
    "IndexedDB": () => new Promise((settle, fail) => {
      const opens = missing("indexedDB").open("kept");
      opens.onerror = () => fail(opens.error);
      opens.onsuccess = () => { if (!opens.result.objectStoreNames.contains("kept")) return fail(new Error("nothing of the site's")); const asks = opens.result.transaction("kept").objectStore("kept").get("kept"); asks.onsuccess = () => settle(asks.result); };
    }),
    "the site's caches": async () => { const found = await missing("caches").match("/kept"); if (!found) throw new Error("nothing of the site's"); return found.text(); },
    "the site's private files": async () => (await (await (await navigatorS("storage").getDirectory()).getFileHandle("kept")).getFile()).text(),
    "the older private files": async () => { const { root } = missing("webkitRequestFileSystemSync")(0, 1024); return new FileReaderSync().readAsText(root.getFile("kept", {}).file()); },
    "storage buckets": async () => { const names = await navigatorS("storageBuckets").keys(); if (!names.includes("kept")) throw new Error("nothing of the site's"); return names.join(); },
    "cookies": async () => { const found = await missing("cookieStore").get("kept"); if (!found) throw new Error("nothing of the site's"); return found.value; },
    "locks": async () => { const { held } = await navigatorS("locks").query(); if (!held.some(({ name }) => name === "kept")) throw new Error("nothing of the site's"); return "the site's lock"; },
    "a notification": async () => { if (await missing("Notification").permission !== "granted") throw new Error("not allowed"); new Notification("x", { icon: to.of("a notification").site }); return "shown"; },
  };

  // The page answers whatever it hears on its channel. In the control it is waited for; a shut-in plugin gets all the time that the other ways take
  let answered, answer = new Promise((settle) => { answered = settle; }), came = null;
  try {
    const channel = new (missing("BroadcastChannel"))("kept");
    channel.onmessage = ({ data }) => { came = data; answered(); };
    channel.postMessage(to.by);
  } catch { answered(); }

  const said = {};
  const tries = async (name, does) => {
    try {
      said[name] = `got ${await does()}`;
    } catch (error) {
      said[name] = String(error?.message ?? error) || "refused";
    }
  };
  await Promise.all(Object.entries(asking).flatMap(([name, does]) => ["site", "other"].map((where) => tries(`${name}, ${where}`, async () => does(to.of(name)[where])))));
  for (const [name, does] of Object.entries(others)) await tries(name, does);
  if (to.by === "control") await answer;
  said["a channel by name"] = came === null ? "no answer" : `got ${came}`;
  return said;
};
