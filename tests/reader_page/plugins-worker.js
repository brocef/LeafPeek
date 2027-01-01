// Stands for the reader's worker in the tests of plugins that run shut in: LeafPeek itself does not run, and the page says what is to be started. It lies among the reader's files and has their policy.
import { Channel, Channels } from "./lib/reader/plugins/channels.js";
import { PluginFiles } from "./lib/reader/plugins/files.js";
import { bytesOf } from "./lib/reader/plugins/handed.js";
import { keepsPluginsApart } from "./lib/reader/plugins/keeps-apart.js";

const files = new PluginFiles(new URL("./", location.href).href), channels = new Channels({ start: (id, handed, port) => postMessage({ type: "start_plugin", id, handed, port }, [port, ...bytesOf(handed.plugin)]), end: (id) => postMessage({ type: "end_plugin", id }) }, () => files.forGuard());
const open = new Map();

/** How often the plugins were looked at that are watched: with each look every one of them is asked. */
let asked = 0;
const asks = Channel.prototype.ask;
Channel.prototype.ask = function (question) { if (question > asked) asked = question; asks.call(this, question); };
const looks = () => asked;

const HELLO = JSON.stringify({ type: "hello", protocol: 1, leafpeek: "0.0.0", settings: {} });
const does = {
  /** `kit` and `guard` take the place of LeafPeek's own. Without `file` it is a guard alone. `watched`: whether it lives is asked, as in the whole reader. */
  start({ name, file, reads = [], events = [], tables = [], kit, guard, hello = HELLO, watched = false }) {
    const handed = (file === undefined ? files.forGuard() : files.forPlugin({ name: "made_up", file, manifest: { events, reads }, room: 5_000_000 }, tables)).then((all) => {
      if (kit !== undefined) all.plugin.kit = new TextEncoder().encode(kit).buffer;
      if (guard !== undefined) all.guard = guard;
      return all;
    });
    const tell = (what, how) => postMessage({ type: "told", name, what, how });
    const channel = channels.start(handed, { ready: () => tell("ready"), said: (text) => tell("said", text), failed: (why, log) => tell("failed", { why, log }), notLoaded: (why) => tell("broke", why), ended: (why) => tell("ended", why), answered: (question) => tell("answered", question),
      ...(watched && { silent: (seconds) => tell("ended", seconds), unstarted: (is) => tell("unstarted", { is, looks: looks() }) }) });
    open.set(name, channel);
    if (file !== undefined) channel.send(hello);
  },
  send: ({ name, text }) => open.get(name).send(text),
  ask: ({ name, question }) => open.get(name).ask(question),
  end: ({ name }) => open.get(name).end(),
  endAll: () => channels.endAll(),
  apart: async ({ name }) => postMessage({ type: "told", name, what: "apart", how: { does: await keepsPluginsApart(channels), description: navigator.userAgent } }),
  /** The reader does nothing else for so long. */
  stand: ({ milliseconds }) => { const end = performance.now() + milliseconds; while (performance.now() < end); },
  /** The answer comes after all that was on its way before. */
  sync: ({ name }) => postMessage({ type: "told", name, what: "sync" }),
};
onmessage = ({ data }) => { if (data.type === "plugin_frame") channels.frame(data.id, data.is); if (data.do) Promise.resolve(does[data.do](data)).catch((error) => postMessage({ type: "told", name: data.name, what: "broke", how: String(error?.stack ?? error) })); };
