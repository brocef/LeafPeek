// LeafPeek's reader with plugins that run shut in, whose files the test names in plugins.json beside this one: `{"ours": […], "files": […]}`, those that count as LeafPeek's own and those of strangers. No page can hand it any.
//
// The test can also have it break, as in breaking-worker.js, put its clock forward, and ask how long it was held up at a time.
import { breaks } from "./breaks.mjs";
import { rust } from "./lib/reader/rust.js";
import { work } from "./lib/reader/work.js";

const real = performance.now.bind(performance);
let forward = 0, beat = real(), longest = 0;
performance.now = () => real() + forward;
setInterval(() => { const now = real(); [longest, beat] = [Math.max(longest, now - beat), now]; }, 5);

const beside = async (name) => (await fetch(new URL(name, location.href))).text();
work(async (loading) => {
  const { ours, files } = JSON.parse(await beside("plugins.json"));
  return rust(loading, await Promise.all([...ours, ...files].map(beside)), ours.map((_, number) => number));
});

const channel = new BroadcastChannel("breaks");
channel.onmessage = ({ data }) => {
  if (data.forward) forward += data.forward;
  else if (data.held) return channel.postMessage({ held: longest });
  else if (data.anew) [longest, beat] = [0, real()];
  else if (data.inside) breaks((asked) => asked.inside === data.inside && asked.since === data.at, { how: data.how });
  else return;
  channel.postMessage("heard");
};
