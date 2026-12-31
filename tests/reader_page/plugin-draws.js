// Has LeafPeek's whole reader run plugins that are shut in, and tells the test's server what the views show of them. A canvas stands in for the game's window, so nothing of a screen is taken.
import { BrowserReader } from "/lib/reader/index.js";
import { tell } from "/plugins.js";

const plugin = (view, name) => view?.plugins.find((one) => one.name === name);
const frames = () => document.querySelectorAll("iframe").length;

async function shareOf(address) {
  const picture = new Image();
  picture.src = address;
  await picture.decode();
  const canvas = Object.assign(document.createElement("canvas"), { width: picture.width, height: picture.height }), pen = canvas.getContext("2d", { colorSpace: "srgb" });
  const draw = () => pen.drawImage(picture, 0, 0);
  draw();
  const drawing = setInterval(draw, 100), track = canvas.captureStream().getVideoTracks()[0];
  let end;
  const ended = new Promise((settle) => (end = settle));
  const stop = () => { clearInterval(drawing); track.stop(); end("page"); };
  return { pictures: new MediaStreamTrackProcessor({ track }).readable, browser: "Google Chrome 159 on MacIntel", ended, stop, source: () => ({ surface: "window", scale: 2 }) };
}

try {
  const reader = new BrowserReader("/reader/1-0/shut-in-worker.js"), came = []; // each look and each view, in the order in which the page got them
  let looked = null, viewed = null;
  reader.subscribe(() => { const { look } = reader.current(); if (look !== looked) { looked = look; came.push({ at: performance.now(), look }); } });
  reader.connection.subscribe(() => { const { view } = reader.connection.current(); if (view && view !== viewed) { viewed = view; came.push({ at: performance.now(), view }); } });
  /** Settles once `found` gives something of the newest view. The test has a limit of time for all of it (tests/browser/page.mjs). */
  const until = (found) => {
    void step(`waits for ${found}`);
    return new Promise((done) => {
      const look = () => {
        const what = found(reader.connection.current().view);
        if (!what) return;
        stop.forEach((one) => one());
        done(what);
      };
      const stop = [reader.subscribe(look), reader.connection.subscribe(look)];
      look();
    });
  };
  const rowsOf = (view) => plugin(view, "price_watch")?.panel.find(({ type }) => type === "table")?.rows;
  const told = (view, name) => plugin(view, name)?.data;
  const seen = {};

  const share = await shareOf("/picture.png"), over = reader.read(share);
  const first = await until((view) => rowsOf(view) && plugin(view, "kill_counter").panel.length > 0 && told(view, "times") && view);
  seen.counter = plugin(first, "kill_counter").panel;
  seen.shop = { rows: rowsOf(first).length, outlines: plugin(first, "price_watch").shapes.length, from: plugin(first, "price_watch").from };
  seen.frames = frames();

  seen.answer = await reader.connection.send({ type: "click", plugin: "times", id: "again" });
  seen.clicks = await until((view) => told(view, "times").clicks);

  // One of them is always late, and one hangs from its third drawing on
  const from = came.length;
  await until((view) => told(view, "times")?.count > told(first, "times").count + 10);
  const part = came.slice(from), looks = part.filter(({ look }) => look), views = part.filter(({ view }) => view);
  seen.pace = { looks: looks.length, views: views.length, late: views.some(({ view }) => told(view, "late")?.count > 3), hangs: told(viewed, "hangs"), problems: viewed.plugins.map(({ problem }) => problem).filter(Boolean) };
  seen.log = reader.lines().filter((line) => /ERROR|WARNING/.test(line));

  void step("has it break over what a plugin says");
  const channel = new BroadcastChannel("breaks"), heard = new Promise((done) => channel.addEventListener("message", done, { once: true })), before = told(viewed, "times");
  channel.postMessage({ inside: "page_heard", at: 0, how: "stack" });
  await heard;
  await until(() => reader.current().restarted);
  channel.postMessage({ forward: 45_000 }); // milliseconds: a stranger's plugin waits so long after any end
  const after = await until((view) => reader.current().restarted && told(view, "times")?.run !== before.run && told(view, "times"));
  seen.anew = { count: after.count <= 3, back: after.back || before.back, frames: frames(), broke: reader.lines().filter((line) => line.includes("LeafPeek broke")).length };

  void step("shares a second time");
  share.stop();
  await over;
  const again = await shareOf("/picture.png"), secondOver = reader.read(again);
  const later = await until((view) => told(view, "times")?.count > after.count + 15 && rowsOf(view) && told(view, "times"));
  seen.again = { same: later.run === after.run, back: later.back, frames: frames() };

  void step("ends");
  seen.finished = await reader.finish();
  await secondOver;
  seen.atTheEnd = frames();
  await tell("/told", seen);
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
