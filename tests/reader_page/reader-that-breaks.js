// LeafPeek's reader on a page, which can be had to break, for the pages of the tests that do so. A canvas stands in for the game's window.
import { BrowserReader } from "/lib/reader/index.js";

export const PART = "a-made-up-part";

/** Settles once `found` gives something, asked after each change of the reader. The test has a limit of time for all of it (tests/browser/page.mjs). */
export function until(reader, found) {
  void step(`waits for ${found}`);
  return new Promise((done) => {
    const look = () => {
      const what = found(reader.current(), reader.connection.current().view);
      if (!what) return;
      stop.forEach((one) => one());
      done(what);
    };
    const stop = [reader.subscribe(look), reader.connection.subscribe(look)];
    look();
  });
}
export const plugin = (view, name) => view?.plugins.find((one) => one.name === name);
export const days = (view) => plugin(view, "market_analyzer")?.settings.lookback_days;
export const faults = (reader) => reader.lines().filter((line) => line.includes("LeafPeek broke")).length;
export const set = (reader, value) => reader.connection.send({ type: "setting", owner: "market_analyzer", name: "lookback_days", value });

const channel = new BroadcastChannel("breaks");
export async function breaks(what) {
  void step(`has it break ${JSON.stringify(what)}`);
  const heard = new Promise((done) => channel.addEventListener("message", done, { once: true }));
  channel.postMessage(what);
  await heard;
}

export async function shareOf(address) {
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

export async function begun(worker = "breaking-worker.js") {
  const reader = new BrowserReader(`/reader/1-0/${worker}`, { keep: PART });
  await until(reader, ({ stage }) => stage === "ready");
  const over = reader.read(await shareOf("/picture.png"));
  await until(reader, (_, view) => view?.values?.level?.value === 41 && plugin(view, "market_analyzer")?.on);
  return { reader, over };
}
export const goesOn = async (reader, broken) => {
  await until(reader, ({ look }, view) => faults(reader) === broken && view?.values?.level?.value === 41 && look.problem === null && plugin(view, "market_analyzer")?.on);
  const { stage, sharing, restarted, keeping } = reader.current(), { view, state } = reader.connection.current();
  return { stage, sharing, restarted, keeping: keeping.state, state, notices: view.notices, days: days(view) };
};
