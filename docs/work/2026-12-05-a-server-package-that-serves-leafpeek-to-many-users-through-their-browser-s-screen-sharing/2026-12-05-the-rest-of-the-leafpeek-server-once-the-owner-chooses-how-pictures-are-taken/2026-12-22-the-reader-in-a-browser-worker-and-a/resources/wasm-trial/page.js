// The trial's own part of the page: the strip on top, the share, and the answers to the app's two questions (/view and /send), which come from the worker in
// this page and never reach the server. (With `--overlay` the worker passes the values on to it, at another address.) The app below the strip is the one that `leafpeek run` serves, unchanged.
const appAddress = document.querySelector("script[data-app]").dataset.app;
const settings = await (await fetch("/trial/settings.json")).json();

const strip = document.createElement("header");
strip.id = "trial";
strip.innerHTML = `<button id="trial-share" disabled></button><button id="trial-stop" hidden>Stop sharing</button>
  <span id="trial-say" role="status"></span><span id="trial-numbers"></span><span id="trial-python"></span><button id="trial-report" hidden>Copy a report</button><p id="trial-problem" role="alert" hidden></p>
  <textarea id="trial-text" aria-label="The report" readonly hidden></textarea>`;
document.body.prepend(strip);
const at = (name) => document.getElementById(`trial-${name}`);
const say = (text) => (at("say").textContent = text);
const lasting = { overlay: null, size: null, interface: null }; // what holds for longer, by what it is about
let passing = null; // what holds for the last picture
const problem = (text) => {
  passing = text;
  at("problem").textContent = [...Object.values(lasting), passing].filter(Boolean).join(" ");
  at("problem").hidden = !at("problem").textContent;
};
const note = (about, text) => {
  lasting[about] = text;
  problem(passing);
};

const testing = settings.pictures > 0;
const SHARE = testing ? "Read the test pictures" : "Share the game's window";
at("share").textContent = SHARE;

// ---- the reader's worker

const worker = new Worker("/trial/worker.js", { type: "module" });
let following = false; // whether the overlay goes with this share
let view = null, broken = false, track = null, asked = 0, allRows = null, newReport = null;
const answers = new Map();

const browserName = (() => { // the same words as the page of `leafpeek browser-share`: the host reads the system at the end
  const known = navigator.userAgentData?.brands?.find((b) => !/Not.A.Brand|Chromium/.test(b.brand));
  const system = settings.letters ? { windows: "Win32", mac: "MacIntel" }[settings.letters] : navigator.platform;
  return `${known ? `${known.brand} ${known.version}` : navigator.userAgent} on ${system}`;
})();

function failed(why) {
  broken = true;
  track?.stop();
  for (const answer of answers.values()) answer(null);
  answers.clear();
  at("share").disabled = true;
  at("share").hidden = false;
  at("stop").hidden = true;
  at("numbers").textContent = "";
  say("LeafPeek's reader has stopped. Load the page again to start it anew.");
  problem(`What went wrong: ${why}`);
  keepReport();
}
worker.onerror = (event) => failed(event.message || "the worker could not be started");
worker.onmessage = ({ data: m }) => {
  if (m.view !== undefined) view = m.view;
  else if (m.answer !== undefined) {
    answers.get(m.answer)?.(m);
    answers.delete(m.answer);
  } else if (m.numbers) showNumbers(m.numbers);
  else if (m.problem !== undefined) problem(m.problem);
  else if (m.progress) say(m.progress);
  else if (m.ready) ready(m);
  else if (m.ended) ended(m.why);
  else if (m.overlay) following = false, note("overlay", "The overlay is closed. It comes back when you share again. If you did not close it, the terminal may say why.");
  else if (m.saved === false) problem(`What LeafPeek keeps could not be saved in this browser: ${m.why}`);
  else if (m.rows) allRows?.(m.rows);
  else if (m.report) newReport?.(m.report);
  else if (m.failed) failed(m.failed);
};

// ---- the app's two questions

const fromServer = window.fetch.bind(window);
window.fetch = async (address, options) => {
  if (address === "/view") {
    if (broken || view === null) throw new TypeError("the reader does not answer");
    return new Response(view, { headers: { "Content-Type": "application/json" } });
  }
  if (address === "/send") {
    if (broken) throw new TypeError("the reader does not answer");
    const ask = (asked += 1);
    const answer = await new Promise((done) => {
      answers.set(ask, done);
      worker.postMessage({ send: options.body, ask });
    });
    if (answer === null) throw new TypeError("the reader does not answer");
    return answer.taken ? new Response(null, { status: 204 }) : new Response(answer.reason, { status: 400 });
  }
  return fromServer(address, options);
};

// ---- the strip

async function ready({ ready: versions, ms }) {
  at("python").textContent = `Reading in this browser (Python ${versions.python} on WebAssembly)${settings.overlay ? " · the values, not the pictures, go to the overlay through the program on this computer" : ""}`;
  at("python").title = `NumPy ${versions.numpy}, OpenCV ${versions.opencv}. Started in ${(ms / 1000).toFixed(1)} seconds.`;
  say(testing ? "Test: pictures from a folder, no game." : "Ready. Press the button and choose the game's window.");
  at("share").disabled = false;
  await import(appAddress);
}

const NORMAL_SIZE = "The game's interface is at normal size, so only the status bar can be read from a browser. Put the game's window on a Retina screen, or choose UI Size Ideal at 2560 x 1440.";
function showNumbers({ count, perSecond, median, slowest, size, bar, known, scale, still }) {
  const pace = perSecond === null ? "" : `${perSecond.toFixed(1)} pictures a second · `;
  at("numbers").textContent = `${pace}reading takes ${Math.round(median)} ms, at most ${Math.round(slowest)} ms · ${size}${bar ? `, ${bar} rows of title bar cut off` : ""}${still ? " · the window is not changing" : ""}`;
  note("size", following && !known ? `The size ${size} is not one this trial knows, so nothing was cut off it: the overlay's drawings may sit too low or too high. The README says how to set it (--title-bar).` : null);
  note("interface", scale === 1 ? NORMAL_SIZE : null);
  at("numbers").title = `The last 60 of ${count} pictures. The plugins' time is not in it.`;
}

function ended(why) {
  track?.stop();
  track = null;
  shares.ended += 1;
  keepReport();
  for (const about in lasting) note(about, null);
  at("numbers").textContent = "";
  at("stop").hidden = true;
  at("share").hidden = false;
  at("share").textContent = testing ? SHARE : "Share again";
  say(why ? `Sharing ended: ${why}` : "Sharing has ended. The last values stay. Share again to go on; nothing is loaded anew.");
}

/** Follows a stream of pictures, wherever it comes from. */
function follow(stream) {
  track = stream.getVideoTracks()[0];
  track.contentHint = "detail";
  const readable = new MediaStreamTrackProcessor({ track, maxBufferSize: 1 }).readable;
  const surface = testing ? "window" : track.getSettings().displaySurface; // in a picture of the whole screen the overlay would be read too
  const overlay = surface === "window" ? settings.overlay : null;
  following = Boolean(overlay);
  shares.started += 1;
  shares.overlay ||= following;
  at("report").hidden = false;
  worker.postMessage({ follow: readable, browser: browserName, overlay }, [readable]);
  at("report").textContent = "Copy a report";
  problem(null);
  note("overlay", settings.overlay && !overlay ? "The overlay needs a share of the game's window, not of a screen or a tab. Stop sharing and choose the window to have it." : null);
  say(testing ? "Reading the test pictures." : "Reading. You can go back to the game; leave this tab open.");
  at("share").hidden = true;
  at("stop").hidden = false;
}

async function chosenWindow() {
  const controller = new CaptureController();
  controller.setFocusBehavior("no-focus-change"); // the browser would otherwise bring the chosen window to the front
  return navigator.mediaDevices.getDisplayMedia({ controller, video: { displaySurface: "window", frameRate: 10, width: { max: 8192 }, height: { max: 8192 } }, audio: false });
}

at("share").addEventListener("click", async () => {
  at("share").disabled = true;
  try {
    follow(testing ? await (await import("/trial/test-pictures.js")).drawn(settings.pictures) : await chosenWindow());
  } catch (error) {
    say(error.name === "NotAllowedError" ? "No window was shared. Press the button to choose one." : `Sharing could not be started: ${error.message}`);
  } finally {
    at("share").disabled = broken;
  }
});
at("stop").addEventListener("click", () => track?.stop());

// ---- the report: numbers about speed, for whoever looks after this trial. Nothing read from the game is in it (report.js), and it goes nowhere but to the clipboard.
// The newest one is kept in this browser, so that there is still one after the page was closed or the reader failed.
const shares = { started: 0, ended: 0, overlay: false };
const KEPT = "leafpeek-trial-report";
const system = browserName;
let lastReport = null;
async function makeReport() {
  if (shares.started) { // also after a failure: the worker still holds its numbers, unless it is gone
    const numbers = await Promise.race([new Promise((done) => {
      newReport = done;
      worker.postMessage({ report: true });
    }), new Promise((done) => setTimeout(done, 10_000, null))]); // a reader that hangs gives none
    if (numbers) lastReport = numbers;
  }
  return { browser: system, "test pictures": testing, shares: { ...shares, "sharing now": track !== null }, "reader failed": broken, ...lastReport };
}
async function keepReport() {
  try {
    localStorage.setItem(KEPT, JSON.stringify(await makeReport()));
  } catch {
    // without it, only the report of a loaded page can be copied
  }
}
setInterval(() => shares.started && !broken && keepReport(), 60_000);
at("report").hidden = localStorage.getItem(KEPT) === null;
at("report").addEventListener("click", async () => {
  const text = shares.started ? JSON.stringify(await makeReport(), null, 1) : JSON.stringify({ "from an earlier page": JSON.parse(localStorage.getItem(KEPT)) }, null, 1);
  at("text").value = text;
  try {
    await navigator.clipboard.writeText(text);
    at("report").textContent = "Copied";
    at("text").hidden = true;
  } catch { // the browser refused: it is shown, to be copied by hand
    at("report").textContent = "Copy a report";
    at("text").hidden = false;
    at("text").select();
  }
});

if (settings.overlay) addEventListener("pagehide", () => navigator.sendBeacon(`${settings.overlay}end`)); // so that nothing stays on the game
addEventListener("visibilitychange", () => worker.postMessage({ hidden: document.hidden }));
/** For a developer at the browser's console: the times of every picture so far. No value and no picture is in it. */
window.trialRows = () => new Promise((done) => {
  allRows = done;
  worker.postMessage({ rows: true });
});

// ---- the start

if (typeof MediaStreamTrackProcessor !== "function" || (!testing && typeof CaptureController !== "function")) {
  say("This browser cannot do it. Open the page in Chrome or Edge on a computer.");
} else {
  say("Another tab has LeafPeek open. Close that one, and this one goes on.");
  // Two tabs would overwrite what the other keeps. The lock is given back when the page goes.
  navigator.locks.request("leafpeek-trial", () => {
    navigator.storage?.persist?.().catch(() => {});
    worker.postMessage({ start: { python: settings.python, browser: browserName, titleBar: settings.titleBar } });
    return new Promise(() => {});
  });
}
