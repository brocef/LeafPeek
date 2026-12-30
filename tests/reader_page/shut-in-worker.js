// LeafPeek's reader with plugins that run shut in, whose files the test names in plugins.json beside this one. No page can hand it any. The test can also have it break, as in breaking-worker.js.
import { breaks } from "./breaks.mjs";
import { rust } from "./lib/reader/rust.js";
import { work } from "./lib/reader/work.js";

const beside = async (name) => (await fetch(new URL(name, location.href))).text();
work(async (loading) => rust(loading, await Promise.all(JSON.parse(await beside("plugins.json")).map(beside))));

const channel = new BroadcastChannel("breaks");
channel.onmessage = ({ data: { inside, at, how } }) => {
  breaks((asked) => asked.inside === inside && asked.since === at, { how });
  channel.postMessage("heard");
};
