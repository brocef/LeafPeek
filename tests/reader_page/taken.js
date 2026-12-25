// Takes a picture for somebody else with LeafPeek's reader, for tests/test_reader_in_browser.py. A canvas stands in for the game's window, so nothing of a screen is taken.
import { BrowserReader } from "/lib/reader/index.js";

const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });

/** A share whose window holds this picture, drawn anew each 100 ms, so that the stream gives pictures although nothing changes. */
async function sharedPicture(address, surface) {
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
  return { pictures: new MediaStreamTrackProcessor({ track }).readable, browser: "Google Chrome 159 on MacIntel", ended, stop, source: () => ({ surface, scale: 2 }) };
}

/** The pixels as a file that keeps them exactly. */
function png(pixels, width, height) {
  const canvas = Object.assign(document.createElement("canvas"), { width, height });
  canvas.getContext("2d", { colorSpace: "srgb" }).putImageData(new ImageData(pixels, width, height), 0, 0);
  return canvas.toDataURL("image/png").split(",")[1];
}

try {
  const { worker, pictures } = await (await fetch("/what.json")).json();
  const reader = new BrowserReader(worker), found = [];
  for (const [address, surface] of pictures) {
    const share = await sharedPicture(address, surface), over = reader.read(share);
    await new Promise((read) => { const stop = reader.subscribe(() => reader.current().look && (stop(), read())); });
    const asked = performance.now(), taken = await reader.takePicture({ after: 1 });
    const { covered, nearlyWhole, width, height, view, ...rest } = taken;
    found.push({ ...rest, waited: performance.now() - asked, ...(taken.taken && { covered: png(covered, width, height), nearlyWhole: png(nearlyWhole, width, height), level: view.values.level.value }) });
    share.stop();
    await over;
  }
  await tell("/told", found);
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
