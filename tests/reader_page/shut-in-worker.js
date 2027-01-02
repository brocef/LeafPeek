// LeafPeek's reader with plugins that run shut in, whose files the test names in plugins.json beside this one: `{"ours": […], "files": […]}`, those that count as LeafPeek's own and those of strangers. No page can hand it any.
// Where the page shares something without pictures it makes its own, for browsers in which a page cannot hand it those of a canvas.
//
// The test can also have it break, as in breaking-worker.js, put its clock forward, and ask how long it was held up at a time.
import { breaks } from "./breaks.mjs";
import { rust } from "./lib/reader/rust.js";
import { work } from "./lib/reader/work.js";

const real = performance.now.bind(performance);
let forward = 0, beat = real(), longest = 0;
performance.now = () => real() + forward;
setInterval(() => { const now = real(); [longest, beat] = [Math.max(longest, now - beat), now]; }, 5);

/** Pictures of a window in which nothing can be read. */
function drawn() {
  const canvas = new OffscreenCanvas(1280, 720), pen = canvas.getContext("2d");
  let timer;
  return new ReadableStream({
    start(to) { timer = setInterval(() => { pen.fillStyle = `rgb(${Math.random() * 255} 0 0)`; pen.fillRect(0, 0, 9, 9); to.enqueue(new VideoFrame(canvas, { timestamp: real() * 1000 })); }, 100); },
    cancel: () => clearInterval(timer),
  });
}

/** Tells the page of each database that goes to a plugin, how many bytes go into the browser's storage, and when a note of what was not kept is there. */
const storage = new BroadcastChannel("storage"), { put } = IDBObjectStore.prototype, { postMessage: posts } = MessagePort.prototype;
IDBObjectStore.prototype.put = function (value, ...more) {
  if (value instanceof Uint8Array) {
    storage.postMessage({ put: value.length });
    if (value.length < 300 && new TextDecoder().decode(value).includes('"since"')) this.transaction.addEventListener("complete", () => storage.postMessage({ noted: true }));
  }
  return put.call(this, value, ...more);
};
MessagePort.prototype.postMessage = function (message, ...more) {
  posts.call(this, message, ...more);
  if (message?.bytes && message.file?.includes('"may_become"')) storage.postMessage({ read: true });
};

const beside = async (name) => (await fetch(new URL(name, location.href))).text();
work(async (loading) => {
  const { ours, files } = JSON.parse(await beside("plugins.json"));
  return rust(loading, await Promise.all([...ours, ...files].map(beside)), ours.map((_, number) => number));
});

const hears = self.onmessage;
self.onmessage = (event) => hears(event.data.type === "share" && !event.data.pictures ? { data: { ...event.data, pictures: drawn() } } : event);

const channel = new BroadcastChannel("breaks");
channel.onmessage = ({ data }) => {
  if (data.forward) forward += data.forward;
  else if (data.held) return channel.postMessage({ held: longest });
  else if (data.anew) [longest, beat] = [0, real()];
  else if (data.inside) breaks((asked) => asked.inside === data.inside && asked.since === data.at, { how: data.how });
  else return;
  channel.postMessage("heard");
};
