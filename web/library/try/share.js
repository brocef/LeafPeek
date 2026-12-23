// The plain page of the share kit: what the kit tells the page, what it tells the worker, and the newest picture, drawn small.
import { chooseWindow, missing } from "../dist/share/index.js";

const at = (id) => document.getElementById(id);
const say = (id, text) => (at(id).textContent = text);
const worker = new Worker("share-worker.js", { type: "module" });
const seen = at("seen").transferControlToOffscreen();
worker.postMessage({ seen }, [seen]);

let share = null, picture = null, failed = false;

function showSource() {
  const { surface, scale } = share.source();
  say("source", `Shared: ${surface}. The screen's scale: ${scale ?? "not said"}. The browser: ${share.browser}.`);
}

worker.onmessage = ({ data }) => {
  if (data.ended) say("worker", `The worker: ended after ${data.count} pictures${data.error ? `, with an error: ${data.error}` : ""}.`);
  else say("worker", `The worker: ${data.count} pictures taken, the last ${data.size}.`);
  if (data.resized && share) showSource(); // the window may stand on another screen now
  if (data.error) share?.stop(); // the browser does not know that nobody reads any more
};

worker.onerror = ({ message }) => {
  failed = true;
  worker.terminate(); // the reader's end, since it may tell none itself
  at("seen").remove(); // and with it the last picture
  say("worker", `The worker: failed (${message ?? "it did not load"}). Load this page again.`);
  at("choose").disabled = at("made-up").disabled = true;
  share?.stop();
};

async function begin() {
  at("choose").disabled = at("made-up").disabled = true;
  try {
    share = await chooseWindow();
  } catch (error) {
    share = null;
    say("page", `The page: nothing is shared (${error.name}: ${error.message}).`);
    at("choose").disabled = at("made-up").disabled = failed;
    return;
  }
  if (failed) share.stop(); // the worker failed while the chooser was open
  say("page", "The page: the share has begun.");
  showSource();
  at("stop").disabled = false;
  worker.postMessage({ pictures: share.pictures }, [share.pictures]);
  const by = await share.ended;
  share = null;
  say("page", `The page: the share has ended, by the ${by}.`);
  at("stop").disabled = at("size").disabled = true;
  at("choose").disabled = at("made-up").disabled = failed;
}

at("choose").onclick = begin;
at("stop").onclick = () => share.stop();

// A made-up picture: a canvas stands in for the window for this one call, so that no chooser opens and nothing of the screen is taken.
at("made-up").onclick = () => {
  const canvas = Object.assign(document.createElement("canvas"), { width: 1366, height: 796 }); // a window of 1366 x 768 with a Mac's title bar
  const pen = canvas.getContext("2d");
  let drawn = 0;
  const draw = () => {
    if (!picture) return;
    pen.fillStyle = drawn % 2 ? "teal" : "navy";
    pen.fillRect(0, 0, canvas.width, canvas.height);
    pen.fillStyle = "white";
    pen.font = `${canvas.height / 4}px sans-serif`;
    pen.fillText(String(drawn++), canvas.width / 10, canvas.height / 2);
    setTimeout(draw, 100);
  };
  const devices = navigator.mediaDevices;
  devices.getDisplayMedia = async () => {
    picture = canvas.captureStream();
    draw();
    return picture;
  };
  void begin().finally(() => (picture = null));
  delete devices.getDisplayMedia; // the browser's own again
  at("size").disabled = false;
  at("size").onclick = () => Object.assign(canvas, canvas.width === 1366 ? { width: 2732, height: 1592 } : { width: 1366, height: 796 });
};

const lacking = missing();
if (lacking.length > 0) {
  say("page", `This browser has no ${lacking.join(" and no ")}, so it cannot share.`);
  at("choose").disabled = at("made-up").disabled = true;
}
