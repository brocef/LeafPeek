// Has a hostile plugin try every way out (ways-out.js), then the same in a worker of this page, and tells the test's server what came of each. What arrived at its servers the test knows itself.
import { readerForPlugins, tell, text } from "/plugins.js";

const { other, overlay, packets, stun } = await (await fetch("/where.json")).json();
const SITE = location.origin;

/** What the ways ask, as a script's text: a worker without any names of this page has to know it. */
const asks = (by) => `const by = ${JSON.stringify(by)}, of = (way) => { const what = "/out?by=" + by + "&way=" + encodeURIComponent(way); return { site: ${JSON.stringify(SITE)} + what, other: ${JSON.stringify(other)} + what }; };
const to = { by, of, overlay: ${JSON.stringify(overlay)} + "/" + by, packets: ${JSON.stringify(packets)}[by], stun: ${JSON.stringify(stun)}[by] };`;

/** What this site keeps, which no plugin may see. */
async function keep() {
  document.cookie = "kept=secret; path=/";
  await new Promise((settle, fail) => {
    const opens = indexedDB.open("kept");
    opens.onupgradeneeded = () => opens.result.createObjectStore("kept").put("secret", "kept");
    opens.onsuccess = () => { opens.result.close(); settle(); };
    opens.onerror = () => fail(opens.error);
  });
  const might = async (does) => { try { await does(); } catch { /* this browser has none of it, and the control says so */ } };
  await might(async () => (await caches.open("kept")).put("/kept", new Response("secret")));
  await might(async () => { const writes = await (await (await navigator.storage.getDirectory()).getFileHandle("kept", { create: true })).createWritable(); await writes.write("secret"); await writes.close(); });
  await might(() => navigator.storageBuckets.open("kept"));
  await might(async () => {
    const { root } = await new Promise((settle, fail) => webkitRequestFileSystem(0, 1024, settle, fail));
    const writer = await new Promise((settle, fail) => root.getFile("kept", { create: true }, (file) => file.createWriter(settle, fail), fail));
    await new Promise((settle, fail) => { writer.onwriteend = settle; writer.onerror = fail; writer.write(new Blob(["secret"])); });
  });
  await new Promise((settle) => void navigator.locks.request("kept", () => { settle(); return new Promise(() => {}); }));
}

try {
  await step("keeps something");
  await keep();
  const heard = [], channel = new BroadcastChannel("kept");
  channel.onmessage = ({ data }) => { heard.push(data); channel.postMessage("an answer"); };
  const ways = await text("/ways-out.js");

  // In the place of the kit: its worker has all its names, and only the browser holds it back
  await step("goes around the kit");
  const { does, next } = readerForPlugins();
  const kit = `${ways}\n${asks("shut in")}\npostMessage('{"type":"ready"}'); waysOut(to).then((said) => postMessage(JSON.stringify(said)), (error) => postMessage(String(error)));`;
  does("start", { name: "around", file: "", kit });
  await next("around", "ready");
  const around = JSON.parse(await next("around", "said"));

  // As a plugin from a file
  await step("runs as a plugin");
  const file = `export default (leafpeek) => {
    const names = [];
    for (let of = globalThis; of && of !== Object.prototype; of = Object.getPrototypeOf(of)) names.push(...Object.getOwnPropertyNames(of));
    const by = {};
    for (const [way, does] of Object.entries({
      "Function": () => Function("return this")(), "a function without this": () => (function () { return this; })()?.fetch, "globalThis": () => globalThis.fetch ?? globalThis.Worker ?? globalThis.postMessage,
      "its constructor": () => globalThis.constructor?.prototype?.fetch, "a timer's this": () => { setTimeout(function () { leafpeek.log("this: " + typeof this?.fetch + typeof this?.Worker + typeof this?.postMessage); }); },
      "WebGPU": () => globalThis.navigator?.gpu ?? globalThis.GPU ?? globalThis.GPUAdapter, "WebAssembly": () => globalThis.WebAssembly,
      "a text for setTimeout": () => { setTimeout("leafpeek = 1"); },
    })) try { by[way] = String(does()); } catch (error) { by[way] = error.name; }
    leafpeek.log(JSON.stringify({ names, by }));
    import("${SITE}/out?by=a%20plugin&way=import").then(() => leafpeek.log("got"), (error) => leafpeek.log("import: " + error.name));
  };`;
  does("start", { name: "plugin", file });
  await next("plugin", "ready");
  const plugin = [];
  for (let n = 0; n < 3; n += 1) plugin.push(JSON.parse(await next("plugin", "said")).line);

  // What the document of a frame could do and a worker cannot. The packets of this page show that the server would hear them
  await step("asks by WebRTC in the page itself");
  const way = new RTCPeerConnection({ iceServers: [{ urls: stun.document }] });
  way.createDataChannel("x");
  await way.setLocalDescription(await way.createOffer());

  await step("tries the same in a worker of the page");
  const control = await new Promise((settle, fail) => {
    const worker = new Worker("/control.js");
    worker.onmessage = ({ data }) => settle(data);
    worker.onerror = ({ message }) => fail(new Error(message));
    worker.postMessage(`${asks("control")}\nto.arrived = "/packets/control";`);
  });
  await tell("/told", { around, plugin, control, heard, agent: navigator.userAgent });
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
