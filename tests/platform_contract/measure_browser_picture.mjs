// The browser's half of measure_browser_picture.py: shares the window with a title, and prints one line of JSON: the size of the first and of the last picture of two
// seconds, where the stand-in's inside begins in the last one, and the kind of share.
//
//     node measure_browser_picture.mjs <the browser's program> <an empty profile folder> <the window's title>
//
// With `--made-up` in the place of the title, a canvas stands in for the shared window and the browser has no window of its own, so nothing of a screen is taken.
// It needs Node 24 and no package: the page is pressed through the browser's debugging port, over Node's own WebSocket.
import { spawn } from "node:child_process";
import { createServer } from "node:http";

const [program, profile, title] = process.argv.slice(2);
const madeUp = title === "--made-up";
const LIMIT = 45_000; // milliseconds for everything, less than measure_browser_picture.py waits, so that no browser is left behind

/** Runs in the page. The stand-in's inside is one brown (#996633), and the title bar and border are lighter or darker, so brightness finds its edges to the pixel, which the browser keeps for each
 * pixel; it keeps colour only for each block of 2 x 2. */
async function measure(made) {
  let stream;
  if (made) {
    const canvas = Object.assign(document.createElement("canvas"), { width: 1002, height: 732 }), pen = canvas.getContext("2d");
    const draw = () => {
      pen.fillStyle = "#f3f3f3";
      pen.fillRect(0, 0, 1002, 732);
      pen.fillStyle = "#996633";
      pen.fillRect(1, 31, 1000, 700);
      pen.fillStyle = `#${(Date.now() % 2 ? "f" : "0").repeat(6)}`; // it blinks, as the stand-in does
      pen.fillRect(491, 371, 20, 20);
    };
    draw();
    setInterval(draw, 100);
    stream = canvas.captureStream();
  } else {
    stream = await navigator.mediaDevices.getDisplayMedia({ video: { displaySurface: "window", frameRate: 10, width: { max: 8192 }, height: { max: 8192 } }, audio: false });
  }
  const [track] = stream.getVideoTracks();
  const reader = new MediaStreamTrackProcessor({ track }).readable.getReader();
  const until = performance.now() + 2000;
  let first = null, last = null;
  do {
    const { value: frame, done } = await reader.read();
    if (done) break;
    last?.close();
    last = frame;
    first ??= [frame.displayWidth, frame.displayHeight];
  } while (performance.now() < until);
  const { displayWidth: width, displayHeight: height } = last;
  const pen = new OffscreenCanvas(width, height).getContext("2d", { colorSpace: "srgb" });
  pen.drawImage(last, 0, 0);
  last.close();
  const { data } = pen.getImageData(0, 0, width, height);
  const inside = (x, y) => {
    const at = 4 * (y * width + x), bright = 0.2126 * data[at] + 0.7152 * data[at + 1] + 0.0722 * data[at + 2];
    return Math.abs(bright - 109) < 20;
  };
  // Along lines that miss the blinking square in the middle.
  const x = Math.round(width * 0.3), y = Math.round(height * 0.3);
  let left = x, top = y;
  while (left > 0 && inside(left - 1, y)) left -= 1;
  while (top > 0 && inside(x, top - 1)) top -= 1;
  const { displaySurface = null } = track.getSettings();
  track.stop();
  return { first, last: [width, height], begins: inside(x, y) ? [left, top] : null, surface: displaySurface };
}

const server = createServer((_, answer) => answer.setHeader("Content-Type", "text/html").end("<!doctype html><title>LeafPeek measures</title>"));
await new Promise((ready) => server.listen(0, "127.0.0.1", ready));
const address = `http://127.0.0.1:${server.address().port}/`;
const browser = spawn(program, [`--user-data-dir=${profile}`, "--remote-debugging-port=0", "--no-first-run", "--no-default-browser-check", "--disable-background-networking", "--disable-sync",
  "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1", ...(madeUp ? ["--headless", "--use-mock-keychain"] : [`--auto-select-desktop-capture-source=${title}`, "--window-size=500,300"]), "about:blank"],
{ stdio: ["ignore", "ignore", "pipe"] });
const late = setTimeout(() => {
  console.log(`it was not done within ${LIMIT / 1000} seconds`);
  browser.kill();
  process.exit(1);
}, LIMIT);
try {
  const debugging = await new Promise((found, failed) => {
    let said = "";
    browser.stderr.on("data", (part) => {
      const match = /DevTools listening on (ws:\S+)/.exec((said += part));
      if (match) found(match[1]);
    });
    browser.on("error", failed);
    browser.on("exit", (code) => failed(new Error(`the browser ended with exit code ${code}: ${said.slice(-500)}`)));
  });
  const socket = new WebSocket(debugging);
  await new Promise((open, failed) => Object.assign(socket, { onopen: open, onerror: () => failed(new Error("the browser's debugging port did not answer")) }));
  const waiting = new Map(), loaded = Promise.withResolvers();
  let asked = 0;
  socket.onmessage = ({ data }) => {
    const { id, result, error, method } = JSON.parse(data);
    if (method === "Page.loadEventFired") loaded.resolve();
    if (id === undefined) return;
    const [found, failed] = waiting.get(id);
    waiting.delete(id);
    if (error) failed(new Error(error.message));
    else found(result);
  };
  const ask = (method, params = {}, sessionId = undefined) => new Promise((found, failed) => {
    waiting.set((asked += 1), [found, failed]);
    socket.send(JSON.stringify({ id: asked, method, params, sessionId }));
  });
  const { targetId } = await ask("Target.createTarget", { url: "about:blank" });
  const { sessionId } = await ask("Target.attachToTarget", { targetId, flatten: true });
  await ask("Page.enable", {}, sessionId);
  await ask("Page.navigate", { url: address }, sessionId);
  await loaded.promise;
  // `userGesture`: the browser opens its chooser only after a press.
  const { result, exceptionDetails } = await ask("Runtime.evaluate", { expression: `(${measure})(${madeUp})`, awaitPromise: true, returnByValue: true, userGesture: true }, sessionId);
  if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? exceptionDetails.text);
  console.log(JSON.stringify(result.value));
  await ask("Browser.close").catch(() => undefined);
} catch (error) {
  console.log(String(error?.message ?? error));
  process.exitCode = 1;
} finally {
  clearTimeout(late);
  browser.kill();
  server.close();
  server.closeAllConnections();
}
